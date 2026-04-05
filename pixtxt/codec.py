import re


_RUN_RE = re.compile(r"^([1-9][0-9]*)\*(.)$")


def decode_rows(lines: list[str], width: int, height: int) -> list[list[str]]:
    if len(lines) != height:
        raise ValueError("rows height mismatch")
    matrix: list[list[str]] = []
    for line in lines:
        if len(line) != width:
            raise ValueError("rows width mismatch")
        matrix.append(list(line))
    return matrix


def decode_rle(lines: list[str], width: int, height: int) -> list[list[str]]:
    if len(lines) != height:
        raise ValueError("rle height mismatch")
    matrix: list[list[str]] = []
    for row_idx, line in enumerate(lines):
        row: list[str] = []
        tokens = line.split()
        for token in tokens:
            match = _RUN_RE.fullmatch(token)
            if not match:
                raise ValueError(f"invalid rle token at row {row_idx}: {token!r}")
            count = int(match.group(1))
            symbol = match.group(2)
            row.extend([symbol] * count)
        if len(row) != width:
            raise ValueError(f"rle width mismatch at row {row_idx}: expected {width}, got {len(row)}")
        matrix.append(row)
    return matrix


def encode_rows(matrix: list[list[str]]) -> list[str]:
    _require_rectangular(matrix)
    _require_single_char_cells(matrix)
    return ["".join(row) for row in matrix]


def encode_rle(matrix: list[list[str]]) -> list[str]:
    _require_rectangular(matrix)
    _require_single_char_cells(matrix)
    encoded: list[str] = []
    for row in matrix:
        if not row:
            encoded.append("")
            continue
        runs: list[str] = []
        current = row[0]
        count = 1
        for symbol in row[1:]:
            if symbol == current:
                count += 1
                continue
            runs.append(f"{count}*{current}")
            current = symbol
            count = 1
        runs.append(f"{count}*{current}")
        encoded.append(" ".join(runs))
    return encoded


def _require_rectangular(matrix: list[list[str]]) -> None:
    if not matrix:
        return
    width = len(matrix[0])
    for row in matrix:
        if len(row) != width:
            raise ValueError("matrix must be rectangular")


def _require_single_char_cells(matrix: list[list[str]]) -> None:
    for row_idx, row in enumerate(matrix):
        for col_idx, cell in enumerate(row):
            if len(cell) != 1:
                raise ValueError(f"matrix cell at ({row_idx},{col_idx}) must be one character")
