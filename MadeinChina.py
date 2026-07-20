#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""PDF 英文标签添加工具启动入口"""

import ctypes
from tkinterdnd2 import Tk

from app import PDFLabelApp


if __name__ == "__main__":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    root = Tk()
    root.withdraw()

    app = PDFLabelApp(root)

    dpi = root.winfo_fpixels('1i')
    scale = dpi / 96.0
    root.tk.call('tk', 'scaling', scale)

    win_w_logical = 650
    win_h_logical = 650
    screen_w = root.winfo_screenwidth() / scale
    screen_h = root.winfo_screenheight() / scale
    pos_x = int((screen_w - win_w_logical) // 2)
    pos_y = int((screen_h - win_h_logical) // 2)
    root.geometry(f"{win_w_logical}x{win_h_logical}+{pos_x}+{pos_y}")
    root.deiconify()
    root.update_idletasks()
    root.mainloop()
