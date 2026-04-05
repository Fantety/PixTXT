<div align="center">
  <h1>PixTXT Python SDK</h1>
  <p>
    <img src="icon-black.svg" alt="PixTXT Logo" width="220" />
  </p>
  <p><i>Python SDK for parsing, validating, optimizing, and exporting PixTXT documents.</i></p>
</div>

---

## Install

```bash
python -m pip install -e .
```

For local development and tests:

```bash
python -m pip install -e .[dev]
```

## Release to PyPI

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
| `from_image` | `from_image(path: str | pathlib.Path, palette_mode: str = "global") -> PixTXTDocument` |
| `to_png` | `to_png(doc: PixTXTDocument, image_id: str, out_path: str | pathlib.Path) -> None` |
| `sheet_to_png` | `sheet_to_png(doc: PixTXTDocument, sheet_id: str, out_path: str | pathlib.Path) -> None` |
| `anim_to_gif` | `anim_to_gif(doc: PixTXTDocument, anim_id: str, out_path: str | pathlib.Path) -> None` |
