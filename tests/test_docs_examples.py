import subprocess
import sys
from pathlib import Path

from PIL import Image

from pixtxt import anim_to_gif, dump, dumps, from_image, loads, sheet_to_png, to_png, validate


def test_readme_quickstart_example() -> None:
    doc = loads(
        """PixTXT 1

@palette global
A:#111111

@image dot 1x1 rows
A
"""
    )
    issues = validate(doc)

    assert len(doc.images) == 1
    assert issues == []


def test_readme_parse_validate_dump_example(tmp_path: Path) -> None:
    text = """PixTXT 1

@meta
title: Demo

@palette global
A:#111111
B:#22AAFF

@image hero 2x2 rows
AB
B.
"""

    doc = loads(text)
    issues = validate(doc, strict=True)
    assert issues == []

    serialized = dumps(doc)
    out = tmp_path / "demo.pxt"
    dump(doc, out, encoding_preference="auto")

    assert serialized.splitlines()[0] == "PixTXT 1"
    assert out.read_text(encoding="ascii") == serialized


def test_readme_export_example(tmp_path: Path) -> None:
    doc = loads(
        """PixTXT 1

@palette global
A:#111111
B:#22AAFF

@image hero_idle 2x2 rows
AB
B.

@image hero_blink 2x2 rows
BA
.A

@anim blink fps=8 loop=1
use: hero_idle, hero_blink

@sheet atlas
cell:2x2
grid:2x1
item: hero_idle at 0,0
item: hero_blink at 1,0
"""
    )

    hero_png = tmp_path / "hero_idle.png"
    atlas_png = tmp_path / "atlas.png"
    blink_gif = tmp_path / "blink.gif"

    to_png(doc, "hero_idle", hero_png)
    sheet_to_png(doc, "atlas", atlas_png)
    anim_to_gif(doc, "blink", blink_gif)

    with Image.open(hero_png) as img:
        assert img.format == "PNG"
        assert img.size == (2, 2)
    with Image.open(atlas_png) as img:
        assert img.format == "PNG"
        assert img.size == (4, 2)
    with Image.open(blink_gif) as img:
        assert img.format == "GIF"
        assert img.n_frames == 2


def test_main_demo_runs_and_prints_summary() -> None:
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parents[1] / "main.py")],
        check=True,
        capture_output=True,
        text=True,
    )
    out = result.stdout
    assert "PixTXT demo summary" in out
    assert "images:" in out
    assert "validation issues:" in out


def test_readme_from_image_extended_examples(tmp_path: Path) -> None:
    static_src = tmp_path / "source.png"
    Image.new("RGBA", (2, 2), (255, 0, 0, 255)).save(static_src, format="PNG")

    static_doc = from_image(static_src, palette_mode="global")
    assert len(static_doc.images) == 1

    gif_src = tmp_path / "blink.gif"
    f1 = Image.new("RGBA", (2, 1), (255, 0, 0, 255))
    f2 = Image.new("RGBA", (2, 1), (0, 0, 255, 255))
    f1.save(gif_src, format="GIF", save_all=True, append_images=[f2], duration=80, loop=0)

    anim_doc = from_image(gif_src, frame_mode="all", anim_id="blink", frame_fps=12, frame_loop=1)
    assert len(anim_doc.images) == 2
    assert len(anim_doc.anims) == 1

    atlas_src = tmp_path / "atlas.png"
    Image.new("RGBA", (4, 2), (0, 0, 0, 0)).save(atlas_src, format="PNG")
    sheet_doc = from_image(atlas_src, cell=(2, 1), grid=(2, 2), sheet_id="actors")
    assert len(sheet_doc.images) == 4
    assert len(sheet_doc.sheets) == 1
