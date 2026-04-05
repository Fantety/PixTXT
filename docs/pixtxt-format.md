# PixTXT Text Format Specification (v1)

This document describes the PixTXT v1 text format.

## 1. Goals

- Human-readable pixel art text
- Low-token representation for LLM generation
- Support for static images, animation, and sprite sheets

## 2. Header

The first non-empty line must be:

```txt
PixTXT 1
```

## 3. Sections

Supported sections:

- `@meta`
- `@palette <name>`
- `@image <id> <WxH> <rows|rle> [palette=<name>]`
- `@anim <id> fps=<int> loop=<0|1>`
- `@sheet <id>`

Recommended order:

1. header
2. meta
3. palette(s)
4. image(s)
5. anim(s)
6. sheet(s)

## 4. Transparency Rule

- `.` is always transparent.
- `.` cannot be redefined as a palette symbol.

## 5. Palette

Example:

```txt
@palette global
A:#111111
B:#22AAFF
```

- Colors are `#RRGGBB`.
- Global palette is required for default image palette resolution.

## 6. Image Encoding

### 6.1 rows

```txt
@image hero 4x2 rows
A..B
BA..
```

### 6.2 rle

```txt
@image hero 4x2 rle
1*A 2*. 1*B
1*B 1*A 2*.
```

Rules:

- Payload must have exactly `height` lines.
- `rows`: each row width must equal image width.
- `rle`: expanded row width must equal image width.

## 7. Animation

```txt
@anim blink fps=8 loop=1
use: hero_0, hero_1, hero_2
```

- `loop=1`: loop playback
- `loop=0`: play once
- Referenced image ids must exist and share same frame size.

## 8. Sprite Sheet

```txt
@sheet actors
cell:16x16
grid:8x4
item: hero_0 at 0,0
item: hero_1 at 1,0
```

Rules:

- Coordinates are zero-based grid coordinates.
- `item` image size must match `cell`.
- Duplicate cell placements are invalid.

## 9. Strict vs Non-Strict

- Non-strict: unknown sections can be preserved as extensions.
- Strict: unknown sections and unknown `@meta` keys are rejected.

## 10. Minimal Example

```txt
PixTXT 1

@meta
title: Demo

@palette global
A:#111111
B:#22AAFF

@image dot 2x2 rows
AB
B.
```
