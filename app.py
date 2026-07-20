import os
import sys
import ctypes
from ctypes import wintypes
import json
import urllib.request
import tempfile
import webbrowser
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, colorchooser
from PyPDF2 import PdfReader, PdfWriter

from config_utils import load_config, save_config
from pdf_utils import (
    STANDARD_FONTS,
    resolve_font_name,
    parse_page_token,
    parse_page_range,
    create_multi_overlay_pdf_bytes,
    add_text_to_pdf,
)

VERSION = "1.4"


class PDFLabelApp:
    def __init__(self, root):
        self.root = root
        root.title("PDF 英文标签添加工具")
        root.resizable(False, False)

        self.selected_files = []
        self.output_dir = None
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
        self.extra_positions_text = ""
        self.update_url_var = tk.StringVar(value="")
        self.auto_check_var = tk.BooleanVar(value=False)
        self.recent_dir_var = tk.StringVar(value="")
        self.recent_dirs = []
        self.last_open_dir = None
        self.progress_var = tk.DoubleVar(value=0.0)

        self.page_width = None
        self.page_height = None
        self.page_rotation = 0

        self.load_config()
        self.create_widgets()
        self.enable_drag_and_drop()
        if self.auto_check_var.get():
            self.root.after(500, lambda: self.check_for_updates(show_result=False, suppress_latest=True))

    def load_config(self):
        config = load_config()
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
        self.extra_positions_text = config.get("extra_positions", "")
        self.update_url_var.set(config.get("update_url", ""))
        self.auto_check_var.set(config.get("auto_check_update", False))
        self.recent_dirs = config.get("recent_dirs", []) or []
        self.last_open_dir = config.get("last_open_dir")
        if self.recent_dirs:
            self.recent_dir_var.set(self.recent_dirs[0])

    def save_config(self, *args):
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
            "extra_positions": self.get_extra_positions_text(),
            "update_url": self.update_url_var.get(),
            "auto_check_update": self.auto_check_var.get(),
            "recent_dirs": self.recent_dirs,
            "last_open_dir": self.last_open_dir,
        }
        save_config(config)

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

    def on_extra_positions_modified(self, event=None):
        if not hasattr(self, 'extra_positions_widget') or not self.extra_positions_widget:
            return
        if self.extra_positions_widget.edit_modified():
            self.save_config()
            self.extra_positions_widget.edit_modified(False)

    def get_extra_positions_text(self):
        if hasattr(self, 'extra_positions_widget') and self.extra_positions_widget:
            return self.extra_positions_widget.get("1.0", "end").strip()
        return self.extra_positions_text

    def get_label_specs(self):
        specs = []
        primary = {
            "x": self.x_pos.get(),
            "y": self.y_pos.get(),
            "unit": self.unit_var.get(),
            "align": self.align_var.get(),
            "rotation": self.rotation_var.get(),
        }
        specs.append(self.convert_position_spec(primary))
        for line in self.get_extra_positions_text().splitlines():
            parsed = self.parse_position_line(line)
            if parsed:
                specs.append(self.convert_position_spec(parsed))
        return specs

    def parse_position_line(self, line):
        parts = [item.strip() for item in line.split(',') if item.strip()]
        if len(parts) < 2:
            return None
        try:
            x = float(parts[0])
            y = float(parts[1])
        except ValueError:
            return None
        align = self.align_var.get()
        rotation = self.rotation_var.get()
        if len(parts) >= 3:
            align = parts[2]
        if len(parts) >= 4:
            try:
                rotation = int(parts[3])
            except ValueError:
                pass
        return {
            "x": x,
            "y": y,
            "unit": self.unit_var.get(),
            "align": align,
            "rotation": rotation,
        }

    def convert_position_spec(self, spec):
        x_pt, y_pt = self.convert_to_points(spec["x"], spec["y"], spec.get("unit", "点"))
        return {
            "x": x_pt,
            "y": y_pt,
            "align": spec.get("align", "左对齐"),
            "rotation": spec.get("rotation", 0),
        }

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
        return parse_page_token(token, total_pages)

    def browse_files(self):
        files = filedialog.askopenfilenames(
            title="选择 PDF 文件（可多选）",
            filetypes=[("PDF 文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if not files:
            return
        self.add_files(files)

    def remove_selected(self, event=None):
        selected = self.listbox.curselection()
        if not selected:
            return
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
            self.output_entry.config(state="normal")
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, "")
            self.output_entry.config(state="readonly")
            self.dir_btn.pack_forget()
            self.output_btn.pack(side=tk.LEFT)
        elif count == 1:
            input_file = self.selected_files[0]
            base, ext = os.path.splitext(input_file)
            suffix = self.suffix_var.get().strip()
            out_path = base + suffix + ".pdf" if suffix else base + ".pdf"
            self.output_entry.config(state="normal")
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, out_path)
            self.output_entry.config(state="normal")
            self.dir_btn.pack_forget()
            self.output_btn.pack(side=tk.LEFT)
        else:
            self.output_entry.config(state="normal")
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, "请选择输出目录")
            self.output_entry.config(state="readonly")
            self.output_btn.pack_forget()
            self.dir_btn.pack(side=tk.LEFT)
            self.output_dir = None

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

    def compare_versions(self, current_version, latest_version):
        def normalize(version):
            parts = []
            for part in str(version).replace('-', '.').split('.'):
                if part.isdigit():
                    parts.append(int(part))
                else:
                    parts.append(part)
            return parts
        return normalize(latest_version) > normalize(current_version)

    def check_for_updates(self, show_result=True, suppress_latest=False):
        url = self.update_url_var.get().strip()
        if not url:
            if show_result:
                messagebox.showinfo("更新检查", "未配置更新地址")
            return False

        try:
            request = urllib.request.Request(url, headers={"User-Agent": "PDFLabelApp"})
            with urllib.request.urlopen(request, timeout=10) as response:
                content = response.read().decode("utf-8").strip()

            latest_version = content
            latest_url = url
            try:
                data = json.loads(content)
                latest_version = data.get("version", latest_version)
                latest_url = data.get("url", latest_url)
            except Exception:
                pass

            latest_version = str(latest_version).strip()
            if not latest_version:
                raise ValueError("未能从更新地址获取版本信息")

            if self.compare_versions(VERSION, latest_version):
                if messagebox.askyesno(
                    "发现更新",
                    f"检测到新版本：{latest_version}\n当前版本：{VERSION}\n是否打开更新地址？"
                ):
                    webbrowser.open(latest_url)
                return True

            if show_result and not suppress_latest:
                messagebox.showinfo("已是最新", f"当前版本 {VERSION} 已是最新")
            return False
        except Exception as e:
            if show_result:
                messagebox.showerror("更新检查失败", f"检查更新失败：\n{str(e)}")
            return False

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
        except Exception:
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
        return x_val, y_val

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

                overlay_bytes = create_multi_overlay_pdf_bytes(
                    page_width,
                    page_height,
                    self.get_text_content(),
                    resolve_font_name(self.font_var.get(), self.bold_var.get(), self.italic_var.get()),
                    self.font_size.get(),
                    self.color_var.get(),
                    self.opacity_var.get(),
                    self.get_label_specs(),
                )
                overlay_reader = PdfReader(overlay_bytes)
                text_page = overlay_reader.pages[0]
                first_page.merge_page(text_page)
                writer = PdfWriter()
                writer.add_page(first_page)

                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf", prefix="preview_", dir=tempfile.gettempdir()) as temp_file:
                    temp_pdf = temp_file.name
                with open(temp_pdf, "wb") as out_f:
                    writer.write(out_f)

            try:
                os.startfile(temp_pdf)
            except Exception:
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
        except Exception:
            self.page_width = None
            self.page_height = None
            self.page_rotation = 0

    def process_files(self):
        if not self.selected_files:
            messagebox.showwarning("提示", "请先添加要处理的 PDF 文件。")
            return

        text = self.get_text_content().strip()
        if not text:
            messagebox.showerror("错误", "文字内容不能为空")
            return

        for f in self.selected_files:
            if not os.path.exists(f):
                messagebox.showerror("错误", f"文件不存在：{f}")
                return

        count = len(self.selected_files)
        if count == 1:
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
                add_text_to_pdf(
                    self.selected_files[0],
                    output_path,
                    text,
                    self.get_label_specs(),
                    self.font_size.get(),
                    resolve_font_name(self.font_var.get(), self.bold_var.get(), self.italic_var.get()),
                    self.page_range_var.get(),
                    self.color_var.get(),
                    self.opacity_var.get(),
                    self.strike_var.get(),
                )
                messagebox.showinfo("完成", f"处理成功！\n保存至：{output_path}")
                self.status_label.config(text=f"成功生成：{os.path.basename(output_path)}", foreground="green")
            except Exception as e:
                messagebox.showerror("错误", f"处理失败：\n{str(e)}")
                self.status_label.config(text="处理失败", foreground="red")
            return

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

                add_text_to_pdf(
                    input_file,
                    output_path,
                    text,
                    self.get_label_specs(),
                    self.font_size.get(),
                    resolve_font_name(self.font_var.get(), self.bold_var.get(), self.italic_var.get()),
                    self.page_range_var.get(),
                    self.color_var.get(),
                    self.opacity_var.get(),
                    self.strike_var.get(),
                )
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

    def create_widgets(self):
        padx_left = 20
        padx_right = 20
        pady_default = 5
        pady_top = 15

        file_frame = ttk.LabelFrame(self.root, text="输入输出设置", padding=(5, 5, 5, 5))
        file_frame.grid(row=0, column=0, columnspan=3, padx=(padx_left, padx_right), pady=(pady_top, pady_default), sticky="we")

        file_frame.columnconfigure(0, weight=0)
        file_frame.columnconfigure(1, weight=0)
        file_frame.columnconfigure(2, weight=1)
        file_frame.columnconfigure(3, weight=1)

        f_row = 0
        ttk.Label(file_frame, text="载入 PDF：").grid(row=f_row, column=0, padx=(5,0), pady=2, sticky="W")
        ttk.Button(file_frame,text="浏览...", width=8,command=self.browse_files).grid(row=f_row, column=1, padx=(0,5), pady=2, sticky="W")

        frame_list = ttk.Frame(file_frame)
        frame_list.grid(row=f_row, column=2, columnspan=2, padx=5, pady=2, sticky="we")
        self.listbox = tk.Listbox(frame_list, width=40, height=3, selectmode=tk.EXTENDED)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(frame_list, orient=tk.VERTICAL, command=self.listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox.config(yscrollcommand=scrollbar.set)
        self.listbox.bind("<Delete>", self.remove_selected)
        self.listbox.bind("<BackSpace>", self.remove_selected)
        f_row += 1

        ttk.Label(file_frame, text="输出文件后缀：").grid(row=f_row, column=0, padx=5, pady=10, sticky="E")
        suffix_entry = ttk.Entry(file_frame, textvariable=self.suffix_var, width=8)
        suffix_entry.grid(row=f_row, column=1, padx=5, pady=10, sticky="W")
        self.suffix_var.trace_add('write', self.save_config)

        right_frame = ttk.Frame(file_frame)
        right_frame.grid(row=f_row, column=2, columnspan=2, padx=5, pady=10, sticky="we")
        ttk.Label(right_frame, text="输出路径：").pack(side=tk.LEFT, padx=(0,5))
        self.output_entry = ttk.Entry(right_frame, width=30)
        self.output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0,5))
        self.output_btn = ttk.Button(right_frame, text="另存为...", command=self.browse_output)
        self.output_btn.pack(side=tk.LEFT)
        self.dir_btn = ttk.Button(right_frame, text="选择目录...", command=self.browse_output_dir)
        self.dir_btn.pack(side=tk.LEFT)
        self.dir_btn.pack_forget()
        f_row += 1

        ttk.Label(file_frame, text="页范围：").grid(row=f_row, column=0, padx=5, pady=5, sticky="E")
        ttk.Entry(file_frame, textvariable=self.page_range_var, width=18).grid(row=f_row, column=1, padx=5, pady=5, sticky="W")
        self.page_range_var.trace_add('write', self.save_config)
        ttk.Label(file_frame, text="示例：1,3-5,first,last").grid(row=f_row, column=2, columnspan=2, sticky="w")
        f_row += 1

        ttk.Label(file_frame, text="更新地址：").grid(row=f_row, column=0, padx=5, pady=5, sticky="E")
        ttk.Entry(file_frame, textvariable=self.update_url_var, width=36).grid(row=f_row, column=1, columnspan=2, padx=5, pady=5, sticky="w")
        ttk.Button(file_frame, text="检查更新", command=self.check_for_updates).grid(row=f_row, column=3, padx=5, pady=5, sticky="w")
        self.update_url_var.trace_add('write', self.save_config)
        f_row += 1

        ttk.Checkbutton(file_frame, text="启动时自动检查更新", variable=self.auto_check_var).grid(row=f_row, column=0, columnspan=2, padx=5, pady=5, sticky="w")
        self.auto_check_var.trace_add('write', self.save_config)
        f_row += 1

        ttk.Label(file_frame, text="最近打开目录：").grid(row=f_row, column=0, padx=5, pady=5, sticky="E")
        self.recent_combo = ttk.Combobox(file_frame, textvariable=self.recent_dir_var,
                                         values=self.recent_dirs, width=28, state="readonly")
        self.recent_combo.grid(row=f_row, column=1, columnspan=2, padx=5, pady=5, sticky="w")
        self.recent_dir_var.trace_add('write', self.save_config)
        ttk.Button(file_frame, text="使用目录", command=self.apply_recent_dir).grid(row=f_row, column=3, padx=5, pady=5, sticky="w")
        f_row += 1

        text_frame = ttk.LabelFrame(self.root, text="文本内容设置", padding=(5, 5, 5, 5))
        text_frame.grid(row=1, column=0, columnspan=3, padx=(padx_left, padx_right), pady=pady_default, sticky="we")
        inner_text = ttk.Frame(text_frame)
        inner_text.grid(row=0, column=0, padx=5, pady=5)

        ttk.Label(inner_text, text="内容：").grid(row=0, column=0, padx=0, pady=2, sticky="ne")
        self.text_widget = tk.Text(inner_text, width=25, height=3, wrap=tk.WORD)
        self.text_widget.grid(row=0, column=1, columnspan=5, padx=(0,5), pady=2, sticky="w")
        self.text_widget.insert("1.0", self.text_content.get())
        self.text_widget.bind("<<Modified>>", self.on_text_modified)
        self.text_widget.edit_modified(False)

        ttk.Label(inner_text, text="字体：").grid(row=1, column=0, padx=0, pady=2, sticky="e")
        ttk.Combobox(inner_text, textvariable=self.font_var, values=STANDARD_FONTS,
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

        text_frame.columnconfigure(0, weight=1)

        coord_frame = ttk.LabelFrame(self.root, text="文本坐标设置", padding=(5, 5, 5, 5))
        coord_frame.grid(row=2, column=0, columnspan=3, padx=(padx_left, padx_right), pady=pady_default, sticky="we")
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

        self.x_pos.trace_add('write', self.on_coord_changed)
        self.y_pos.trace_add('write', self.on_coord_changed)
        self.unit_var.trace_add('write', self.on_coord_changed)

        ttk.Label(inner_coord, text="（原点在左下角，72 点 = 1 英寸）",
                    foreground="grey", font=("TkDefaultFont", 8)).grid(row=2, column=0, columnspan=6,
                                                                padx=5, pady=(2, 0))
        self.hint_label = ttk.Label(inner_coord, text="请添加 PDF 文件", foreground="blue", font=("TkDefaultFont", 8))
        self.hint_label.grid(row=3, column=0, columnspan=6, padx=5, pady=(2, 0))

        ttk.Label(inner_coord, text="附加标签位置：").grid(row=4, column=0, padx=0, pady=2, sticky="ne")
        self.extra_positions_widget = tk.Text(inner_coord, width=45, height=3, wrap=tk.WORD)
        self.extra_positions_widget.grid(row=4, column=1, columnspan=5, padx=(0,5), pady=2, sticky="w")
        self.extra_positions_widget.insert("1.0", self.extra_positions_text)
        self.extra_positions_widget.bind("<<Modified>>", self.on_extra_positions_modified)
        ttk.Label(inner_coord, text="每行格式：x,y[,对齐,旋转]，例如 20,20 或 560,820,右对齐,0",
                    foreground="grey", font=("TkDefaultFont", 8)).grid(row=5, column=0, columnspan=6,
                                                                padx=5, pady=(2, 0))

        coord_frame.columnconfigure(0, weight=1)

        btn_frame = ttk.Frame(self.root)
        btn_frame.grid(row=3, column=0, columnspan=3, pady=10)
        ttk.Button(btn_frame, text="预览第一页", command=self.preview_first_page).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="添加文字并生成 PDF", command=self.process_files).pack(side=tk.LEFT, padx=5)

        self.progress_bar = ttk.Progressbar(self.root, variable=self.progress_var, maximum=100, mode='determinate')
        self.progress_bar.grid(row=4, column=0, columnspan=3, sticky="we", padx=(padx_left, padx_right), pady=(0, 8))

        self.status_label = ttk.Label(self.root, text="请添加 PDF 文件", foreground="gray")
        self.status_label.grid(row=5, column=0, columnspan=3, pady=(0, 10))

        self.root.columnconfigure(1, weight=1)


if __name__ == "__main__":
    try:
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
