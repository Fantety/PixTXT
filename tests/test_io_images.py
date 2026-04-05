from pathlib import Path

import pytest
from PIL import Image

from pixtxt import (
    AnimDef,
    ImageDef,
    PaletteDef,
    PixTXTDocument,
    SheetDef,
    SheetItem,
    anim_to_gif,
    from_image,
    sheet_to_png,
    to_png,
)
from pixtxt.errors import PixTXTSemanticError


FIXTURES = Path(__file__).parent / "fixtures"


def test_from_image_builds_deterministic_doc_from_fixture() -> None:
    fixture = FIXTURES / "input_8x8.png"

    doc1 = from_image(fixture)
    doc2 = from_image(fixture)

    assert doc1.images[0].image_id == "input_8x8_0"
    assert doc1.images[0].encoding == "rows"
    assert doc1.images[0].width == 8
    assert doc1.images[0].height == 8
    assert doc1.images[0].payload == doc2.images[0].payload
    assert doc1.palettes[0].name == "global"
    assert doc1.palettes[0].colors == doc2.palettes[0].colors
    assert "." in "".join(doc1.images[0].payload)


def test_to_png_maps_dot_to_transparency_and_validates_doc(tmp_path) -> None:
    doc = PixTXTDocument(
        palettes=[PaletteDef(name="global", colors={"A": "#FF0000"})],
        images=[ImageDef(image_id="hero", width=2, height=2, encoding="rows", payload=["A.", ".A"])],
    )

    out = tmp_path / "hero.png"
    to_png(doc, "hero", out)

    with Image.open(out) as rendered:
        rgba = rendered.convert("RGBA")
        assert rgba.getpixel((0, 0)) == (255, 0, 0, 255)
        assert rgba.getpixel((1, 0)) == (0, 0, 0, 0)
        assert rgba.getpixel((0, 1)) == (0, 0, 0, 0)
        assert rgba.getpixel((1, 1)) == (255, 0, 0, 255)

    invalid = PixTXTDocument(images=[ImageDef(image_id="x", width=1, height=1, encoding="rows", payload=["A"])])
    with pytest.raises(PixTXTSemanticError):
        to_png(invalid, "x", tmp_path / "bad.png")


def test_sheet_to_png_renders_images_into_grid_cells(tmp_path) -> None:
    doc = PixTXTDocument(
        palettes=[PaletteDef(name="global", colors={"A": "#FF0000", "B": "#0000FF"})],
        images=[
            ImageDef(image_id="red", width=1, height=1, encoding="rows", payload=["A"]),
            ImageDef(image_id="blue", width=1, height=1, encoding="rows", payload=["B"]),
        ],
        sheets=[
            SheetDef(
                sheet_id="atlas",
                cell_width=1,
                cell_height=1,
                grid_width=2,
                grid_height=1,
                items=[SheetItem(image_id="red", x=0, y=0), SheetItem(image_id="blue", x=1, y=0)],
            )
        ],
    )

    out = tmp_path / "atlas.png"
    sheet_to_png(doc, "atlas", out)

    with Image.open(out) as rendered:
        rgba = rendered.convert("RGBA")
        assert rgba.size == (2, 1)
        assert rgba.getpixel((0, 0)) == (255, 0, 0, 255)
        assert rgba.getpixel((1, 0)) == (0, 0, 255, 255)


def test_anim_to_gif_writes_gif_and_rejects_mixed_frame_sizes(tmp_path) -> None:
    doc = PixTXTDocument(
        palettes=[PaletteDef(name="global", colors={"A": "#FF0000", "B": "#0000FF"})],
        images=[
            ImageDef(image_id="f1", width=1, height=1, encoding="rows", payload=["A"]),
            ImageDef(image_id="f2", width=1, height=1, encoding="rows", payload=["B"]),
        ],
        anims=[AnimDef(anim_id="blink", fps=10, loop=1, frames=["f1", "f2"])],
    )

    out = tmp_path / "blink.gif"
    anim_to_gif(doc, "blink", out)

    with Image.open(out) as gif:
        assert gif.format == "GIF"
        assert gif.n_frames == 2
        assert gif.info.get("loop") == 0

    mixed = PixTXTDocument(
        palettes=[PaletteDef(name="global", colors={"A": "#FF0000"})],
        images=[
            ImageDef(image_id="a", width=1, height=1, encoding="rows", payload=["A"]),
            ImageDef(image_id="b", width=2, height=1, encoding="rows", payload=["AA"]),
        ],
        anims=[AnimDef(anim_id="bad", fps=8, loop=1, frames=["a", "b"])],
    )
    with pytest.raises(PixTXTSemanticError):
        anim_to_gif(mixed, "bad", tmp_path / "bad.gif")


def test_anim_to_gif_loop_zero_is_not_infinite(tmp_path) -> None:
    doc = PixTXTDocument(
        palettes=[PaletteDef(name="global", colors={"A": "#FF0000", "B": "#0000FF"})],
        images=[
            ImageDef(image_id="f1", width=1, height=1, encoding="rows", payload=["A"]),
            ImageDef(image_id="f2", width=1, height=1, encoding="rows", payload=["B"]),
        ],
        anims=[AnimDef(anim_id="once", fps=10, loop=0, frames=["f1", "f2"])],
    )

    out = tmp_path / "once.gif"
    anim_to_gif(doc, "once", out)

    with Image.open(out) as gif:
        assert gif.format == "GIF"
        assert gif.info.get("loop") != 0


def test_to_png_rejects_invalid_palette_hex_color(tmp_path) -> None:
    doc = PixTXTDocument(
        palettes=[PaletteDef(name="global", colors={"A": "#GG0000"})],
        images=[ImageDef(image_id="hero", width=1, height=1, encoding="rows", payload=["A"])],
    )

    with pytest.raises(PixTXTSemanticError, match="PALETTE_INVALID_COLOR"):
        to_png(doc, "hero", tmp_path / "bad_hex.png")
