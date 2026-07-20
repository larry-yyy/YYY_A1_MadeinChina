# PDF 英文标签添加工具

<img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
<img src="https://img.shields.io/badge/Python-3.6+-blue.svg" alt="Python">

## 📖 项目简介

本工具用于直接在 PDF 文件上叠加英文标签文本，适合出口产品外箱或包装需要标注 Made in China等文字时使用。

相比截图后粘贴文字的方式，本工具具有：

- 文本清晰，不影响原 PDF 内容
- 支持单页、批量多文件处理
- 可精确定位文字位置
- 支持保存常用配置
- 支持 Windows、macOS、Linux

---

# ✨ 功能特点

✅ 支持单个 PDF 与批量 PDF 处理
✅ 自定义文字内容
✅ 支持字体、字号、颜色、透明度
✅ 支持加粗、斜体、删除线、旋转
✅ 支持多种坐标单位：点、百分比、毫米、厘米
✅ 支持页面范围：单页、区间、全部
✅ 预览第一页结果
✅ 自动保存配置到 config.json
✅ 拖拽添加 PDF 文件
✅ 原文件不修改，另存为新 PDF


---

# 🖥 运行环境

| 项目 | 要求 |
|------|------|
| Python | 3.6+ |
| 操作系统 | Windows 7 / 10 / 11（macOS、Linux 亦可） |
| GUI | tkinter（Python 自带） |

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
点击“浏览...”选择一个或多个 PDF 文件，或直接拖拽 PDF 到文件列表。

已选文件会显示在列表中。支持多选（Ctrl / Shift）。

删除选中项：Delete / Backspace

---

## 2. 设置输出
单文件：点击“另存为...”选择输出 PDF 路径

多文件：点击“选择目录...”指定输出目录，程序会自动生成文件名
默认输出文件名格式：
```
原文件名_1.pdf
```
可自定义后缀，例如 _copy、_final、_MadeInChina

---

## 3. 输入文字与样式
默认文字：Made in China
可修改内容、字体、字号、颜色和透明度。

支持标准 PDF 字体：

- Helvetica
- Times-Roman
- Courier

也可组合：

- 加粗
- 斜体
- 删除线
- 文本旋转

---

## 4.坐标设置
支持以下单位：

- 点(pt)：PDF 原生坐标，72pt = 1 inch
- 百分比(%)：按页面宽高计算
- 毫米(mm)：自动转换为 pt
- 厘米(cm)：自动转换为 pt

页面原点为左下角，坐标方向为：
```
↑ Y
│
└────────→ X
```

---

## 5.页面范围
可输入页码范围，例如：

- 1
- 1-3
- 1,3,5
- all 或 全部

支持“第一页”“最后一页”等描述。

---

## 6. 预览
先点击“预览第一页”生成临时 PDF，检查位置、字体与效果是否满意。

---

## 7. 生成 PDF
点击“添加文字并生成 PDF”开始处理：

- 单文件：输出到指定路径
- 多文件：输出到指定目录

完成后会提示成功数量与失败数量。

---



# 💡 常见问题

### 为什么预览没有文字？

可能原因：

- 坐标超出页面可视范围
- 单位选择错误
- 字号过大

建议：

- 先调整坐标
- 使用“预览第一页”检查

---

### 可以添加中文吗？

默认仅支持 PDF 标准字体，不适合中文显示。

如果需要中文，请修改源码，选择并嵌入支持中文的字体。

---

### 会不会覆盖原文件？
不会。程序会另存为新文件，原 PDF 保持不变。

---

## 配置文件在哪里？

config.json 与程序同目录。

保存内容：

- 文字
- 字号
- 坐标
- 单位
- 字体
- 样式设置

删除配置文件后会恢复默认值。

---



# 📁 项目结构

```
.
├── MadeinChina.py
├── app.py
├── config_utils.py
├── pdf_utils.py
├── config.json
├── requirements.txt
├── README.md
└── LICENSE
```

---

# 🤝 贡献

欢迎：

- Fork
- Pull Request
- Issue

共同完善本项目。

---

# 📄 License

本项目采用 **MIT License**。

---

# 👤 作者

**羊羊羊**

创建时间：

```
2026-07-13
```

当前版本：

```
v1.2
```

---

# ❤️ 致谢

感谢以下优秀开源项目：

- PyPDF2
- reportlab

提供了强大的 PDF 处理能力。

---

> 让出口标签制作更加简单、规范、高效。