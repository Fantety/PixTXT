import re

from .codec import decode_rle, decode_rows
from .errors import Issue
from .models import AnimDef, ImageDef, PaletteDef, PixTXTDocument, SheetDef


_ALLOWED_META_KEYS = {"title", "author", "license", "description", "tags"}
_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def validate_doc(doc: PixTXTDocument, strict: bool = False) -> list[Issue]:
    issues: list[Issue] = []

    _check_meta_keys(doc, issues, strict)
    _check_duplicates(doc, issues)
    _check_palette_colors(doc, issues)

    palette_by_name = _first_palette_by_name(doc.palettes)
    global_palette = palette_by_name.get("global")
    if global_palette is None:
        _add_issue(issues, "REQUIRED_GLOBAL_PALETTE", "Missing required @palette global", "@palette global")

    image_sizes: dict[str, tuple[int, int]] = {}
    for image in doc.images:
        image_sizes[image.image_id] = (image.width, image.height)
        _check_image(image, palette_by_name, global_palette, issues)

    for anim in doc.anims:
        _check_anim(anim, image_sizes, issues)

    for sheet in doc.sheets:
        _check_sheet(sheet, image_sizes, issues)

    return issues


def _check_meta_keys(doc: PixTXTDocument, issues: list[Issue], strict: bool) -> None:
    if not strict:
        return
    for key in doc.meta:
        if key not in _ALLOWED_META_KEYS:
            _add_issue(issues, "META_UNKNOWN_KEY", f"Unknown @meta key '{key}' in strict mode", "@meta")


def _check_duplicates(doc: PixTXTDocument, issues: list[Issue]) -> None:
    _check_duplicate_values([p.name for p in doc.palettes], "DUPLICATE_PALETTE_NAME", "@palette", issues)
    _check_duplicate_values([i.image_id for i in doc.images], "DUPLICATE_IMAGE_ID", "@image", issues)
    _check_duplicate_values([a.anim_id for a in doc.anims], "DUPLICATE_ANIM_ID", "@anim", issues)
    _check_duplicate_values([s.sheet_id for s in doc.sheets], "DUPLICATE_SHEET_ID", "@sheet", issues)


def _check_duplicate_values(values: list[str], code: str, section: str, issues: list[Issue]) -> None:
    seen: set[str] = set()
    for value in values:
        if value in seen:
            _add_issue(issues, code, f"Duplicate identifier '{value}'", f"{section} {value}")
            continue
        seen.add(value)


def _check_palette_colors(doc: PixTXTDocument, issues: list[Issue]) -> None:
    for palette in doc.palettes:
        for symbol, color in palette.colors.items():
            if not _HEX_COLOR_RE.fullmatch(color):
                _add_issue(
                    issues,
                    "PALETTE_INVALID_COLOR",
                    f"Invalid color '{color}' for symbol '{symbol}' in palette '{palette.name}'",
                    f"@palette {palette.name}",
                )


def _check_image(
    image: ImageDef,
    palette_by_name: dict[str, PaletteDef],
    global_palette: PaletteDef | None,
    issues: list[Issue],
) -> None:
    effective_symbols: set[str] = set()
    if global_palette is not None:
        effective_symbols.update(global_palette.colors.keys())

    if image.palette_name is not None and image.palette_name != "global":
        local_palette = palette_by_name.get(image.palette_name)
        if local_palette is None:
            _add_issue(
                issues,
                "IMAGE_UNKNOWN_PALETTE",
                f"Image '{image.image_id}' references unknown palette '{image.palette_name}'",
                f"@image {image.image_id}",
            )
        else:
            effective_symbols.update(local_palette.colors.keys())

    matrix = _decode_image_payload(image, issues)
    if matrix is None:
        return

    for row_idx, row in enumerate(matrix):
        for col_idx, symbol in enumerate(row):
            if symbol == ".":
                continue
            if symbol not in effective_symbols:
                _add_issue(
                    issues,
                    "IMAGE_UNDEFINED_SYMBOL",
                    f"Undefined symbol '{symbol}' in image '{image.image_id}'",
                    f"@image {image.image_id}:{row_idx + 1}:{col_idx + 1}",
                )


def _decode_image_payload(image: ImageDef, issues: list[Issue]) -> list[list[str]] | None:
    if image.pixels:
        if len(image.pixels) != image.height:
            _add_issue(
                issues,
                "IMAGE_PAYLOAD_DIMENSIONS",
                f"Invalid image payload for '{image.image_id}': rows height mismatch",
                f"@image {image.image_id}",
            )
            return None
        for row in image.pixels:
            if len(row) != image.width:
                _add_issue(
                    issues,
                    "IMAGE_PAYLOAD_DIMENSIONS",
                    f"Invalid image payload for '{image.image_id}': rows width mismatch",
                    f"@image {image.image_id}",
                )
                return None
        return image.pixels

    try:
        if image.encoding == "rows":
            return decode_rows(image.payload, width=image.width, height=image.height)
        if image.encoding == "rle":
            return decode_rle(image.payload, width=image.width, height=image.height)
    except ValueError as exc:
        _add_issue(
            issues,
            "IMAGE_PAYLOAD_DIMENSIONS",
            f"Invalid image payload for '{image.image_id}': {exc}",
            f"@image {image.image_id}",
        )
        return None

    _add_issue(
        issues,
        "IMAGE_UNKNOWN_ENCODING",
        f"Unknown encoding '{image.encoding}' for image '{image.image_id}'",
        f"@image {image.image_id}",
    )
    return None


def _check_anim(anim: AnimDef, image_sizes: dict[str, tuple[int, int]], issues: list[Issue]) -> None:
    if anim.loop not in (0, 1):
        _add_issue(
            issues,
            "ANIM_LOOP_INVALID",
            f"Animation '{anim.anim_id}' has invalid loop value '{anim.loop}'",
            f"@anim {anim.anim_id}",
        )

    frame_sizes: list[tuple[int, int]] = []
    for frame_id in anim.frames:
        size = image_sizes.get(frame_id)
        if size is None:
            _add_issue(
                issues,
                "ANIM_MISSING_IMAGE",
                f"Animation '{anim.anim_id}' references missing image '{frame_id}'",
                f"@anim {anim.anim_id}",
            )
            continue
        frame_sizes.append(size)

    if not frame_sizes:
        return
    expected = frame_sizes[0]
    for size in frame_sizes[1:]:
        if size != expected:
            _add_issue(
                issues,
                "ANIM_FRAME_SIZE_MISMATCH",
                f"Animation '{anim.anim_id}' has inconsistent frame sizes",
                f"@anim {anim.anim_id}",
            )
            return


def _check_sheet(sheet: SheetDef, image_sizes: dict[str, tuple[int, int]], issues: list[Issue]) -> None:
    used_cells: set[tuple[int, int]] = set()
    for item in sheet.items:
        if not (0 <= item.x < sheet.grid_width and 0 <= item.y < sheet.grid_height):
            _add_issue(
                issues,
                "SHEET_CELL_OUT_OF_RANGE",
                f"Sheet '{sheet.sheet_id}' item '{item.image_id}' cell is out of range",
                f"@sheet {sheet.sheet_id}",
            )

        cell = (item.x, item.y)
        if cell in used_cells:
            _add_issue(
                issues,
                "SHEET_DUPLICATE_CELL",
                f"Sheet '{sheet.sheet_id}' has duplicate cell placement at {item.x},{item.y}",
                f"@sheet {sheet.sheet_id}",
            )
        else:
            used_cells.add(cell)

        if item.image_id not in image_sizes:
            _add_issue(
                issues,
                "SHEET_MISSING_IMAGE",
                f"Sheet '{sheet.sheet_id}' references missing image '{item.image_id}'",
                f"@sheet {sheet.sheet_id}",
            )
            continue

        image_width, image_height = image_sizes[item.image_id]
        if image_width != sheet.cell_width or image_height != sheet.cell_height:
            _add_issue(
                issues,
                "SHEET_IMAGE_SIZE_MISMATCH",
                f"Image '{item.image_id}' size does not match sheet cell size",
                f"@sheet {sheet.sheet_id}",
            )


def _first_palette_by_name(palettes: list[PaletteDef]) -> dict[str, PaletteDef]:
    lookup: dict[str, PaletteDef] = {}
    for palette in palettes:
        if palette.name not in lookup:
            lookup[palette.name] = palette
    return lookup


def _add_issue(issues: list[Issue], code: str, message: str, location: str) -> None:
    issues.append(Issue(level="error", code=code, message=message, location=location))
