from pixtxt import dumps, loads, optimize
from pixtxt.codec import decode_rle, decode_rows
from pixtxt.models import AnimDef, ImageDef, PaletteDef, PixTXTDocument, SheetDef


def _matrix_for_image(image: ImageDef) -> list[list[str]]:
    if image.encoding == "rows":
        return decode_rows(image.payload, width=image.width, height=image.height)
    return decode_rle(image.payload, width=image.width, height=image.height)


def _image_matrices(doc: PixTXTDocument) -> dict[str, list[list[str]]]:
    return {image.image_id: _matrix_for_image(image) for image in doc.images}


def test_document_collections_are_ordered_lists() -> None:
    doc = PixTXTDocument()

    assert isinstance(doc.palettes, list)
    assert isinstance(doc.images, list)
    assert isinstance(doc.anims, list)
    assert isinstance(doc.sheets, list)
    assert isinstance(doc.extensions, list)

    doc.palettes.extend(
        [
            PaletteDef(name="z_last", colors={"A": "#000000"}),
            PaletteDef(name="a_first", colors={"B": "#111111"}),
        ]
    )
    doc.images.extend(
        [
            ImageDef(image_id="second", width=1, height=1, encoding="rows", payload=["A"]),
            ImageDef(image_id="first", width=1, height=1, encoding="rows", payload=["B"]),
        ]
    )
    doc.anims.extend(
        [
            AnimDef(anim_id="second_anim", fps=8, loop=1, frames=[]),
            AnimDef(anim_id="first_anim", fps=8, loop=1, frames=[]),
        ]
    )
    doc.sheets.extend(
        [
            SheetDef(sheet_id="second_sheet", cell_width=1, cell_height=1, grid_width=1, grid_height=1, items=[]),
            SheetDef(sheet_id="first_sheet", cell_width=1, cell_height=1, grid_width=1, grid_height=1, items=[]),
        ]
    )

    assert [palette.name for palette in doc.palettes] == ["z_last", "a_first"]
    assert [image.image_id for image in doc.images] == ["second", "first"]
    assert [anim.anim_id for anim in doc.anims] == ["second_anim", "first_anim"]
    assert [sheet.sheet_id for sheet in doc.sheets] == ["second_sheet", "first_sheet"]


def test_lookup_maps_are_derived_and_duplicate_preserving() -> None:
    doc = PixTXTDocument(
        palettes=[
            PaletteDef(name="global", colors={"A": "#000000"}),
            PaletteDef(name="global", colors={"B": "#111111"}),
        ],
        images=[
            ImageDef(image_id="hero", width=1, height=1, encoding="rows", payload=["A"]),
            ImageDef(image_id="hero", width=1, height=1, encoding="rows", payload=["B"]),
        ],
    )

    palette_lookup = doc.build_palette_lookup()
    image_lookup = doc.build_image_lookup()

    assert [palette.colors for palette in palette_lookup["global"]] == [{"A": "#000000"}, {"B": "#111111"}]
    assert [image.payload for image in image_lookup["hero"]] == [["A"], ["B"]]

    doc.palettes.append(PaletteDef(name="global", colors={"C": "#222222"}))
    doc.images.append(ImageDef(image_id="hero", width=1, height=1, encoding="rows", payload=["C"]))

    refreshed_palette_lookup = doc.build_palette_lookup()
    refreshed_image_lookup = doc.build_image_lookup()

    assert len(palette_lookup["global"]) == 2
    assert len(image_lookup["hero"]) == 2
    assert len(refreshed_palette_lookup["global"]) == 3
    assert len(refreshed_image_lookup["hero"]) == 3


def test_parser_serializer_optimizer_preserve_image_matrix_equivalence() -> None:
    text = """PixTXT 1
@palette global
A:#000000
B:#FFFFFF
@image hero_rows 4x2 rows
A..B
BA..
@image hero_rle 4x2 rle
1*A 2*. 1*B
1*B 1*A 2*.
"""

    parsed = loads(text)
    roundtripped = loads(dumps(parsed))
    optimized = optimize(parsed)

    assert _image_matrices(roundtripped) == _image_matrices(parsed)
    assert _image_matrices(optimized) == _image_matrices(parsed)


def test_image_pixels_is_canonical_representation() -> None:
    parsed = loads(
        """PixTXT 1
@palette global
A:#000000
@image hero 2x1 rows
A.
"""
    )
    assert parsed.images[0].pixels == [["A", "."]]

    doc = PixTXTDocument(
        palettes=[PaletteDef(name="global", colors={"A": "#000000"})],
        images=[
            ImageDef(
                image_id="x",
                width=2,
                height=1,
                encoding="rows",
                payload=[".."],
                pixels=[["A", "."]],
            )
        ],
    )
    out = dumps(doc)
    assert "A." in out


def test_rle_parse_populates_canonical_pixels() -> None:
    parsed = loads(
        """PixTXT 1
@palette global
A:#000000
@image hero 3x1 rle
1*A 2*.
"""
    )
    assert parsed.images[0].pixels == [["A", ".", "."]]


def test_dumps_rejects_malformed_canonical_pixels() -> None:
    import pytest

    doc = PixTXTDocument(
        palettes=[PaletteDef(name="global", colors={"A": "#000000"})],
        images=[
            ImageDef(
                image_id="x",
                width=2,
                height=1,
                encoding="rows",
                pixels=[["A"]],
            )
        ],
    )
    with pytest.raises(ValueError, match="pixels width mismatch|height mismatch"):
        dumps(doc)
