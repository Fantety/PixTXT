<div align="center">
  <h1>PixTXT Python SDK</h1>
  <p>
    <img src="icon-black.svg" alt="PixTXT Logo" width="220" />
  </p>
  <p><i>Python SDK for parsing, validating, optimizing, and exporting PixTXT documents.</i></p>
  <p>
    <a href="README_CN.md">🇨🇳 中文</a> |
    <a href="README.md">🇺🇸 English</a>
  </p>
</div>

---

## What is PixTXT?

PixTXT is a text format for pixel art designed for human readability, low token cost, and reliable LLM generation.

- Readable: `rows` encoding is easy to inspect and edit by eye.
- Token-efficient: `rle` encoding compresses repeated runs.
- Structured: supports `@meta`, `@palette`, `@image`, `@anim`, and `@sheet`.
- Engineering-friendly: works well with git diff, CI validation, and automation.

Minimal example:

```txt
PixTXT 1

@palette global
A:#111111
B:#22AAFF

@image dot 2x2 rows
AB
B.
```

## Documentation

- PixTXT text format (English): `docs/pixtxt-format.md`
- PixTXT text format (中文): `docs/pixtxt-format.zh-CN.md`
- PyPI release guide: `docs/pypi-release-guide.md`

## Install

```bash
python -m pip install -e .
```

For local development and tests:

```bash
python -m pip install -e .[dev]
```

## Release to PyPI

For a full step-by-step guide and troubleshooting, see `docs/pypi-release-guide.md`.

### 1) Configure credentials safely

- Copy `.pypirc.example` to your user home as `%USERPROFILE%\.pypirc`.
- Replace placeholder tokens with your real API tokens.
- Keep real token files out of git.

### 2) Release to TestPyPI first

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\release.ps1 -Target test
```

### 3) Release to production PyPI

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\release.ps1 -Target prod
```

### 4) Verify installation

```bash
python -m pip install --upgrade pixtxt
python -c "import pixtxt; print(pixtxt.__all__)"
```

## Quickstart

```python
from pixtxt import loads, validate

doc = loads("""PixTXT 1

@palette global
A:#111111

@image dot 1x1 rows
A
""")
issues = validate(doc)

print(f"images={len(doc.images)} issues={len(issues)}")
```

## Typical Workflow

1. Parse/load PixTXT.
2. Validate for issues.
3. Optimize (`rows`/`rle`) if needed.
4. Dump `.pxt` output.
5. Export PNG/GIF assets.

## SDK Guide

### Core Data Model

Main objects in `pixtxt.models`:

- `PixTXTDocument`
  - `meta: dict[str, str]`
  - `palettes: list[PaletteDef]`
  - `images: list[ImageDef]`
  - `anims: list[AnimDef]`
  - `sheets: list[SheetDef]`
  - `extensions: list[tuple[str, list[str]]]`
- `PaletteDef(name, colors)`
- `ImageDef(image_id, width, height, encoding, payload, pixels, palette_name)`
- `AnimDef(anim_id, fps, loop, frames)`
- `SheetDef(sheet_id, cell_width, cell_height, grid_width, grid_height, items)`
- `SheetItem(image_id, x, y)`

`ImageDef.pixels` is the canonical internal matrix representation.

### Parse and Validate

```python
from pixtxt import loads, validate

text = """PixTXT 1
@palette global
A:#000000
@image dot 1x1 rows
A
"""

doc = loads(text, strict=False)
issues = validate(doc, strict=False)

if issues:
    for issue in issues:
        print(issue.code, issue.location, issue.message)
```

Strict mode behavior:

- `loads(..., strict=True)`: rejects unknown sections and unknown `@meta` keys.
- `validate(..., strict=True)`: reports strict-only semantic issues.

### Read and Write Files

```python
from pixtxt import load, dump

doc = load("assets/hero.pxt", strict=False)
dump(doc, "out/hero_copy.pxt", encoding_preference="auto")
```

`encoding_preference`:

- `"auto"`: preserve image encoding preference per image.
- `"rows"`: force rows output.
- `"rle"`: force rle output.

### Optimize for Token Cost

```python
from pixtxt import load, optimize, dump

doc = load("assets/anim.pxt")
optimized = optimize(doc, mode="token")
dump(optimized, "out/anim_optimized.pxt")
```

Optimizer guarantees matrix-equivalent output.

### Render and Export Assets

Single image to PNG:

```python
from pixtxt import load, to_png

doc = load("assets/hero.pxt")
to_png(doc, "hero_idle", "out/hero_idle.png")
```

Sheet to PNG:

```python
from pixtxt import load, sheet_to_png

doc = load("assets/hero.pxt")
sheet_to_png(doc, "atlas", "out/atlas.png")
```

Animation to GIF:

```python
from pixtxt import load, anim_to_gif

doc = load("assets/hero.pxt")
anim_to_gif(doc, "walk", "out/walk.gif")
```

### Import Existing Images

Single static image:

```python
from pixtxt import from_image, dump

doc = from_image("assets/source.png", palette_mode="global")
dump(doc, "out/source.pxt")
```

Animated GIF/APNG (import all frames and auto-create `@anim`):

```python
from pixtxt import from_image, dump

doc = from_image(
    "assets/blink.gif",
    frame_mode="all",
    anim_id="blink",
    frame_fps=12,  # fallback when source timing is unavailable
    frame_loop=1,
    use_source_timing=True,
)
dump(doc, "out/blink_anim.pxt")
```

Sprite sheet slicing (grid -> images + `@sheet`):

```python
from pixtxt import from_image, dump

doc = from_image(
    "assets/atlas.png",
    cell=(16, 16),
    grid=(8, 4),
    sheet_id="actors",
    naming="rowcol",  # or "index"
)
dump(doc, "out/atlas_sheet.pxt")
```

### Errors

The SDK exposes typed errors:

- `PixTXTParseError`: text parsing errors.
- `PixTXTSemanticError`: semantic consistency errors.
- `PixTXTValidationError`: validation aggregation category.

For reporting-style checks, prefer `validate(doc)` which returns `list[Issue]`.

## Parse / Validate / Dump

```python
from pathlib import Path

from pixtxt import dump, dumps, loads, validate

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
Path("out").mkdir(parents=True, exist_ok=True)
dump(doc, "out/demo.pxt", encoding_preference="auto")

print(serialized.splitlines()[0])  # PixTXT 1
```

## PNG / GIF Export

```python
from pathlib import Path

from pixtxt import anim_to_gif, loads, sheet_to_png, to_png

doc = loads("""PixTXT 1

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
""")

Path("out").mkdir(parents=True, exist_ok=True)
to_png(doc, "hero_idle", "out/hero_idle.png")
sheet_to_png(doc, "atlas", "out/atlas.png")
anim_to_gif(doc, "blink", "out/blink.gif")
```

## Strict Mode Notes

- `loads(..., strict=True)` rejects unknown section headers and unknown `@meta` keys.
- `validate(..., strict=True)` reports `META_UNKNOWN_KEY` for non-standard `@meta` keys.
- In non-strict mode, unknown sections are preserved as `doc.extensions`.

## API Signatures

| Function | Signature |
| --- | --- |
| `load` | `load(path: str | pathlib.Path, strict: bool = False) -> PixTXTDocument` |
| `loads` | `loads(text: str, strict: bool = False) -> PixTXTDocument` |
| `dump` | `dump(doc: PixTXTDocument, path: str | pathlib.Path, encoding_preference: str = "auto") -> None` |
| `dumps` | `dumps(doc: PixTXTDocument, encoding_preference: str = "auto") -> str` |
| `validate` | `validate(doc: PixTXTDocument, strict: bool = False) -> list[Issue]` |
| `optimize` | `optimize(doc: PixTXTDocument, mode: str = "token") -> PixTXTDocument` |
| `from_image` | `from_image(path, palette_mode="global", frame_mode="first", cell=None, grid=None, sheet_id=None, anim_id=None, frame_fps=8, frame_loop=1, naming="index", use_source_timing=False) -> PixTXTDocument` |
| `to_png` | `to_png(doc: PixTXTDocument, image_id: str, out_path: str | pathlib.Path) -> None` |
| `sheet_to_png` | `sheet_to_png(doc: PixTXTDocument, sheet_id: str, out_path: str | pathlib.Path) -> None` |
| `anim_to_gif` | `anim_to_gif(doc: PixTXTDocument, anim_id: str, out_path: str | pathlib.Path) -> None` |
