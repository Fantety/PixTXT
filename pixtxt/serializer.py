from pathlib import Path

from .codec import decode_rle, decode_rows, encode_rle, encode_rows
from .models import ImageDef, PixTXTDocument


_HEADER = "PixTXT 1"


def dumps(doc: PixTXTDocument, encoding_preference: str = "auto") -> str:
    if encoding_preference not in {"auto", "rows", "rle"}:
        raise ValueError("encoding_preference must be one of: auto, rows, rle")

    lines: list[str] = [_HEADER]

    meta_lines = _serialize_meta(doc)
    if meta_lines:
        lines.extend([""] + meta_lines)

    for palette in doc.palettes:
        lines.extend(["", f"@palette {palette.name}"])
        for symbol, color in sorted(palette.colors.items()):
            lines.append(f"{symbol}:{color}")

    for image in doc.images:
        effective_encoding, effective_payload = _effective_image_encoding_and_payload(image, encoding_preference)

        header = f"@image {image.image_id} {image.width}x{image.height} {effective_encoding}"
        if image.palette_name is not None:
            header = f"{header} palette={image.palette_name}"
        lines.extend(["", header])
        lines.extend(effective_payload)

    for anim in doc.anims:
        lines.extend(["", f"@anim {anim.anim_id} fps={anim.fps} loop={anim.loop}"])
        lines.append(f"use: {', '.join(anim.frames)}")

    for sheet in doc.sheets:
        lines.extend(["", f"@sheet {sheet.sheet_id}"])
        lines.append(f"cell:{sheet.cell_width}x{sheet.cell_height}")
        lines.append(f"grid:{sheet.grid_width}x{sheet.grid_height}")
        for item in sheet.items:
            lines.append(f"item: {item.image_id} at {item.x},{item.y}")

    for section_name, extension_lines in doc.extensions:
        lines.extend(["", f"@{section_name}"])
        lines.extend(extension_lines)

    text = "\n".join(lines) + "\n"
    _ensure_ascii(text)
    return text


def dump(doc: PixTXTDocument, path: str | Path, encoding_preference: str = "auto") -> None:
    output = dumps(doc, encoding_preference=encoding_preference)
    Path(path).write_text(output, encoding="ascii", newline="\n")


def _serialize_meta(doc: PixTXTDocument) -> list[str]:
    if not doc.meta:
        return []
    lines = ["@meta"]
    for key in sorted(doc.meta):
        lines.append(f"{key}: {doc.meta[key]}")
    return lines


def _ensure_ascii(text: str) -> None:
    try:
        text.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError("PixTXT serialization requires ASCII-only output") from exc


def _effective_image_encoding_and_payload(image: ImageDef, encoding_preference: str) -> tuple[str, list[str]]:
    if image.encoding not in {"rows", "rle"}:
        raise ValueError(f"Unsupported image encoding: {image.encoding}")

    matrix = _image_matrix(image)

    if encoding_preference == "auto":
        if image.encoding == "rows":
            return "rows", encode_rows(matrix)
        return "rle", encode_rle(matrix)

    if encoding_preference == image.encoding:
        if encoding_preference == "rows":
            return "rows", encode_rows(matrix)
        return "rle", encode_rle(matrix)

    if encoding_preference == "rows":
        return "rows", encode_rows(matrix)
    return "rle", encode_rle(matrix)


def _decode_image_payload(image: ImageDef) -> list[list[str]]:
    if image.encoding == "rows":
        return decode_rows(image.payload, width=image.width, height=image.height)
    if image.encoding == "rle":
        return decode_rle(image.payload, width=image.width, height=image.height)
    raise ValueError(f"Unsupported image encoding: {image.encoding}")


def _image_matrix(image: ImageDef) -> list[list[str]]:
    matrix = image.pixels if image.pixels else _decode_image_payload(image)
    if len(matrix) != image.height:
        raise ValueError(
            f"Image '{image.image_id}' pixels height mismatch: expected {image.height}, got {len(matrix)}"
        )
    for row in matrix:
        if len(row) != image.width:
            raise ValueError(f"Image '{image.image_id}' pixels width mismatch: expected {image.width}")
    return matrix
