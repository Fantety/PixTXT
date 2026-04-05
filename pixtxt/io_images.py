from pathlib import Path

from PIL import Image
from PIL import ImageSequence

from .codec import decode_rle, decode_rows
from .errors import PixTXTSemanticError
from .models import AnimDef, ImageDef, PaletteDef, PixTXTDocument, SheetDef, SheetItem
from .validator import validate_doc


_SYMBOL_POOL = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!$%&()+-/:;<=>?[]^_{|}~"


def from_image(
    path: str | Path,
    palette_mode: str = "global",
    frame_mode: str = "first",
    cell: tuple[int, int] | None = None,
    grid: tuple[int, int] | None = None,
    sheet_id: str | None = None,
    anim_id: str | None = None,
    frame_fps: int = 8,
    frame_loop: int = 1,
    naming: str = "index",
    use_source_timing: bool = False,
) -> PixTXTDocument:
    if palette_mode != "global":
        raise ValueError("palette_mode must be 'global'")
    if frame_mode not in {"first", "all"}:
        raise ValueError("frame_mode must be 'first' or 'all'")
    if (cell is None) != (grid is None):
        raise ValueError("cell and grid must be provided together")
    if frame_fps <= 0:
        raise ValueError("frame_fps must be > 0")
    if frame_loop not in (0, 1):
        raise ValueError("frame_loop must be 0 or 1")
    if naming not in {"index", "rowcol"}:
        raise ValueError("naming must be 'index' or 'rowcol'")

    image_path = Path(path)
    rgba_frames, frame_durations_ms = _load_rgba_frames(image_path, frame_mode)

    if cell is not None and grid is not None:
        if len(rgba_frames) > 1:
            raise ValueError("cell/grid slicing currently supports frame_mode='first' only")
        matrices_rgba = _slice_sheet_rgba(rgba_frames[0], cell, grid)
        image_defs, color_to_symbol = _encode_images_from_rgba_matrices(
            matrices_rgba,
            id_builder=lambda idx: _build_image_id(image_path.stem, idx, naming, grid),
        )

        items: list[SheetItem] = []
        for idx, image in enumerate(image_defs):
            x = idx % grid[0]
            y = idx // grid[0]
            items.append(SheetItem(image_id=image.image_id, x=x, y=y))

        colors = _colors_from_symbol_map(color_to_symbol)
        return PixTXTDocument(
            palettes=[PaletteDef(name="global", colors=colors)],
            images=image_defs,
            sheets=[
                SheetDef(
                    sheet_id=sheet_id or f"{image_path.stem}_sheet",
                    cell_width=cell[0],
                    cell_height=cell[1],
                    grid_width=grid[0],
                    grid_height=grid[1],
                    items=items,
                )
            ],
        )

    matrices_rgba = [_rgba_to_matrix(frame) for frame in rgba_frames]
    image_defs, color_to_symbol = _encode_images_from_rgba_matrices(
        matrices_rgba,
        id_builder=lambda idx: _build_image_id(image_path.stem, idx, naming),
    )

    anims: list[AnimDef] = []
    if len(image_defs) > 1:
        resolved_fps = frame_fps
        if use_source_timing:
            resolved_fps = _fps_from_durations(frame_durations_ms, fallback_fps=frame_fps)
        anims.append(
            AnimDef(
                anim_id=anim_id or f"{image_path.stem}_anim",
                fps=resolved_fps,
                loop=frame_loop,
                frames=[image.image_id for image in image_defs],
            )
        )

    colors = _colors_from_symbol_map(color_to_symbol)
    return PixTXTDocument(
        palettes=[PaletteDef(name="global", colors=colors)],
        images=image_defs,
        anims=anims,
    )


def to_png(doc: PixTXTDocument, image_id: str, out_path: str | Path) -> None:
    _ensure_valid(doc)
    image = _require_image(doc, image_id)
    rgba = _render_image_rgba(doc, image)
    rgba.save(Path(out_path), format="PNG")


def sheet_to_png(doc: PixTXTDocument, sheet_id: str, out_path: str | Path) -> None:
    _ensure_valid(doc)
    sheet = _require_sheet(doc, sheet_id)

    width = sheet.cell_width * sheet.grid_width
    height = sheet.cell_height * sheet.grid_height
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))

    image_lookup = {image.image_id: image for image in doc.images}
    for item in sheet.items:
        image = image_lookup.get(item.image_id)
        if image is None:
            raise PixTXTSemanticError(f"Sheet '{sheet_id}' references missing image '{item.image_id}'")
        tile = _render_image_rgba(doc, image)
        canvas.paste(tile, (item.x * sheet.cell_width, item.y * sheet.cell_height), tile)

    canvas.save(Path(out_path), format="PNG")


def anim_to_gif(doc: PixTXTDocument, anim_id: str, out_path: str | Path) -> None:
    _ensure_valid(doc)
    anim = _require_anim(doc, anim_id)
    if not anim.frames:
        raise PixTXTSemanticError(f"Animation '{anim_id}' has no frames")
    if anim.fps <= 0:
        raise PixTXTSemanticError(f"Animation '{anim_id}' must have fps > 0")

    frames = [_render_image_rgba(doc, _require_image(doc, frame_id)) for frame_id in anim.frames]

    frame_size = frames[0].size
    for frame in frames[1:]:
        if frame.size != frame_size:
            raise PixTXTSemanticError(f"Animation '{anim_id}' has mixed frame sizes")

    duration_ms = max(1, int(round(1000 / anim.fps)))
    save_kwargs = {
        "format": "GIF",
        "save_all": True,
        "append_images": frames[1:],
        "duration": duration_ms,
        "disposal": 2,
        "optimize": False,
    }
    if anim.loop == 1:
        save_kwargs["loop"] = 0
    frames[0].save(Path(out_path), **save_kwargs)


def _ensure_valid(doc: PixTXTDocument) -> None:
    issues = validate_doc(doc)
    if not issues:
        return
    first = issues[0]
    location = f" at {first.location}" if first.location else ""
    raise PixTXTSemanticError(f"Invalid PixTXT document: {first.code}{location}: {first.message}")


def _require_image(doc: PixTXTDocument, image_id: str) -> ImageDef:
    for image in doc.images:
        if image.image_id == image_id:
            return image
    raise PixTXTSemanticError(f"Image '{image_id}' not found")


def _require_sheet(doc: PixTXTDocument, sheet_id: str) -> SheetDef:
    for sheet in doc.sheets:
        if sheet.sheet_id == sheet_id:
            return sheet
    raise PixTXTSemanticError(f"Sheet '{sheet_id}' not found")


def _require_anim(doc: PixTXTDocument, anim_id: str) -> AnimDef:
    for anim in doc.anims:
        if anim.anim_id == anim_id:
            return anim
    raise PixTXTSemanticError(f"Animation '{anim_id}' not found")


def _decode_image(image: ImageDef) -> list[list[str]]:
    if image.pixels:
        return image.pixels
    if image.encoding == "rows":
        return decode_rows(image.payload, width=image.width, height=image.height)
    if image.encoding == "rle":
        return decode_rle(image.payload, width=image.width, height=image.height)
    raise PixTXTSemanticError(f"Unsupported image encoding '{image.encoding}'")


def _effective_palette(doc: PixTXTDocument, image: ImageDef) -> dict[str, str]:
    palette_by_name: dict[str, PaletteDef] = {}
    for palette in doc.palettes:
        if palette.name not in palette_by_name:
            palette_by_name[palette.name] = palette

    global_palette = palette_by_name.get("global")
    if global_palette is None:
        raise PixTXTSemanticError("Missing required global palette")

    colors = dict(global_palette.colors)
    if image.palette_name and image.palette_name != "global":
        local = palette_by_name.get(image.palette_name)
        if local is None:
            raise PixTXTSemanticError(
                f"Image '{image.image_id}' references unknown palette '{image.palette_name}'"
            )
        colors.update(local.colors)
    return colors


def _render_image_rgba(doc: PixTXTDocument, image: ImageDef) -> Image.Image:
    matrix = _decode_image(image)
    palette = _effective_palette(doc, image)

    pixels: list[tuple[int, int, int, int]] = []
    for row in matrix:
        for symbol in row:
            if symbol == ".":
                pixels.append((0, 0, 0, 0))
                continue
            color = palette.get(symbol)
            if color is None:
                raise PixTXTSemanticError(
                    f"Undefined symbol '{symbol}' in image '{image.image_id}' during rendering"
                )
            pixels.append(_hex_to_rgba(color))

    out = Image.new("RGBA", (image.width, image.height))
    out.putdata(pixels)
    return out


def _hex_to_rgba(hex_color: str) -> tuple[int, int, int, int]:
    return (
        int(hex_color[1:3], 16),
        int(hex_color[3:5], 16),
        int(hex_color[5:7], 16),
        255,
    )


def _load_rgba_frames(image_path: Path, frame_mode: str) -> tuple[list[Image.Image], list[int | None]]:
    frames: list[Image.Image] = []
    durations_ms: list[int | None] = []
    with Image.open(image_path) as image:
        if frame_mode == "all" and getattr(image, "is_animated", False):
            for frame in ImageSequence.Iterator(image):
                frames.append(frame.convert("RGBA"))
                durations_ms.append(_coerce_duration_ms(frame.info.get("duration")))
        else:
            frames.append(image.convert("RGBA"))
            durations_ms.append(_coerce_duration_ms(image.info.get("duration")))
    return frames, durations_ms


def _rgba_to_matrix(image: Image.Image) -> list[list[tuple[int, int, int, int]]]:
    width, height = image.size
    flat_pixels = list(image.getdata())
    matrix: list[list[tuple[int, int, int, int]]] = []
    for y in range(height):
        row = flat_pixels[y * width : (y + 1) * width]
        matrix.append(row)
    return matrix


def _slice_sheet_rgba(
    image: Image.Image,
    cell: tuple[int, int],
    grid: tuple[int, int],
) -> list[list[list[tuple[int, int, int, int]]]]:
    cell_w, cell_h = cell
    grid_w, grid_h = grid
    if cell_w <= 0 or cell_h <= 0:
        raise ValueError("cell width/height must be > 0")
    if grid_w <= 0 or grid_h <= 0:
        raise ValueError("grid width/height must be > 0")

    width, height = image.size
    required_w = cell_w * grid_w
    required_h = cell_h * grid_h
    if width != required_w or height != required_h:
        raise ValueError(
            f"image size {width}x{height} does not match cell*grid size {required_w}x{required_h}"
        )

    source = _rgba_to_matrix(image)
    out: list[list[list[tuple[int, int, int, int]]]] = []
    for gy in range(grid_h):
        for gx in range(grid_w):
            tile: list[list[tuple[int, int, int, int]]] = []
            start_x = gx * cell_w
            start_y = gy * cell_h
            for y in range(start_y, start_y + cell_h):
                tile.append(source[y][start_x : start_x + cell_w])
            out.append(tile)
    return out


def _encode_images_from_rgba_matrices(
    matrices_rgba: list[list[list[tuple[int, int, int, int]]]],
    id_builder,
) -> tuple[list[ImageDef], dict[tuple[int, int, int], str]]:
    color_to_symbol: dict[tuple[int, int, int], str] = {}
    images: list[ImageDef] = []

    for idx, matrix_rgba in enumerate(matrices_rgba):
        height = len(matrix_rgba)
        width = len(matrix_rgba[0]) if height > 0 else 0
        pixels: list[list[str]] = []
        payload: list[str] = []

        for row_rgba in matrix_rgba:
            row_chars: list[str] = []
            for r, g, b, a in row_rgba:
                if a == 0:
                    row_chars.append(".")
                    continue

                rgb = (r, g, b)
                symbol = color_to_symbol.get(rgb)
                if symbol is None:
                    symbol_idx = len(color_to_symbol)
                    if symbol_idx >= len(_SYMBOL_POOL):
                        raise PixTXTSemanticError("Image has more colors than supported PixTXT symbols")
                    symbol = _SYMBOL_POOL[symbol_idx]
                    color_to_symbol[rgb] = symbol
                row_chars.append(symbol)

            pixels.append(row_chars)
            payload.append("".join(row_chars))

        images.append(
            ImageDef(
                image_id=id_builder(idx),
                width=width,
                height=height,
                encoding="rows",
                payload=payload,
                pixels=pixels,
            )
        )

    return images, color_to_symbol


def _colors_from_symbol_map(color_to_symbol: dict[tuple[int, int, int], str]) -> dict[str, str]:
    colors: dict[str, str] = {}
    for (r, g, b), symbol in color_to_symbol.items():
        colors[symbol] = f"#{r:02X}{g:02X}{b:02X}"
    return colors


def _build_image_id(stem: str, idx: int, naming: str, grid: tuple[int, int] | None = None) -> str:
    if naming == "rowcol" and grid is not None:
        grid_w = grid[0]
        row = idx // grid_w
        col = idx % grid_w
        return f"{stem}_r{row}_c{col}"
    return f"{stem}_{idx}"


def _coerce_duration_ms(value) -> int | None:
    if value is None:
        return None
    try:
        duration = int(value)
    except (TypeError, ValueError):
        return None
    if duration <= 0:
        return None
    return duration


def _fps_from_durations(durations_ms: list[int | None], fallback_fps: int) -> int:
    valid = [ms for ms in durations_ms if ms is not None and ms > 0]
    if not valid:
        return fallback_fps
    avg_ms = sum(valid) / len(valid)
    fps = int(round(1000.0 / avg_ms))
    return max(1, fps)
