from pathlib import Path

from PIL import Image

from .codec import decode_rle, decode_rows
from .errors import PixTXTSemanticError
from .models import AnimDef, ImageDef, PaletteDef, PixTXTDocument, SheetDef
from .validator import validate_doc


_SYMBOL_POOL = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!$%&()+-/:;<=>?[]^_{|}~"


def from_image(path: str | Path, palette_mode: str = "global") -> PixTXTDocument:
    if palette_mode != "global":
        raise ValueError("palette_mode must be 'global'")

    image_path = Path(path)
    with Image.open(image_path) as image:
        rgba = image.convert("RGBA")
        width, height = rgba.size
        pixels = list(rgba.getdata())

    color_to_symbol: dict[tuple[int, int, int], str] = {}
    payload: list[str] = []
    for y in range(height):
        row_chars: list[str] = []
        for x in range(width):
            r, g, b, a = pixels[(y * width) + x]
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
        payload.append("".join(row_chars))

    colors: dict[str, str] = {}
    for (r, g, b), symbol in color_to_symbol.items():
        colors[symbol] = f"#{r:02X}{g:02X}{b:02X}"

    return PixTXTDocument(
        palettes=[PaletteDef(name="global", colors=colors)],
        images=[
            ImageDef(
                image_id=f"{image_path.stem}_0",
                width=width,
                height=height,
                encoding="rows",
                payload=payload,
                pixels=[list(row) for row in payload],
            )
        ],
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
