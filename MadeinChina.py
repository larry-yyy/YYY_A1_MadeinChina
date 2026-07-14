#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
PDF 英文标签添加工具

新增功能：
    - 字体实时预览（tkinter 映射）
    - 坐标单位切换（点/百分比/毫米/厘米）
    - 实时显示当前坐标对应的百分比值
    - 后缀配置持久化（config.json）

依赖库：
    - PyPDF2 (>=3.0.0)
    - reportlab (>=3.6.0)
    - tkinter (标准库)
"""

import os
import json
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PyPDF2 import PdfReader, PdfWriter, errors as pdf_errors
from reportlab.pdfgen import canvas
from io import BytesIO

# 配置文件路径（程序目录下的 config.json）
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")


class PDFLabelApp:
    def __init__(self, root):
        self.root = root
        root.title("PDF 英文文字添加工具")
        root.resizable(False, False)

        # 变量
        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.text_content = tk.StringVar(value="Made in China")
        self.font_size = tk.IntVar(value=8)
        self.x_pos = tk.DoubleVar(value=17.0)      # 改为 DoubleVar 支持小数
        self.y_pos = tk.DoubleVar(value=10.0)
        self.suffix_var = tk.StringVar(value="_1")
        self.font_var = tk.StringVar(value="Helvetica")
        self.unit_var = tk.StringVar(value="点")    # 单位

        # 页面尺寸（从输入 PDF 读取）
        self.page_width = None
        self.page_height = None

        # 加载后缀配置
        self.load_suffix_config()
        self.suffix_var.trace_add('write', self.save_suffix_config)

        self.create_widgets()

    def load_suffix_config(self):
        """从程序目录下的 config.json 读取后缀"""
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    if 'suffix' in config:
                        self.suffix_var.set(config['suffix'])
        except Exception:
            pass

    def save_suffix_config(self, *args):
        """将当前后缀写入 config.json"""
        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump({'suffix': self.suffix_var.get()}, f)
        except Exception:
            pass

    def create_widgets(self):
        row = 0

        # 输入文件（上边距加大）
        ttk.Label(self.root, text="输入 PDF：").grid(row=row, column=0, padx=10, pady=(15,5), sticky="e")
        ttk.Entry(self.root, textvariable=self.input_path, width=40).grid(row=row, column=1, padx=5, pady=(15,5))
        ttk.Button(self.root, text="浏览...", command=self.browse_input).grid(row=row, column=2, padx=5, pady=(15,5))
        row += 1

        # 输出文件
        ttk.Label(self.root, text="输出 PDF：").grid(row=row, column=0, padx=10, pady=5, sticky="e")
        ttk.Entry(self.root, textvariable=self.output_path, width=40).grid(row=row, column=1, padx=5, pady=5)
        ttk.Button(self.root, text="另存为...", command=self.browse_output).grid(row=row, column=2, padx=5, pady=5)
        row += 1

        # 默认后缀
        ttk.Label(self.root, text="默认后缀：").grid(row=row, column=0, padx=10, pady=5, sticky="e")
        ttk.Entry(self.root, textvariable=self.suffix_var, width=10).grid(row=row, column=1, padx=5, pady=5, sticky="w")
        row += 1

        # 文字内容
        ttk.Label(self.root, text="文字内容：").grid(row=row, column=0, padx=10, pady=5, sticky="e")
        ttk.Entry(self.root, textvariable=self.text_content, width=30).grid(row=row, column=1, padx=5, pady=5, sticky="w")
        row += 1

        # 字号
        ttk.Label(self.root, text="字号：").grid(row=row, column=0, padx=10, pady=5, sticky="e")
        ttk.Spinbox(self.root, from_=6, to=72, textvariable=self.font_size, width=5).grid(row=row, column=1, padx=5, pady=5, sticky="w")
        row += 1

        # 字体选择 + 预览
        ttk.Label(self.root, text="字体：").grid(row=row, column=0, padx=10, pady=5, sticky="e")
        font_options = [
            "Helvetica", "Times-Roman", "Courier", "Arial",
            "Verdana", "Times-Bold", "Helvetica-Bold", "Courier-Bold"
        ]
        self.font_combo = ttk.Combobox(self.root, textvariable=self.font_var,
                                       values=font_options, width=15, state="readonly")
        self.font_combo.grid(row=row, column=1, padx=5, pady=5, sticky="w")

        # 预览标签
        self.preview_label = ttk.Label(self.root, text="Aa", font=("Helvetica", 12))
        self.preview_label.grid(row=row, column=2, padx=5, pady=5, sticky="w")
        # 绑定字体变化事件
        self.font_var.trace_add('write', self.update_preview_font)
        row += 1

        # 坐标框架（包含两行：输入框 + 单位 + 辅助提示）
        frame_coord = ttk.Frame(self.root)
        frame_coord.grid(row=row, column=0, columnspan=3, padx=10, pady=5)

        # 第一行：X、Y 输入 + 单位下拉框
        ttk.Label(frame_coord, text="X 坐标：").grid(row=0, column=0, padx=5, pady=2, sticky="w")
        self.x_entry = ttk.Entry(frame_coord, textvariable=self.x_pos, width=8)
        self.x_entry.grid(row=0, column=1, padx=5, pady=2, sticky="w")

        ttk.Label(frame_coord, text="Y 坐标：").grid(row=0, column=2, padx=10, pady=2, sticky="w")
        self.y_entry = ttk.Entry(frame_coord, textvariable=self.y_pos, width=8)
        self.y_entry.grid(row=0, column=3, padx=5, pady=2, sticky="w")

        # 单位下拉框
        unit_options = ["点", "百分比", "毫米", "厘米"]
        ttk.Combobox(frame_coord, textvariable=self.unit_var, values=unit_options,
                     width=6, state="readonly").grid(row=0, column=4, padx=10, pady=2, sticky="w")

        # 绑定输入变化，更新辅助提示
        self.x_pos.trace_add('write', self.update_coord_hint)
        self.y_pos.trace_add('write', self.update_coord_hint)
        self.unit_var.trace_add('write', self.update_coord_hint)

        # 第二行：原点说明
        ttk.Label(frame_coord, text="（原点在左下角，72 点 = 1 英寸）",
                  foreground="gray", font=("Arial", 8)).grid(row=1, column=0, columnspan=5,
                                                              padx=5, pady=(2, 0), sticky="w")

        # 第三行：辅助提示（百分比值）
        self.hint_label = ttk.Label(frame_coord, text="请先选择输入 PDF", foreground="blue", font=("Arial", 8))
        self.hint_label.grid(row=2, column=0, columnspan=5, padx=5, pady=(2, 0), sticky="w")
        row += 1

        # 操作按钮
        ttk.Button(self.root, text="添加文字并生成 PDF", command=self.process_pdf).grid(row=row, column=0, columnspan=3, pady=15)
        row += 1

        # 状态栏
        self.status_label = ttk.Label(self.root, text="请选择输入文件", foreground="gray")
        self.status_label.grid(row=row, column=0, columnspan=3)

    def update_preview_font(self, *args):
        """更新预览标签的字体"""
        font_name = self.font_var.get()
        # 使用 tkinter 的 Font 来设置预览，如果字体不存在则回退
        try:
            # 直接尝试设置字体，tkinter 会自动映射
            self.preview_label.config(font=(font_name, 12))
        except:
            # 如果出错，使用系统默认
            self.preview_label.config(font=("Arial", 12))

    def browse_input(self):
        file_path = filedialog.askopenfilename(
            title="选择输入 PDF",
            filetypes=[("PDF 文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if file_path:
            self.input_path.set(file_path)
            # 根据后缀自动生成输出路径
            base, ext = os.path.splitext(file_path)
            suffix = self.suffix_var.get().strip()
            if suffix:
                self.output_path.set(base + suffix + ".pdf")
            else:
                self.output_path.set(base + ".pdf")
            self.status_label.config(text="已选择输入文件", foreground="green")

            # 读取第一页尺寸，用于单位换算和提示
            try:
                with open(file_path, "rb") as f:
                    reader = PdfReader(f)
                    first_page = reader.pages[0]
                    self.page_width = float(first_page.mediabox.width)
                    self.page_height = float(first_page.mediabox.height)
                self.update_coord_hint()
                self.status_label.config(text="已读取页面尺寸", foreground="green")
            except Exception as e:
                self.page_width = None
                self.page_height = None
                self.hint_label.config(text="无法读取页面尺寸，请检查PDF文件", foreground="red")
                self.status_label.config(text="读取失败", foreground="red")

    def browse_output(self):
        file_path = filedialog.asksaveasfilename(
            title="保存 PDF 为",
            defaultextension=".pdf",
            filetypes=[("PDF 文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if file_path:
            self.output_path.set(file_path)
            self.status_label.config(text="已指定输出路径", foreground="green")

    def update_coord_hint(self, *args):
        """更新辅助提示：显示当前坐标对应的百分比值"""
        if self.page_width is None or self.page_height is None:
            self.hint_label.config(text="请先选择输入 PDF 以获取页面尺寸", foreground="blue")
            return

        try:
            x_val = self.x_pos.get()
            y_val = self.y_pos.get()
        except:
            self.hint_label.config(text="坐标值无效", foreground="red")
            return

        # 根据当前单位将输入值转换为点
        unit = self.unit_var.get()
        x_pt, y_pt = self.convert_to_points(x_val, y_val, unit)

        # 计算百分比
        x_percent = (x_pt / self.page_width) * 100 if self.page_width else 0
        y_percent = (y_pt / self.page_height) * 100 if self.page_height else 0

        self.hint_label.config(
            text=f"X: {x_pt:.1f} pt ({x_percent:.1f}%)   Y: {y_pt:.1f} pt ({y_percent:.1f}%)",
            foreground="blue"
        )

    def convert_to_points(self, x_val, y_val, unit):
        """将用户输入值按单位转换为点"""
        if unit == "点":
            return x_val, y_val
        elif unit == "百分比":
            if self.page_width is None or self.page_height is None:
                return x_val, y_val  # 回退
            return x_val / 100 * self.page_width, y_val / 100 * self.page_height
        elif unit == "毫米":
            # 1 英寸 = 25.4 mm, 1 英寸 = 72 pt
            return x_val * 72 / 25.4, y_val * 72 / 25.4
        elif unit == "厘米":
            # 1 英寸 = 2.54 cm
            return x_val * 72 / 2.54, y_val * 72 / 2.54
        else:
            return x_val, y_val

    def process_pdf(self):
        input_file = self.input_path.get().strip()
        output_file = self.output_path.get().strip()
        text = self.text_content.get().strip()
        if not text:
            messagebox.showerror("错误", "文字内容不能为空")
            return
        if not input_file or not output_file:
            messagebox.showerror("错误", "请选择输入和输出路径")
            return
        if not os.path.exists(input_file):
            messagebox.showerror("错误", "输入文件不存在")
            return

        # 检查输出目录是否可写
        output_dir = os.path.dirname(output_file)
        if output_dir and not os.path.exists(output_dir):
            messagebox.showerror("错误", f"输出目录不存在：{output_dir}")
            return
        if output_dir and not os.access(output_dir, os.W_OK):
            messagebox.showerror("错误", f"输出目录不可写：{output_dir}")
            return

        # 若输出文件已存在，询问是否覆盖
        if os.path.exists(output_file):
            if not messagebox.askyesno("文件已存在", f"文件 {os.path.basename(output_file)} 已存在，是否覆盖？"):
                return

        try:
            self.status_label.config(text="正在处理，请稍候...", foreground="blue")
            self.root.update()

            # 获取当前坐标值并转换为点
            x_val = self.x_pos.get()
            y_val = self.y_pos.get()
            unit = self.unit_var.get()
            x_pt, y_pt = self.convert_to_points(x_val, y_val, unit)

            self.add_text_to_pdf(
                input_file, output_file, text,
                x_pt, y_pt,
                self.font_size.get(), self.font_var.get()
            )

            self.status_label.config(text=f"✅ 成功生成：{os.path.basename(output_file)}", foreground="green")
            messagebox.showinfo("完成", f"文字已添加成功！\n保存至：{output_file}")
        except pdf_errors.PdfReadError as e:
            self.status_label.config(text=f"❌ PDF 读取错误", foreground="red")
            messagebox.showerror("PDF 错误", f"无法读取输入 PDF 文件：\n{str(e)}\n请确认文件有效且未损坏。")
        except PermissionError as e:
            self.status_label.config(text=f"❌ 权限错误", foreground="red")
            messagebox.showerror("权限错误", f"无法写入输出文件：\n{str(e)}")
        except Exception as e:
            self.status_label.config(text=f"❌ 处理失败", foreground="red")
            messagebox.showerror("错误", f"处理出错：\n{str(e)}")

    def add_text_to_pdf(self, input_pdf_path, output_pdf_path, text, x, y, font_size, font_name):
        with open(input_pdf_path, "rb") as f:
            existing_pdf = PdfReader(f)
            first_page = existing_pdf.pages[0]
            page_width = float(first_page.mediabox.width)
            page_height = float(first_page.mediabox.height)

            # 生成文字层
            packet = BytesIO()
            c = canvas.Canvas(packet, pagesize=(page_width, page_height))
            c.setFont(font_name, font_size)
            c.drawString(x, y, text)
            c.save()
            packet.seek(0)
            text_pdf = PdfReader(packet)
            text_page = text_pdf.pages[0]

            # 合并所有页面
            output = PdfWriter()
            total_pages = len(existing_pdf.pages)
            for i, page in enumerate(existing_pdf.pages, start=1):
                page.merge_page(text_page)
                output.add_page(page)
                self.status_label.config(text=f"正在处理第 {i}/{total_pages} 页...")
                self.root.update_idletasks()

            with open(output_pdf_path, "wb") as out_f:
                output.write(out_f)


if __name__ == "__main__":
    # 启用 Windows 高 DPI 支持
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    root = tk.Tk()
    root.withdraw()

    app = PDFLabelApp(root)

    # 获取系统 DPI 并设置 tkinter 缩放因子
    dpi = root.winfo_fpixels('1i')
    scale = dpi / 96.0
    root.tk.call('tk', 'scaling', scale)

    # 窗口尺寸（适当增大高度）
    win_w_logical = 520
    win_h_logical = 400

    screen_w_physical = root.winfo_screenwidth()
    screen_h_physical = root.winfo_screenheight()
    screen_w_logical = screen_w_physical / scale
    screen_h_logical = screen_h_physical / scale
    pos_x = int((screen_w_logical - win_w_logical) // 2)
    pos_y = int((screen_h_logical - win_h_logical) // 2)

    root.geometry(f"{win_w_logical}x{win_h_logical}+{pos_x}+{pos_y}")
    root.deiconify()
    root.mainloop()