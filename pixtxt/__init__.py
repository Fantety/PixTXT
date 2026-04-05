from pathlib import Path

from .errors import Issue, PixTXTParseError, PixTXTSemanticError, PixTXTValidationError
from .models import AnimDef, ImageDef, PaletteDef, PixTXTDocument, SheetDef, SheetItem
from .optimizer import optimize
from .parser import parse_text
from .io_images import anim_to_gif, from_image, sheet_to_png, to_png
from .serializer import dump as dump_file
from .serializer import dumps
from .validator import validate_doc


def loads(text: str, strict: bool = False) -> PixTXTDocument:
    return parse_text(text, strict=strict)


def load(path: str | Path, strict: bool = False) -> PixTXTDocument:
    text = Path(path).read_text(encoding="ascii")
    return loads(text, strict=strict)


def dump(doc: PixTXTDocument, path: str | Path, encoding_preference: str = "auto") -> None:
    dump_file(doc, path, encoding_preference=encoding_preference)


def validate(doc: PixTXTDocument, strict: bool = False) -> list[Issue]:
    return validate_doc(doc, strict=strict)


__all__ = [
    "AnimDef",
    "ImageDef",
    "Issue",
    "PaletteDef",
    "PixTXTDocument",
    "PixTXTParseError",
    "PixTXTSemanticError",
    "PixTXTValidationError",
    "SheetDef",
    "SheetItem",
    "dump",
    "dumps",
    "from_image",
    "load",
    "loads",
    "optimize",
    "sheet_to_png",
    "to_png",
    "anim_to_gif",
    "validate",
]
