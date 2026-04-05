from pixtxt.errors import Issue, PixTXTError, PixTXTParseError, PixTXTSemanticError, PixTXTValidationError
from pixtxt.models import (
    AnimDef,
    ImageDef,
    PaletteDef,
    PixTXTDocument,
    SheetDef,
    SheetItem,
)


def test_document_defaults_are_stable() -> None:
    doc = PixTXTDocument()
    assert doc.version == 1
    assert doc.palettes == []
    assert doc.images == []
    assert doc.anims == []
    assert doc.sheets == []


def test_image_def_has_required_fields() -> None:
    img = ImageDef(image_id="hero_0", width=16, height=16, encoding="rows", payload=[])
    assert img.image_id == "hero_0"
    assert img.width == 16
    assert img.height == 16
    assert img.encoding == "rows"
    assert img.payload == []


def test_lookup_builders_keep_duplicates() -> None:
    doc = PixTXTDocument(
        palettes=[
            PaletteDef(name="global", colors={"A": "#000000"}),
            PaletteDef(name="global", colors={"B": "#ffffff"}),
        ],
        images=[
            ImageDef(image_id="hero", width=1, height=1, encoding="rows", payload=["A"]),
            ImageDef(image_id="hero", width=1, height=1, encoding="rows", payload=["B"]),
        ],
        anims=[
            AnimDef(anim_id="idle", fps=8, loop=1, frames=["hero"]),
            AnimDef(anim_id="idle", fps=10, loop=0, frames=["hero"]),
        ],
        sheets=[
            SheetDef(
                sheet_id="actors",
                cell_width=1,
                cell_height=1,
                grid_width=1,
                grid_height=1,
                items=[SheetItem(image_id="hero", x=0, y=0)],
            ),
            SheetDef(
                sheet_id="actors",
                cell_width=1,
                cell_height=1,
                grid_width=1,
                grid_height=1,
                items=[SheetItem(image_id="hero", x=0, y=0)],
            ),
        ],
    )

    palette_lookup = doc.build_palette_lookup()
    image_lookup = doc.build_image_lookup()
    anim_lookup = doc.build_anim_lookup()
    sheet_lookup = doc.build_sheet_lookup()

    assert len(palette_lookup["global"]) == 2
    assert len(image_lookup["hero"]) == 2
    assert len(anim_lookup["idle"]) == 2
    assert len(sheet_lookup["actors"]) == 2


def test_issue_and_error_types() -> None:
    issue = Issue(level="error", code="DUPLICATE_IMAGE_ID", message="duplicate", location="@image hero")
    assert issue.level == "error"
    assert issue.code == "DUPLICATE_IMAGE_ID"
    assert issue.message == "duplicate"
    assert issue.location == "@image hero"

    parse_error = PixTXTParseError("parse failed")
    semantic_error = PixTXTSemanticError("semantic failed")
    validation_error = PixTXTValidationError("validation failed")

    assert isinstance(parse_error, PixTXTError)
    assert isinstance(semantic_error, PixTXTError)
    assert isinstance(validation_error, PixTXTError)
