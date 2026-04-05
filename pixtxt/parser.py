import re

from .codec import decode_rle, decode_rows
from .errors import PixTXTParseError
from .models import AnimDef, ImageDef, PaletteDef, PixTXTDocument, SheetDef, SheetItem


_HEADER = "PixTXT 1"
_ID_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")
_INT_RE = re.compile(r"^(0|[1-9][0-9]*)$")
_SIZE_RE = re.compile(r"^(0|[1-9][0-9]*)x(0|[1-9][0-9]*)$")
_HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
_RLE_RUN_RE = re.compile(r"([1-9][0-9]*)\*([^\s])")
_ALLOWED_META_KEYS = {"title", "author", "license", "description", "tags"}
_SYMBOL_PUNCT = set("!$%&()+-/:;<=>?[]^_{|}~")


def parse_text(text: str, strict: bool = False) -> PixTXTDocument:
    lines = _normalize_lines(text)
    if not lines:
        raise PixTXTParseError("Missing header")
    if lines[0] != _HEADER:
        raise PixTXTParseError("Invalid header: expected 'PixTXT 1'")

    doc = PixTXTDocument(version=1)
    i = 1
    total = len(lines)

    while i < total:
        line = lines[i]
        if line == "":
            i += 1
            continue
        if not line.startswith("@"):
            raise PixTXTParseError(f"Expected section header at line {i + 1}")

        if line == "@meta":
            i = _parse_meta(lines, i + 1, doc, strict)
            continue
        if line.startswith("@palette "):
            i = _parse_palette(lines, i, doc)
            continue
        if line.startswith("@image "):
            i = _parse_image(lines, i, doc)
            continue
        if line.startswith("@anim "):
            i = _parse_anim(lines, i, doc)
            continue
        if line.startswith("@sheet "):
            i = _parse_sheet(lines, i, doc)
            continue

        section_name = _parse_unknown_section_name(line, i + 1)
        if strict:
            raise PixTXTParseError(f"Unknown section '@{section_name}' at line {i + 1}")
        i = _parse_extension(lines, i + 1, doc, section_name)

    return doc


def _normalize_lines(text: str) -> list[str]:
    for ch in text:
        if ord(ch) > 127:
            raise PixTXTParseError("Non-ASCII characters are not allowed")
    if "\t" in text:
        raise PixTXTParseError("Tabs are not allowed")
    raw_lines = text.splitlines()
    return [line.rstrip(" ") for line in raw_lines]


def _parse_meta(lines: list[str], i: int, doc: PixTXTDocument, strict: bool) -> int:
    total = len(lines)
    while i < total:
        line = lines[i]
        if line == "":
            i += 1
            continue
        if line.startswith("@"):
            return i
        if ":" not in line:
            raise PixTXTParseError(f"Invalid @meta entry at line {i + 1}")
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.lstrip(" ")
        if not _ID_RE.fullmatch(key):
            raise PixTXTParseError(f"Invalid @meta key at line {i + 1}")
        if strict and key not in _ALLOWED_META_KEYS:
            raise PixTXTParseError(f"Unknown @meta key '{key}' at line {i + 1}")
        doc.meta[key] = value
        i += 1
    return i


def _parse_palette(lines: list[str], i: int, doc: PixTXTDocument) -> int:
    header = lines[i]
    parts = header.split(" ")
    if len(parts) != 2 or not _ID_RE.fullmatch(parts[1]):
        raise PixTXTParseError(f"Invalid @palette header at line {i + 1}")

    palette = PaletteDef(name=parts[1])
    i += 1
    total = len(lines)
    while i < total:
        line = lines[i]
        if line == "":
            i += 1
            continue
        if line.startswith("@"):
            break
        if ":" not in line:
            raise PixTXTParseError(f"Invalid palette entry at line {i + 1}")
        symbol, color = line.split(":", 1)
        symbol = symbol.strip()
        color = color.strip()
        if not _is_valid_palette_symbol(symbol):
            raise PixTXTParseError(f"Invalid palette symbol at line {i + 1}")
        if not _HEX_RE.fullmatch(color):
            raise PixTXTParseError(f"Invalid palette color at line {i + 1}")
        palette.colors[symbol] = color
        i += 1

    doc.palettes.append(palette)
    return i


def _parse_image(lines: list[str], i: int, doc: PixTXTDocument) -> int:
    header = lines[i]
    parts = header.split(" ")
    if len(parts) not in (4, 5):
        raise PixTXTParseError(f"Invalid @image header at line {i + 1}")
    if parts[0] != "@image" or not _ID_RE.fullmatch(parts[1]):
        raise PixTXTParseError(f"Invalid @image header at line {i + 1}")

    size_match = _SIZE_RE.fullmatch(parts[2])
    if not size_match:
        raise PixTXTParseError(f"Invalid image size at line {i + 1}")
    width = int(size_match.group(1))
    height = int(size_match.group(2))
    if width <= 0 or height <= 0:
        raise PixTXTParseError(f"Image dimensions must be greater than zero at line {i + 1}")

    encoding = parts[3]
    if encoding not in ("rows", "rle"):
        raise PixTXTParseError(f"Invalid image encoding at line {i + 1}")

    palette_name = None
    if len(parts) == 5:
        if not parts[4].startswith("palette="):
            raise PixTXTParseError(f"Invalid @image header at line {i + 1}")
        palette_name = parts[4][len("palette=") :]
        if not _ID_RE.fullmatch(palette_name):
            raise PixTXTParseError(f"Invalid palette name at line {i + 1}")

    image = ImageDef(
        image_id=parts[1],
        width=width,
        height=height,
        encoding=encoding,
        payload=[],
        palette_name=palette_name,
    )

    payload_start = i + 1
    payload_end = payload_start + height
    if payload_end > len(lines):
        raise PixTXTParseError(f"Image payload shorter than height at line {i + 1}")

    payload = lines[payload_start:payload_end]
    if encoding == "rows":
        for row_idx, row in enumerate(payload, start=payload_start + 1):
            if len(row) != width:
                raise PixTXTParseError(f"Row width mismatch at line {row_idx}")
            for ch in row:
                if not _is_valid_pixel_char(ch):
                    raise PixTXTParseError(f"Invalid pixel symbol at line {row_idx}")
    if encoding == "rle":
        for row_idx, row in enumerate(payload, start=payload_start + 1):
            expanded_width = _validate_rle_row(row, row_idx)
            if expanded_width != width:
                raise PixTXTParseError(f"RLE width mismatch at line {row_idx}")

    image.payload = payload
    if encoding == "rows":
        image.pixels = decode_rows(payload, width=width, height=height)
    else:
        image.pixels = decode_rle(payload, width=width, height=height)
    doc.images.append(image)
    return payload_end


def _parse_anim(lines: list[str], i: int, doc: PixTXTDocument) -> int:
    header = lines[i]
    parts = header.split(" ")
    if len(parts) != 4 or parts[0] != "@anim":
        raise PixTXTParseError(f"Invalid @anim header at line {i + 1}")
    if not _ID_RE.fullmatch(parts[1]):
        raise PixTXTParseError(f"Invalid anim id at line {i + 1}")
    if not parts[2].startswith("fps=") or not _INT_RE.fullmatch(parts[2][4:]):
        raise PixTXTParseError(f"Invalid fps in @anim at line {i + 1}")
    if not parts[3].startswith("loop=") or parts[3][5:] not in ("0", "1"):
        raise PixTXTParseError(f"Invalid loop in @anim at line {i + 1}")

    use_line_index = _next_nonempty_index(lines, i + 1)
    if use_line_index >= len(lines):
        raise PixTXTParseError(f"Missing use: line for @anim at line {i + 1}")
    use_line = lines[use_line_index]
    if not use_line.startswith("use:"):
        raise PixTXTParseError(f"Missing use: line for @anim at line {i + 1}")

    frame_text = use_line[4:].lstrip(" ")
    frames = []
    if frame_text:
        for token in frame_text.split(","):
            frame_id = token.strip()
            if not _ID_RE.fullmatch(frame_id):
                raise PixTXTParseError(f"Invalid frame id in @anim at line {use_line_index + 1}")
            frames.append(frame_id)

    doc.anims.append(
        AnimDef(
            anim_id=parts[1],
            fps=int(parts[2][4:]),
            loop=int(parts[3][5:]),
            frames=frames,
        )
    )
    return use_line_index + 1


def _parse_sheet(lines: list[str], i: int, doc: PixTXTDocument) -> int:
    header = lines[i]
    parts = header.split(" ")
    if len(parts) != 2 or parts[0] != "@sheet" or not _ID_RE.fullmatch(parts[1]):
        raise PixTXTParseError(f"Invalid @sheet header at line {i + 1}")

    cell_index = _next_nonempty_index(lines, i + 1)
    grid_index = _next_nonempty_index(lines, cell_index + 1)
    if grid_index >= len(lines):
        raise PixTXTParseError(f"Incomplete @sheet block at line {i + 1}")

    cell_line = lines[cell_index]
    grid_line = lines[grid_index]
    if not cell_line.startswith("cell:"):
        raise PixTXTParseError(f"Missing cell: line for @sheet at line {i + 1}")
    if not grid_line.startswith("grid:"):
        raise PixTXTParseError(f"Missing grid: line for @sheet at line {i + 1}")

    cell_match = _SIZE_RE.fullmatch(cell_line[5:])
    grid_match = _SIZE_RE.fullmatch(grid_line[5:])
    if not cell_match:
        raise PixTXTParseError(f"Invalid cell size for @sheet at line {cell_index + 1}")
    if not grid_match:
        raise PixTXTParseError(f"Invalid grid size for @sheet at line {grid_index + 1}")
    if int(cell_match.group(1)) <= 0 or int(cell_match.group(2)) <= 0:
        raise PixTXTParseError(f"Sheet cell dimensions must be greater than zero at line {cell_index + 1}")
    if int(grid_match.group(1)) <= 0 or int(grid_match.group(2)) <= 0:
        raise PixTXTParseError(f"Sheet grid dimensions must be greater than zero at line {grid_index + 1}")

    sheet = SheetDef(
        sheet_id=parts[1],
        cell_width=int(cell_match.group(1)),
        cell_height=int(cell_match.group(2)),
        grid_width=int(grid_match.group(1)),
        grid_height=int(grid_match.group(2)),
        items=[],
    )

    i = grid_index + 1
    total = len(lines)
    while i < total:
        line = lines[i]
        if line == "":
            i += 1
            continue
        if line.startswith("@"):
            break
        if not line.startswith("item: "):
            raise PixTXTParseError(f"Invalid @sheet item at line {i + 1}")
        m = re.fullmatch(r"item: ([A-Za-z_][A-Za-z0-9_-]*) at (0|[1-9][0-9]*),(0|[1-9][0-9]*)", line)
        if not m:
            raise PixTXTParseError(f"Invalid @sheet item at line {i + 1}")
        sheet.items.append(SheetItem(image_id=m.group(1), x=int(m.group(2)), y=int(m.group(3))))
        i += 1

    doc.sheets.append(sheet)
    return i


def _parse_unknown_section_name(line: str, line_no: int) -> str:
    name = line[1:]
    if not _ID_RE.fullmatch(name):
        raise PixTXTParseError(f"Invalid section header at line {line_no}")
    return name


def _parse_extension(lines: list[str], i: int, doc: PixTXTDocument, section_name: str) -> int:
    extension_lines: list[str] = []
    total = len(lines)
    while i < total:
        line = lines[i]
        if line.startswith("@"):
            break
        extension_lines.append(line)
        i += 1
    while extension_lines and extension_lines[-1] == "":
        extension_lines.pop()
    doc.extensions.append((section_name, extension_lines))
    return i


def _is_valid_palette_symbol(symbol: str) -> bool:
    if len(symbol) != 1:
        return False
    if symbol == "." or symbol in {"@", "#", "*", ","}:
        return False
    if symbol == " " or symbol == "\t":
        return False
    ch = symbol[0]
    return ch.isalnum() or ch in _SYMBOL_PUNCT


def _validate_rle_row(row: str, line_no: int) -> int:
    if row == "":
        raise PixTXTParseError(f"Invalid rle row at line {line_no}")
    pos = 0
    total = 0
    while pos < len(row):
        match = _RLE_RUN_RE.match(row, pos)
        if not match:
            raise PixTXTParseError(f"Invalid rle row at line {line_no}")
        total += int(match.group(1))
        symbol = match.group(2)
        if not _is_valid_pixel_char(symbol):
            raise PixTXTParseError(f"Invalid pixel symbol at line {line_no}")
        pos = match.end()
        if pos == len(row):
            break
        if row[pos] != " ":
            raise PixTXTParseError(f"Invalid rle row at line {line_no}")
        while pos < len(row) and row[pos] == " ":
            pos += 1
        if pos == len(row):
            raise PixTXTParseError(f"Invalid rle row at line {line_no}")
    return total


def _is_valid_pixel_char(ch: str) -> bool:
    return ch == "." or _is_valid_palette_symbol(ch)


def _next_nonempty_index(lines: list[str], start: int) -> int:
    i = start
    while i < len(lines) and lines[i] == "":
        i += 1
    return i
