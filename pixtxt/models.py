from dataclasses import dataclass, field
from typing import Callable, TypeVar


T = TypeVar("T")


@dataclass(slots=True)
class PaletteDef:
    name: str
    colors: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class ImageDef:
    image_id: str
    width: int
    height: int
    encoding: str
    payload: list[str] = field(default_factory=list)
    pixels: list[list[str]] = field(default_factory=list)
    palette_name: str | None = None


@dataclass(slots=True)
class AnimDef:
    anim_id: str
    fps: int
    loop: int
    frames: list[str] = field(default_factory=list)


@dataclass(slots=True)
class SheetItem:
    image_id: str
    x: int
    y: int


@dataclass(slots=True)
class SheetDef:
    sheet_id: str
    cell_width: int
    cell_height: int
    grid_width: int
    grid_height: int
    items: list[SheetItem] = field(default_factory=list)


@dataclass(slots=True)
class PixTXTDocument:
    version: int = 1
    meta: dict[str, str] = field(default_factory=dict)
    palettes: list[PaletteDef] = field(default_factory=list)
    images: list[ImageDef] = field(default_factory=list)
    anims: list[AnimDef] = field(default_factory=list)
    sheets: list[SheetDef] = field(default_factory=list)
    extensions: list[tuple[str, list[str]]] = field(default_factory=list)

    def build_palette_lookup(self) -> dict[str, list[PaletteDef]]:
        return _build_lookup(self.palettes, lambda p: p.name)

    def build_image_lookup(self) -> dict[str, list[ImageDef]]:
        return _build_lookup(self.images, lambda i: i.image_id)

    def build_anim_lookup(self) -> dict[str, list[AnimDef]]:
        return _build_lookup(self.anims, lambda a: a.anim_id)

    def build_sheet_lookup(self) -> dict[str, list[SheetDef]]:
        return _build_lookup(self.sheets, lambda s: s.sheet_id)


def _build_lookup(items: list[T], key_fn: Callable[[T], str]) -> dict[str, list[T]]:
    lookup: dict[str, list[T]] = {}
    for item in items:
        key = key_fn(item)
        bucket = lookup.setdefault(key, [])
        bucket.append(item)
    return lookup
