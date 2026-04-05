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


def test_from_image_supports_animated_gif_frames_as_anim(tmp_path) -> None:
    gif_path = tmp_path / "blink.gif"
    frame1 = Image.new("RGBA", (2, 1), (255, 0, 0, 255))
    frame2 = Image.new("RGBA", (2, 1), (0, 0, 255, 255))
    frame1.save(gif_path, format="GIF", save_all=True, append_images=[frame2], duration=80, loop=0)

    doc = from_image(gif_path, frame_mode="all", anim_id="blink", frame_fps=12, frame_loop=1)

    assert len(doc.images) == 2
    assert doc.images[0].image_id == "blink_0"
    assert doc.images[1].image_id == "blink_1"
    assert len(doc.anims) == 1
    assert doc.anims[0].anim_id == "blink"
    assert doc.anims[0].frames == ["blink_0", "blink_1"]


def test_from_image_supports_sheet_grid_slicing(tmp_path) -> None:
    sheet = Image.new("RGBA", (4, 2), (0, 0, 0, 0))
    sheet.putpixel((0, 0), (255, 0, 0, 255))
    sheet.putpixel((2, 0), (0, 255, 0, 255))
    sheet.putpixel((0, 1), (0, 0, 255, 255))
    sheet.putpixel((2, 1), (255, 255, 0, 255))
    sheet_path = tmp_path / "atlas.png"
    sheet.save(sheet_path, format="PNG")

    doc = from_image(sheet_path, cell=(2, 1), grid=(2, 2), sheet_id="atlas")

    assert len(doc.images) == 4
    assert len(doc.sheets) == 1
    assert doc.sheets[0].sheet_id == "atlas"
    assert doc.sheets[0].cell_width == 2
    assert doc.sheets[0].cell_height == 1
    assert doc.sheets[0].grid_width == 2
    assert doc.sheets[0].grid_height == 2
    assert len(doc.sheets[0].items) == 4
    assert doc.sheets[0].items[0].x == 0 and doc.sheets[0].items[0].y == 0
    assert doc.sheets[0].items[1].x == 1 and doc.sheets[0].items[1].y == 0
    assert doc.sheets[0].items[2].x == 0 and doc.sheets[0].items[2].y == 1
    assert doc.sheets[0].items[3].x == 1 and doc.sheets[0].items[3].y == 1


def test_from_image_sheet_grid_supports_index_naming(tmp_path) -> None:
    sheet = Image.new("RGBA", (4, 2), (0, 0, 0, 0))
    sheet_path = tmp_path / "atlas.png"
    sheet.save(sheet_path, format="PNG")

    doc = from_image(sheet_path, cell=(2, 1), grid=(2, 2), naming="index")

    assert [img.image_id for img in doc.images] == ["atlas_0", "atlas_1", "atlas_2", "atlas_3"]


def test_from_image_sheet_grid_supports_rowcol_naming(tmp_path) -> None:
    sheet = Image.new("RGBA", (4, 2), (0, 0, 0, 0))
    sheet_path = tmp_path / "atlas.png"
    sheet.save(sheet_path, format="PNG")

    doc = from_image(sheet_path, cell=(2, 1), grid=(2, 2), naming="rowcol")

    assert [img.image_id for img in doc.images] == [
        "atlas_r0_c0",
        "atlas_r0_c1",
        "atlas_r1_c0",
        "atlas_r1_c1",
    ]


def test_from_image_sheet_requires_cell_grid_match_size(tmp_path) -> None:
    path = tmp_path / "x.png"
    Image.new("RGBA", (3, 3), (255, 0, 0, 255)).save(path, format="PNG")

    with pytest.raises(ValueError, match="does not match"):
        from_image(path, cell=(2, 2), grid=(2, 2))


def test_from_image_rejects_invalid_naming_mode(tmp_path) -> None:
    path = tmp_path / "x.png"
    Image.new("RGBA", (2, 2), (255, 0, 0, 255)).save(path, format="PNG")

    with pytest.raises(ValueError, match="naming"):
        from_image(path, naming="bad")


def test_from_image_animated_uses_source_timing_for_fps(tmp_path) -> None:
    gif_path = tmp_path / "timed.gif"
    frame1 = Image.new("RGBA", (2, 1), (255, 0, 0, 255))
    frame2 = Image.new("RGBA", (2, 1), (0, 0, 255, 255))
    # 100ms per frame -> approx 10 fps
    frame1.save(gif_path, format="GIF", save_all=True, append_images=[frame2], duration=100, loop=0)

    doc = from_image(gif_path, frame_mode="all", use_source_timing=True)

    assert len(doc.anims) == 1
    assert doc.anims[0].fps == 10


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


def test_anim_to_gif_sets_disposal_to_clear_previous_frame(tmp_path) -> None:
    doc = PixTXTDocument(
        palettes=[PaletteDef(name="global", colors={"A": "#FF0000", "B": "#0000FF"})],
        images=[
            ImageDef(image_id="f1", width=2, height=1, encoding="rows", payload=["A."]),
            ImageDef(image_id="f2", width=2, height=1, encoding="rows", payload=[".B"]),
        ],
        anims=[AnimDef(anim_id="blink", fps=10, loop=1, frames=["f1", "f2"])],
    )

    out = tmp_path / "dispose.gif"
    anim_to_gif(doc, "blink", out)

    with Image.open(out) as gif:
        gif.seek(0)
        assert getattr(gif, "disposal_method", 0) == 2
        gif.seek(1)
        assert getattr(gif, "disposal_method", 0) == 2


def test_to_png_rejects_invalid_palette_hex_color(tmp_path) -> None:
    doc = PixTXTDocument(
        palettes=[PaletteDef(name="global", colors={"A": "#GG0000"})],
        images=[ImageDef(image_id="hero", width=1, height=1, encoding="rows", payload=["A"])],
    )

    with pytest.raises(PixTXTSemanticError, match="PALETTE_INVALID_COLOR"):
        to_png(doc, "hero", tmp_path / "bad_hex.png")
