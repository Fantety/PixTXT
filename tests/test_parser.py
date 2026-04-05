from pathlib import Path

import pytest

from pixtxt import loads
from pixtxt.errors import PixTXTParseError


FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_minimal_valid_document() -> None:
    text = (FIXTURES / "minimal_valid.pxt").read_text(encoding="ascii")
    doc = loads(text)
    assert doc.version == 1
    assert doc.meta["title"] == "Minimal"
    assert [p.name for p in doc.palettes] == ["global"]
    assert [i.image_id for i in doc.images] == ["dot"]
    assert [a.anim_id for a in doc.anims] == ["blink"]
    assert [s.sheet_id for s in doc.sheets] == ["sprites"]


def test_invalid_header_raises_parse_error() -> None:
    text = (FIXTURES / "invalid_header.pxt").read_text(encoding="ascii")
    with pytest.raises(PixTXTParseError, match="header"):
        loads(text)


def test_unknown_section_is_extension_in_non_strict_mode() -> None:
    text = """PixTXT 1
@x_extra
hello
world
"""
    doc = loads(text)
    assert doc.extensions == [("x_extra", ["hello", "world"])]


def test_unknown_section_errors_in_strict_mode() -> None:
    text = """PixTXT 1
@x_extra
hello
"""
    with pytest.raises(PixTXTParseError, match="Unknown section"):
        loads(text, strict=True)


def test_unknown_meta_key_allowed_in_non_strict() -> None:
    text = """PixTXT 1
@meta
custom_key: ok
"""
    doc = loads(text)
    assert doc.meta["custom_key"] == "ok"


def test_unknown_meta_key_errors_in_strict() -> None:
    text = """PixTXT 1
@meta
custom_key: ok
"""
    with pytest.raises(PixTXTParseError, match="Unknown @meta key"):
        loads(text, strict=True)


def test_tabs_are_forbidden() -> None:
    text = "PixTXT 1\n@meta\ntitle:\tbad\n"
    with pytest.raises(PixTXTParseError, match="Tabs are not allowed"):
        loads(text)


def test_trailing_spaces_are_ignored() -> None:
    text = "PixTXT 1  \n@meta  \ntitle: demo   \n"
    doc = loads(text)
    assert doc.meta["title"] == "demo"


def test_rle_accepts_one_or_more_spaces_between_runs() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@image hero 4x1 rle
1*.  3*A
"""
    doc = loads(text)
    assert doc.images[0].payload == ["1*.  3*A"]


def test_image_payload_consumes_exact_height_lines() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@image hero 2x2 rows
AA
..
@meta
title: done
"""
    doc = loads(text)
    assert doc.images[0].payload == ["AA", ".."]
    assert doc.meta["title"] == "done"


def test_image_payload_missing_line_raises() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@image hero 2x2 rows
AA
"""
    with pytest.raises(PixTXTParseError, match="payload"):
        loads(text)


def test_rows_width_mismatch_raises() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@image hero 4x1 rows
AA
"""
    with pytest.raises(PixTXTParseError, match="width mismatch"):
        loads(text)


def test_rle_width_mismatch_raises() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@image hero 4x1 rle
2*. 1*A
"""
    with pytest.raises(PixTXTParseError, match="width mismatch"):
        loads(text)


def test_rle_zero_run_rejected() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@image hero 1x1 rle
0*A
"""
    with pytest.raises(PixTXTParseError, match="Invalid rle row"):
        loads(text)


def test_palette_symbol_charset_is_enforced() -> None:
    text = """PixTXT 1
@palette global
.:#000000
"""
    with pytest.raises(PixTXTParseError, match="palette symbol"):
        loads(text)


def test_rows_pixel_symbol_charset_is_enforced() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@image hero 2x1 rows
@A
"""
    with pytest.raises(PixTXTParseError, match="pixel symbol"):
        loads(text)


def test_rle_pixel_symbol_charset_is_enforced() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@image hero 2x1 rle
1*@ 1*A
"""
    with pytest.raises(PixTXTParseError, match="pixel symbol"):
        loads(text)


def test_non_ascii_is_rejected() -> None:
    text = "PixTXT 1\n@meta\ntitle: cafe\u00e9\n"
    with pytest.raises(PixTXTParseError, match="Non-ASCII"):
        loads(text)


def test_zero_image_dimension_rejected() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@image hero 0x1 rows

"""
    with pytest.raises(PixTXTParseError, match="greater than zero"):
        loads(text)


def test_zero_sheet_dimension_rejected() -> None:
    text = """PixTXT 1
@sheet actors
cell:0x1
grid:1x1
"""
    with pytest.raises(PixTXTParseError, match="greater than zero"):
        loads(text)


def test_anim_use_allows_blank_line_before_use() -> None:
    text = """PixTXT 1
@anim idle fps=8 loop=1

use: hero_0
"""
    doc = loads(text)
    assert doc.anims[0].frames == ["hero_0"]


def test_sheet_allows_blank_lines_before_cell_and_grid() -> None:
    text = """PixTXT 1
@sheet actors

cell:1x1

grid:1x1
"""
    doc = loads(text)
    assert doc.sheets[0].sheet_id == "actors"


def test_supports_crlf_line_endings() -> None:
    text = "PixTXT 1\r\n@meta\r\ntitle: CRLF\r\n"
    doc = loads(text)
    assert doc.meta["title"] == "CRLF"
