# PDF 英文标签添加工具

> 给已经排好版的 PDF 标签（条码、型号、规格）叠加一行 `Made in China`，位置精确到毫米，单个或批量输出新 PDF，**原文件不动**。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Release](https://img.shields.io/github/v/release/larry-yyy/YYY_A1_MadeinChina?label=release)](https://github.com/larry-yyy/YYY_A1_MadeinChina/releases/latest)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%2F%2011-0078D4.svg)](#-运行环境)

<p align="center">
  <img src="docs/screenshots/ui.png" width="520" alt="程序界面">
</p>

<p align="center">
  <b>原始标签 PDF</b> &nbsp;→&nbsp; <b>叠加 Made in China 后</b><br>
  <img src="docs/screenshots/before-after.png" width="880" alt="加标签前后对比">
</p>

## ⚡ 下载即用

| 方式 | 适用 | 怎么用 |
|------|------|--------|
| **下载 exe** | Windows 10 / 11 | 到 [Releases](https://github.com/larry-yyy/YYY_A1_MadeinChina/releases/latest) 下载 `MadeinChina.exe`，双击运行，免装 Python |
| 源码运行 | 任意平台 | `pip install -r requirements.txt`，然后 `python MadeinChina.py` |

> exe 未做代码签名，若被 SmartScreen 拦截：**更多信息 → 仍要运行**。部分杀毒软件会把 PyInstaller 打包的程序误报为病毒，处理办法见下方「常见问题」。

## 🤔 为什么不直接用截图贴字

| | 本工具 | 截图贴字 |
|---|---|---|
| 输出质量 | 矢量文字，放大、打印都不糊 | 位图，分辨率写死 |
| 原文件 | 不修改，另存为新 PDF | 常常覆盖原件或降质 |
| 批量 | 几十个 PDF 一次跑完 | 一张张手工贴 |
| 位置复用 | 坐标存进 `config.json`，下次直接套用 | 每次重新对位 |

---

# ✨ 功能特点

✅ 支持单个 PDF 与批量 PDF 处理
✅ 自定义文字内容
✅ 支持字体、字号、颜色、透明度
✅ 支持加粗、斜体、删除线、旋转
✅ 支持多种坐标单位：点、百分比、毫米、厘米
✅ 支持页面范围：单页、区间、全部（`1,3,5`、`3-5`、`first,last`、`all`）
✅ 预览第一页结果
✅ 自动保存配置到 config.json
✅ 拖拽添加 PDF 文件
✅ 原文件不修改，另存为新 PDF

---

# 🖥 运行环境

| 项目 | 要求 |
|------|------|
| Python | 3.8+（开发与测试使用 3.12） |
| 操作系统 | Windows 10 / 11 已实测；macOS、Linux 理论可用但未实测 |
| GUI | tkinter（Python 自带） |
| 依赖 | PyPDF2、reportlab、tkinterdnd2 |

推荐使用虚拟环境：

```
python -m venv venv
venv\Scripts\activate
```

安装依赖：

```
pip install -r requirements.txt
```

---

# 🚀 启动程序

```bash
python MadeinChina.py
```

---

# 📑 使用说明

## 1. 添加 PDF

点击“浏览...”选择一个或多个 PDF，或直接把 PDF 拖进文件列表。

已选文件会显示在列表中，支持多选（Ctrl / Shift）。删除选中项：Delete / Backspace。

---

## 2. 设置输出

- 单文件：点击“另存为...”选择输出路径
- 多文件：点击“选择目录...”指定输出目录，程序自动生成文件名
- 输出后缀可自定义，例如 `_2`、`_copy`、`_MadeInChina`

默认输出文件名格式：

```
原文件名_1.pdf
```

---

## 3. 输入文字与样式

默认内容 `Made in China`、字号 8、字体 Helvetica、黑色；需要的样式直接勾选即可，改动会自动存进 `config.json`，下次打开沿用。

支持标准 PDF 字体：

- Helvetica
- Times-Roman
- Courier

可再叠加：

- 加粗 / 斜体 / 删除线
- 文本旋转（0–359°）
- 透明度（0.0–1.0）

---

## 4. 坐标设置

支持四种单位：

- 点（pt）：PDF 原生坐标，72pt = 1 inch
- 百分比（%）：按页面宽高计算
- 毫米（mm）：自动换算为 pt
- 厘米（cm）：自动换算为 pt

PDF 页面原点在左下角：

```
↑ Y
│
└────────→ X
```

选好文件后程序会读取页面尺寸，并在坐标框下方给出提示。对齐方式支持左对齐 / 居中 / 右对齐。

---

## 5. 页面范围

| 写法 | 含义 |
|------|------|
| `1` | 第 1 页 |
| `3-5` | 第 3 到第 5 页 |
| `1,3,5` | 指定多页 |
| `1-3,last` | 前 3 页加最后一页 |
| `all` 或 `全部` | 所有页 |

不填则处理全部页面。

---

## 6. 预览

先点“预览第一页”生成临时 PDF，确认位置、字体、颜色没问题再批量处理。

---

## 7. 生成 PDF

点击“添加文字并生成 PDF”：

- 单文件：输出到指定路径
- 多文件：输出到指定目录

完成后提示成功与失败数量。原 PDF 始终保持不变。

---

# ❓ 常见问题

### 预览里看不到文字？

- 坐标超出了页面范围（尤其 Y 轴靠近 0 时，文字会跑到页面外）
- 单位选择错误（选了 mm 却按 pt 填的数）
- 字号过大或透明度太低

建议从 `X 居中 / Y = 10pt / 字号 8` 开始微调。

### 可以加中文吗？

默认只使用 PDF 标准字体，不含中文字形。需要中文请自行嵌入支持中文的字体（例如通过 reportlab 注册系统字体后替换 `pdf_utils.py` 中的字体设置）。

### 会不会覆盖原文件？

不会。程序始终另存为新文件。

### 配置文件在哪里？

与程序同目录的 `config.json`，保存文字、字号、坐标、单位、字体和样式。删除后恢复默认值。

### 运行 exe 提示“Windows 已保护你的电脑”，或者被杀毒软件报毒？

这不是程序有问题。exe 是用 PyInstaller 打包的，**没有购买代码签名证书**，Windows 不认识发布者；杀软也普遍把“单文件自解压”当成可疑行为。仓库里的源码只有 5 个 `.py` 文件，可以自己逐行看。

三种处理办法：

1. **SmartScreen 拦截**：点“更多信息” → “仍要运行”
2. **杀软报毒**：把 exe 加入信任区 / 排除项，或者直接走第 3 条
3. **想彻底避开**：`pip install -r requirements.txt` 后运行 `python MadeinChina.py`，功能和 exe 完全一致

> 提醒：通过网盘、聊天工具转发 exe 会带上“来自网络”的标记，被拦截的概率更高。发给同事时，让对方自己从 Releases 页面下载，或自己在公司内网共享目录里放一份。

---

# ⚠️ 已知限制

- **仅支持 PDF 标准字体**：不内置中文、日文字体，需要时自行嵌入
- **macOS / Linux 未实测**：`tkinterdnd2` 在 macOS 上拖拽大概率不可用，可改用“浏览...”按钮；打包的 exe 仅适用于 Windows
- **exe 未签名**：首次运行可能触发 SmartScreen 或杀软误报，属正常现象，处理办法见「常见问题」；从源码运行可完全避开

---

# 📁 项目结构

```
.
├── MadeinChina.py          # 启动入口（DPI 适配、窗口居中）
├── app.py                  # tkinter 界面与交互
├── config_utils.py         # 配置读写
├── pdf_utils.py            # 坐标/页范围解析，reportlab 叠加文字
├── config.json             # 本地配置（不提交）
├── requirements.txt
├── MadeinChina.ico         # 图标
├── docs/screenshots/       # README 截图与前后对比
├── README.md
└── LICENSE
```

---

# 🤝 贡献

欢迎 Fork、提交 Pull Request、提 Issue 一起完善。

---

# 👤 作者

**羊羊羊** · [@larry-yyy](https://github.com/larry-yyy)

创建时间：2026-07-13 ｜ 当前版本：[v1.2](https://github.com/larry-yyy/YYY_A1_MadeinChina/releases/latest)

---

# 📄 License

本项目采用 **MIT License**。

---

# ❤️ 致谢

- [PyPDF2](https://pypi.org/project/PyPDF2/)
- [reportlab](https://www.reportlab.com/)
- [tkinterdnd2](https://pypi.org/project/tkinterdnd2/)

> 让出口标签制作更加简单、规范、高效。
