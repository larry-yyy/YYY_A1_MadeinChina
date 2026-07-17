#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
PDF 英文标签添加工具
====================

【为什么做这个工具】
处理出口美国（如沃尔玛）商品时，外箱或产品标签需要清晰标注 "Made in China"。
以前用 Word 截图+文本框的方式，位置不统一、清晰度差、多页处理麻烦。
本工具直接操作 PDF，在每一页固定位置叠加文字，规范且高效。

【主要功能】
- 为单个或多个 PDF 的每一页添加英文/数字文本（默认 "Made in China"）
- 自定义文字内容、字体（Helvetica、Times-Roman 等）、字号（6~72）
- 坐标可调，原点在页面左下角，支持四种单位：点、百分比、毫米、厘米
- 预览第一页效果，确认后再批量生成
- 批量处理时自动按原文件名 + 自定义后缀（如 "_1"）保存到指定目录
- 参数自动保存，下次启动无需重新设置

【使用步骤】
1. 点击“浏览...”添加 PDF 文件（支持多选）
2. 设置输出路径：
   - 单文件：点击“另存为...”指定输出文件
   - 多文件：点击“选择目录...”指定输出文件夹，程序自动生成带后缀的文件
3. 调整文字内容和样式，以及 X/Y 坐标（单位可选）
4. （可选）点击“预览第一页”检查位置
5. 点击“添加文字并生成 PDF”执行处理

【运行依赖】
- Python 3.6+
- PyPDF2、reportlab（安装：pip install PyPDF2 reportlab）
- tkinter（一般 Python 自带）

【注意事项】
- 退格键和删除键可以删除已载入文件
- 坐标系原点在左下角，Y 向上为正
- 本工具使用标准 PDF 字体，仅支持英文/数字（如需中文，需更换中文字体并嵌入）
- 建议先预览确认位置，避免文字超出页面

【作者】 羊羊羊
【创建】 2026-07-13
【版本】 1.3
【许可】 MIT License
"""
import os
import re
import sys
import json
import ctypes
from ctypes import wintypes
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, colorchooser
from PyPDF2 import PdfReader, PdfWriter, errors as pdf_errors
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from io import BytesIO
import tempfile
import webbrowser

# 配置文件路径
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")


class PDFLabelApp:
    def __init__(self, root):
        self.root = root
        root.title("PDF 英文标签添加工具")
        root.resizable(False, False)

        # 变量
        self.selected_files = []          # 存储选中的文件路径列表
        self.output_dir = None            # 多文件时的输出目录
        self.text_content = tk.StringVar(value="Made in China")
        self.font_size = tk.IntVar(value=8)
        self.x_pos = tk.DoubleVar(value=17.0)
        self.y_pos = tk.DoubleVar(value=10.0)
        self.suffix_var = tk.StringVar(value="_1")
        self.font_var = tk.StringVar(value="Helvetica")
        self.unit_var = tk.StringVar(value="点")
        self.color_var = tk.StringVar(value="#000000")
        self.opacity_var = tk.DoubleVar(value=1.0)
        self.bold_var = tk.BooleanVar(value=False)
        self.italic_var = tk.BooleanVar(value=False)
        self.strike_var = tk.BooleanVar(value=False)
        self.align_var = tk.StringVar(value="左对齐")
        self.rotation_var = tk.IntVar(value=0)
        self.page_range_var = tk.StringVar(value="1")
        self.recent_dir_var = tk.StringVar(value="")
        self.recent_dirs = []
        self.last_open_dir = None
        self.progress_var = tk.DoubleVar(value=0.0)

        # 页面尺寸
        self.page_width = None
        self.page_height = None
        self.page_rotation = 0

        # 加载配置
        self.load_config()

        self.create_widgets()
        self.enable_drag_and_drop()

    # ---------- 配置持久化 ----------
    def load_config(self):
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.text_content.set(config.get("text", "Made in China"))
                    self.font_size.set(config.get("font_size", 8))
                    self.x_pos.set(config.get("x", 17.0))
                    self.y_pos.set(config.get("y", 10.0))
                    self.suffix_var.set(config.get("suffix", "_1"))
                    self.font_var.set(config.get("font", "Helvetica"))
                    self.unit_var.set(config.get("unit", "点"))
                    self.color_var.set(config.get("color", "#000000"))
                    self.opacity_var.set(config.get("opacity", 1.0))
                    self.bold_var.set(config.get("bold", False))
                    self.italic_var.set(config.get("italic", False))
                    self.strike_var.set(config.get("strike", False))
                    self.align_var.set(config.get("align", "左对齐"))
                    self.rotation_var.set(config.get("rotation", 0))
                    self.page_range_var.set(config.get("page_range", "1"))
                    self.recent_dirs = config.get("recent_dirs", []) or []
                    self.last_open_dir = config.get("last_open_dir")
                    if self.recent_dirs:
                        self.recent_dir_var.set(self.recent_dirs[0])
        except Exception:
            pass

    def save_config(self, *args):
        try:
            config = {
                "text": self.get_text_content(),
                "font_size": self.font_size.get(),
                "x": self.x_pos.get(),
                "y": self.y_pos.get(),
                "suffix": self.suffix_var.get(),
                "font": self.font_var.get(),
                "unit": self.unit_var.get(),
                "color": self.color_var.get(),
                "opacity": self.opacity_var.get(),
                "bold": self.bold_var.get(),
                "italic": self.italic_var.get(),
                "strike": self.strike_var.get(),
                "align": self.align_var.get(),
                "rotation": self.rotation_var.get(),
                "page_range": self.page_range_var.get(),
                "recent_dirs": self.recent_dirs,
                "last_open_dir": self.last_open_dir,
            }
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
        except Exception:
            pass
    
    def choose_color(self):
        color = colorchooser.askcolor(title="选择文字颜色", initialcolor=self.color_var.get())
        if color and color[1]:
            self.color_var.set(color[1])
            self.save_config()

    def get_text_content(self):
        if hasattr(self, 'text_widget') and self.text_widget:
            return self.text_widget.get("1.0", "end").rstrip("\n")
        return self.text_content.get()

    def on_text_modified(self, event=None):
        if not hasattr(self, 'text_widget') or not self.text_widget:
            return
        if self.text_widget.edit_modified():
            self.save_config()
            self.text_widget.edit_modified(False)

    def add_files(self, files):
        added = False
        for f in files:
            if os.path.isfile(f) and f.lower().endswith('.pdf') and f not in self.selected_files:
                self.selected_files.append(f)
                self.listbox.insert(tk.END, f)
                added = True
        if added:
            self.update_output_mode()
            self.last_open_dir = os.path.dirname(self.selected_files[0])
            self.update_recent_dirs(self.last_open_dir)
            try:
                self.read_page_size(self.selected_files[0])
                self.update_coord_hint()
                self.status_label.config(text=f"已添加 {len(self.selected_files)} 个 PDF 文件", foreground="green")
            except Exception:
                pass

    def update_recent_dirs(self, directory):
        if not directory:
            return
        if directory in self.recent_dirs:
            self.recent_dirs.remove(directory)
        self.recent_dirs.insert(0, directory)
        self.recent_dirs = self.recent_dirs[:5]
        self.recent_dir_var.set(self.recent_dirs[0])
        if hasattr(self, 'recent_combo'):
            self.recent_combo.config(values=self.recent_dirs)
        self.save_config()

    def apply_recent_dir(self):
        dir_path = self.recent_dir_var.get().strip()
        if dir_path and os.path.isdir(dir_path):
            self.output_dir = dir_path
            self.output_entry.config(state='normal')
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, dir_path)
            self.output_entry.config(state='readonly')
            self.status_label.config(text=f"已使用最近目录：{dir_path}", foreground="green")
            self.update_recent_dirs(dir_path)
        else:
            messagebox.showerror("错误", "请选择有效的最近目录")

    def parse_page_token(self, token, total_pages):
        token = token.strip()
        if token in ('first', '首', '第一页'):
            return 0
        if token in ('last', '最后', '最后一页'):
            return total_pages - 1
        if token.isdigit():
            n = int(token)
            return max(0, min(total_pages - 1, n - 1))
        return None

    def parse_page_range(self, page_range, total_pages):
        if not page_range or not page_range.strip():
            return list(range(total_pages))
        text = page_range.replace('，', ',').replace(' ', '').lower()
        if text in ('all', '全部'):
            return list(range(total_pages))

        pages = set()
        for part in text.split(','):
            if not part:
                continue
            if '-' in part:
                start_str, end_str = part.split('-', 1)
                start = self.parse_page_token(start_str, total_pages)
                end = self.parse_page_token(end_str, total_pages)
                if start is None or end is None:
                    continue
                begin, finish = min(start, end), max(start, end)
                for i in range(begin, finish + 1):
                    if 0 <= i < total_pages:
                        pages.add(i)
            else:
                idx = self.parse_page_token(part, total_pages)
                if idx is not None and 0 <= idx < total_pages:
                    pages.add(idx)
        if not pages:
            return list(range(total_pages))
        return sorted(pages)

    def enable_drag_and_drop(self):
        if sys.platform != 'win32':
            return
        try:
            hwnd = self.root.winfo_id()
            user32 = ctypes.windll.user32
            shell32 = ctypes.windll.shell32
            shell32.DragAcceptFiles(hwnd, True)

            WNDPROC = ctypes.WINFUNCTYPE(wintypes.LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
            user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
            user32.GetWindowLongPtrW.restype = ctypes.c_void_p
            user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
            user32.SetWindowLongPtrW.restype = ctypes.c_void_p
            user32.CallWindowProcW.argtypes = [ctypes.c_void_p, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            user32.CallWindowProcW.restype = wintypes.LRESULT
            shell32.DragQueryFileW.argtypes = [wintypes.HANDLE, wintypes.UINT, wintypes.LPWSTR, ctypes.c_uint]
            shell32.DragQueryFileW.restype = wintypes.UINT
            shell32.DragFinish.argtypes = [wintypes.HANDLE]
            shell32.DragFinish.restype = None

            self._old_wndproc = user32.GetWindowLongPtrW(hwnd, -4)
            self._wndproc = WNDPROC(lambda hwnd, msg, wparam, lparam: self._window_proc(hwnd, msg, wparam, lparam))
            user32.SetWindowLongPtrW(hwnd, -4, self._wndproc)
            self._user32 = user32
            self._shell32 = shell32
        except Exception:
            pass

    def _window_proc(self, hwnd, msg, wparam, lparam):
        WM_DROPFILES = 0x0233
        if msg == WM_DROPFILES:
            try:
                hDrop = wparam
                count = self._shell32.DragQueryFileW(hDrop, 0xFFFFFFFF, None, 0)
                files = []
                for i in range(count):
                    length = self._shell32.DragQueryFileW(hDrop, i, None, 0)
                    buffer = ctypes.create_unicode_buffer(length + 1)
                    self._shell32.DragQueryFileW(hDrop, i, buffer, length + 1)
                    files.append(buffer.value)
                self._shell32.DragFinish(hDrop)
                self.add_files(files)
            except Exception:
                pass
            return 0
        if getattr(self, '_old_wndproc', None):
            return self._user32.CallWindowProcW(self._old_wndproc, hwnd, msg, wparam, lparam)
        return 0

    def resolve_font_name(self, base_font, bold, italic):
        if base_font.startswith("Helvetica"):
            if bold and italic:
                return "Helvetica-BoldOblique"
            if bold:
                return "Helvetica-Bold"
            if italic:
                return "Helvetica-Oblique"
            return "Helvetica"
        if base_font.startswith("Times"):
            if bold and italic:
                return "Times-BoldItalic"
            if bold:
                return "Times-Bold"
            if italic:
                return "Times-Italic"
            return "Times-Roman"
        if base_font.startswith("Courier"):
            if bold and italic:
                return "Courier-BoldOblique"
            if bold:
                return "Courier-Bold"
            if italic:
                return "Courier-Oblique"
            return "Courier"
        return base_font
    
    def draw_text_with_style(self, c, text, x, y, font_name, font_size):
        c.setFont(font_name, font_size)
        c.setFillColor(colors.HexColor(self.color_var.get()))
        c.setFillAlpha(self.opacity_var.get())

        align = self.align_var.get()
        lines = text.replace('\\n', '\n').splitlines() or ['']
        line_height = font_size * 1.2
        rotation = self.rotation_var.get() % 360

        c.saveState()
        c.translate(x, y)
        if rotation:
            c.rotate(rotation)

        for index, line in enumerate(lines):
            line_y = - index * line_height
            width = c.stringWidth(line, font_name, font_size)
            if align == "居中":
                c.drawCentredString(0, line_y, line)
                if self.strike_var.get():
                    c.setStrokeColor(colors.HexColor(self.color_var.get()))
                    c.setLineWidth(max(0.5, font_size / 15))
                    c.line(-width / 2, line_y + font_size * 0.3, width / 2, line_y + font_size * 0.3)
            elif align == "右对齐":
                c.drawRightString(0, line_y, line)
                if self.strike_var.get():
                    c.setStrokeColor(colors.HexColor(self.color_var.get()))
                    c.setLineWidth(max(0.5, font_size / 15))
                    c.line(-width, line_y + font_size * 0.3, 0, line_y + font_size * 0.3)
            else:
                c.drawString(0, line_y, line)
                if self.strike_var.get():
                    c.setStrokeColor(colors.HexColor(self.color_var.get()))
                    c.setLineWidth(max(0.5, font_size / 15))
                    c.line(0, line_y + font_size * 0.3, width, line_y + font_size * 0.3)

        c.restoreState()

    # ---------- 界面构建 ----------
    def create_widgets(self):
        padx_left = 20
        padx_right = 20
        pady_default = 5
        pady_top = 15

        # ==================== 文件区域 ====================
        file_frame = ttk.LabelFrame(self.root, text="输入输出设置", padding=(5, 5, 5, 5))
        file_frame.grid(row=0, column=0, columnspan=3, padx=(padx_left, padx_right), pady=(pady_top, pady_default), sticky="we")

        # 列配置：左侧两列固定，右侧两列可伸缩（让右侧内容填充）
        file_frame.columnconfigure(0, weight=0)   # 左侧标签列
        file_frame.columnconfigure(1, weight=0)   # 左侧控件列
        file_frame.columnconfigure(2, weight=1)   # 右侧区域第一列
        file_frame.columnconfigure(3, weight=1)   # 右侧区域第二列（跨列时均匀分配）

        f_row = 0

        # ========== 第1行：载入PDF + 按钮（左），文件列表框（右，跨两列） ==========
        ttk.Label(file_frame, text="载入 PDF：").grid(row=f_row, column=0, padx=(5,0), pady=2, sticky="W")
        ttk.Button(file_frame,text="浏览...", width=8,command=self.browse_files).grid(row=f_row, column=1, padx=(0,5), pady=2, sticky="W")

        frame_list = ttk.Frame(file_frame)
        frame_list.grid(row=f_row, column=2, columnspan=2, padx=5, pady=2, sticky="we")
        self.listbox = tk.Listbox(frame_list, width=40, height=3, selectmode=tk.EXTENDED)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)  # 填充整个框架
        scrollbar = ttk.Scrollbar(frame_list, orient=tk.VERTICAL, command=self.listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox.config(yscrollcommand=scrollbar.set)
        self.listbox.bind("<Delete>", self.remove_selected)
        self.listbox.bind("<BackSpace>", self.remove_selected)
        f_row += 1

        # ========== 第2行：输出后缀（左），输出路径+按钮（右，跨两列） ==========
        ttk.Label(file_frame, text="输出文件后缀：").grid(row=f_row, column=0, padx=5, pady=10, sticky="E")  # 右对齐，靠近输入框
        suffix_entry = ttk.Entry(file_frame, textvariable=self.suffix_var, width=8)
        suffix_entry.grid(row=f_row, column=1, padx=5, pady=10, sticky="W")
        self.suffix_var.trace_add('write', self.save_config)

        # 右侧框架：包含标签、输入框、两个叠放的按钮
        right_frame = ttk.Frame(file_frame)
        right_frame.grid(row=f_row, column=2, columnspan=2, padx=5, pady=10, sticky="we")
        ttk.Label(right_frame, text="输出路径：").pack(side=tk.LEFT, padx=(0,5))
        self.output_entry = ttk.Entry(right_frame, width=30)
        self.output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0,5))  # 填充剩余宽度
        # 两个按钮叠放，默认显示“另存为”
        self.output_btn = ttk.Button(right_frame, text="另存为...", command=self.browse_output)
        self.output_btn.pack(side=tk.LEFT)
        self.dir_btn = ttk.Button(right_frame, text="选择目录...", command=self.browse_output_dir)
        self.dir_btn.pack(side=tk.LEFT)
        self.dir_btn.pack_forget()  # 默认隐藏
        f_row += 1

        ttk.Label(file_frame, text="页范围：").grid(row=f_row, column=0, padx=5, pady=5, sticky="E")
        ttk.Entry(file_frame, textvariable=self.page_range_var, width=18).grid(row=f_row, column=1, padx=5, pady=5, sticky="W")
        self.page_range_var.trace_add('write', self.save_config)
        ttk.Label(file_frame, text="示例：1,3-5,first,last").grid(row=f_row, column=2, columnspan=2, sticky="w")
        f_row += 1

        ttk.Label(file_frame, text="最近打开目录：").grid(row=f_row, column=0, padx=5, pady=5, sticky="E")
        self.recent_combo = ttk.Combobox(file_frame, textvariable=self.recent_dir_var,
                                         values=self.recent_dirs, width=28, state="readonly")
        self.recent_combo.grid(row=f_row, column=1, columnspan=2, padx=5, pady=5, sticky="w")
        self.recent_dir_var.trace_add('write', self.save_config)
        ttk.Button(file_frame, text="使用目录", command=self.apply_recent_dir).grid(row=f_row, column=3, padx=5, pady=5, sticky="w")
        f_row += 1

        # ==================== 文字设置区域 ====================
        text_frame = ttk.LabelFrame(self.root, text="文本内容设置", padding=(5, 5, 5, 5))
        text_frame.grid(row=1, column=0, columnspan=3, padx=(padx_left, padx_right), pady=pady_default, sticky="we")
        # 文字内容、字号、字体在同一行，居中
        # 使用一个内部Frame方便居中
        inner_text = ttk.Frame(text_frame)
        inner_text.grid(row=0, column=0, padx=5, pady=5)

        ttk.Label(inner_text, text="内容：").grid(row=0, column=0, padx=0, pady=2, sticky="ne")
        self.text_widget = tk.Text(inner_text, width=25, height=3, wrap=tk.WORD)
        self.text_widget.grid(row=0, column=1, columnspan=5, padx=(0,5), pady=2, sticky="w")
        self.text_widget.insert("1.0", self.text_content.get())
        self.text_widget.bind("<<Modified>>", self.on_text_modified)
        self.text_widget.edit_modified(False)

        ttk.Label(inner_text, text="字体：").grid(row=1, column=0, padx=0, pady=2, sticky="e")
        font_options = [
            "Helvetica", "Times-Roman", "Courier", "Arial",
            "Verdana", "Times-Bold", "Helvetica-Bold", "Courier-Bold"
        ]
        ttk.Combobox(inner_text, textvariable=self.font_var, values=font_options,
                        width=12, state="readonly").grid(row=1, column=1, padx=(0,5), pady=2, sticky="w")
        self.font_var.trace_add('write', self.save_config)

        ttk.Label(inner_text, text="字号：").grid(row=1, column=2, padx=(15,0), pady=2, sticky="e")
        ttk.Spinbox(inner_text, from_=6, to=72, textvariable=self.font_size, width=4).grid(row=1, column=3, padx=0, pady=2, sticky="w")
        self.font_size.trace_add('write', self.save_config)

        ttk.Label(inner_text, text="颜色：").grid(row=2, column=0, padx=0, pady=2, sticky="e")
        ttk.Button(inner_text, text="选择颜色", command=self.choose_color).grid(row=2, column=1, padx=(0,5), pady=2, sticky="w")
        ttk.Label(inner_text, textvariable=self.color_var).grid(row=2, column=2, padx=(0,5), pady=2, sticky="w")

        ttk.Label(inner_text, text="透明度：").grid(row=2, column=3, padx=(15,0), pady=2, sticky="e")
        ttk.Spinbox(inner_text, from_=0.0, to=1.0, increment=0.1, textvariable=self.opacity_var, width=4).grid(row=2, column=4, padx=0, pady=2, sticky="w")
        self.opacity_var.trace_add('write', self.save_config)

        ttk.Label(inner_text, text="旋转：").grid(row=3, column=0, padx=0, pady=2, sticky="e")
        ttk.Spinbox(inner_text, from_=-360, to=360, increment=1, textvariable=self.rotation_var, width=6).grid(row=3, column=1, padx=(0,5), pady=2, sticky="w")
        self.rotation_var.trace_add('write', self.save_config)

        ttk.Checkbutton(inner_text, text="加粗", variable=self.bold_var).grid(row=3, column=2, padx=0, pady=2, sticky="w")
        ttk.Checkbutton(inner_text, text="倾斜", variable=self.italic_var).grid(row=3, column=3, padx=0, pady=2, sticky="w")
        ttk.Checkbutton(inner_text, text="划线", variable=self.strike_var).grid(row=3, column=4, padx=0, pady=2, sticky="w")
        self.bold_var.trace_add('write', self.save_config)
        self.italic_var.trace_add('write', self.save_config)
        self.strike_var.trace_add('write', self.save_config)

        # 让内部Frame居中
        text_frame.columnconfigure(0, weight=1)

        # ==================== 坐标区域 ====================
        coord_frame = ttk.LabelFrame(self.root, text="文本坐标设置", padding=(5, 5, 5, 5))
        coord_frame.grid(row=2, column=0, columnspan=3, padx=(padx_left, padx_right), pady=pady_default, sticky="we")
        # 第一行：X、Y、单位（居中）
        inner_coord = ttk.Frame(coord_frame)
        inner_coord.grid(row=0, column=0, padx=5, pady=5)
        ttk.Label(inner_coord, text="X 坐标：").grid(row=0, column=0, padx=0, pady=2, sticky="e")
        ttk.Entry(inner_coord, textvariable=self.x_pos, width=5).grid(row=0, column=1, padx=(0,5), pady=2, sticky="w")
        ttk.Label(inner_coord, text="Y 坐标：").grid(row=0, column=2, padx=(15,0), pady=2, sticky="e")
        ttk.Entry(inner_coord, textvariable=self.y_pos, width=5).grid(row=0, column=3, padx=(0,5), pady=2, sticky="w")
        unit_options = ["点", "百分比", "毫米", "厘米"]
        ttk.Label(inner_coord, text="单位：").grid(row=0, column=4, padx=(15,0), pady=2, sticky="e")
        ttk.Combobox(inner_coord, textvariable=self.unit_var, values=unit_options,
                        width=6, state="readonly").grid(row=0, column=5, padx=0, pady=2, sticky="w")

        ttk.Label(inner_coord, text="对齐：").grid(row=1, column=0, padx=0, pady=2, sticky="e")
        align_options = ["左对齐", "居中", "右对齐"]
        ttk.Combobox(inner_coord, textvariable=self.align_var, values=align_options,
                        width=8, state="readonly").grid(row=1, column=1, padx=(0,5), pady=2, sticky="w")
        self.align_var.trace_add('write', self.save_config)

        # 绑定变化
        self.x_pos.trace_add('write', self.on_coord_changed)
        self.y_pos.trace_add('write', self.on_coord_changed)
        self.unit_var.trace_add('write', self.on_coord_changed)

        # 第二行：原点说明（居中）
        ttk.Label(inner_coord, text="（原点在左下角，72 点 = 1 英寸）",
                    foreground="grey", font=("TkDefaultFont", 8)).grid(row=2, column=0, columnspan=6,
                                                                padx=5, pady=(2, 0))
        # 第三行：辅助提示（居中）
        self.hint_label = ttk.Label(inner_coord, text="请添加 PDF 文件", foreground="blue", font=("TkDefaultFont", 8))
        self.hint_label.grid(row=3, column=0, columnspan=6, padx=5, pady=(2, 0))

        coord_frame.columnconfigure(0, weight=1)

        # ==================== 操作按钮 ====================
        btn_frame = ttk.Frame(self.root)
        btn_frame.grid(row=3, column=0, columnspan=3, pady=10)
        ttk.Button(btn_frame, text="预览第一页", command=self.preview_first_page).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="添加文字并生成 PDF", command=self.process_files).pack(side=tk.LEFT, padx=5)

        self.progress_bar = ttk.Progressbar(self.root, variable=self.progress_var, maximum=100, mode='determinate')
        self.progress_bar.grid(row=4, column=0, columnspan=3, sticky="we", padx=(padx_left, padx_right), pady=(0, 8))

        # ==================== 状态栏 ====================
        self.status_label = ttk.Label(self.root, text="请添加 PDF 文件", foreground="gray")
        self.status_label.grid(row=5, column=0, columnspan=3, pady=(0, 10))

        # 配置主窗口列权重，使各区域自动伸展
        self.root.columnconfigure(1, weight=1)

    # ---------- 文件浏览 ----------
    def browse_files(self):
        files = filedialog.askopenfilenames(
            title="选择 PDF 文件（可多选）",
            filetypes=[("PDF 文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if not files:
            return
        self.add_files(files)

    def remove_selected(self, event=None):
        """删除列表中选中的项"""
        selected = self.listbox.curselection()
        if not selected:
            return
        # 从后往前删除
        for idx in reversed(selected):
            del self.selected_files[idx]
            self.listbox.delete(idx)
        self.update_output_mode()
        if not self.selected_files:
            self.status_label.config(text="文件列表已清空", foreground="blue")
        else:
            self.status_label.config(text=f"已移除选中，剩余 {len(self.selected_files)} 个", foreground="blue")

    def update_output_mode(self):
        count = len(self.selected_files)
        if count == 0:
            # 清空并设为只读
            self.output_entry.config(state="normal")
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, "")
            self.output_entry.config(state="readonly")
            # 显示“另存为”按钮，隐藏“选择目录”
            self.dir_btn.pack_forget()
            self.output_btn.pack(side=tk.LEFT)  # 重新显示
        elif count == 1:
            input_file = self.selected_files[0]
            base, ext = os.path.splitext(input_file)
            suffix = self.suffix_var.get().strip()
            out_path = base + suffix + ".pdf" if suffix else base + ".pdf"
            self.output_entry.config(state="normal")
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, out_path)
            self.output_entry.config(state="normal")  # 保持可编辑
            self.dir_btn.pack_forget()
            self.output_btn.pack(side=tk.LEFT)
        else:  # 多文件
            self.output_entry.config(state="normal")
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, "请选择输出目录")
            self.output_entry.config(state="readonly")
            self.output_btn.pack_forget()
            self.dir_btn.pack(side=tk.LEFT)
            self.output_dir = None

    # ---------- 输出路径/目录选择 ----------
    def browse_output(self):
        if not self.selected_files:
            self.status_label.config(text="请先添加 PDF 文件", foreground="red")
            return
        file_path = filedialog.asksaveasfilename(
            title="保存 PDF 为",
            defaultextension=".pdf",
            filetypes=[("PDF 文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if file_path:
            self.output_entry.config(state="normal")
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, file_path)
            self.output_entry.config(state="normal")
            self.status_label.config(text="已指定输出路径", foreground="green")

    def browse_output_dir(self):
        dir_path = filedialog.askdirectory(title="选择输出目录")
        if dir_path:
            self.output_dir = dir_path
            self.output_entry.config(state="normal")
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, dir_path)
            self.output_entry.config(state="readonly")
            self.status_label.config(text=f"输出目录：{dir_path}", foreground="green")

    # ---------- 坐标变化处理 ----------
    def on_coord_changed(self, *args):
        self.save_config()
        self.update_coord_hint()

    def update_coord_hint(self):
        if self.page_width is None or self.page_height is None:
            self.hint_label.config(text="请添加 PDF 文件以获取尺寸", foreground="blue")
            return
        try:
            x_val = self.x_pos.get()
            y_val = self.y_pos.get()
        except:
            self.hint_label.config(text="坐标值无效", foreground="red")
            return
        unit = self.unit_var.get()
        x_pt, y_pt = self.convert_to_points(x_val, y_val, unit)
        x_percent = x_pt / self.page_width * 100 if self.page_width else 0
        y_percent = y_pt / self.page_height * 100 if self.page_height else 0
        rotation_text = f" 旋转：{self.page_rotation}°" if self.page_rotation else ""
        self.hint_label.config(
            text=f"X: {x_pt:.1f} pt ({x_percent:.1f}%)   Y: {y_pt:.1f} pt ({y_percent:.1f}%){rotation_text}",
            foreground="blue"
        )

    # ---------- 单位转换 ----------
    def convert_to_points(self, x_val, y_val, unit):
        if unit == "点":
            return x_val, y_val
        elif unit == "百分比":
            if self.page_width is None or self.page_height is None:
                return x_val, y_val
            return x_val / 100 * self.page_width, y_val / 100 * self.page_height
        elif unit == "毫米":
            return x_val * 72 / 25.4, y_val * 72 / 25.4
        elif unit == "厘米":
            return x_val * 72 / 2.54, y_val * 72 / 2.54
        else:
            return x_val, y_val

    # ---------- 预览 ----------
    def preview_first_page(self):
        if not self.selected_files:
            messagebox.showwarning("提示", "请先添加至少一个 PDF 文件。")
            return
        input_file = self.selected_files[0]
        if not os.path.exists(input_file):
            messagebox.showerror("错误", f"文件不存在：{input_file}")
            return

        try:
            if self.page_width is None or self.page_height is None:
                self.read_page_size(input_file)

            x_val = self.x_pos.get()
            y_val = self.y_pos.get()
            unit = self.unit_var.get()
            x_pt, y_pt = self.convert_to_points(x_val, y_val, unit)

            with open(input_file, "rb") as f:
                reader = PdfReader(f)
                first_page = reader.pages[0]
                page_width = float(first_page.mediabox.width)
                page_height = float(first_page.mediabox.height)

                packet = BytesIO()
                c = canvas.Canvas(packet, pagesize=(page_width, page_height))
                font_name = self.resolve_font_name(self.font_var.get(), self.bold_var.get(), self.italic_var.get())
                self.draw_text_with_style(c, self.text_content.get(), x_pt, y_pt, font_name, self.font_size.get())
                c.save()
                packet.seek(0)
                text_pdf = PdfReader(packet)
                text_page = text_pdf.pages[0]

                first_page.merge_page(text_page)
                writer = PdfWriter()
                writer.add_page(first_page)

                temp_dir = tempfile.gettempdir()
                temp_pdf = os.path.join(temp_dir, "preview_madeinChina.pdf")
                with open(temp_pdf, "wb") as out_f:
                    writer.write(out_f)

            try:
                os.startfile(temp_pdf)
            except:
                webbrowser.open(temp_pdf)

            self.status_label.config(text="预览已生成，请查看", foreground="green")

        except Exception as e:
            messagebox.showerror("预览错误", f"生成预览失败：\n{str(e)}")

    def read_page_size(self, file_path):
        try:
            with open(file_path, "rb") as f:
                reader = PdfReader(f)
                first_page = reader.pages[0]
                self.page_width = float(first_page.mediabox.width)
                self.page_height = float(first_page.mediabox.height)
                self.page_rotation = int(first_page.get('/Rotate', 0) or 0)
        except:
            self.page_width = None
            self.page_height = None
            self.page_rotation = 0

    # ---------- 处理 ----------
    def process_files(self):
        if not self.selected_files:
            messagebox.showwarning("提示", "请先添加要处理的 PDF 文件。")
            return

        text = self.get_text_content().strip()
        if not text:
            messagebox.showerror("错误", "文字内容不能为空")
            return

        # 检查文件存在性
        for f in self.selected_files:
            if not os.path.exists(f):
                messagebox.showerror("错误", f"文件不存在：{f}")
                return

        count = len(self.selected_files)
        if count == 1:
            # 单文件
            output_path = self.output_entry.get().strip()
            if not output_path:
                messagebox.showerror("错误", "请指定输出文件路径")
                return
            output_dir = os.path.dirname(output_path)
            if output_dir and not os.path.exists(output_dir):
                messagebox.showerror("错误", f"输出目录不存在：{output_dir}")
                return
            if output_dir and not os.access(output_dir, os.W_OK):
                messagebox.showerror("错误", f"输出目录不可写：{output_dir}")
                return
            if os.path.exists(output_path):
                if not messagebox.askyesno("文件已存在", f"文件 {os.path.basename(output_path)} 已存在，是否覆盖？"):
                    return
            try:
                x_val = self.x_pos.get()
                y_val = self.y_pos.get()
                unit = self.unit_var.get()
                x_pt, y_pt = self.convert_to_points(x_val, y_val, unit)
                self.add_text_to_pdf(self.selected_files[0], output_path, text, x_pt, y_pt,
                                     self.font_size.get(), self.font_var.get(), self.page_range_var.get())
                messagebox.showinfo("完成", f"处理成功！\n保存至：{output_path}")
                self.status_label.config(text=f"成功生成：{os.path.basename(output_path)}", foreground="green")
            except Exception as e:
                messagebox.showerror("错误", f"处理失败：\n{str(e)}")
                self.status_label.config(text="处理失败", foreground="red")
            return

        # 多文件
        if not self.output_dir:
            messagebox.showerror("错误", "请选择输出目录")
            return
        if not os.path.exists(self.output_dir):
            try:
                os.makedirs(self.output_dir)
            except Exception as e:
                messagebox.showerror("错误", f"无法创建输出目录：\n{str(e)}")
                return
        if not os.access(self.output_dir, os.W_OK):
            messagebox.showerror("错误", f"输出目录不可写：{self.output_dir}")
            return

        suffix = self.suffix_var.get().strip()
        success = 0
        fail = 0
        fail_details = []

        self.progress_var.set(0)
        self.progress_bar.update_idletasks()
        self.status_label.config(text="正在批量处理...", foreground="blue")
        self.root.update()

        total = len(self.selected_files)
        for idx, input_file in enumerate(self.selected_files, 1):
            try:
                base_name = os.path.basename(input_file)
                base, ext = os.path.splitext(base_name)
                if suffix:
                    output_name = base + suffix + ".pdf"
                else:
                    output_name = base + ".pdf"
                output_path = os.path.join(self.output_dir, output_name)

                x_val = self.x_pos.get()
                y_val = self.y_pos.get()
                unit = self.unit_var.get()
                x_pt, y_pt = self.convert_to_points(x_val, y_val, unit)

                self.add_text_to_pdf(input_file, output_path, text, x_pt, y_pt,
                                     self.font_size.get(), self.font_var.get(), self.page_range_var.get())
                success += 1
                self.progress_var.set(idx / total * 100)
                self.progress_bar.update_idletasks()
                self.status_label.config(text=f"处理中 {idx}/{total}: {base_name} 成功")
                self.root.update_idletasks()
            except Exception as e:
                fail += 1
                fail_details.append(f"{base_name}: {str(e)}")
                self.progress_var.set(idx / total * 100)
                self.progress_bar.update_idletasks()
                self.status_label.config(text=f"处理中 {idx}/{total}: {base_name} 失败")
                self.root.update_idletasks()

        msg = f"批量处理完成！\n成功：{success} 个\n失败：{fail} 个"
        if fail_details:
            msg += "\n\n失败详情：\n" + "\n".join(fail_details)
        messagebox.showinfo("批量完成", msg)
        if fail == 0:
            self.status_label.config(text=f"全部成功！共 {success} 个文件", foreground="green")
        else:
            self.status_label.config(text=f"完成，成功 {success}，失败 {fail}", foreground="orange")

    # ---------- 核心添加文字 ----------
    def add_text_to_pdf(self, input_pdf_path, output_pdf_path, text, x, y, font_size, font_name, page_range="1"):
        with open(input_pdf_path, "rb") as f:
            existing_pdf = PdfReader(f)
            total_pages = len(existing_pdf.pages)
            pages_to_modify = self.parse_page_range(page_range, total_pages)
            output = PdfWriter()

            for page_index, page in enumerate(existing_pdf.pages):
                if page_index in pages_to_modify:
                    page_width = float(page.mediabox.width)
                    page_height = float(page.mediabox.height)
                    packet = BytesIO()
                    c = canvas.Canvas(packet, pagesize=(page_width, page_height))
                    resolved_font = self.resolve_font_name(font_name, self.bold_var.get(), self.italic_var.get())
                    self.draw_text_with_style(c, text, x, y, resolved_font, font_size)
                    c.save()
                    packet.seek(0)
                    text_pdf = PdfReader(packet)
                    text_page = text_pdf.pages[0]
                    page.merge_page(text_page)
                output.add_page(page)

            with open(output_pdf_path, "wb") as out_f:
                output.write(out_f)


if __name__ == "__main__":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    root = tk.Tk()
    root.withdraw()

    app = PDFLabelApp(root)

    dpi = root.winfo_fpixels('1i')
    scale = dpi / 96.0
    root.tk.call('tk', 'scaling', scale)

    win_w_logical = 650
    win_h_logical = 550
    screen_w = root.winfo_screenwidth() / scale
    screen_h = root.winfo_screenheight() / scale
    pos_x = int((screen_w - win_w_logical) // 2)
    pos_y = int((screen_h - win_h_logical) // 2)
    root.geometry(f"{win_w_logical}x{win_h_logical}+{pos_x}+{pos_y}")
    root.deiconify()
    root.mainloop()