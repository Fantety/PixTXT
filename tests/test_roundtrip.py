from dataclasses import asdict
from pathlib import Path

from pixtxt import dumps, loads


FIXTURES = Path(__file__).parent / "fixtures"


def _normalized(doc):
    return asdict(doc)


def test_parse_dump_parse_preserves_structure() -> None:
    text = (FIXTURES / "minimal_valid.pxt").read_text(encoding="ascii")
    first = loads(text)
    second = loads(dumps(first))
    assert _normalized(first) == _normalized(second)


def test_non_strict_extensions_are_preserved_across_roundtrip() -> None:
    text = """PixTXT 1
@meta
title: demo
@x_extra
hello
world
"""
    first = loads(text)
    second = loads(dumps(first))
    assert second.extensions == [("x_extra", ["hello", "world"])]


def test_serializer_emits_canonical_section_order() -> None:
    text = """PixTXT 1
@image hero 1x1 rows
A
@palette global
A:#000000
@meta
title: Hero
"""
    out = dumps(loads(text))

    meta_pos = out.index("@meta")
    palette_pos = out.index("@palette global")
    image_pos = out.index("@image hero")

    assert meta_pos < palette_pos < image_pos


def test_dumps_applies_forced_encoding_preference() -> None:
    text = """PixTXT 1
@palette global
A:#000000
@image hero 4x1 rows
....
"""
    out = dumps(loads(text), encoding_preference="rle")
    assert "@image hero 4x1 rle" in out
    assert "4*." in out
