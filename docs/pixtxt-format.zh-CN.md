# PixTXT 文本格式规范（v1）

本文档说明 PixTXT v1 文本格式。

## 1. 设计目标

- 人类可读的像素画文本表示
- 适合 LLM 生成的低 token 成本
- 支持静态图、动画与精灵表

## 2. 文件头

首个非空行必须是：

```txt
PixTXT 1
```

## 3. 支持的区块

- `@meta`
- `@palette <name>`
- `@image <id> <WxH> <rows|rle> [palette=<name>]`
- `@anim <id> fps=<int> loop=<0|1>`
- `@sheet <id>`

推荐顺序：

1. 文件头
2. meta
3. palette
4. image
5. anim
6. sheet

## 4. 透明规则

- `.` 永远表示透明。
- `.` 不能作为调色板符号。

## 5. 调色板

示例：

```txt
@palette global
A:#111111
B:#22AAFF
```

- 颜色格式必须为 `#RRGGBB`。
- 默认情况下需要 `global` 调色板用于图像解析。

## 6. 图像编码

### 6.1 rows（逐行）

```txt
@image hero 4x2 rows
A..B
BA..
```

### 6.2 rle（游程）

```txt
@image hero 4x2 rle
1*A 2*. 1*B
1*B 1*A 2*.
```

规则：

- 像素块行数必须等于 `height`。
- `rows` 每行字符数必须等于 `width`。
- `rle` 每行展开后长度必须等于 `width`。

## 7. 动画

```txt
@anim blink fps=8 loop=1
use: hero_0, hero_1, hero_2
```

- `loop=1`：循环播放
- `loop=0`：播放一次
- 引用帧必须存在，且尺寸一致。

## 8. 精灵表

```txt
@sheet actors
cell:16x16
grid:8x4
item: hero_0 at 0,0
item: hero_1 at 1,0
```

规则：

- 坐标是从 0 开始的网格坐标。
- `item` 图像尺寸必须与 `cell` 一致。
- 同一网格位置不能重复放置。

## 9. 严格模式与非严格模式

- 非严格模式：可保留未知 section 作为扩展。
- 严格模式：未知 section 和未知 `@meta` key 会被拒绝。

## 10. 最小示例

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
