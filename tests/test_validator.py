from pathlib import Path

from pixtxt import AnimDef, ImageDef, PixTXTDocument, loads, validate


FIXTURES = Path(__file__).parent / "fixtures"


def _load_fixture(name: str):
    text = (FIXTURES / name).read_text(encoding="ascii")
    return loads(text)


def test_validator_reports_missing_frame_reference() -> None:
    issues = validate(_load_fixture("invalid_refs.pxt"))
    assert any(i.code == "ANIM_MISSING_IMAGE" for i in issues)


def test_validator_reports_sheet_bounds_error() -> None:
    issues = validate(_load_fixture("invalid_sheet_bounds.pxt"))
    assert any(i.code == "SHEET_CELL_OUT_OF_RANGE" for i in issues)


def test_validator_reports_duplicate_ids_and_names() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@palette global
A:#111111
@image x 1x1 rows
A
@image x 1x1 rows
A
@anim walk fps=8 loop=1
use: x
@anim walk fps=8 loop=1
use: x
@sheet atlas
cell:1x1
grid:1x1
item: x at 0,0
@sheet atlas
cell:1x1
grid:1x1
"""
    issues = validate(loads(text))
    codes = {i.code for i in issues}
    assert "DUPLICATE_PALETTE_NAME" in codes
    assert "DUPLICATE_IMAGE_ID" in codes
    assert "DUPLICATE_ANIM_ID" in codes
    assert "DUPLICATE_SHEET_ID" in codes


def test_validator_requires_global_palette() -> None:
    text = """PixTXT 1
@palette local
A:#000000
@image a 1x1 rows
A
"""
    issues = validate(loads(text))
    assert any(i.code == "REQUIRED_GLOBAL_PALETTE" for i in issues)


def test_validator_checks_palette_existence_and_effective_symbols() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@palette alt
B:#ffffff
@image one 1x1 rows palette=missing
A
@image two 1x1 rows palette=alt
C
"""
    issues = validate(loads(text))
    codes = {i.code for i in issues}
    assert "IMAGE_UNKNOWN_PALETTE" in codes
    assert "IMAGE_UNDEFINED_SYMBOL" in codes


def test_validator_checks_anim_frame_size_mismatch() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@image a 1x1 rows
A
@image b 2x1 rows
AA
@anim blink fps=8 loop=1
use: a, b
"""
    issues = validate(loads(text))
    assert any(i.code == "ANIM_FRAME_SIZE_MISMATCH" for i in issues)


def test_validator_checks_sheet_reference_and_size_constraints() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@image tiny 1x1 rows
A
@image wide 2x1 rows
AA
@sheet atlas
cell:1x1
grid:2x1
item: tiny at 0,0
item: tiny at 0,0
item: missing at 1,0
item: wide at 1,0
"""
    issues = validate(loads(text))
    codes = {i.code for i in issues}
    assert "SHEET_DUPLICATE_CELL" in codes
    assert "SHEET_MISSING_IMAGE" in codes
    assert "SHEET_IMAGE_SIZE_MISMATCH" in codes


def test_validator_checks_sheet_bounds_even_when_image_missing() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@sheet atlas
cell:1x1
grid:1x1
item: missing at 2,0
item: missing at 2,0
"""
    issues = validate(loads(text))
    codes = {i.code for i in issues}
    assert "SHEET_MISSING_IMAGE" in codes
    assert "SHEET_CELL_OUT_OF_RANGE" in codes
    assert "SHEET_DUPLICATE_CELL" in codes


def test_validator_checks_loop_domain() -> None:
    doc = PixTXTDocument(
        palettes=[],
        images=[],
        anims=[AnimDef(anim_id="idle", fps=8, loop=2, frames=[])],
        sheets=[],
    )
    issues = validate(doc)
    assert any(i.code == "ANIM_LOOP_INVALID" for i in issues)


def test_validator_checks_image_payload_dimensions() -> None:
    doc = PixTXTDocument(
        palettes=[],
        images=[ImageDef(image_id="x", width=2, height=1, encoding="rows", payload=["A"])],
        anims=[],
        sheets=[],
    )
    issues = validate(doc)
    assert any(i.code == "IMAGE_PAYLOAD_DIMENSIONS" for i in issues)


def test_validator_strict_meta_keys() -> None:
    doc = loads("PixTXT 1\n@meta\ncustom: value\n")
    issues = validate(doc, strict=True)
    assert any(i.code == "META_UNKNOWN_KEY" for i in issues)
