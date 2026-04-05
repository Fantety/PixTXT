<div align="center">
  <h1>PixTXT Python SDK</h1>
  <p>
    <img src="icon-black.svg" alt="PixTXT Logo" width="220" />
  </p>
  <p><i>用于解析、校验、优化与导出 PixTXT 像素文本的 Python SDK。</i></p>
  <p>
    <a href="README_CN.md">🇨🇳 中文</a> |
    <a href="README.md">🇺🇸 English</a>
  </p>
</div>

---

## 什么是 PixTXT？

PixTXT 是一种面向像素画的文本格式，强调人类可读、低 token 成本以及稳定的 LLM 生成效果。

- 可读性强：`rows` 编码可直接肉眼查看和编辑。
- 更省 token：`rle` 编码可压缩重复像素。
- 结构清晰：支持 `@meta`、`@palette`、`@image`、`@anim`、`@sheet`。
- 工程友好：适合 git diff、CI 校验与自动化流程。

最小示例：

```txt
PixTXT 1

@palette global
A:#111111
B:#22AAFF

@image dot 2x2 rows
AB
B.
```

## 文档

- PixTXT 文本格式（English）：`docs/pixtxt-format.md`
- PixTXT 文本格式（中文）：`docs/pixtxt-format.zh-CN.md`
- PyPI 发布指南：`docs/pypi-release-guide.md`

## 安装

```bash
python -m pip install -e .
```

本地开发与测试依赖：

```bash
python -m pip install -e .[dev]
```

## 发布到 PyPI

完整步骤与故障排查请查看：`docs/pypi-release-guide.md`。

### 1) 安全配置凭据

- 复制 `.pypirc.example` 到用户目录 `%USERPROFILE%\.pypirc`。
- 将示例 token 替换为真实 token。
- 不要把真实 token 提交到仓库。

### 2) 先发布到 TestPyPI

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\release.ps1 -Target test
```

### 3) 再发布到正式 PyPI

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\release.ps1 -Target prod
```

### 4) 安装验证

```bash
python -m pip install --upgrade pixtxt
python -c "import pixtxt; print(pixtxt.__all__)"
```

## 快速开始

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

## 典型工作流

1. 解析或加载 PixTXT。
2. 执行语义校验。
3. 视需要执行 `rows/rle` 优化。
4. 输出 `.pxt` 文本。
5. 导出 PNG/GIF 资源。

## 在程序中打印 PixTXT

当你希望在内存中拿到 PixTXT 文本（日志打印、喂给 LLM、通过 API 返回）时，使用 `dumps(doc)`。

```python
from pixtxt import dumps, from_image

doc = from_image("assets/source.png")
text = dumps(doc)
print(text)
```

当你希望落盘为 `.pxt` 文件时，使用 `dump(doc, path)`。

```python
from pixtxt import dump, from_image

doc = from_image("assets/source.png")
dump(doc, "out/source.pxt")
```

打印优化后的 PixTXT：

```python
from pixtxt import dumps, from_image, optimize

doc = from_image("assets/source.png")
optimized = optimize(doc, mode="token")
print(dumps(optimized))
```

## SDK 指南

### 核心数据模型

`pixtxt.models` 的核心对象：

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

其中 `ImageDef.pixels` 是内部标准像素矩阵表示。

### 解析与校验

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

严格模式说明：

- `loads(..., strict=True)`：拒绝未知 section 与未知 `@meta` 键。
- `validate(..., strict=True)`：输出严格规则相关 issue。

### 文件读写

```python
from pixtxt import load, dump

doc = load("assets/hero.pxt", strict=False)
dump(doc, "out/hero_copy.pxt", encoding_preference="auto")
```

`encoding_preference`：

- `"auto"`：按图像当前编码偏好输出
- `"rows"`：强制 rows
- `"rle"`：强制 rle

### Token 优化

```python
from pixtxt import load, optimize, dump

doc = load("assets/anim.pxt")
optimized = optimize(doc, mode="token")
dump(optimized, "out/anim_optimized.pxt")
```

优化后保证像素矩阵语义等价。

### 渲染与导出

单图导出 PNG：

```python
from pixtxt import load, to_png

doc = load("assets/hero.pxt")
to_png(doc, "hero_idle", "out/hero_idle.png")
```

精灵表导出 PNG：

```python
from pixtxt import load, sheet_to_png

doc = load("assets/hero.pxt")
sheet_to_png(doc, "atlas", "out/atlas.png")
```

动画导出 GIF：

```python
from pixtxt import load, anim_to_gif

doc = load("assets/hero.pxt")
anim_to_gif(doc, "walk", "out/walk.gif")
```

### 图片导入 PixTXT

导入静态图：

```python
from pixtxt import from_image, dump

doc = from_image("assets/source.png", palette_mode="global")
dump(doc, "out/source.pxt")
```

导入动画 GIF/APNG（多帧并自动生成 `@anim`）：

```python
from pixtxt import from_image, dump

doc = from_image(
    "assets/blink.gif",
    frame_mode="all",
    anim_id="blink",
    frame_fps=12,  # 源帧时序不可用时回退
    frame_loop=1,
    use_source_timing=True,
)
dump(doc, "out/blink_anim.pxt")
```

精灵表切分导入（网格 -> 多图 + `@sheet`）：

```python
from pixtxt import from_image, dump

doc = from_image(
    "assets/atlas.png",
    cell=(16, 16),
    grid=(8, 4),
    sheet_id="actors",
    naming="rowcol",  # 或 "index"
)
dump(doc, "out/atlas_sheet.pxt")
```

通过代码创建 `@anim`（精灵表切分后常用）：

```python
from pixtxt import from_image, dump, AnimDef, anim_to_gif

doc = from_image(
    "assets/run-Sheet.png",
    cell=(34, 50),
    grid=(8, 1),
    sheet_id="actors",
    naming="rowcol",  # run-Sheet_r0_c0 ... run-Sheet_r0_c7
)

doc.anims.append(
    AnimDef(
        anim_id="walk",
        fps=12,
        loop=1,  # 1=循环, 0=单次
        frames=[
            "run-Sheet_r0_c0",
            "run-Sheet_r0_c1",
            "run-Sheet_r0_c2",
            "run-Sheet_r0_c3",
            "run-Sheet_r0_c4",
            "run-Sheet_r0_c5",
            "run-Sheet_r0_c6",
            "run-Sheet_r0_c7",
        ],
    )
)

dump(doc, "out/run_sheet_with_anim.pxt")
anim_to_gif(doc, "walk", "out/walk.gif")
```

### 错误类型

- `PixTXTParseError`：解析错误
- `PixTXTSemanticError`：语义一致性错误
- `PixTXTValidationError`：校验聚合错误类别

如果希望“收集问题而不是抛异常”，建议使用 `validate(doc)`，返回 `list[Issue]`。

## 端到端示例

### A) 静态图 -> PixTXT -> PNG

```python
from pixtxt import from_image, dump, load, to_png

doc = from_image("assets/hero.png")
dump(doc, "out/hero.pxt")

doc2 = load("out/hero.pxt")
to_png(doc2, doc2.images[0].image_id, "out/hero_roundtrip.png")
```

### B) 动画 GIF -> PixTXT 动画 -> GIF

```python
from pixtxt import from_image, dump, anim_to_gif

doc = from_image(
    "assets/run.gif",
    frame_mode="all",
    anim_id="run",
    use_source_timing=True,
    frame_fps=12,
    frame_loop=1,
)

dump(doc, "out/run_anim.pxt")
anim_to_gif(doc, "run", "out/run_rebuilt.gif")
```

### C) 精灵表 -> 多图 + Sheet -> 手动创建 Anim -> GIF

```python
from pixtxt import from_image, dump, AnimDef, anim_to_gif

doc = from_image(
    "assets/run-Sheet.png",
    cell=(34, 50),
    grid=(8, 1),
    sheet_id="actors",
    naming="rowcol",
)

doc.anims.append(
    AnimDef(
        anim_id="walk",
        fps=12,
        loop=1,
        frames=[
            "run-Sheet_r0_c0",
            "run-Sheet_r0_c1",
            "run-Sheet_r0_c2",
            "run-Sheet_r0_c3",
            "run-Sheet_r0_c4",
            "run-Sheet_r0_c5",
            "run-Sheet_r0_c6",
            "run-Sheet_r0_c7",
        ],
    )
)

dump(doc, "out/run_sheet_with_anim.pxt")
anim_to_gif(doc, "walk", "out/walk.gif")
```

## 常见问题排查

### `Animation '<id>' not found`

原因：文档里没有对应 `@anim`。

修复：

- 先查看当前动画 ID：

```python
print([a.anim_id for a in doc.anims])
```

- 如无动画，按上面的示例 C 手动添加 `AnimDef(...)`。

### `image size WxH does not match cell*grid size ...`

原因：`cell` 与 `grid` 的乘积与原图尺寸不一致。

修复：确保：

- `cell_w * grid_w == image_width`
- `cell_h * grid_h == image_height`

### TestPyPI 安装解析失败

使用双索引安装（主包走 TestPyPI，依赖可回退 PyPI）：

```bash
uv add --index https://test.pypi.org/simple/ --index https://pypi.org/simple pixtxt
```

### 上传报错：`filename was previously used`

提升版本号（`pyproject.toml`），重新 build + upload。

## Parse / Validate / Dump 示例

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

## PNG / GIF 导出示例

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

## 严格模式说明

- `loads(..., strict=True)` 会拒绝未知 section 与未知 `@meta` 键。
- `validate(..., strict=True)` 会输出 `META_UNKNOWN_KEY` 等严格规则 issue。
- 非严格模式下，未知 section 会保留在 `doc.extensions`。

## API 签名

| 函数 | 签名 |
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
