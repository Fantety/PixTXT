import inspect

import pytest

import pixtxt
from pixtxt import ImageDef, PaletteDef, PixTXTDocument, dump, dumps, load


@pytest.mark.parametrize(
    ("func", "expected"),
    [
        (pixtxt.load, [("path", inspect._empty), ("strict", False)]),
        (pixtxt.loads, [("text", inspect._empty), ("strict", False)]),
        (
            pixtxt.dump,
            [("doc", inspect._empty), ("path", inspect._empty), ("encoding_preference", "auto")],
        ),
        (pixtxt.dumps, [("doc", inspect._empty), ("encoding_preference", "auto")]),
        (pixtxt.validate, [("doc", inspect._empty), ("strict", False)]),
        (pixtxt.optimize, [("doc", inspect._empty), ("mode", "token")]),
        (
            pixtxt.from_image,
            [
                ("path", inspect._empty),
                ("palette_mode", "global"),
                ("frame_mode", "first"),
                ("cell", None),
                ("grid", None),
                ("sheet_id", None),
                ("anim_id", None),
                ("frame_fps", 8),
                ("frame_loop", 1),
                ("naming", "index"),
                ("use_source_timing", False),
            ],
        ),
        (pixtxt.to_png, [("doc", inspect._empty), ("image_id", inspect._empty), ("out_path", inspect._empty)]),
        (pixtxt.sheet_to_png, [("doc", inspect._empty), ("sheet_id", inspect._empty), ("out_path", inspect._empty)]),
        (pixtxt.anim_to_gif, [("doc", inspect._empty), ("anim_id", inspect._empty), ("out_path", inspect._empty)]),
    ],
)
def test_public_api_signatures_and_defaults(func, expected) -> None:
    sig = inspect.signature(func)
    params = list(sig.parameters.values())

    assert [param.name for param in params] == [name for name, _ in expected]
    assert [param.default for param in params] == [default for _, default in expected]


@pytest.mark.parametrize(
    "name",
    [
        "load",
        "loads",
        "dump",
        "dumps",
        "validate",
        "optimize",
        "from_image",
        "to_png",
        "sheet_to_png",
        "anim_to_gif",
    ],
)
def test_public_api_surface_is_exported(name: str) -> None:
    assert hasattr(pixtxt, name)
    assert name in pixtxt.__all__


def test_load_reads_from_path(tmp_path) -> None:
    path = tmp_path / "in.pxt"
    path.write_text("PixTXT 1\n", encoding="ascii")

    doc = load(path)

    assert isinstance(doc, PixTXTDocument)


def test_dump_writes_ascii_text_to_path(tmp_path) -> None:
    doc = PixTXTDocument()
    out = tmp_path / "out.pxt"

    dump(doc, out)

    content = out.read_text(encoding="ascii")
    assert content == "PixTXT 1\n"


def test_dump_applies_encoding_preference(tmp_path) -> None:
    doc = PixTXTDocument()
    doc.palettes.append(PaletteDef(name="global", colors={"A": "#000000"}))
    doc.images.append(ImageDef(image_id="hero", width=4, height=1, encoding="rows", payload=["...."]))

    out = tmp_path / "preferred.pxt"
    dump(doc, out, encoding_preference="rle")

    content = out.read_text(encoding="ascii")
    assert "@image hero 4x1 rle" in content


def test_dumps_rejects_unsupported_image_encoding() -> None:
    doc = PixTXTDocument()
    doc.images.append(ImageDef(image_id="bad", width=1, height=1, encoding="weird", payload=["A"]))
    with pytest.raises(ValueError, match="Unsupported image encoding"):
        dumps(doc)
