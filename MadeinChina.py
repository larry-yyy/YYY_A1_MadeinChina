import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PyPDF2 import PdfReader, PdfWriter, errors as pdf_errors
from reportlab.pdfgen import canvas
from io import BytesIO

class PDFLabelApp:
    def __init__(self, root):
        self.root = root
        root.title("PDF 英文标签添加工具")
        root.resizable(False, False)

        # 变量
        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.text_content = tk.StringVar(value="Made in China")
        self.font_size = tk.IntVar(value=8)
        self.x_pos = tk.IntVar(value=17)
        self.y_pos = tk.IntVar(value=10)
        self.suffix_var = tk.StringVar(value="_1")          # 默认后缀
        self.font_var = tk.StringVar(value="Helvetica")     # 默认字体

        self.create_widgets()

    def create_widgets(self):
        # 行索引
        row = 0

        # 输入文件
        ttk.Label(self.root, text="输入 PDF：").grid(row=row, column=0, padx=10, pady=5, sticky="e")
        ttk.Entry(self.root, textvariable=self.input_path, width=40).grid(row=row, column=1, padx=5, pady=5)
        ttk.Button(self.root, text="浏览...", command=self.browse_input).grid(row=row, column=2, padx=5, pady=5)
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

        # 字体选择
        ttk.Label(self.root, text="字体：").grid(row=row, column=0, padx=10, pady=5, sticky="e")
        font_options = [
            "Helvetica", "Times-Roman", "Courier", "Arial",
            "Verdana", "Times-Bold", "Helvetica-Bold", "Courier-Bold"
        ]
        ttk.Combobox(self.root, textvariable=self.font_var, values=font_options, width=15, state="readonly").grid(
            row=row, column=1, padx=5, pady=5, sticky="w"
        )
        row += 1

        # 坐标框架（包含两行：输入框 + 说明）
        frame_coord = ttk.Frame(self.root)
        frame_coord.grid(row=row, column=0, columnspan=3, padx=10, pady=5)
        # 第一行：X、Y 输入
        ttk.Label(frame_coord, text="X 坐标（点）：").grid(row=0, column=0, padx=5, pady=2, sticky="w")
        ttk.Spinbox(frame_coord, from_=0, to=500, textvariable=self.x_pos, width=6).grid(row=0, column=1, padx=5, pady=2, sticky="w")
        ttk.Label(frame_coord, text="Y 坐标（点）：").grid(row=0, column=2, padx=10, pady=2, sticky="w")
        ttk.Spinbox(frame_coord, from_=0, to=500, textvariable=self.y_pos, width=6).grid(row=0, column=3, padx=5, pady=2, sticky="w")
        # 第二行：原点说明
        ttk.Label(frame_coord, text="（原点在左下角，72 点 = 1 英寸，约 2.54 厘米）",
                  foreground="gray", font=("Arial", 8)).grid(row=1, column=0, columnspan=4,
                                                              padx=5, pady=(5, 0), sticky="w")
        row += 1

        # 操作按钮
        ttk.Button(self.root, text="添加文字并生成 PDF", command=self.process_pdf).grid(row=row, column=0, columnspan=3, pady=15)
        row += 1

        # 状态栏
        self.status_label = ttk.Label(self.root, text="请选择输入文件", foreground="gray")
        self.status_label.grid(row=row, column=0, columnspan=3)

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

    def browse_output(self):
        file_path = filedialog.asksaveasfilename(
            title="保存 PDF 为",
            defaultextension=".pdf",
            filetypes=[("PDF 文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if file_path:
            self.output_path.set(file_path)
            self.status_label.config(text="已指定输出路径", foreground="green")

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

            self.add_text_to_pdf(
                input_file, output_file, text,
                self.x_pos.get(), self.y_pos.get(),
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
    # 启用 Windows 高 DPI 支持（使界面自动缩放）
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    root = tk.Tk()
    root.withdraw()

    app = PDFLabelApp(root)

    # 获取系统 DPI 并设置 tkinter 缩放因子
    dpi = root.winfo_fpixels('1i')          # 每英寸像素数
    scale = dpi / 96.0                      # 相对于标准 96 DPI 的缩放
    root.tk.call('tk', 'scaling', scale)    # 应用缩放

    # 计算窗口逻辑尺寸（物理尺寸 / 缩放因子），使窗口在不同 DPI 下物理大小保持一致
    win_w_logical = 620
    win_h_logical = 420

    # 获取屏幕物理尺寸，转换为逻辑尺寸用于居中
    screen_w_physical = root.winfo_screenwidth()
    screen_h_physical = root.winfo_screenheight()
    screen_w_logical = screen_w_physical / scale
    screen_h_logical = screen_h_physical / scale
    pos_x = int((screen_w_logical - win_w_logical) // 2)
    pos_y = int((screen_h_logical - win_h_logical) // 2)

    root.geometry(f"{win_w_logical}x{win_h_logical}+{pos_x}+{pos_y}")
    root.deiconify()
    root.mainloop()