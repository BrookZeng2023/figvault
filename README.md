# figvault

[![ci](https://github.com/BrookZeng2023/figvault/actions/workflows/ci.yml/badge.svg)](https://github.com/BrookZeng2023/figvault/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.10%2B-3776ab)
![licence](https://img.shields.io/badge/licence-MIT-2ea44f)

**One slide page in. One reusable vector asset out — with a number proving it didn't change.**

[English](#english) · [中文](#中文)

![How a page becomes an asset](docs/images/pipeline.svg)

---

## English

### What it does

Turns a single-page `.pptx` — the kind you cut out of a figure-heavy deck — into a
figure you can drop into a paper, a slide, or a website without opening the deck again.

```bash
figvault export --source examples/demo-src --out my-vault --deck demo --license CC0-1.0
```

```
my-vault/furnace/
├── canonical.svg    vector master
├── preview.png      thumbnail
├── source.pptx      still editable
└── asset.json       licence, provenance, checksums
```

![What one asset contains](docs/images/anatomy.svg)

### Fidelity is measured, not claimed

Every export is rendered again in a second engine and compared against the source.

![Fidelity comparison](docs/images/fidelity.png)

### Install

```bash
git clone https://github.com/BrookZeng2023/figvault && cd figvault
python -m venv .venv && source .venv/bin/activate
pip install -e .
figvault doctor          # finds LibreOffice, pdftocairo, Chrome
```

Needs LibreOffice, poppler (`pdftocairo`) and Chrome/Chromium. `doctor` tells you
which one is missing, and each can be pointed at explicitly with an environment
variable.

### Commands

| Command | Does |
|---|---|
| `figvault export` | single-page decks → asset directories |
| `figvault verify` | compare previews against reference renders |
| `figvault catalogue` | build a gallery document over a vault |
| `figvault doctor` | report which renderers were found |

### Why the pipeline detours through PDF

LibreOffice's own SVG export is lossy: on a measured test page it silently dropped
two of four switches, while its PDF export kept them. So the vector path is
`pptx → PDF → SVG`. Text arrives as outlines and effect bitmaps stay bitmaps —
fidelity instead of editability, which is why `source.pptx` ships beside it.

### Honest limits

- Effects the PDF stores as bitmaps (soft edges, shadows) stay bitmaps.
- Text is outlined, so it is not editable in the SVG. The pptx is.
- One page per input file. A multi-page deck is refused rather than guessed at.

### Design and contributing

- [`docs/DESIGN.md`](docs/DESIGN.md) — why the layers, the pipeline, the fidelity budget
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — how to run the checks
- Layering (`domain → application → adapters → interfaces`) is enforced by
  `lint-imports`; tests need no renderers.

MIT licensed.

---

## 中文

### 做什么

把单页 `.pptx`（从大 deck 里切出来的那种图）变成一张能直接放进论文、幻灯片或网页的图，
不需要再打开原始 deck。

```bash
figvault export --source examples/demo-src --out my-vault --deck demo --license CC0-1.0
```

每个资产四个文件：`canonical.svg` 矢量主件、`preview.png` 预览、`source.pptx` 可继续编辑、
`asset.json` 许可证与溯源。**没有许可证的图不能用在论文里**，所以这个字段不是装饰。

### 保真度是量出来的，不是声称的

每次导出都用第二个渲染引擎重画一遍，和源文件对比，报出差异像素比例。

![保真对比](docs/images/fidelity.png)

20 个元件实测：中位数 1.1%，最差 2.9%，差异集中在字形轮廓与边缘（同一矢量在不同
分辨率下的光栅化），没有内容缺失或位移。

### 安装

```bash
git clone https://github.com/BrookZeng2023/figvault && cd figvault
python -m venv .venv && source .venv/bin/activate
pip install -e .
figvault doctor          # 检查 LibreOffice、pdftocairo、Chrome
```

三个渲染器都要有；`doctor` 会告诉你缺哪个，也都可以用环境变量显式指定路径。

### 命令

| 命令 | 作用 |
|---|---|
| `figvault export` | 单页 deck → 资产目录 |
| `figvault verify` | 预览图和参考渲染图比对 |
| `figvault catalogue` | 生成整个库的画廊文档 |
| `figvault doctor` | 报告找到了哪些渲染器 |

### 为什么要绕一趟 PDF

LibreOffice 自己的 SVG 导出会丢形状：在一个实测页面上，它把 4 个开关里的 2 个静默丢了，
而 PDF 导出是完整的。所以矢量路径是 `pptx → PDF → SVG`。代价是文字转轮廓、软阴影仍是位图；
换来的是保真且不依赖本机字体，可编辑版本由同目录的 `source.pptx` 保留。

### 明确的限制

- PDF 里是位图的效果（软边缘、阴影）在 SVG 里还是位图。
- 文字已转轮廓，在 SVG 里不可编辑——去改 pptx。
- 一个输入文件一页；多页 deck 会直接报错，而不是猜你要哪页。

### 设计与贡献

- [`docs/DESIGN.md`](docs/DESIGN.md) — 分层、管线、保真预算为什么这么定
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — 怎么跑检查
- `domain → application → adapters → interfaces` 分层由 `lint-imports` 强制；单元测试不需要渲染器。

MIT 许可。