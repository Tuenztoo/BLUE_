#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Minecraft 皮肤头部拆分工具 · 蓝图排版版

主界面（轻量）：
    源文件 / 编辑流程 / 启动流程 / 流程下拉 / 蓝图编辑器 / 资源管理器 / 设置
    源文件、编辑流程、启动流程 会用曲线连到流程下拉，像节点编辑器一样。

流程编辑器（曲线连线，数据流）：
    源文件 → 暂停 → 蓝图 → 放大 → 重命名 → 导出
    源文件输出整张皮肤。蓝图节点输入一张图，按蓝图里“有效 Result”的数量
    长出对应输出点，再加一个“图组”输出；节点高度随端口数量自动变化。
    只有连在流程线上的节点会被执行，孤立的节点不会弹窗、不会导出。

蓝图编辑器（箭头连线）：
    输入（示例图，只在设计时参照）→ 画布 → Result
    · 选区：在示例图上拖框拉出来的矩形素材，自动命名 选区1、选区2……
    · 画布：固定尺寸的板子；映射 = 某个选区贴在画布上的坐标，
      列表顺序就是叠放顺序（后面的盖住前面的）。
    · Result：命名模板写在这里，输出的是画布合成图。
    · 一个 Result 只接一个画布；N 个有效 Result = 流程里 N 个输出点 + 图组。

命名模板：
    {L*2}{"cm"}{_}{W*2}{"cm"}      示例：8cm_4cm
    L / W 是结果图（画布）的像素宽高；另有 Time / Text / Skin / Canvas /
    Result / Index 等变量。

依赖:
    pip install pillow

运行:
    python skin_head_gui.py
"""

import math
import time
import os
import re
import sys
import json
import base64
import traceback
import subprocess
import threading
import shutil
import zipfile
import copy
from array import array
from collections import deque
import tempfile
import uuid
import ctypes
import urllib.request
import tkinter as tk
import tkinter.font as tkfont
from datetime import datetime
from pathlib import Path
from tkinter import ttk, filedialog, messagebox, colorchooser, simpledialog

from PIL import Image, ImageTk, ImageDraw, ImageGrab, ImageFilter, ImageFont, ImageChops

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    HAS_DND = True
except Exception:
    try:
        import sys as _sys
        _dnd = Path(__file__).resolve().parent / ".dndlibs2"
        if _dnd.is_dir():
            _sys.path.insert(0, str(_dnd))
        from tkinterdnd2 import TkinterDnD, DND_FILES
        HAS_DND = True
    except Exception:
        TkinterDnD = None
        DND_FILES = None
        HAS_DND = False


# ====================================================================
# 常量与主题
# ====================================================================

ZOOM_MIN = 0.35
ZOOM_MAX = 2.5

APP_NAME = "BLUE"
APP_VERSION = "3.2.0"
APP_SUB = "图纸工坊 · Blueprint Layout & Usage Engine"
APP_TITLE = f"{APP_NAME} {APP_VERSION} — 图纸工坊"
APP_AUTHOR = ""
APP_QQ = ""
APP_COST = ""

THEMES = {
    "dark": {
        "BG":           "#151513",
        "BG2":          "#1B1A18",
        "CARD":         "#201F1C",
        "CARD_HEADER":  "#262521",
        "FG":           "#ECE8DF",
        "ACCENT":       "#8FA9E6",
        "ACCENT_HOVER": "#A6BCEE",
        "ACCENT_FG":    "#11151F",
        "MUTED":        "#8C877C",
        "BORDER":       "#302E29",
        "HOVER":        "#2B2A25",
        "PORT_IMG":     "#8FA9E6",
        "PORT_TXT":     "#D2A45C",
        "OK":           "#7FC49B",
        "DANGER":       "#E58574",
        "SHADOW":       "#090908",
        "GRID":         "#22211D",
        "BOARD":        "#1E1D1A",
    },
    "light": {
        "BG":           "#F3EFE7",
        "BG2":          "#FAF7F1",
        "CARD":         "#FFFEFB",
        "CARD_HEADER":  "#F8F4EC",
        "FG":           "#1D1C19",
        "ACCENT":       "#2A4B8D",
        "ACCENT_HOVER": "#34589C",
        "ACCENT_FG":    "#FBFAF6",
        "MUTED":        "#8A8375",
        "BORDER":       "#E2DBCE",
        "HOVER":        "#ECE6DA",
        "PORT_IMG":     "#2A4B8D",
        "PORT_TXT":     "#A9772E",
        "OK":           "#3E7D5C",
        "DANGER":       "#B0463A",
        "SHADOW":       "#D6CCB8",
        "GRID":         "#EAE4D8",
        "BOARD":        "#FFFEFB",
    },
    "sand": {
        "BG":           "#f3ede3",
        "BG2":          "#faf5ec",
        "CARD":         "#fffdf8",
        "CARD_HEADER":  "#f6ede0",
        "FG":           "#2b241c",
        "ACCENT":       "#b8642c",
        "ACCENT_HOVER": "#9c5120",
        "ACCENT_FG":    "#ffffff",
        "MUTED":        "#776a5c",
        "BORDER":       "#dfd2bf",
        "HOVER":        "#eee2d2",
        "PORT_IMG":     "#b8642c",
        "PORT_TXT":     "#8a5a12",
        "OK":           "#3f7d45",
        "DANGER":       "#b23a2e",
        "SHADOW":       "#d6c7b2",
        "GRID":         "#eadfce",
        "BOARD":        "#fffdf8",
    },
    "forest": {
        "BG":           "#0f1a16",
        "BG2":          "#14231d",
        "CARD":         "#192a23",
        "CARD_HEADER":  "#1e3229",
        "FG":           "#e8f1ea",
        "ACCENT":       "#62d39a",
        "ACCENT_HOVER": "#8de7b7",
        "ACCENT_FG":    "#0b1712",
        "MUTED":        "#8ba89a",
        "BORDER":       "#2b4539",
        "HOVER":        "#233b30",
        "PORT_IMG":     "#62d39a",
        "PORT_TXT":     "#e8b45c",
        "OK":           "#7ee787",
        "DANGER":       "#ff7b72",
        "SHADOW":       "#08100d",
        "GRID":         "#20352b",
        "BOARD":        "#1b2d25",
    },
    "sakura": {
        "BG":           "#fbf1f4",
        "BG2":          "#fff7f9",
        "CARD":         "#ffffff",
        "CARD_HEADER":  "#fbe8ef",
        "FG":           "#33232a",
        "ACCENT":       "#c94f7c",
        "ACCENT_HOVER": "#a93d66",
        "ACCENT_FG":    "#ffffff",
        "MUTED":        "#816a74",
        "BORDER":       "#ecd2dc",
        "HOVER":        "#f7e2e9",
        "PORT_IMG":     "#c94f7c",
        "PORT_TXT":     "#9a5b18",
        "OK":           "#2f7d4f",
        "DANGER":       "#b23a4a",
        "SHADOW":       "#e5cdd6",
        "GRID":         "#f5dde6",
        "BOARD":        "#ffffff",
    },
}

CHECKER_PRESETS = {
    "dark":  ("#2E2D29", "#262521"),
    "light": ("#EBE5D9", "#DFD8C9"),
    "sand":  ("#eadcc8", "#dfcfb8"),
    "forest": ("#2b4638", "#21382c"),
    "sakura": ("#f7e1e9", "#edd0db"),
}

NODE_COLORS = {
    "source":    "#3E6DB0",
    "pause":     "#B0842E",
    "blueprint": "#6A5AB8",
    "make":      "#2C8A8F",
    "break":     "#B55A7C",
    "upscale":   "#2F8E78",
    "rename":    "#3E8A5E",
    "export":    "#C0583F",
    "condition": "#AE8628",
    "autotrim":  "#A3782C",
    "autopack":  "#5A6EC0",
    "autoborder": "#97724A",
}

DELETE_ITEM_NAME = "delete_me"
DELETE_IMAGE_SIZE = 16

if getattr(sys, "frozen", False):
    SCRIPT_DIR = Path(sys.executable).resolve().parent
else:
    SCRIPT_DIR = Path(__file__).resolve().parent

SETTINGS_FILE = SCRIPT_DIR / "skin_head_settings.json"
WORKFLOWS_DIR = SCRIPT_DIR / "workflows"
BLUEPRINTS_DIR = SCRIPT_DIR / "blueprints"

for _d in (WORKFLOWS_DIR, BLUEPRINTS_DIR):
    try:
        _d.mkdir(exist_ok=True)
    except Exception:
        pass


# ====================================================================
# 小工具
# ====================================================================

def make_checker(w, h, c1, c2, cell=8):
    if w <= 0 or h <= 0:
        return Image.new("RGB", (max(1, w), max(1, h)), c1)
    img = Image.new("RGB", (w, h), c1)
    d = ImageDraw.Draw(img)
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            if ((x // cell) + (y // cell)) % 2:
                d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=c2)
    return img


_AA_CARD_CACHE = {}
_AA_SHADOW_CACHE = {}


def _hex_rgb(color):
    color = str(color).lstrip("#")
    if len(color) == 3:
        color = "".join(ch * 2 for ch in color)
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def _aa_shadow_layer(w, h, r, shadow, dy=3, blur=10, pad=0, ss=2, alpha=110):
    """柔和投影层（单通道蒙版）。只对 alpha 做模糊与下采样，避免颜色振铃。"""
    key = (w, h, round(r, 2), shadow, dy, blur, pad, ss, alpha)
    layer = _AA_SHADOW_CACHE.get(key)
    if layer is not None:
        return layer
    W, H = int(round(w * ss)), int(round(h * ss))
    P = int(round(pad * ss))
    mask = Image.new("L", (W + P * 2, H + P * 2), 0)
    off = int(round(dy * ss))
    ImageDraw.Draw(mask).rounded_rectangle(
        (P, P + off, P + W, P + H + off), radius=int(round(r * ss)), fill=alpha)
    mask = mask.filter(ImageFilter.GaussianBlur(blur * ss / 2.0))
    mask = mask.resize((w + pad * 2, h + pad * 2), Image.LANCZOS)
    if len(_AA_SHADOW_CACHE) > 300:
        _AA_SHADOW_CACHE.clear()
    _AA_SHADOW_CACHE[key] = mask
    return mask


def aa_card_photo(w, h, r, fill, outline=None, outline_w=1.0, shadow=None,
                  shadow_dy=3, shadow_blur=10, shadow_alpha=110, ss=2):
    """抗锯齿圆角卡片（可选柔和投影）。返回 (PhotoImage, pad)，pad 为四周留白（逻辑像素）。"""
    w = max(2, int(round(w)))
    h = max(2, int(round(h)))
    r = max(0.0, min(float(r), w / 2.0, h / 2.0))
    pad = int(math.ceil(shadow_blur * 1.5 + abs(shadow_dy) + 1)) if shadow else 0
    key = (w, h, round(r, 2), fill, outline or "", round(outline_w, 2),
           shadow or "", shadow_dy, shadow_blur, shadow_alpha if shadow else 0, ss)
    photo = _AA_CARD_CACHE.get(key)
    if photo is not None:
        return photo, pad
    if len(_AA_CARD_CACHE) > 600:
        _AA_CARD_CACHE.clear()
    W, H = w * ss, h * ss
    rad = int(round(r * ss))
    box = (0, 0, W - 1, H - 1)
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle(box, radius=rad, fill=255)
    af = m.resize((w, h), Image.LANCZOS)
    out = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    if shadow:
        smask = _aa_shadow_layer(w, h, r, shadow, shadow_dy, shadow_blur,
                                 pad, ss, shadow_alpha)
        sh = Image.new("RGBA", out.size, _hex_rgb(shadow) + (0,))
        sh.putalpha(smask)
        out = Image.alpha_composite(out, sh)
    base = Image.new("RGBA", (w, h), _hex_rgb(fill) + (0,))
    base.putalpha(af)
    if outline and outline_w > 0:
        me = Image.new("L", (W, H), 0)
        ImageDraw.Draw(me).rounded_rectangle(
            box, radius=rad, outline=255,
            width=max(1, int(round(outline_w * ss))))
        ae = me.resize((w, h), Image.LANCZOS)
        edge = Image.new("RGBA", (w, h), _hex_rgb(outline) + (0,))
        edge.putalpha(ae)
        base = Image.alpha_composite(base, edge)
    out.alpha_composite(base, (pad, pad))
    photo = ImageTk.PhotoImage(out)
    _AA_CARD_CACHE[key] = photo
    return photo, pad


class IconButton(tk.Canvas):
    """细线图标按钮，避免用一串文字当工具栏。"""

    def __init__(self, parent, kind, command, bg, fg, hover_bg,
                 hover_fg=None, size=28, accent=None, tip=""):
        super().__init__(parent, width=size, height=size, bg=bg,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.kind = kind
        self.command = command
        self.bg = bg
        self.fg = fg
        self.hover_bg = hover_bg
        self.hover_fg = hover_fg or fg
        self.size = size
        self.accent = accent or fg
        self.tip = tip
        self._tip = None
        self._tip_job = None
        self._anim_job = None
        self._cur_bg = bg
        self._cur_fg = fg
        self.bind("<Button-1>", lambda e: self.command())
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self._draw(self.fg, self.bg)

    def _draw(self, color, bg):
        self.configure(bg=bg)
        self.delete("all")
        s = self.size
        p = 6
        w = 2
        # 圆角底板：静默时与背景融为一体，悬停时浮出柔和圆角底
        if bg != self.bg:
            round_rect(self, 1, 1, s - 1, s - 1, 8, fill=bg, outline="")
        else:
            self.create_rectangle(1, 1, s - 2, s - 2, outline="", fill=bg)
        if self.kind == "plus":
            self.create_line(s / 2, p, s / 2, s - p, fill=color, width=w)
            self.create_line(p, s / 2, s - p, s / 2, fill=color, width=w)
        elif self.kind == "copy":
            self.create_rectangle(p + 3, p, s - p, s - p - 3,
                                  outline=color, width=w)
            self.create_rectangle(p, p + 4, s - p - 3, s - p,
                                  outline=color, width=w)
        elif self.kind == "trash":
            self.create_line(p, p + 4, s - p, p + 4, fill=color, width=w)
            self.create_line(s / 2 - 4, p + 1, s / 2 + 4, p + 1,
                             fill=color, width=w)
            self.create_line(p + 3, p + 4, p + 4, s - p,
                             fill=color, width=w)
            self.create_line(s - p - 3, p + 4, s - p - 4, s - p,
                             fill=color, width=w)
            self.create_line(p + 4, s - p, s - p - 4, s - p,
                             fill=color, width=w)
        elif self.kind == "folder":
            self.create_line(p, p + 4, p, s - p, s - p, s - p,
                             s - p, p + 8, fill=color, width=w)
            self.create_line(p, p + 4, s / 2 - 2, p + 4,
                             s / 2 + 1, p, s - p, p + 4, fill=color, width=w)
        elif self.kind == "open":
            self.create_line(p, p + 5, p, s - p, s - p, s - p,
                             fill=color, width=w)
            self.create_line(p, p + 5, s / 2 - 2, p + 5,
                             s / 2 + 2, p + 1, s - p, p + 5,
                             fill=color, width=w)
            self.create_line(s - p - 7, s - p - 9, s - p - 2, s - p - 9,
                             s - p - 2, s - p - 4, fill=color, width=w)
            self.create_line(s - p - 7, s - p - 9, s - p - 2, s - p - 4,
                             fill=color, width=w)
        elif self.kind == "save":
            self.create_rectangle(p, p, s - p, s - p,
                                  outline=color, width=w)
            self.create_rectangle(p + 3, p + 3, s - p - 4, s - p - 8,
                                  outline=color, width=1)
            self.create_rectangle(p + 4, s - p - 6, s - p - 4, s - p - 1,
                                  outline=color, width=1)
        elif self.kind == "min":
            self.create_line(p, s / 2, s - p, s / 2, fill=color, width=w)
        elif self.kind == "max":
            self.create_rectangle(p, p, s - p, s - p, outline=color, width=w)
        elif self.kind == "restore":
            self.create_rectangle(p + 3, p, s - p, s - p - 3,
                                  outline=color, width=w)
            self.create_rectangle(p, p + 3, s - p - 3, s - p,
                                  outline=color, width=w)
        elif self.kind == "close":
            self.create_line(p, p, s - p, s - p, fill=color, width=w)
            self.create_line(s - p, p, p, s - p, fill=color, width=w)

    def _enter(self, _e=None):
        self._animate(self.hover_fg, self.hover_bg)
        if self.tip:
            self._tip_job = self.after(350, self._show_tip)

    def _leave(self, _e=None):
        if self._tip_job:
            try:
                self.after_cancel(self._tip_job)
            except Exception:
                pass
            self._tip_job = None
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None
        self._animate(self.fg, self.bg)

    def _animate(self, fg, bg, step=0, steps=7):
        if self._anim_job:
            try:
                self.after_cancel(self._anim_job)
            except Exception:
                pass
            self._anim_job = None
        if step == 0:
            self._from_fg, self._from_bg = self._cur_fg, self._cur_bg
        t = step / steps
        e = 1 - (1 - t) ** 2
        c1 = self._mix(self._from_fg, fg, e)
        c2 = self._mix(self._from_bg, bg, e)
        self._cur_fg, self._cur_bg = c1, c2
        self._draw(c1, c2)
        if step < steps:
            self._anim_job = self.after(
                18, lambda: self._animate(fg, bg, step + 1, steps))

    @staticmethod
    def _mix(a, b, t):
        try:
            a = a.lstrip("#")
            b = b.lstrip("#")
            return "#%02x%02x%02x" % tuple(
                int(int(a[i:i + 2], 16) * (1 - t) +
                    int(b[i:i + 2], 16) * t) for i in (0, 2, 4))
        except Exception:
            return b

    def _show_tip(self):
        if self._tip is not None:
            return
        try:
            x = self.winfo_rootx() + 8
            y = self.winfo_rooty() + self.size + 4
            top = tk.Toplevel(self)
            top.overrideredirect(True)
            top.configure(bg="#1d1d24")
            tk.Label(top, text=self.tip, bg="#1d1d24", fg="#e9e9ee",
                     font=("Microsoft YaHei", 8), padx=8, pady=4).pack()
            top.geometry(f"+{x}+{y}")
            self._tip = top
        except Exception:
            pass


class SlimScrollbar(tk.Canvas):
    """自绘细滚动条：无箭头、无系统边框。"""

    def __init__(self, parent, command, bg, thumb, hover, width=9):
        super().__init__(parent, width=width, bg=bg,
                         highlightthickness=0, bd=0)
        self.command = command
        self.width = width
        self.bg = bg
        self.thumb = thumb
        self.hover = hover
        self._first = 0.0
        self._last = 1.0
        self._drag = None
        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<Button-1>", self._press)
        self.bind("<B1-Motion>", self._motion)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Enter>", lambda e: self._draw(self.hover))
        self.bind("<Leave>", lambda e: self._draw())

    def set(self, first, last):
        try:
            self._first = max(0.0, min(1.0, float(first)))
            self._last = max(0.0, min(1.0, float(last)))
        except (TypeError, ValueError):
            self._first, self._last = 0.0, 1.0
        self._draw()

    def _geom(self):
        h = max(1, self.winfo_height())
        y1 = int(self._first * h)
        y2 = max(y1 + 18, int(self._last * h))
        return h, y1, min(y2, h)

    def _draw(self, color=None):
        self.delete("all")
        h, y1, y2 = self._geom()
        if self._last - self._first >= 0.999:
            self.create_rectangle(2, 2, self.width - 2, h - 2,
                                  fill=self.bg, outline="")
            return
        self.create_rectangle(2, y1 + 1, self.width - 2, y2 - 1,
                              fill=color or self.thumb, outline="")
        self.create_rectangle(2, y1, self.width - 2, y1 + 6,
                              fill=color or self.thumb, outline="")
        self.create_rectangle(2, y2 - 6, self.width - 2, y2,
                              fill=color or self.thumb, outline="")

    def _press(self, event):
        h, y1, y2 = self._geom()
        if y1 <= event.y <= y2:
            self._drag = event.y - y1
        else:
            self.command("moveto", max(0.0, min(0.999, event.y / max(1, h))))
            self._drag = (y2 - y1) // 2

    def _motion(self, event):
        if self._drag is None:
            return
        h = max(1, self.winfo_height())
        frac = (event.y - self._drag) / h
        self.command("moveto", max(0.0, min(0.999, frac)))

    def _release(self, _event=None):
        self._drag = None


def flatten_on_bg(img, bg_rgb):
    """把 RGBA 图压到纯色背景上（导出时可选）。"""
    if img.mode == "RGB":
        return img
    bg = Image.new("RGB", img.size, tuple(bg_rgb))
    bg.paste(img, (0, 0), img)
    return bg


def sanitize_name(name):
    name = (name or "").strip()
    name = re.sub(r'[\\/:*?"<>|\r\n\t]', "_", name)
    name = name.strip(" .")
    return name


def ask_import_name(parent, folder, base):
    """导入外部 JSON 时，保证 workflows/blueprints 里名字不冲突。"""
    name = sanitize_name(base) or "导入"
    while True:
        if not (Path(folder) / f"{name}.json").exists():
            return name
        new = simpledialog.askstring(
            "重名", f"{name}.json 已经存在，换个名字：",
            initialvalue=f"{name}_2", parent=parent)
        if not new:
            return None
        name = sanitize_name(new) or name


def fmt_num(v, max_digits=4):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if abs(f - round(f)) < 1e-6:
        return str(int(round(f)))
    s = f"{f:.{max_digits}f}".rstrip("0").rstrip(".")
    return s if s else "0"


def _explorer_windows():
    """返回当前所有 Explorer 文件夹窗口 [(hwnd, title)]。"""
    if not sys.platform.startswith("win"):
        return []
    user32 = ctypes.windll.user32
    out = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(hwnd, _lp):
        try:
            cls = ctypes.create_unicode_buffer(128)
            user32.GetClassNameW(hwnd, cls, 128)
            if "CabinetWClass" not in cls.value:
                return True
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            out.append((hwnd, buf.value))
        except Exception:
            pass
        return True

    user32.EnumWindows(cb, 0)
    return out


def _bring_explorer_to_front(folder, before, timeout=2.0):
    """等待 Explorer 窗口出现并置前；成功返回 True。"""
    import time as _time
    user32 = ctypes.windll.user32
    name = Path(folder).name.lower()
    deadline = _time.time() + timeout
    while _time.time() < deadline:
        _time.sleep(0.15)
        for hwnd, title in _explorer_windows():
            fresh = hwnd not in before
            match = name and name in (title or "").lower()
            if fresh or match:
                try:
                    user32.ShowWindow(hwnd, 9)       # SW_RESTORE
                    user32.SetForegroundWindow(hwnd)  # bring to front
                except Exception:
                    pass
                return True
    return False


def open_in_file_manager(path):
    """用 Windows Explorer 打开目录/文件；强制新窗口并置前。"""
    path = Path(path)
    log = SCRIPT_DIR / "打开文件夹日志.txt"

    def write_log(msg):
        try:
            with open(log, "a", encoding="utf-8") as f:
                f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}\n")
        except Exception:
            pass

    try:
        if not path.exists():
            raise FileNotFoundError(f"路径不存在：{path}")
        path = path.resolve()
        write_log(f"打开：{path}  dir={path.is_dir()}")
        if sys.platform.startswith("win"):
            windir = Path(os.environ.get("WINDIR", r"C:\Windows"))
            explorer = windir / "explorer.exe"
            if not explorer.exists():
                explorer = Path("explorer.exe")
            if path.is_dir():
                before = {h for h, _t in _explorer_windows()}
                attempts = (
                    ("/separate,", [str(explorer), "/separate,", str(path)]),
                    ("/n,", [str(explorer), "/n,", str(path)]),
                    ("plain", [str(explorer), str(path)]),
                )
                for label, cmd in attempts:
                    try:
                        subprocess.Popen(
                            cmd, close_fds=True,
                            creationflags=getattr(
                                subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
                        write_log(f"Explorer {label} 已启动")
                    except Exception as exc:
                        write_log(f"Explorer {label} 失败：{exc}")
                        continue
                    if _bring_explorer_to_front(path, before, 1.6):
                        write_log("Explorer 窗口已置前")
                        return True
                write_log("Explorer 启动后没有找到窗口，尝试 ShellExecute")
            else:
                cmd = [str(explorer), "/select,", str(path)]
                subprocess.Popen(
                    cmd, close_fds=True,
                    creationflags=getattr(
                        subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
                write_log("Explorer /select 已启动")
                return True
            try:
                rc = ctypes.windll.shell32.ShellExecuteW(
                    None, "open", str(path), None, None, 1)
                write_log(f"ShellExecute 返回 {rc}")
                if int(rc) > 32:
                    return True
            except Exception as exc2:
                write_log(f"ShellExecute 失败：{exc2}")
            try:
                os.startfile(str(path))  # type: ignore[attr-defined]
                write_log("os.startfile 成功")
                return True
            except Exception as exc3:
                write_log(f"os.startfile 失败：{exc3}")
                raise exc3
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
            return True
        else:
            subprocess.Popen(["xdg-open", str(path)])
            return True
    except Exception as exc:
        write_log(f"最终失败：{exc!r}")
        messagebox.showerror(
            "打开失败",
            f"无法打开：\n{path}\n\n{exc}\n\n"
            f"详细日志：\n{log}",
            parent=None)
        return False


def load_rgba(path):
    with Image.open(path) as im:
        return im.convert("RGBA")


# ====================================================================
# 图像数据模型
# ====================================================================

class ImageItem:
    """流程里流动的一张图。

    - name       名字（蓝图 Result 命名 / 重命名会改它）
    - image      PIL.Image
    - part       skin / custom（来源标记）
    - px_scale   放大倍数（图片像素 = 逻辑像素 × px_scale）
    - result     来自蓝图的哪个 Result（打包用）
    """

    __slots__ = ("name", "image", "part", "px_scale", "result", "empty")

    def __init__(self, name, image, part="custom", px_scale=1, result="", empty=False):
        self.name = name
        self.image = image
        self.part = part
        self.px_scale = max(1, int(px_scale))
        self.result = result
        self.empty = bool(empty)

    @property
    def logic_w(self):
        return self.image.width / self.px_scale

    @property
    def logic_h(self):
        return self.image.height / self.px_scale

    def copy(self, name=None, result=None):
        return ImageItem(
            self.name if name is None else name,
            self.image,
            self.part,
            self.px_scale,
            self.result if result is None else result,
            self.empty,
        )

    def scaled(self, factor):
        factor = max(1, int(factor))
        item = self.copy()
        if self.empty:
            return item
        item.image = self.image.resize(
            (self.image.width * factor, self.image.height * factor),
            Image.NEAREST)
        item.px_scale = self.px_scale * factor
        return item

    def __repr__(self):
        return f"<ImageItem {self.name!r} {self.image.size}>"


class Payload:
    """一组 ImageItem（流程里“图像”端口传的就是它）。"""

    def __init__(self, items=None):
        self.items = list(items or [])

    def __len__(self):
        return len(self.items)

    def __iter__(self):
        return iter(self.items)

    def add(self, item):
        self.items.append(item)

    def extend(self, other):
        if isinstance(other, Payload):
            self.items.extend(other.items)
        else:
            self.items.extend(other)
        return self

    def is_empty(self):
        return not self.items

    def __repr__(self):
        return f"<Payload {[it.name for it in self.items]}>"


# ====================================================================
# 自动裁白 / 自动装箱
# ====================================================================

def make_delete_me_image():
    """空图最终占位：16×16 红色小 X。"""
    im = Image.new("RGBA", (DELETE_IMAGE_SIZE, DELETE_IMAGE_SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line((2, 2, DELETE_IMAGE_SIZE - 3, DELETE_IMAGE_SIZE - 3),
           fill=(229, 57, 53, 255), width=2)
    d.line((DELETE_IMAGE_SIZE - 3, 2, 2, DELETE_IMAGE_SIZE - 3),
           fill=(229, 57, 53, 255), width=2)
    return im


def make_empty_item(item):
    return ImageItem(
        DELETE_ITEM_NAME, make_delete_me_image(),
        getattr(item, "part", "custom"),
        getattr(item, "px_scale", 1),
        getattr(item, "result", ""), empty=True)


def _bg_rgb(bg):
    try:
        return tuple(int(v) for v in tuple(bg)[:3])
    except Exception:
        return (255, 255, 255)


def _non_bg_mask(image, bg):
    """返回 L 模式掩码：非背景色且不透明的像素为 255。"""
    im = image.convert("RGBA")
    rgb = _bg_rgb(bg)
    diff = ImageChops.difference(
        im.convert("RGB"), Image.new("RGB", im.size, rgb))
    r, g, b = diff.split()
    diffmax = ImageChops.lighter(ImageChops.lighter(r, g), b)
    mask = diffmax.point(lambda v: 255 if v else 0)
    alpha = im.getchannel("A").point(lambda v: 255 if v else 0)
    return ImageChops.multiply(mask, alpha), im


def auto_trim_image(im, bg):
    """裁掉四边背景色；全背景返回 None。"""
    mask, rgba = _non_bg_mask(im, bg)
    bbox = mask.getbbox()
    if bbox is None:
        return None
    if bbox == (0, 0, rgba.width, rgba.height):
        return rgba.copy()
    return rgba.crop(bbox)


class PackingCancelled(Exception):
    """Raised inside a long autopack when the user stops the flow."""


class _PackTimeout(Exception):
    """Internal: autopack used its time budget and should return its best."""


def _components_of_mask(mask, diag=False, cancel=None):
    """返回每个四/八连通块的 bbox 和标签数组。"""
    w, h = mask.size
    raw = mask.tobytes()
    n = w * h
    labels = array("i", [-1]) * n
    offsets = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    if diag:
        offsets += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    comps = []
    for start in range(n):
        if cancel is not None and (start & 0xFFF) == 0 and cancel():
            raise PackingCancelled()
        if not raw[start] or labels[start] != -1:
            continue
        cid = len(comps)
        labels[start] = cid
        q = deque([start])
        visited = 0
        minx = maxx = start % w
        miny = maxy = start // w
        while q:
            pos = q.popleft()
            visited += 1
            if cancel is not None and (visited & 0xFFF) == 0 and cancel():
                raise PackingCancelled()
            px, py = pos % w, pos // w
            if px < minx: minx = px
            elif px > maxx: maxx = px
            if py < miny: miny = py
            elif py > maxy: maxy = py
            for dx, dy in offsets:
                nx, ny = px + dx, py + dy
                if nx < 0 or ny < 0 or nx >= w or ny >= h:
                    continue
                ni = ny * w + nx
                if raw[ni] and labels[ni] == -1:
                    labels[ni] = cid
                    q.append(ni)
        comps.append({"id": cid, "bbox": (minx, miny, maxx + 1, maxy + 1)})
    return labels, comps


def _extract_component(im, labels, comp, width):
    x0, y0, x1, y1 = comp["bbox"]
    bw, bh = x1 - x0, y1 - y0
    crop = im.crop((x0, y0, x1, y1)).convert("RGBA")
    bits = bytearray(bw * bh)
    cid = comp["id"]
    for yy in range(bh):
        row = (y0 + yy) * width + x0
        for xx in range(bw):
            if labels[row + xx] == cid:
                bits[yy * bw + xx] = 255
    m = Image.frombytes("L", (bw, bh), bytes(bits))
    patch = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    patch.paste(crop, (0, 0), m)
    return patch


def _prune_free(rects):
    rects = [r for r in rects if r[2] > 0 and r[3] > 0]
    out = []
    for i, r in enumerate(rects):
        if any(i != j and r[0] >= f[0] and r[1] >= f[1]
               and r[0] + r[2] <= f[0] + f[2]
               and r[1] + r[3] <= f[1] + f[3]
               for j, f in enumerate(rects)):
            continue
        if r not in out:
            out.append(r)
    return out


def _maxrects_try(sizes, order, bin_w, bin_h, gap):
    free = [(0, 0, bin_w, bin_h)]
    placed = [None] * len(sizes)
    for idx in order:
        bw, bh = sizes[idx]
        iw, ih = bw + gap, bh + gap
        best = None
        best_score = None
        for f in free:
            fx, fy, fw, fh = f
            if iw <= fw and ih <= fh:
                score = (min(fw - iw, fh - ih), max(fw - iw, fh - ih))
                if best is None or score < best_score:
                    best = f
                    best_score = score
        if best is None:
            return None
        fx, fy, fw, fh = best
        placed[idx] = (fx, fy)
        ux, uy, uw, uh = fx, fy, iw, ih
        new = []
        for r in free:
            rx, ry, rw, rh = r
            if ux >= rx + rw or ux + uw <= rx or uy >= ry + rh or uy + uh <= ry:
                new.append(r)
                continue
            if ux > rx:
                new.append((rx, ry, ux - rx, rh))
            if ux + uw < rx + rw:
                new.append((ux + uw, ry, rx + rw - (ux + uw), rh))
            if uy > ry:
                new.append((rx, ry, rw, uy - ry))
            if uy + uh < ry + rh:
                new.append((rx, uy + uh, rw, ry + rh - (uy + uh)))
        free = _prune_free(new)
        if not free and idx != order[-1]:
            return None
    return placed


def _best_pack(sizes, bin_w, bin_h, gap):
    n = len(sizes)
    orders = []
    for key in (
        lambda i: (-sizes[i][1], -sizes[i][0], i),
        lambda i: (-sizes[i][0], -sizes[i][1], i),
        lambda i: (-(sizes[i][0] * sizes[i][1]), -max(sizes[i]), i),
        lambda i: (-max(sizes[i]), -sizes[i][1], i),
    ):
        order = sorted(range(n), key=key)
        if order not in orders:
            orders.append(order)
    best = None
    best_score = None
    for order in orders:
        # leave room for the trailing gap, then clamp the canvas to the
        # actual occupied rectangle; used dimensions must stay <= original
        placed = _maxrects_try(sizes, order, bin_w + gap, bin_h + gap, gap)
        if placed is None:
            continue
        used_w = max(placed[i][0] + sizes[i][0] for i in range(n))
        used_h = max(placed[i][1] + sizes[i][1] for i in range(n))
        if used_w > bin_w or used_h > bin_h:
            continue
        score = (used_w * used_h, max(used_w, used_h), used_w)
        if best is None or score < best_score:
            best = (placed, used_w, used_h)
            best_score = score
    return best


def auto_pack_image(im, bg, gap=4, diag=False, cancel=None, time_budget=0.8):
    """按真实像素排布，不旋转；大图按时间预算尽早返回一个可行结果。

    cancel 在长时间扫描中会被反复检查；用户按下「停止流程」后抛出
    PackingCancelled，由 FlowRunner 结束当前任务，而不是等扫描跑完。
    """
    def _cancelled():
        return cancel is not None and bool(cancel())

    rgba = im.convert("RGBA")
    mask, rgba = _non_bg_mask(rgba, bg)
    if mask.getbbox() is None:
        return None
    if _cancelled():
        raise PackingCancelled()
    labels, comps = _components_of_mask(mask, diag=diag, cancel=cancel)
    if not comps:
        return None
    gap = max(0, int(gap or 0))
    W, H = rgba.size

    shapes = []
    for comp in comps:
        if _cancelled():
            raise PackingCancelled()
        x0, y0, x1, y1 = comp["bbox"]
        bw, bh = x1 - x0, y1 - y0
        rows = []
        drows = []
        cid = comp["id"]
        for yy in range(bh):
            row = 0
            base = (y0 + yy) * W + x0
            for xx in range(bw):
                if labels[base + xx] == cid:
                    row |= 1 << xx
            rows.append(row)
            d = row
            for dd in range(1, gap + 1):
                d |= (row << dd) | (row >> dd)
            drows.append(d)
        shapes.append({"rows": rows, "drows": drows, "w": bw, "h": bh,
                       "area": sum(r.bit_count() for r in rows)})

    n = len(shapes)
    sizes = [(sh["w"], sh["h"]) for sh in shapes]

    def shelf_candidate():
        """Linear-time fallback: shelves sorted by height, wide enough to fit."""
        order = sorted(range(n), key=lambda i: (-sizes[i][1], -sizes[i][0], i))
        placed = [None] * n
        x = y = row_h = 0
        for idx in order:
            sw, shh = sizes[idx]
            if sw > W or shh > H:
                return None
            if x and x + sw > W:
                x = 0
                y += row_h + gap
                row_h = 0
            if x + sw > W or y + shh > H:
                return None
            placed[idx] = (x, y)
            x += sw + gap
            row_h = max(row_h, shh)
        used_w = max(x + sizes[i][0] for i, (x, y) in enumerate(placed))
        used_h = max(y + sizes[i][1] for i, (x, y) in enumerate(placed))
        return (used_w * used_h, max(used_w, used_h), used_w,
                [(i, x, y) for i, (x, y) in enumerate(placed)])

    # A quick rectangle candidate gives large inputs a good result immediately.
    best = shelf_candidate()
    if n <= 64:
        fast = _best_pack(sizes, W, H, gap)
        if fast is not None:
            placed, fw, fh = fast
            cand = (fw * fh, max(fw, fh), fw,
                    [(i, x, y) for i, (x, y) in enumerate(placed)
                     if x is not None])
            if best is None or cand[:3] < best[:3]:
                best = cand

    deadline = time.monotonic() + max(0.05, float(time_budget or 0.0))

    def try_order(order, bin_w):
        occ = [0] * H
        occ_exp = [0] * H
        positions = []
        for idx in order:
            if _cancelled():
                raise PackingCancelled()
            if time.monotonic() > deadline:
                raise _PackTimeout()
            sh = shapes[idx]
            sw, shh = sh["w"], sh["h"]
            if sw > bin_w or shh > H:
                return None
            found = None
            for yy in range(H - shh + 1):
                if (yy & 7) == 0:
                    if _cancelled():
                        raise PackingCancelled()
                    if time.monotonic() > deadline:
                        raise _PackTimeout()
                for xx in range(bin_w - sw + 1):
                    ok = True
                    for j, row in enumerate(sh["rows"]):
                        if occ[yy + j] & (row << xx):
                            ok = False
                            break
                        if not ok:
                            break
                        if occ_exp[yy + j] & (row << xx):
                            ok = False
                            break
                        for dy in range(-gap, gap + 1):
                            ry = yy + j + dy
                            if 0 <= ry < H and occ[ry] & (sh["drows"][j] << xx):
                                ok = False
                                break
                        if not ok:
                            break
                    if ok:
                        found = (xx, yy)
                        break
                if found:
                    break
            if found is None:
                return None
            xx, yy = found
            positions.append((idx, xx, yy))
            for j, row in enumerate(sh["rows"]):
                occ[yy + j] |= row << xx
                for dy in range(-gap, gap + 1):
                    ry = yy + j + dy
                    if 0 <= ry < H:
                        occ_exp[ry] |= sh["drows"][j] << xx
        used_w = max(x + shapes[idx]["w"] for idx, x, y in positions)
        used_h = max(y + shapes[idx]["h"] for idx, x, y in positions)
        return (used_w * used_h, max(used_w, used_h), used_w, positions)

    import random
    rng = random.Random(12345)
    keys = [
        lambda i: (-shapes[i]["area"], -shapes[i]["h"], -shapes[i]["w"], i),
        lambda i: (-shapes[i]["h"], -shapes[i]["w"], -shapes[i]["area"], i),
        lambda i: (-shapes[i]["w"], -shapes[i]["h"], -shapes[i]["area"], i),
        lambda i: (-max(shapes[i]["w"], shapes[i]["h"]), -shapes[i]["area"], i),
    ]
    orders = []
    for key in keys:
        o = sorted(range(n), key=key)
        if o not in orders:
            orders.append(o)
    for _ in range(12):
        o = list(range(n))
        rng.shuffle(o)
        if o not in orders:
            orders.append(o)

    max_w = max(sh["w"] for sh in shapes)
    timed_out = False
    poly_best = None
    for bin_w in range(max_w, W + 1):
        if _cancelled():
            raise PackingCancelled()
        if time.monotonic() > deadline:
            timed_out = True
            break
        # Keep the original narrow-first search behaviour: after the polygon
        # search has a result, wider bins rarely improve on it and are costly.
        if poly_best is not None and bin_w * H >= poly_best[0]:
            continue
        for order in orders:
            try:
                res = try_order(order, bin_w)
            except _PackTimeout:
                timed_out = True
                break
            if res is None:
                continue
            key = res[:3]
            if poly_best is None or key < poly_best[:3]:
                poly_best = res
        if timed_out:
            break
    if poly_best is not None and (best is None or poly_best[:3] < best[:3]):
        best = poly_best

    if best is None:
        return rgba.copy()
    used_area, _mx, _mw, positions = best
    if used_area >= W * H:
        return rgba.copy()
    out_h = max(y + shapes[idx]["h"] for idx, x, y in positions)
    if _cancelled():
        raise PackingCancelled()
    out = Image.new("RGBA", (best[2], out_h),
                    _bg_rgb(bg) + (255,))
    for idx, x, y in positions:
        if _cancelled():
            raise PackingCancelled()
        comp = comps[idx]
        patch = _extract_component(rgba, labels, comp, W)
        out.alpha_composite(patch, (x, y))
    return out

def build_source_payload(skin_path):
    """整张皮肤原图作为唯一输入（不再预先拆分）。"""
    img = load_rgba(skin_path)
    scale = max(1, img.width // 64)
    return Payload([ImageItem(Path(skin_path).stem, img, "skin", scale)])


def logical_size(item):
    return int(round(item.logic_w)), int(round(item.logic_h))


def default_image_name(item, skin, index=1):
    """没有模板命名时的兜底：皮肤名_宽x高。"""
    w, h = logical_size(item)
    base = sanitize_name(item.name)
    if not base or base in ("1", "2", "eye") or item.part == "skin":
        base = sanitize_name(skin) or "image"
    return f"{base}_{w}x{h}"

# ====================================================================
# 命名模板引擎：{L*2}{"cm"}{_}{W*2}{"cm"}
# ====================================================================

class TemplateError(Exception):
    pass


VAR_HELP = (
    ("L", "结果图横向像素（画布宽）"),
    ("W", "结果图纵向像素（画布高）"),
    ("Time", "时间，例如 202610310303"),
    ("Text", "字符输入的文本"),
    ("Skin", "皮肤文件名"),
    ("Canvas", "画布名字"),
    ("Result", "Result 名字"),
    ("Index", "序号，从 1 开始"),
    ("Name", "图像 / 画布名字"),
)

_VAR_ALIASES = {
    "长": "L", "宽": "W", "时间": "Time", "名字": "Name", "名称": "Name",
    "文字": "Text", "皮肤": "Skin", "画布": "Canvas", "序号": "Index",
    "name": "Name", "text": "Text", "skin": "Skin", "time": "Time",
    "canvas": "Canvas", "index": "Index", "result": "Result",
    "px_l": "L", "px_w": "W",
}

_NUM_RE = re.compile(r"\d+(?:\.\d+)?")
_NAME_RE = re.compile(r"[A-Za-z_\u4e00-\u9fff][A-Za-z0-9_\u4e00-\u9fff]*")
# 支持英文引号，也支持中文弯引号（方便直接粘贴示例）
_QUOTE_PAIRS = {'"': '"', "'": "'", "“": "”", "‘": "’"}


def _num(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return v
    text = str(v).strip()
    try:
        return float(text)
    except ValueError:
        raise TemplateError(f"“{v}”不是数字")


def format_value(v):
    if isinstance(v, bool):
        return "是" if v else "否"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if abs(v - round(v)) < 1e-9:
            return str(int(round(v)))
        return f"{v:.4f}".rstrip("0").rstrip(".")
    return str(v)


def _op_add(a, b):
    if isinstance(a, str) or isinstance(b, str):
        return format_value(a) + format_value(b)
    return _num(a) + _num(b)


def _op_sub(a, b):
    return _num(a) - _num(b)


def _op_mul(a, b):
    return _num(a) * _num(b)


def _op_div(a, b):
    b = _num(b)
    if b == 0:
        raise TemplateError("除以 0")
    return _num(a) / b


def _op_mod(a, b):
    b = _num(b)
    if b == 0:
        raise TemplateError("对 0 取余")
    return _num(a) % b


def _f_round(args):
    if not args:
        raise TemplateError("round 需要参数")
    digits = int(_num(args[1])) if len(args) > 1 else 0
    return round(_num(args[0]), digits)


def _f_int(args):
    if not args:
        raise TemplateError("int 需要参数")
    return int(_num(args[0]))


def _f_str(args):
    if not args:
        raise TemplateError("str 需要参数")
    return format_value(args[0])


_FUNCS = {
    "round": (_f_round, (1, 2)),
    "int": (_f_int, (1,)),
    "str": (_f_str, (1,)),
    "abs": (lambda a: abs(_num(a[0])), (1,)),
    "floor": (lambda a: math.floor(_num(a[0])), (1,)),
    "ceil": (lambda a: math.ceil(_num(a[0])), (1,)),
    "upper": (lambda a: str(a[0]).upper(), (1,)),
    "lower": (lambda a: str(a[0]).lower(), (1,)),
    "max": (lambda a: max(_num(x) for x in a), (1, 9)),
    "min": (lambda a: min(_num(x) for x in a), (1, 9)),
}


def _call_func(name, args):
    entry = _FUNCS.get(name)
    if entry is None:
        raise TemplateError(f"未知函数：{name}")
    fn, (lo, hi) = entry
    if len(args) < lo or len(args) > hi:
        raise TemplateError(f"{name} 的参数个数不对")
    try:
        return fn(args)
    except TemplateError:
        raise
    except Exception as exc:
        raise TemplateError(f"{name} 计算失败：{exc}") from exc


class _ExprParser:
    def __init__(self, text, variables):
        self.text = text
        self.pos = 0
        self.variables = variables

    def error(self, msg):
        raise TemplateError(f"{msg}（表达式：{self.text.strip()}）")

    def peek(self):
        return self.text[self.pos] if self.pos < len(self.text) else ""

    def ws(self):
        while self.pos < len(self.text) and self.text[self.pos].isspace():
            self.pos += 1

    def parse(self):
        self.ws()
        if self.pos >= len(self.text):
            return ""
        value = self.expr()
        self.ws()
        if self.pos < len(self.text):
            self.error(f"多余的字符：{self.text[self.pos:]}")
        return value

    def expr(self):
        value = self.term()
        while True:
            self.ws()
            ch = self.peek()
            if ch == "+":
                self.pos += 1
                value = _op_add(value, self.term())
            elif ch == "-":
                self.pos += 1
                value = _op_sub(value, self.term())
            else:
                return value

    def term(self):
        value = self.unary()
        while True:
            self.ws()
            ch = self.peek()
            if ch == "*":
                self.pos += 1
                value = _op_mul(value, self.unary())
            elif ch == "/":
                self.pos += 1
                value = _op_div(value, self.unary())
            elif ch == "%":
                self.pos += 1
                value = _op_mod(value, self.unary())
            else:
                return value

    def unary(self):
        self.ws()
        ch = self.peek()
        if ch == "-":
            self.pos += 1
            return -_num(self.unary())
        if ch == "+":
            self.pos += 1
            return self.unary()
        return self.atom()

    def atom(self):
        self.ws()
        text = self.text
        i = self.pos
        if i >= len(text):
            self.error("表达式不完整")
        ch = text[i]

        if ch in _QUOTE_PAIRS:
            end_ch = _QUOTE_PAIRS[ch]
            end = text.find(end_ch, i + 1)
            if end < 0:
                self.error("字符串没有闭合")
            self.pos = end + 1
            return text[i + 1:end]

        if ch.isdigit() or (ch == "." and i + 1 < len(text) and text[i + 1].isdigit()):
            m = _NUM_RE.match(text, i)
            self.pos = m.end()
            raw = m.group(0)
            return float(raw) if "." in raw else int(raw)

        if ch == "(":
            self.pos += 1
            value = self.expr()
            self.ws()
            if self.peek() != ")":
                self.error("缺少右括号")
            self.pos += 1
            return value

        m = _NAME_RE.match(text, i)
        if not m:
            self.error(f"看不懂的字符：{ch}")
        name = m.group(0)
        self.pos = m.end()
        self.ws()
        if self.peek() == "(":
            self.pos += 1
            args = []
            self.ws()
            if self.peek() == ")":
                self.pos += 1
            else:
                while True:
                    args.append(self.expr())
                    self.ws()
                    c = self.peek()
                    if c == ",":
                        self.pos += 1
                        continue
                    if c == ")":
                        self.pos += 1
                        break
                    self.error("函数参数缺少逗号或右括号")
            return _call_func(name, args)

        if name in self.variables:
            return self.variables[name]
        alias = _VAR_ALIASES.get(name)
        if alias and alias in self.variables:
            return self.variables[alias]
        raise TemplateError(f"未知变量：{name}")


def eval_expression(expr, variables):
    s = expr.strip()
    if not s:
        return ""
    # {_} / {-} 这种纯符号块当字面量，其它未知名字按变量报错
    if re.fullmatch(r"[_\-.#/\\]+", s):
        return s
    return _ExprParser(s, variables).parse()


def render_template(template, variables):
    template = "" if template is None else str(template)
    out = []
    i = 0
    n = len(template)
    while i < n:
        ch = template[i]
        if ch == "{":
            j = template.find("}", i + 1)
            if j < 0:
                raise TemplateError(f"大括号没有闭合：{template[i:]}")
            value = eval_expression(template[i + 1:j], variables)
            out.append(format_value(value))
            i = j + 1
        else:
            j = template.find("{", i)
            if j < 0:
                j = n
            out.append(template[i:j])
            i = j
    return "".join(out)


def item_variables(item, text, ctx, index=1):
    """重命名 / 导出 里一张图能用的变量（像素）。"""
    now = ctx.get("now") or datetime.now()
    w, h = logical_size(item)
    return {
        "L": w,
        "W": h,
        "Time": now.strftime("%Y%m%d%H%M"),
        "Date": now.strftime("%Y%m%d"),
        "Name": item.name,
        "Text": text or "",
        "Skin": ctx.get("skin", ""),
        "Part": item.part,
        "Index": index,
        "Result": item.result or "",
        "Canvas": item.name,
    }


def result_variables(canvas, result, text, ctx, index=1):
    """Result 命名能用的变量：L / W 是画布（结果图）像素。"""
    now = ctx.get("now") or datetime.now()
    return {
        "L": int(canvas.width),
        "W": int(canvas.height),
        "Time": now.strftime("%Y%m%d%H%M"),
        "Date": now.strftime("%Y%m%d"),
        "Name": canvas.name,
        "Canvas": canvas.name,
        "Text": text or "",
        "Skin": ctx.get("skin", ""),
        "Index": index,
        "Result": result.name,
    }


def template_sample_vars(text="示例"):
    """蓝图编辑器里的示例预览用。"""
    now = datetime.now()
    return {
        "L": 64, "W": 64,
        "Time": now.strftime("%Y%m%d%H%M"),
        "Date": now.strftime("%Y%m%d"),
        "Name": "画布 1", "Canvas": "画布 1", "Text": text,
        "Skin": "皮肤", "Index": 1, "Result": "result1",
    }


# ====================================================================
# 蓝图数据模型（v2）
#   输入：一张示例图（只在设计时当参照）
#   选区：在示例图上拉的矩形 (x, y, w, h)
#   画布：固定尺寸，映射 = 某个选区 + 画布坐标，按列表顺序叠放
#   Result：命名模板，一个 Result 只接一个画布
# ====================================================================

BP_VERSION = 2
DEFAULT_CANVAS_W = 64
DEFAULT_CANVAS_H = 64
DEFAULT_RESULT_TEMPLATE = '{Skin}{"_"}{L}{"x"}{W}'

DEFAULT_BLUEPRINT_JSON = r'''{
  "version": 2,
  "name": "基础",
  "ref_image": "基础_ref.png",
  "image_w": 64,
  "image_h": 64,
  "next_id": 9,
  "next_sel": 9,
  "next_map": 13,
  "next_rect": 4,
  "selections": [
    {
      "id": 1,
      "name": "11",
      "x": 0,
      "y": 8,
      "w": 24,
      "h": 8
    },
    {
      "id": 2,
      "name": "12",
      "x": 8,
      "y": 0,
      "w": 16,
      "h": 8
    },
    {
      "id": 3,
      "name": "13",
      "x": 24,
      "y": 8,
      "w": 8,
      "h": 8
    },
    {
      "id": 4,
      "name": "21",
      "x": 32,
      "y": 8,
      "w": 24,
      "h": 8
    },
    {
      "id": 5,
      "name": "23",
      "x": 56,
      "y": 8,
      "w": 8,
      "h": 8
    },
    {
      "id": 6,
      "name": "22",
      "x": 40,
      "y": 0,
      "w": 16,
      "h": 8
    },
    {
      "id": 7,
      "name": "选区7",
      "x": 9,
      "y": 13,
      "w": 2,
      "h": 2
    },
    {
      "id": 8,
      "name": "选区8",
      "x": 13,
      "y": 13,
      "w": 2,
      "h": 2
    }
  ],
  "nodes": [
    {
      "id": 1,
      "kind": "input",
      "name": "示例皮肤",
      "x": -48,
      "y": 300
    },
    {
      "id": 2,
      "kind": "canvas",
      "name": "画布 1",
      "x": 316.0,
      "y": 108.0,
      "width": 24,
      "height": 16,
      "mappings": [
        {
          "id": 1,
          "kind": "selection",
          "ref_id": 1,
          "x": 0,
          "y": 8
        },
        {
          "id": 2,
          "kind": "selection",
          "ref_id": 2,
          "x": 8,
          "y": 0
        },
        {
          "id": 3,
          "kind": "selection",
          "ref_id": 3,
          "x": 0,
          "y": 0
        },
        {
          "id": 4,
          "kind": "rect",
          "ref_id": 1,
          "x": 9,
          "y": 13
        },
        {
          "id": 8,
          "kind": "rect",
          "ref_id": 2,
          "x": 13,
          "y": 13
        },
        {
          "id": 10,
          "kind": "rect",
          "ref_id": 3,
          "x": 17,
          "y": 1
        }
      ]
    },
    {
      "id": 3,
      "kind": "result",
      "name": "result1",
      "x": 704,
      "y": 116,
      "template": ""
    },
    {
      "id": 4,
      "kind": "canvas",
      "name": "画布 2",
      "x": 312.0,
      "y": 268.0,
      "width": 24,
      "height": 16,
      "mappings": [
        {
          "id": 5,
          "kind": "selection",
          "ref_id": 4,
          "x": 0,
          "y": 8
        },
        {
          "id": 6,
          "kind": "selection",
          "ref_id": 5,
          "x": 0,
          "y": 0
        },
        {
          "id": 7,
          "kind": "selection",
          "ref_id": 6,
          "x": 8,
          "y": 0
        }
      ]
    },
    {
      "id": 5,
      "kind": "rect",
      "name": "矩形 1",
      "x": -52,
      "y": 132,
      "rects": [
        {
          "id": 1,
          "name": "矩形1",
          "w": 2,
          "h": 2,
          "color": "#ffffff"
        },
        {
          "id": 2,
          "name": "矩形2",
          "w": 2,
          "h": 2,
          "color": "#ffffff"
        },
        {
          "id": 3,
          "name": "矩形3",
          "w": 6,
          "h": 6,
          "color": "#ffffff"
        }
      ]
    },
    {
      "id": 6,
      "kind": "result",
      "name": "result2",
      "x": 704,
      "y": 276,
      "template": ""
    },
    {
      "id": 7,
      "kind": "canvas",
      "name": "画布 3",
      "x": 316,
      "y": 432,
      "width": 8,
      "height": 2,
      "mappings": [
        {
          "id": 11,
          "kind": "selection",
          "ref_id": 7,
          "x": 1,
          "y": 0
        },
        {
          "id": 12,
          "kind": "selection",
          "ref_id": 8,
          "x": 5,
          "y": 0
        }
      ]
    },
    {
      "id": 8,
      "kind": "result",
      "name": "result3",
      "x": 708,
      "y": 440,
      "template": ""
    }
  ],
  "edges": [
    [
      1,
      2
    ],
    [
      2,
      3
    ],
    [
      1,
      4
    ],
    [
      5,
      2
    ],
    [
      4,
      6
    ],
    [
      1,
      7
    ],
    [
      7,
      8
    ]
  ]
}'''

DEFAULT_WORKFLOW_JSON = r'''{
  "name": "默认流程",
  "next_id": 15,
  "nodes": [
    {
      "id": 1,
      "type": "source",
      "x": -48,
      "y": 84,
      "params": {
        "path": ""
      },
      "skip": false
    },
    {
      "id": 2,
      "type": "pause",
      "x": 256,
      "y": 48,
      "params": {
        "mode": "询问",
        "message": "输入这次结果的名字（可留空）",
        "default": "",
        "open_folder": false
      },
      "skip": false
    },
    {
      "id": 3,
      "type": "blueprint",
      "x": 584,
      "y": 48,
      "params": {
        "name": "基础"
      },
      "skip": false
    },
    {
      "id": 4,
      "type": "export",
      "x": 2176,
      "y": 84,
      "params": {
        "dir": "",
        "pattern": "",
        "overwrite": false
      },
      "skip": false
    },
    {
      "id": 6,
      "type": "rename",
      "x": 1496,
      "y": -72,
      "params": {
        "pattern": "{Text}{“_90cm_60cm_一层”}",
        "indexed": true
      },
      "skip": false
    },
    {
      "id": 7,
      "type": "rename",
      "x": 1508,
      "y": 60,
      "params": {
        "pattern": "{Text}{“_”}{L*4.125}{\"cm_\"}{W*4.125}{\"cm_二层\"}",
        "indexed": true
      },
      "skip": false
    },
    {
      "id": 9,
      "type": "pause",
      "x": 880,
      "y": 56,
      "params": {
        "mode": "提示",
        "message": "请改进二层皮肤",
        "default": "",
        "open_folder": true
      },
      "skip": false
    },
    {
      "id": 10,
      "type": "upscale",
      "x": 1840,
      "y": 152,
      "params": {
        "factor": 64
      },
      "skip": false
    },
    {
      "id": 11,
      "type": "break",
      "x": 1164,
      "y": 52,
      "params": {
        "count": 3
      },
      "skip": false
    },
    {
      "id": 13,
      "type": "rename",
      "x": 1508,
      "y": 192,
      "params": {
        "pattern": "{Text}{\"_eyes\"}",
        "indexed": true
      },
      "skip": false
    },
    {
      "id": 14,
      "type": "make",
      "x": 1836,
      "y": 0,
      "params": {
        "count": 3
      },
      "skip": false
    }
  ],
  "edges": [
    [
      1,
      "image",
      2,
      "image"
    ],
    [
      2,
      "image",
      3,
      "image"
    ],
    [
      2,
      "answer",
      3,
      "text"
    ],
    [
      2,
      "answer",
      6,
      "text"
    ],
    [
      2,
      "answer",
      7,
      "text"
    ],
    [
      2,
      "answer",
      4,
      "text"
    ],
    [
      3,
      "group",
      9,
      "image"
    ],
    [
      10,
      "image",
      4,
      "image"
    ],
    [
      9,
      "image",
      11,
      "group"
    ],
    [
      11,
      "out1",
      6,
      "image"
    ],
    [
      11,
      "out2",
      7,
      "image"
    ],
    [
      11,
      "out3",
      13,
      "image"
    ],
    [
      2,
      "answer",
      13,
      "text"
    ],
    [
      6,
      "image",
      14,
      "in1"
    ],
    [
      7,
      "image",
      14,
      "in2"
    ],
    [
      13,
      "image",
      14,
      "in3"
    ],
    [
      14,
      "group",
      10,
      "image"
    ]
  ]
}'''

DEFAULT_BLUEPRINT_REF_B64 = "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAOAUlEQVR4nO1ba6xcVRX+9uOcOTNz751WikgMmugPSAPSgoC0ieEf/CSBVuQhVkGtqRGVP0aNBTUm8EOR0IoYMEEo0BCkESJI8REqFSqQ/gDfGjVKQwpt770zcx57L7PWPmfuzH1Dp2EKrGTnvPbZZ6+1117vo7AEfPy888mgDVLlDdJy8OW1cw6tVguHpyYR2Rq8I9RqNTgoFMZgx+5fVW+OJOilOtAC95VS0qIownSnjTiOA1GMkdZpd2CiCKMOdqkOShMUGRDcwMqDSLiCL+99+GGg0wGSBmBrQKcNaIurr70Gow5qqQ6XrT+PIpfDUVG+YHpEYALs+NlDgNFAox4Yim+mKaAMoAhqxUnquOYAGN7oggu888z70Iww32bUkpj5IjTngoyI+CWmRTge31tAhQUkInjvGH8Y3v+6XFgFeA1oXnzyIjS8qgQlE2a0QS/ZQxloXv4SmBDOFSBPMwSojkIML4hzW0iAjhLo227bMLZYBwVGpkSyBAdC7gs5wntoJoYjGA9o5xF5D+shx1EHdeVHP7zoQikfpH8FpE3vHp8fLfz0t/vUiMgAP7ArmNWr/S9PyUMrjSLryn1rrBCCicCqvwItUjMYTDwGOQ+nj44TLlpzBum+ZSKtoIzGo/teUEOUAXrgUimCRgGLLKy6ieRo4wTWKthIo3CZ9GXhX7XcOWnO5fCeVaeHdgTtnTTLneaBjWefRtz671267my5XlEzGEtqvTYexxgrNdGl684ZeGfjujNp4/oz6HVxgOpbaV61ihye1zPrImofwJ2/eRZIakCWibHzqfPPQNJoIY9Y/8+FylYQ+VB+oze2YyNKY2BZ5yGIJo8rPnKmKBewYC0XSPMZeVx+7hryVOCS9efQg3uelS9GbK/IC/OPyccH/vBHtaAW8J5Xr4C2EQ5NpXLv4b9N4YTT1iJrd5EVHqs+eDp2/b0jz7rtdq/1A7k8NCrgfQ5XFNKYa3zBrQuXp7h83Zo5VPjY+rPIJEmwPRhdpXHf759TxJpFeTnne0xk7hO7AhvXrZVxPKw0hkvXryVuCxH5kvVrSQf97nstTVPcu2sX7rrvfsRRArQP48///g92PvaL3osP7X4cL/3zH/Js2kOe7XziibDSbCswu1e2gPconEOWZchzJoSTreG8D7YFG1dzwGPHnhcUG5XcGGG+u3PvcyotRUwgQjjfsfd5ttj7IHzbeo9o/h0nELO24kn1Q9rNgZx1WIwHH/k5PCnoE1oYP1Tr9WmOxTjxxBNx51MvBquPt4WjWVwQEJvN5Y6vZSuw0AAoasyZ2P17gnAT9TtLzO3aE4ghY/FZeXXf08/PsHW5BQplFzV0SHmoi8/9EMt3oRqLPRs3kBYejWQcO3c9hCz97yJDAPH4CbjsogsR6widIwfnPK8msxD078c3A9TsG9d++mvkkAj1oLvYv+8RQLfhWdcpg/17F1c9WzbfRIc7OZK6RppNizbJnUKu2GfQiJnljUOaFMg1uxoJjNeInIfxXdx9x3cWHf/qq75KdbsSrpjE9h/cCKNyQGdQE2NqKL5AjhXIVAO5ttBqCpmJEaELTRqqDIYsBgc7ClNFDU1PcBQLzztdQxY1oVATX8mZDJ2og9ywFRlDFwYcOYjV0vEDTw0UNIaCrVH2SzQvVPBU3xAB7tp63YpNW79/qLoRFQmcTsT7Zzkme/h10LbWBKgg3Hbz9eDF4Vc7Hrh8y41Y9Z73gToFlDJwBT9T0JRDS/xIi6pbkgDGCQG9ypEbJhrfe8P4w/YjL8ArjQJGscU3BSg2dnhiZlne8+RUikhpxF2gTgBbyxMNYNV4E2DjCECWE4i0OFmabQ2vob1dOPzUB05ZFOyh8FEDKdsXan5bZDmgNn1mK2Upr/Q4rGmim05hxaoa9u57FNR9BbCdIEl9AvgGTl99nhy5kbXItMN01hZ93KxPIKc6dATcc8tm+UA0DeRN4IovbkceEXxm0c1SFNYjjg0iZaCcgeGtQAWsmRQLFGRly5FiVilK19rC5zUYk4gqNToHxysZUh2LyvSujXpc4J5tNy6Lb22KJnLtYJj6pgNvprD7yV0YSzqyIDIZWfky6MET4Ulp5gwLR2PIea+rArFpoB5PIM0Py+CPXXAuasbggt1PY1xN4zVfl0nmogsVjGU1xatfcgAbPZTA8/iUlFMMlh2rLPEvNIfneNVZa1l4lYixVKAhHEQcnPDdZXOA/esLv0SR51A8oGHWzFCv8QCBgM7p4OzwKuhJ7H/xSZBYKPzRCaxeczFcbuF1gVwV6Ez+D02ODbI86POSJqmJsfEEhw/zfjfiRhtGngohghAVJaJlkCUgXE2F+/CB7ZZguzBXMOcFr6UU0Pr1BWKsUVPwyOTFyFhkhZOIj4zFUR9WX6WRGTigAKkyQMorIBK4lA1sr4sDFCB1boAIrx58FcaOS4yhZ69Xky1jjmHc0iPtZ2KmRNW3D0HpI/MLnARvoWlpWVWBznyB1LMHR4I8M5YqJ+fZkeEPE7sfzOY1EHiv1eE1s3MNRjlYlSMmDohotJotKJfKnr/w188IEdjYq0UeY40xQT6sl5dz1gjMEcJ9xpXhtOCKsTAWY49CYIaP/A1uqmrlvVpuERcWcZ4gyudalwuBrcxNXnRxungCpddW0qi3AtyP919PWovG8EF+yGBlYNjUAK2ECA888ww2Xrsdulatip9lJle2xcyqhvsVZ2DA/qje4fnydhEuVLKJ5pjdyyIA5oEB1lvEmuYPVm22zS4oGCXIh0HDOEZ5mDLGGDwYGni3QqIvDClGWP+z6pzVoGNxwia8YRnFW7QNGw16pouBnn0jeIehLQbVBHkifF5NjkPmRnOwJOxpshqOty+vUn/oaAkIixC2Q0WgGeeo2iZhe4ZnQV2K3SICdXlg2VnhJgI2oDDYg4lRIV1mgqrJzKYeI8mBDw6fsZtbSyIhCKfJOKphdNRLqYX+c9mGJXrv03zFpm7wHWf6lEjzFrCiNTyU9rCMhysVxXIJkKYpsizvrRy7v1XI+8iRI1jZavUQDhOcIQBRBC2BURacbCvyEpH4/nEtRrfbEaJEkZU4Q0UgQV5sSxUiy/OAxCQph8onObrSiyaJ+hXJGJaFDaVKQDKRa4qQzEPYBQnQ7XYlYKEKJQRgHd/P/jzx8KES8b6XPUWiMnU5uTzLxBDhRGk3y2DisOJCkDiWsajiNmL20yDHkr9v0BIxxiGiDHfcej1qs9R6tRVIUdj3EiKDCGOVa1gyuP2OG5ZE/vw1Ww4JBwgBGBGhnF4+AcDR4Uz8Bt53jaQFZevo5BmiyGDn7cEc3rB5OzSlmKhzVDkFdacC9bUJJu0CE4zYzO124WjQsgvGEhtNpe0hVmLYGomuQ9tkaeTPvvqQ8q419GDE5z7/XZrOYmScLmengDQMsaE6icRk2HbrN0YqWWqHPSBHeu/+8VfmRXLzlq0jly3Twx6wYxbOtE3bRbNwbw0C5BxKW/DZ0nvzuCcAIcfV190yh9U3XLONismhf240YcM124jbQtdvC7jyszcNEAAjCvpYDczZ23fgOOCAd+AdeJuDwojD5dd+mzj0Pi9UIXoOnau+sD1y3P/DxXOMx8wXGDawmzsTkpkFUkAR8gnBT62IMfo1yu/AW1YGXLXpy2TjMaR5G7mbRtZ+DUXelpogjrg/uuvxRb/5iSu+TrWoJe9uu/WbqEvvFKqVHBN5ZYc94HRRoJ5oZEqh8BrdQqFIOaxHAyW3C4FDDIcGnNTPlDfLeqNjAfpoB7jre1tX9F/HrQl0rUZXKymyyHKLNNNIuwrddGkCSHZIZ1IHwPl/meExLDq3RzvApi9tHagvOHzoADJEaI63kGcasHWYyMCpRNJuy+GATP5JsBL95SoQjg4eK1BHO8AH3nsyJUlD/hMaW7kSk50UamwCJ7//VJh4AsbX4TlO7znzTOEPFMURaCN5QVIhcqw1B2YjuLwBzfl/SmFVgZqflklmOhZFRywPfBv3/+RbaiQ4IDMxNCJYitCenAashWpP4l9/eQmnrj4LrdYqdLkshlPdZbQ5lH4GHV6oZlncGIAMZ4K4qjSWspnAAUBOIeGp0IYaYhW6PdoBKrnGpSvyb0GJSlxM40/7fyfEMZwC4foD+aHC9AiQqwZWn3UhPKoSFy9BVWJjxvB2KK07suBKoioBqof4I4Yd1kBSRVT9RVJCjHSmdEGqN0LNSZXlkaNUg/Qh1JfX49xvD6rco9QSDU952aGNtMDwmqs5GHFJXlT5tZIAqiYEUlKIFWBQ4IdSGhaeBg7GWWjfQJF1hjjDYUDplEip2ywQwdffb6DWMCRmZ7/VnyqTwidhfamrExINpu/fdAL4sqglVH7wWg08LYsXQimulHr0JTqtaAJDM+94ol69QUA+1AYR/4ukMzGmCj+NEdwCfv7bUl5TnpYbmZOas0nX614WTAyucuX2ht/2Iq6OHFUZoFkQ9v9n1Jeqrn6a6NUFsB1gLVzfNFhQ9pBX1RbhWiL+EcsDBaffZwTlJ79wA3VSTp9zMddsdFj19n2ftYvuSu3zAz+6WR4MnQAvv3wAExMTvetmfabMfjbwhIr0NXiEDDRDtT2kAENS6VwmkUGpriiLRDWh/IzQbNg6lyNJ9WmeO0G4909jqHqaKf1g+SP1iDNoq6NF+JRTTiG2ArlxDcCBVw7KeQXvWjFDDPkgzXAHG0BPPf3sQIlsrwCjmh2XfKgMmg1kb6HSBrIOYfwkMxqWIOaBqqZgKRCh2Q1VpRVUv+T1qsC4IrWs/SFv0VTvhrXDm/b/AWbsqeV6bPGFAAAAAElFTkSuQmCC"



class Selection:
    __slots__ = ("id", "name", "x", "y", "w", "h")

    def __init__(self, sid, name, x, y, w, h):
        self.id = int(sid)
        self.name = name
        self.x = int(x)
        self.y = int(y)
        self.w = max(1, int(w))
        self.h = max(1, int(h))

    def box(self):
        return (self.x, self.y, self.x + self.w, self.y + self.h)

    def describe(self):
        return f"{self.name}  ({self.x},{self.y}) {self.w}×{self.h}"

    def to_dict(self):
        return {"id": self.id, "name": self.name, "x": self.x, "y": self.y,
                "w": self.w, "h": self.h}

    @classmethod
    def from_dict(cls, d):
        return cls(d.get("id", 0), d.get("name", "选区"), d.get("x", 0),
                   d.get("y", 0), d.get("w", 1), d.get("h", 1))


class Mapping:
    __slots__ = ("id", "kind", "ref_id", "x", "y", "rotation")

    def __init__(self, mid, kind="selection", ref_id=0, x=0, y=0, rotation=0):
        self.id = int(mid)
        self.kind = kind            # selection / rect
        self.ref_id = int(ref_id)
        self.x = int(x)
        self.y = int(y)
        self.rotation = int(rotation) % 360
        if self.rotation not in (90, 180, 270):
            self.rotation = 0

    def to_dict(self):
        return {"id": self.id, "kind": self.kind, "ref_id": self.ref_id,
                "x": self.x, "y": self.y, "rotation": self.rotation}

    @classmethod
    def from_dict(cls, d):
        rot = d.get("rotation", 0)
        if "kind" in d:
            return cls(d.get("id", 0), d.get("kind", "selection"),
                       d.get("ref_id", 0), d.get("x", 0), d.get("y", 0), rot)
        # 旧格式：只有 selection_id
        return cls(d.get("id", 0), "selection", d.get("selection_id", 0),
                   d.get("x", 0), d.get("y", 0), rot)


class RectItem:
    __slots__ = ("id", "name", "w", "h", "color", "mode", "fill",
                 "border", "border_width", "border_color")

    def __init__(self, rid, name, w, h, color="#ffffff", mode="color",
                 fill=True, border=False, border_width=1,
                 border_color="#000000"):
        self.id = int(rid)
        self.name = name
        self.w = max(1, int(w))
        self.h = max(1, int(h))
        self.color = color if re.fullmatch(r"#[0-9a-fA-F]{6}", color or "") \
            else "#ffffff"
        self.mode = mode if mode in ("color", "mask") else "color"
        self.fill = bool(fill)
        self.border = bool(border)
        self.border_width = max(0, min(64, int(border_width or 0)))
        self.border_color = (border_color
                             if re.fullmatch(r"#[0-9a-fA-F]{6}",
                                             border_color or "")
                             else "#000000")

    def to_dict(self):
        return {"id": self.id, "name": self.name, "w": self.w, "h": self.h,
                "color": self.color, "mode": self.mode, "fill": self.fill,
                "border": self.border, "border_width": self.border_width,
                "border_color": self.border_color}

    @classmethod
    def from_dict(cls, d):
        return cls(d.get("id", 0), d.get("name", "矩形"), d.get("w", 8),
                   d.get("h", 8), d.get("color", "#ffffff"),
                   d.get("mode", "color"), d.get("fill", True),
                   d.get("border", False), d.get("border_width", 1),
                   d.get("border_color", "#000000"))


def parse_hex_color(color):
    c = (color or "#ffffff").lstrip("#")
    if len(c) != 6:
        c = "ffffff"
    try:
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    except ValueError:
        return (255, 255, 255, 255)


class _SHFILEINFOW(ctypes.Structure):
    _fields_ = [
        ("hIcon", ctypes.c_void_p),
        ("iIcon", ctypes.c_int),
        ("dwAttributes", ctypes.c_uint32),
        ("szDisplayName", ctypes.c_wchar * 260),
        ("szTypeName", ctypes.c_wchar * 80),
    ]


class _ICONINFO(ctypes.Structure):
    _fields_ = [
        ("fIcon", ctypes.c_bool),
        ("xHotspot", ctypes.c_uint32),
        ("yHotspot", ctypes.c_uint32),
        ("hbmMask", ctypes.c_void_p),
        ("hbmColor", ctypes.c_void_p),
    ]


class _BITMAP(ctypes.Structure):
    _fields_ = [
        ("bmType", ctypes.c_long),
        ("bmWidth", ctypes.c_long),
        ("bmHeight", ctypes.c_long),
        ("bmWidthBytes", ctypes.c_long),
        ("bmPlanes", ctypes.c_ushort),
        ("bmBitsPixel", ctypes.c_ushort),
        ("bmBits", ctypes.c_void_p),
    ]


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", ctypes.c_uint32),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", ctypes.c_ushort),
        ("biBitCount", ctypes.c_ushort),
        ("biCompression", ctypes.c_uint32),
        ("biSizeImage", ctypes.c_uint32),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", ctypes.c_uint32),
        ("biClrImportant", ctypes.c_uint32),
    ]


class _BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", _BITMAPINFOHEADER),
                ("bmiColors", ctypes.c_uint32 * 3)]


def _hicon_to_pil(hicon):
    if not hicon:
        return None
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    user32.GetIconInfo.argtypes = [ctypes.c_void_p,
                                   ctypes.POINTER(_ICONINFO)]
    user32.GetIconInfo.restype = ctypes.c_bool
    user32.GetDC.argtypes = [ctypes.c_void_p]
    user32.GetDC.restype = ctypes.c_void_p
    user32.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    user32.DestroyIcon.argtypes = [ctypes.c_void_p]
    gdi32.GetObjectW.argtypes = [ctypes.c_void_p, ctypes.c_int,
                                 ctypes.c_void_p]
    gdi32.GetObjectW.restype = ctypes.c_int
    gdi32.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                                ctypes.c_uint, ctypes.c_uint,
                                ctypes.c_void_p,
                                ctypes.POINTER(_BITMAPINFO),
                                ctypes.c_uint]
    gdi32.GetDIBits.restype = ctypes.c_int
    gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
    ii = _ICONINFO()
    if not user32.GetIconInfo(hicon, ctypes.byref(ii)):
        return None
    hdc = user32.GetDC(None)
    try:
        if ii.hbmColor:
            bm = _BITMAP()
            if not gdi32.GetObjectW(ii.hbmColor, ctypes.sizeof(bm),
                                    ctypes.byref(bm)):
                return None
            w, h = int(bm.bmWidth), int(bm.bmHeight)
            if w <= 0 or h <= 0:
                return None
            bi = _BITMAPINFO()
            bi.bmiHeader.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
            bi.bmiHeader.biWidth = w
            bi.bmiHeader.biHeight = -h
            bi.bmiHeader.biPlanes = 1
            bi.bmiHeader.biBitCount = 32
            bi.bmiHeader.biCompression = 0
            buf = ctypes.create_string_buffer(w * h * 4)
            got = gdi32.GetDIBits(hdc, ii.hbmColor, 0, h, buf,
                                  ctypes.byref(bi), 0)
            if got:
                im = Image.frombuffer("RGBA", (w, h), buf.raw,
                                      "raw", "BGRA", 0, 1).copy()
                alpha = im.getchannel("A")
                if alpha.getextrema()[1] == 0:
                    im.putalpha(255)
                return im
        return None
    finally:
        if ii.hbmColor:
            gdi32.DeleteObject(ii.hbmColor)
        if ii.hbmMask:
            gdi32.DeleteObject(ii.hbmMask)
        user32.ReleaseDC(0, hdc)


def shell_icon_image(path, is_dir=False, size=48):
    """从 Windows Shell 取文件夹/文件的原生图标。失败返回 None。"""
    if not sys.platform.startswith("win"):
        return None
    try:
        shell32 = ctypes.windll.shell32
        shell32.SHGetFileInfoW.argtypes = [
            ctypes.c_wchar_p, ctypes.c_uint32,
            ctypes.POINTER(_SHFILEINFOW), ctypes.c_uint32,
            ctypes.c_uint32]
        shell32.SHGetFileInfoW.restype = ctypes.c_void_p
        flags = 0x000000100  # SHGFI_ICON
        flags |= 0x000000000  # SHGFI_LARGEICON
        info = _SHFILEINFOW()
        p = Path(path)
        if is_dir:
            # 用系统通用文件夹图标，避免快捷方式/同步叠加层
            shell32.SHGetFileInfoW("folder", 0x10, ctypes.byref(info),
                                   ctypes.sizeof(info),
                                   flags | 0x000000010)
        else:
            # 已有文件用真实关联图标；未知后缀用文件属性拿通用图标
            if p.exists():
                shell32.SHGetFileInfoW(str(p), 0, ctypes.byref(info),
                                       ctypes.sizeof(info), flags)
            else:
                shell32.SHGetFileInfoW(str(p), 0x80, ctypes.byref(info),
                                       ctypes.sizeof(info),
                                       flags | 0x000000010)
        hicon = info.hIcon
        if not hicon:
            return None
        try:
            im = _hicon_to_pil(hicon)
        finally:
            ctypes.windll.user32.DestroyIcon(hicon)
        if im is None:
            return None
        if size and im.width != size:
            im = im.resize((size, size), Image.LANCZOS)
        return im
    except Exception:
        return None


def tint_shell_icon(im, accent, bg, strength=0.9):
    """把 Windows 图标按主题色重染，保留高光/阴影和透明通道。"""
    if im is None:
        return None
    try:
        from PIL import ImageOps
        rgba = im.convert("RGBA")
        gray = ImageOps.grayscale(rgba).convert("L")
        dark = IconButton._mix(accent, "#000000", 0.58)
        light = IconButton._mix(accent, "#ffffff", 0.62)
        colored = ImageOps.colorize(gray, black=dark, white=light)
        colored = colored.convert("RGBA")
        colored.putalpha(rgba.getchannel("A"))
        return colored
    except Exception:
        return im


class BpNode:
    def __init__(self, nid, kind, name="", x=0.0, y=0.0):
        self.id = int(nid)
        self.kind = kind            # input / canvas / result / rect
        self.name = name
        self.x = float(x)
        self.y = float(y)
        # 画布
        self.width = DEFAULT_CANVAS_W
        self.height = DEFAULT_CANVAS_H
        self.mappings = []
        # Result
        self.template = ""
        # 矩形节点
        self.rects = []

    def to_dict(self):
        d = {"id": self.id, "kind": self.kind, "name": self.name,
             "x": self.x, "y": self.y}
        if self.kind == "canvas":
            d["width"] = self.width
            d["height"] = self.height
            d["mappings"] = [m.to_dict() for m in self.mappings]
        elif self.kind == "result":
            d["template"] = self.template
        elif self.kind == "rect":
            d["rects"] = [r.to_dict() for r in self.rects]
        return d

    @classmethod
    def from_dict(cls, d):
        n = cls(d.get("id", 0), d.get("kind", "canvas"),
                d.get("name", ""), d.get("x", 0), d.get("y", 0))
        n.width = max(1, int(d.get("width", DEFAULT_CANVAS_W)))
        n.height = max(1, int(d.get("height", DEFAULT_CANVAS_H)))
        n.mappings = [Mapping.from_dict(m) for m in d.get("mappings", [])]
        n.template = d.get("template", "")
        n.rects = [RectItem.from_dict(r) for r in d.get("rects", [])]
        return n


class Blueprint:
    def __init__(self, name="新蓝图"):
        self.name = name
        self.ref_image = ""       # 相对 blueprints/ 的示例图文件名
        self.image_w = 0
        self.image_h = 0
        self.selections = []
        self.nodes = {}
        self.edges = []           # [(from_id, to_id)]
        self.next_id = 1
        self.next_sel = 1
        self.next_map = 1
        self.next_rect = 1

    # ---------- 节点 ----------
    def _new_node(self, kind, x, y, name):
        node = BpNode(self.next_id, kind, name, x, y)
        self.next_id += 1
        self.nodes[node.id] = node
        return node

    def add_input(self, x=40, y=140, name="示例皮肤"):
        for n in self.nodes.values():
            if n.kind == "input":
                return n
        return self._new_node("input", x, y, name)

    def add_canvas(self, x=320, y=120, name=None):
        if not name:
            name = f"画布 {len(self.canvas_nodes()) + 1}"
        node = self._new_node("canvas", x, y, name)
        node.width = DEFAULT_CANVAS_W
        node.height = DEFAULT_CANVAS_H
        return node

    def add_result(self, x=700, y=140, name=None):
        if not name:
            existing = {n.name for n in self.result_nodes()}
            i = len(existing) + 1
            while f"result{i}" in existing:
                i += 1
            name = f"result{i}"
        node = self._new_node("result", x, y, name)
        node.template = DEFAULT_RESULT_TEMPLATE
        return node

    def add_rect_node(self, x=320, y=300, name=None):
        if not name:
            name = f"矩形 {len(self.rect_nodes()) + 1}"
        node = self._new_node("rect", x, y, name)
        self.add_rect(node, 8, 8, "#6cb4ff")
        return node

    def remove_node(self, nid):
        node = self.nodes.get(nid)
        if node is not None and node.kind == "rect":
            for rect in list(node.rects):
                self._drop_rect_mappings(rect.id)
        if nid in self.nodes:
            del self.nodes[nid]
            self.edges = [e for e in self.edges if nid not in e]

    def connect(self, a, b):
        if a == b or a not in self.nodes or b not in self.nodes:
            return False
        if self.would_cycle(a, b):
            return False
        src, dst = self.nodes[a], self.nodes[b]
        if src.kind in ("input", "rect") and dst.kind == "canvas":
            if src.kind == "input":
                # 画布只有一个图像输入；矩形节点可以接多个
                self.edges = [e for e in self.edges
                              if not (e[1] == b and self.nodes.get(e[0]) is not None
                                      and self.nodes[e[0]].kind == "input")]
        elif src.kind == "canvas" and dst.kind == "result":
            # 一个 Result 只接一个画布
            self.edges = [e for e in self.edges
                          if not (e[1] == b and self.nodes.get(e[0]) is not None
                                  and self.nodes[e[0]].kind == "canvas")]
        else:
            return False
        self.edges.append((a, b))
        return True

    def would_cycle(self, a, b):
        stack = [b]
        seen = set()
        while stack:
            cur = stack.pop()
            if cur == a:
                return True
            if cur in seen:
                continue
            seen.add(cur)
            for x, y in self.edges:
                if x == cur:
                    stack.append(y)
        return False

    def input_node(self):
        for n in self.nodes.values():
            if n.kind == "input":
                return n
        return None

    def canvas_nodes(self):
        return [n for n in self.nodes.values() if n.kind == "canvas"]

    def result_nodes(self):
        return [n for n in self.nodes.values() if n.kind == "result"]

    def canvas_of_result(self, rid):
        for a, b in self.edges:
            if b == rid:
                node = self.nodes.get(a)
                if node is not None and node.kind == "canvas":
                    return node
        return None

    def result_of_canvas(self, cid):
        for a, b in self.edges:
            if a == cid:
                node = self.nodes.get(b)
                if node is not None and node.kind == "result":
                    return node
        return None

    def result_ports(self):
        """有效 Result：接了一个画布。"""
        ports = []
        for n in self.result_nodes():
            if self.canvas_of_result(n.id) is not None:
                ports.append((n.id, n.name or f"result{n.id}"))
        return ports

    def prune_edges(self):
        keep = []
        for a, b in self.edges:
            na, nb = self.nodes.get(a), self.nodes.get(b)
            if na is None or nb is None:
                continue
            ok = ((na.kind in ("input", "rect") and nb.kind == "canvas")
                  or (na.kind == "canvas" and nb.kind == "result"))
            if ok:
                keep.append((a, b))
        self.edges = keep

    # ---------- 选区 ----------
    def add_selection(self, x, y, w, h, name=None):
        if not name:
            existing = {s.name for s in self.selections}
            i = self.next_sel
            while f"选区{i}" in existing:
                i += 1
            name = f"选区{i}"
        sel = Selection(self.next_sel, name, x, y, w, h)
        self.next_sel = max(self.next_sel, sel.id) + 1
        self.selections.append(sel)
        return sel

    def selection(self, sid):
        for s in self.selections:
            if s.id == sid:
                return s
        return None

    def remove_selection(self, sid):
        self.selections = [s for s in self.selections if s.id != sid]
        for canvas in self.canvas_nodes():
            canvas.mappings = [m for m in canvas.mappings
                               if not (m.kind == "selection" and m.ref_id == sid)]

    # ---------- 矩形 ----------
    def rect_nodes(self):
        return [n for n in self.nodes.values() if n.kind == "rect"]

    def add_rect(self, node, w=8, h=8, color="#ffffff", name=None):
        if not name:
            existing = {r.name for r in node.rects}
            i = self.next_rect
            while f"矩形{i}" in existing:
                i += 1
            name = f"矩形{i}"
        rect = RectItem(self.next_rect, name, w, h, color,
                        border_color=color)
        self.next_rect = max(self.next_rect, rect.id) + 1
        node.rects.append(rect)
        return rect

    def find_rect(self, rid):
        for node in self.rect_nodes():
            for rect in node.rects:
                if rect.id == rid:
                    return node, rect
        return None, None

    def remove_rect(self, node, rid):
        node.rects = [r for r in node.rects if r.id != rid]
        self._drop_rect_mappings(rid)

    def _drop_rect_mappings(self, rid):
        for canvas in self.canvas_nodes():
            canvas.mappings = [m for m in canvas.mappings
                               if not (m.kind == "rect" and m.ref_id == rid)]

    def input_for_canvas(self, cid):
        for a, b in self.edges:
            if b == cid:
                node = self.nodes.get(a)
                if node is not None and node.kind == "input":
                    return node
        return None

    def materials_for(self, canvas):
        """画布能用的素材：连接的输入图选区 + 连接的矩形节点里的矩形。"""
        out = []
        if self.input_for_canvas(canvas.id) is not None:
            for sel in self.selections:
                out.append(("selection", sel.id, f"选区 · {sel.name}",
                            sel.w, sel.h))
        for a, b in self.edges:
            if b != canvas.id:
                continue
            node = self.nodes.get(a)
            if node is not None and node.kind == "rect":
                for rect in node.rects:
                    out.append(("rect", rect.id,
                                f"矩形 · {node.name}/{rect.name}",
                                rect.w, rect.h))
        return out

    def material_size(self, kind, ref_id, rotation=0):
        if kind == "rect":
            _node, rect = self.find_rect(ref_id)
            w, h = (rect.w, rect.h) if rect is not None else (0, 0)
        else:
            sel = self.selection(ref_id)
            w, h = (sel.w, sel.h) if sel is not None else (0, 0)
        if int(rotation) % 180 == 90:
            w, h = h, w
        return w, h

    # ---------- 映射 ----------
    def add_mapping(self, canvas, kind, ref_id, x=0, y=0):
        m = Mapping(self.next_map, kind, ref_id, x, y)
        self.next_map += 1
        canvas.mappings.append(m)
        return m

    def mapping(self, canvas, mid):
        for m in canvas.mappings:
            if m.id == mid:
                return m
        return None

    def remove_mapping(self, canvas, mid):
        canvas.mappings = [m for m in canvas.mappings if m.id != mid]

    def move_mapping(self, canvas, mid, delta):
        for i, m in enumerate(canvas.mappings):
            if m.id == mid:
                j = max(0, min(len(canvas.mappings) - 1, i + delta))
                if i != j:
                    canvas.mappings.insert(j, canvas.mappings.pop(i))
                return True
        return False

    # ---------- 序列化 ----------
    def to_dict(self):
        return {
            "version": BP_VERSION,
            "name": self.name,
            "ref_image": self.ref_image,
            "image_w": self.image_w,
            "image_h": self.image_h,
            "next_id": self.next_id,
            "next_sel": self.next_sel,
            "next_map": self.next_map,
            "next_rect": self.next_rect,
            "selections": [s.to_dict() for s in self.selections],
            "nodes": [n.to_dict() for n in sorted(self.nodes.values(),
                                                  key=lambda x: x.id)],
            "edges": [list(e) for e in self.edges],
        }

    @classmethod
    def from_dict(cls, d):
        bp = cls(d.get("name", "蓝图"))
        if int(d.get("version", 1)) < BP_VERSION:
            bp._migrate_v1(d)
            return bp
        bp.ref_image = d.get("ref_image", "") or ""
        bp.image_w = int(d.get("image_w", 0) or 0)
        bp.image_h = int(d.get("image_h", 0) or 0)
        bp.next_id = max(1, int(d.get("next_id", 1)))
        bp.next_sel = max(1, int(d.get("next_sel", 1)))
        bp.next_map = max(1, int(d.get("next_map", 1)))
        bp.next_rect = max(1, int(d.get("next_rect", 1)))
        bp.selections = [Selection.from_dict(x) for x in d.get("selections", [])]
        for nd in d.get("nodes", []):
            n = BpNode.from_dict(nd)
            bp.nodes[n.id] = n
            bp.next_id = max(bp.next_id, n.id + 1)
        for s in bp.selections:
            bp.next_sel = max(bp.next_sel, s.id + 1)
        for n in bp.canvas_nodes():
            for m in n.mappings:
                bp.next_map = max(bp.next_map, m.id + 1)
        for n in bp.rect_nodes():
            for r in n.rects:
                bp.next_rect = max(bp.next_rect, r.id + 1)
        bp.edges = [tuple(e) for e in d.get("edges", []) if len(e) == 2]
        bp.prune_edges()
        return bp

    def _migrate_v1(self, d):
        """旧版（筛选映射 + 画布命名）尽量保留节点和名字。"""
        old = {}
        for nd in d.get("nodes", []):
            if nd.get("kind") not in ("canvas", "result"):
                continue
            node = BpNode(nd.get("id", 0), nd.get("kind"),
                          nd.get("name", ""), nd.get("x", 0), nd.get("y", 0))
            node.width = DEFAULT_CANVAS_W
            node.height = DEFAULT_CANVAS_H
            node.template = nd.get("template", "") or ""
            old[node.id] = node
        for node in old.values():
            self.nodes[node.id] = node
        self.next_id = max([0] + [n.id for n in old.values()]) + 1
        inp = self.add_input(40, 140)
        for edge in d.get("edges", []):
            if len(edge) != 2:
                continue
            a, b = edge
            if a not in self.nodes and b in self.nodes:
                a = inp.id       # 旧输入节点被换成了新的
            na, nb = self.nodes.get(a), self.nodes.get(b)
            if na is None or nb is None:
                continue
            if na.kind == "input" and nb.kind == "canvas":
                self.edges.append((a, b))
            elif na.kind == "canvas" and nb.kind == "result":
                if not nb.template:
                    nb.template = na.template or DEFAULT_RESULT_TEMPLATE
                self.edges.append((a, b))
        self.prune_edges()


def make_default_blueprint(name="基础"):
    bp = Blueprint(name)
    inp = bp.add_input(40, 150)
    sel = bp.add_selection(0, 0, 32, 16, "头部一层")
    canvas = bp.add_canvas(330, 120, "画布 1")
    canvas.width, canvas.height = 32, 16
    bp.add_mapping(canvas, "selection", sel.id, 0, 0)
    res = bp.add_result(700, 150, "result1")
    res.template = DEFAULT_RESULT_TEMPLATE
    bp.connect(inp.id, canvas.id)
    bp.connect(canvas.id, res.id)
    return bp


def render_result_image(bp, canvas, image, scale):
    """把画布上的映射真正画出来。"""
    w = max(1, int(canvas.width))
    h = max(1, int(canvas.height))
    board = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for mapping in canvas.mappings:
        rot = int(getattr(mapping, "rotation", 0)) % 360
        if mapping.kind == "rect":
            _node, rect = bp.find_rect(mapping.ref_id)
            if rect is None:
                continue
            rw, rh = (rect.h, rect.w) if rot % 180 == 90 else (rect.w, rect.h)
            mx, my = int(mapping.x), int(mapping.y)
            if getattr(rect, "mode", "color") == "mask":
                draw = ImageDraw.Draw(board)
                draw.rectangle((mx, my, mx + rw - 1, my + rh - 1),
                               fill=(0, 0, 0, 0))
                continue
            t = max(0, int(getattr(rect, "border_width", 0)))
            if not getattr(rect, "fill", True) and not getattr(
                    rect, "border", False):
                continue
            block = Image.new("RGBA", (rw + t * 2, rh + t * 2),
                              (0, 0, 0, 0))
            if getattr(rect, "fill", True):
                fill = Image.new("RGBA", (rw, rh),
                                 parse_hex_color(rect.color))
                block.alpha_composite(fill, (t, t))
            if getattr(rect, "border", False) and t > 0:
                bd = ImageDraw.Draw(block)
                bd.rectangle((0, 0, rw + t * 2 - 1, rh + t * 2 - 1),
                             outline=parse_hex_color(rect.border_color),
                             width=max(1, t * 2))
            if rot:
                block = block.rotate(-rot, expand=True)
            board.paste(block, (mx - t, my - t), block)
            continue
        sel = bp.selection(mapping.ref_id)
        if sel is None or image is None:
            continue
        x0 = int(round(sel.x * scale))
        y0 = int(round(sel.y * scale))
        x1 = int(round((sel.x + sel.w) * scale))
        y1 = int(round((sel.y + sel.h) * scale))
        if x1 <= x0 or y1 <= y0:
            continue
        crop = image.crop((x0, y0, x1, y1)).convert("RGBA")
        if rot:
            crop = crop.rotate(-rot, expand=True)
        board.paste(crop, (int(mapping.x), int(mapping.y)), crop)
    return board


def run_blueprint(bp, image, text, ctx, extra_text=None):
    """执行蓝图。

    返回 (ports, group)
      ports: {result_id: Payload}  每个有效 Result 一张画布图
      group: Payload               所有结果打包
    """
    design_w = bp.image_w or image.width
    scale = (image.width / design_w) if design_w else 1.0
    ports = {}
    group_items = []
    for idx, (rid, label) in enumerate(bp.result_ports(), 1):
        canvas = bp.canvas_of_result(rid)
        if canvas is None:
            continue
        board = render_result_image(bp, canvas, image, scale)
        res_node = bp.nodes.get(rid)
        template = (res_node.template if res_node is not None else "") \
            or DEFAULT_RESULT_TEMPLATE
        variables = result_variables(canvas, res_node, text, ctx, idx)
        if extra_text:
            variables.update(extra_text)
        name = sanitize_name(render_template(template, variables))
        if not name:
            name = label
        item = ImageItem(name, board, "custom", 1, label)
        ports[rid] = Payload([item])
        group_items.append(item)
    return ports, Payload(group_items)


class BlueprintRepo:
    def __init__(self, folder):
        self.folder = Path(folder)
        self._cache = {}
        try:
            self.folder.mkdir(exist_ok=True)
        except Exception:
            pass

    def list(self):
        try:
            return sorted(p.stem for p in self.folder.glob("*.json"))
        except Exception:
            return []

    def path_of(self, name):
        return self.folder / f"{sanitize_name(name)}.json"

    def ref_path(self, name):
        return self.folder / f"{sanitize_name(name)}_ref.png"

    def load(self, name, force=False):
        if not name:
            return None
        path = self.path_of(name)
        if not path.exists():
            self._cache.pop(name, None)
            return None
        try:
            mtime = path.stat().st_mtime
        except Exception:
            mtime = 0
        cached = self._cache.get(name)
        if cached is not None and cached[0] == mtime and not force:
            return cached[1]
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            bp = Blueprint.from_dict(data)
            bp.name = name
            self._cache[name] = (mtime, bp)
            return bp
        except Exception:
            traceback.print_exc()
            return None

    def save(self, bp):
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.path_of(bp.name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(bp.to_dict(), f, ensure_ascii=False, indent=2)
        self._cache.pop(bp.name, None)
        return path

    def delete(self, name):
        for path in (self.path_of(name), self.ref_path(name)):
            try:
                if path.exists():
                    path.unlink()
            except Exception:
                pass
        self._cache.pop(name, None)

    def ensure_default(self):
        names = self.list()
        if names:
            return "基础" if "基础" in names else names[0]
        try:
            bp = Blueprint.from_dict(json.loads(DEFAULT_BLUEPRINT_JSON))
            bp.name = "基础"
            self.save(bp)
            ref = bp.ref_image
            if ref and DEFAULT_BLUEPRINT_REF_B64:
                (self.folder / ref).write_bytes(
                    base64.b64decode(DEFAULT_BLUEPRINT_REF_B64))
            return "基础"
        except Exception:
            traceback.print_exc()
            bp = make_default_blueprint("基础")
            self.save(bp)
            return "基础"


BP_REPO = BlueprintRepo(BLUEPRINTS_DIR)



# ====================================================================
# 流程数据模型
# ====================================================================

# 参数格式：(名字, 标签, 默认值, 类型[, 选项])
NODE_TYPES = {
    "source": {
        "title": "源文件",
        "desc": "读取整张皮肤 PNG（蓝图里再拉框裁切）",
        "params": [
            ("path", "皮肤文件", "", "file"),
        ],
        "hint": "主界面选了源文件时，会优先使用主界面的源文件。",
    },
    "pause": {
        "title": "暂停",
        "desc": "停下来等你操作；询问模式会把回答送到“回答”输出",
        "params": [
            ("mode", "模式", "询问", "choice", ("提示", "询问")),
            ("message", "提示内容", "输入这次结果的名字", "text"),
            ("default", "默认值", "", "text"),
            ("open_folder", "自动打开", False, "bool"),
        ],
        "hint": "有图输入时，暂停会把当前图导出到 临时/暂停_…/；改完点继续会读回修改后的图。",
    },
    "blueprint": {
        "title": "蓝图",
        "desc": "按蓝图拼图，并给每个 Result 命名",
        "params": [
            ("name", "蓝图", "", "blueprint"),
        ],
        "hint": "输入一张图；每个有效 Result 一个输出点，外加一个图组输出。",
    },
    "autotrim": {
        "title": "自动裁白",
        "desc": "裁掉图片四边的背景色，缩小画布",
        "params": [],
        "hint": "背景色取设置里的导出背景色；逐张处理，不改名字。全背景的图会变成 delete_me 红色小 X。",
    },
    "autoborder": {
        "title": "增加边缘",
        "desc": "在图片四周加上设置背景色的边缘",
        "params": [
            ("thickness", "厚度", 4, "int"),
        ],
        "hint": "自动裁白的反向操作；背景色取设置里的导出背景色，逐张处理，输出宽高 = 原图 + 2×厚度。",
    },
    "autopack": {
        "title": "自动装箱",
        "desc": "把图内被背景色隔开的元素重新紧凑排列",
        "params": [
            ("gap", "元素间距", 4, "int"),
            ("diag", "对角设为同元素", False, "bool"),
        ],
        "hint": "单图进单图出，图组进图组出；不旋转，不合并多张图。装不进原尺寸就保持原图。",
    },
    "upscale": {
        "title": "放大",
        "desc": "把图片像素放大 N 倍",
        "params": [
            ("factor", "倍数", 4, "int"),
        ],
        "hint": "在蓝图前放大，L / W 会跟着变；在蓝图后放大，名字不受影响。",
    },
    "rename": {
        "title": "重命名",
        "desc": "把图组里的图统一改名字",
        "params": [
            ("pattern", "命名模式", "{Skin}_{Name}", "text"),
            ("indexed", "重名时加序号", True, "bool"),
        ],
        "hint": "Text 只来自接在这个节点上的暂停“回答”，不连就是空。可用 {Skin} {Name} {Index} {Text} {L} {W} {Result}。",
    },
    "make": {
        "title": "Make 合并",
        "desc": "把多张图 / 多个组合并成一个图组",
        "params": [
            ("count", "输入数量", 2, "int"),
        ],
        "hint": "每个输入接一张图或一个组，输出一个图组；没连的输入会跳过。",
    },
    "break": {
        "title": "Break 拆分",
        "desc": "把图组拆成一张张图，输出数量自动匹配",
        "params": [],
        "hint": "接到图组后会自动出现对应数量的输出点（最多 64 个）。",
    },
    "condition": {
        "title": "判断",
        "desc": "按条件选择 if / else 分支；支持多个 Text 输入与 and / or",
        "params": [
            ("expr", "条件", "{Text}=2", "text"),
        ],
        "hint": "表达式可用 {Text}、{人物} 等输入变量；支持 = != < > <= >=、and、or、括号。",
    },
    "export": {
        "title": "导出",
        "desc": "把图 / 图组写到文件夹",
        "params": [
            ("dir", "导出根目录", "", "dir"),
            ("pattern", "命名模式", "", "text"),
            ("overwrite", "同名覆盖", False, "bool"),
        ],
        "hint": "字符输入会当成文件夹名；图片按自己的 Result 命名导出。命名模式留空 = 用图自己的名字。",
    },
}

NODE_ORDER = ("source", "pause", "blueprint", "make", "break",
              "condition", "autotrim", "autoborder", "autopack", "upscale", "rename", "export")

# 有原生字符输入的节点；只有这些节点能管理/新增 Text
TEXT_NODE_TYPES = {"blueprint", "rename", "export", "condition"}
NATIVE_TEXT = {
    "blueprint": ("text", "Text"),
    "rename": ("text", "Text"),
    "export": ("text", "文件夹名"),
    "condition": ("text", "Text"),
}

MAX_MAKE_INPUTS = 16
MAX_BREAK_PORTS = 64


class Port:
    __slots__ = ("key", "label", "kind")

    def __init__(self, key, label, kind="image"):
        self.key = key
        self.label = label
        self.kind = kind          # image / text

    def __repr__(self):
        return f"<Port {self.key}:{self.label}:{self.kind}>"


def blueprint_of(node):
    return BP_REPO.load((node.params or {}).get("name", ""))


def clamp_port_count(value, lo, hi, default):
    try:
        n = int(value)
    except (TypeError, ValueError):
        n = default
    return max(lo, min(hi, n))


class ConditionError(Exception):
    pass


def node_texts(node):
    """节点自己的 Text 输入列表；原生 Text 永远排第一。"""
    params = node.params if isinstance(node.params, dict) else {}
    texts = params.get("texts")
    if not isinstance(texts, list):
        texts = []
    clean = []
    for i, t in enumerate(texts):
        if not isinstance(t, dict):
            continue
        key = str(t.get("key") or f"text{i}")
        name = str(t.get("name") or f"text{i}")
        clean.append({"key": key, "name": name})
    native = NATIVE_TEXT.get(getattr(node, "type", ""))
    if native is not None:
        key, label = native
        if not any(t["key"] == key for t in clean):
            clean.insert(0, {"key": key, "name": label})
    params["texts"] = clean
    return clean


def condition_texts(node):
    return node_texts(node)


def _cond_num(value):
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'“”‘’":
        s = s[1:-1].strip()
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def _cond_compare(a, b, op):
    if op in ("=", "==", "!=", "<>"):
        na, nb = _cond_num(a), _cond_num(b)
        eq = (na == nb) if (na is not None and nb is not None) else (
            str(a).strip() == str(b).strip())
        return eq if op in ("=", "==") else not eq
    na, nb = _cond_num(a), _cond_num(b)
    if na is not None and nb is not None:
        left, right = na, nb
    else:
        left, right = str(a).strip(), str(b).strip()
    if op == "<":
        return left < right
    if op == ">":
        return left > right
    if op == "<=":
        return left <= right
    if op == ">=":
        return left >= right
    raise ConditionError(f"不支持的运算符：{op}")


def _cond_tokens(expr):
    tokens = []
    i = 0
    n = len(expr)
    while i < n:
        ch = expr[i]
        if ch.isspace():
            i += 1
            continue
        if ch == "{":
            j = expr.find("}", i + 1)
            if j < 0:
                raise ConditionError("大括号没有闭合")
            raw = expr[i + 1:j].strip()
            if not raw:
                raise ConditionError("大括号里没有内容")
            if (len(raw) >= 2 and raw[0] == raw[-1]
                    and raw[0] in "\"'“”‘’"):
                tokens.append(("val", raw[1:-1]))
            elif re.fullmatch(r"-?\d+(?:\.\d+)?", raw):
                tokens.append(("val", float(raw)))
            else:
                tokens.append(("var", raw))
            i = j + 1
            continue
        if ch in "\"'“”‘’":
            quote = ch
            close = {"“": "”", "‘": "’"}.get(quote, quote)
            j = i + 1
            buf = []
            while j < n and expr[j] != close:
                if expr[j] == "\\" and j + 1 < n:
                    buf.append(expr[j + 1])
                    j += 2
                else:
                    buf.append(expr[j])
                    j += 1
            if j >= n:
                raise ConditionError("引号没有闭合")
            tokens.append(("val", "".join(buf)))
            i = j + 1
            continue
        two = expr[i:i + 2]
        if two in (">=", "<=", "!=", "==", "<>", "&&", "||"):
            if two == "&&":
                tokens.append(("and", "and"))
            elif two == "||":
                tokens.append(("or", "or"))
            else:
                tokens.append(("op", "!=" if two == "<>" else two))
            i += 2
            continue
        if ch in "()":
            tokens.append(("lp" if ch == "(" else "rp", ch))
            i += 1
            continue
        if ch in "=<>":
            tokens.append(("op", ch))
            i += 1
            continue
        if ch in "+-" or ch.isdigit() or (ch == "." and i + 1 < n
                                         and expr[i + 1].isdigit()):
            m = re.match(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", expr[i:])
            if m:
                tokens.append(("val", float(m.group(0))))
                i += len(m.group(0))
                continue
        if ch.isalpha() or ch == "_" or ord(ch) > 127:
            j = i + 1
            while j < n and (expr[j].isalnum() or expr[j] == "_"
                             or ord(expr[j]) > 127):
                j += 1
            word = expr[i:j]
            low = word.lower()
            if low in ("and", "or", "not"):
                tokens.append((low, low))
            elif low in ("true", "false"):
                tokens.append(("val", low == "true"))
            else:
                tokens.append(("var", word))
            i = j
            continue
        raise ConditionError(f"不认识的字符：{ch}")
    return tokens


class _ConditionParser:
    def __init__(self, tokens, values):
        self.tokens = tokens
        self.values = values
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self):
        tok = self.peek()
        if tok is not None:
            self.pos += 1
        return tok

    def parse(self):
        value = self.parse_or()
        if self.peek() is not None:
            raise ConditionError("表达式后面还有多余内容")
        return value

    def parse_or(self):
        left = self.parse_and()
        while self.peek() and self.peek()[0] == "or":
            self.take()
            right = self.parse_and()
            left = bool(left) or bool(right)
        return left

    def parse_and(self):
        left = self.parse_not()
        while self.peek() and self.peek()[0] == "and":
            self.take()
            right = self.parse_not()
            left = bool(left) and bool(right)
        return left

    def parse_not(self):
        if self.peek() and self.peek()[0] == "not":
            self.take()
            return not bool(self.parse_not())
        return self.parse_compare()

    def parse_compare(self):
        left = self.parse_atom()
        tok = self.peek()
        if tok and tok[0] == "op":
            op = self.take()[1]
            right = self.parse_atom()
            return _cond_compare(left, right, op)
        return left

    def parse_atom(self):
        tok = self.take()
        if tok is None:
            raise ConditionError("表达式不完整")
        kind, value = tok
        if kind == "lp":
            result = self.parse_or()
            close = self.take()
            if close is None or close[0] != "rp":
                raise ConditionError("括号没有闭合")
            return result
        if kind == "val":
            return value
        if kind == "var":
            if value in self.values:
                return self.values[value]
            raise ConditionError(f"没有叫“{value}”的 Text 输入")
        raise ConditionError("这里需要一个值或变量")


def eval_condition(expr, values):
    expr = str(expr or "").strip()
    if not expr:
        raise ConditionError("条件不能为空")
    tokens = _cond_tokens(expr)
    if not tokens:
        raise ConditionError("条件不能为空")
    return _ConditionParser(tokens, values).parse()


def _node_ports_base(node):
    """返回节点自己的输入/输出端口（不含额外 Text）。"""
    t = node.type
    if t == "source":
        return [], [Port("image", "图像", "image")]
    if t == "pause":
        outs = [Port("image", "继续", "image")]
        if (node.params or {}).get("mode", "询问") == "询问":
            outs.append(Port("answer", "回答", "text"))
        return [Port("image", "图像（可选）", "image")], outs
    if t == "blueprint":
        ins = [Port("image", "图像", "image")]
        bp = blueprint_of(node)
        outs = []
        if bp is not None:
            for rid, label in bp.result_ports():
                outs.append(Port(f"res:{rid}", label, "image"))
        outs.append(Port("group", "图组", "image"))
        return ins, outs
    if t == "make":
        n = clamp_port_count((node.params or {}).get("count", 2),
                             1, MAX_MAKE_INPUTS, 2)
        ins = [Port(f"in{i}", f"图像{i}", "image")
               for i in range(1, n + 1)]
        return ins, [Port("group", "图组", "image")]
    if t == "break":
        n = clamp_port_count((node.params or {}).get("count", 1),
                             1, MAX_BREAK_PORTS, 1)
        outs = [Port(f"out{i}", f"图{i}", "image")
                for i in range(1, n + 1)]
        return [Port("group", "图组", "image")], outs
    if t == "rename":
        return ([Port("image", "图像", "image")],
                [Port("image", "图像", "image")])
    if t == "condition":
        return ([Port("image", "图像（可选）", "image")],
                [Port("if", "if", "image"),
                 Port("else", "else", "image")])
    if t in ("autotrim", "autoborder", "autopack", "upscale"):
        return ([Port("image", "图像", "image")],
                [Port("image", "图像", "image")])
    if t == "export":
        return ([Port("image", "图 / 图组", "image")], [])
    return [], []


def node_ports(node):
    """节点自身端口 + 所有额外 Text 输入。"""
    ins, outs = _node_ports_base(node)
    used = {p.key for p in ins}
    for tinfo in node_texts(node):
        if tinfo["key"] not in used:
            ins.append(Port(tinfo["key"], tinfo["name"], "text"))
    return ins, outs


def node_defaults(ntype):
    params = {}
    for p in NODE_TYPES.get(ntype, {}).get("params", []):
        params[p[0]] = p[2]
    return params


def node_param_lines(node):
    """节点上显示的参数摘要。"""
    info = NODE_TYPES.get(node.type, {})
    lines = []
    for p in info.get("params", []):
        pname, plabel, pdefault = p[0], p[1], p[2]
        ptype = p[3] if len(p) > 3 else "text"
        value = (node.params or {}).get(pname, pdefault)
        if ptype == "bool":
            continue
        if ptype == "file":
            value = Path(str(value)).name if value else "未选择"
        elif ptype == "blueprint":
            value = value or "未选择"
            bp = BP_REPO.load(value) if value else None
            if bp is not None:
                value = f"{value}（{len(bp.result_ports())}R）"
        elif pname == "dir" and not value:
            value = "默认"
        elif pname == "pattern" and node.type == "export" and not value:
            value = "跟随图片名"
        if ptype == "choice":
            value = value
        text = f"{plabel}：{value}"
        if len(text) > 26:
            text = text[:25] + "…"
        lines.append(text)
    extra_texts = node_texts(node)
    if extra_texts:
        names = " / ".join(t["name"] for t in extra_texts)
        lines.append(f"Text：{names}")
    if node.type == "break":
        n = clamp_port_count((node.params or {}).get("count", 1),
                             1, MAX_BREAK_PORTS, 1)
        lines.append(f"输出：{n} 个（自动）")
    return lines


def default_progress(ntype):
    title = NODE_TYPES.get(ntype, {}).get("title", ntype)
    return {"on": ntype == "pause", "title": title, "content": ""}


class WfNode:
    def __init__(self, nid, ntype, x=0.0, y=0.0, params=None, skip=False,
                 progress=None):
        self.id = nid
        self.type = ntype
        self.x = float(x)
        self.y = float(y)
        self.params = params if params is not None else node_defaults(ntype)
        self.skip = bool(skip)
        base = default_progress(ntype)
        if isinstance(progress, dict):
            base.update(progress)
        self.progress = {
            "on": bool(base.get("on")),
            "title": str(base.get("title") or ""),
            "content": str(base.get("content") or ""),
        }

    def to_dict(self):
        return {"id": self.id, "type": self.type, "x": self.x, "y": self.y,
                "params": self.params, "skip": self.skip,
                "progress": self.progress}

    @classmethod
    def from_dict(cls, d):
        ntype = d.get("type", "source")
        params = node_defaults(ntype)
        params.update(d.get("params", {}) or {})
        prog = d.get("progress")
        if prog is None and ntype == "pause":
            prog = {"on": True}
        return cls(d.get("id", 0), ntype, d.get("x", 0), d.get("y", 0),
                   params, d.get("skip", False), prog)


class Workflow:
    def __init__(self, name="未命名"):
        self.name = name
        self.nodes = {}
        self.edges = []          # [(from_id, from_port, to_id, to_port)]
        self.next_id = 1

    def add_node(self, ntype, x=0.0, y=0.0, params=None):
        nid = self.next_id
        self.next_id += 1
        node = WfNode(nid, ntype, x, y, params)
        self.nodes[nid] = node
        return node

    def remove_node(self, nid):
        if nid in self.nodes:
            del self.nodes[nid]
            self.edges = [e for e in self.edges if nid not in (e[0], e[2])]
            self.sync_dynamic_ports()

    def connect(self, a, ap, b, bp):
        # 一个输入端口只留一根线
        self.edges = [e for e in self.edges
                      if not (e[2] == b and e[3] == bp)]
        self.edges.append((a, ap, b, bp))
        self.sync_dynamic_ports()

    def disconnect_input(self, nid, port=None):
        self.edges = [e for e in self.edges
                      if not (e[2] == nid and (port is None or e[3] == port))]
        self.sync_dynamic_ports()

    def disconnect_output(self, nid, port=None):
        self.edges = [e for e in self.edges
                      if not (e[0] == nid and (port is None or e[1] == port))]
        self.sync_dynamic_ports()

    def edge_to(self, nid, port):
        for e in self.edges:
            if e[2] == nid and e[3] == port:
                return e
        return None

    def edge_from(self, nid, port):
        for e in self.edges:
            if e[0] == nid and e[1] == port:
                return e
        return None

    def get_next(self, nid):
        for a, _ap, b, _bp in self.edges:
            if a == nid:
                return b
        return None

    def find_start(self):
        targets = {e[2] for e in self.edges}
        roots = [nid for nid in self.nodes if nid not in targets]
        if not roots:
            return None
        sources = [nid for nid in roots if self.nodes[nid].type == "source"]
        pool = sources or roots
        pool.sort(key=lambda n: (self.nodes[n].x, self.nodes[n].id))
        return pool[0]

    def topo_order(self):
        indeg = {nid: 0 for nid in self.nodes}
        adj = {nid: [] for nid in self.nodes}
        for a, _ap, b, _bp in self.edges:
            if a in self.nodes and b in self.nodes:
                indeg[b] += 1
                adj[a].append(b)
        ready = [nid for nid, d in indeg.items() if d == 0]
        ready.sort(key=lambda n: (self.nodes[n].x, n))
        order = []
        while ready:
            nid = ready.pop(0)
            order.append(nid)
            for nxt in adj[nid]:
                indeg[nxt] -= 1
                if indeg[nxt] == 0:
                    ready.append(nxt)
                    ready.sort(key=lambda n: (self.nodes[n].x, n))
        if len(order) != len(self.nodes):
            raise RuntimeError("检测到循环连线，流程无法执行")
        return order

    def prune_edges(self):
        keep = []
        for e in self.edges:
            a, ap, b, bp = e
            na = self.nodes.get(a)
            nb = self.nodes.get(b)
            if na is None or nb is None:
                continue
            out_ports = {p.key: p for p in node_ports(na)[1]}
            in_ports = {p.key: p for p in node_ports(nb)[0]}
            p_out = out_ports.get(ap)
            p_in = in_ports.get(bp)
            if p_out is None or p_in is None:
                continue
            if p_out.kind != p_in.kind:
                continue
            keep.append(e)
        self.edges = keep

    # ---------- Make / Break 的自动端口 ----------
    def port_item_count(self, node, port_key, path=None):
        """静态推断某个输出端口会带几张图；推不出来返回 None。"""
        if node is None:
            return None
        path = set() if path is None else path
        if node.id in path:
            return None
        path = path | {node.id}
        t = node.type
        if t == "source":
            return 1
        if t == "blueprint":
            if port_key == "group":
                bp = blueprint_of(node)
                return len(bp.result_ports()) if bp is not None else 1
            return 1
        if t == "make":
            total = 0
            for port in node_ports(node)[0]:
                edge = self.edge_to(node.id, port.key)
                if edge is None:
                    continue
                src = self.nodes.get(edge[0])
                count = self.port_item_count(src, edge[1], path)
                if count is None:
                    return None
                total += count
            return total
        if t == "break":
            return 1
        if t in ("pause", "autotrim", "autoborder", "autopack", "upscale", "rename"):
            edge = self.edge_to(node.id, "image")
            if edge is None:
                return 1
            return self.port_item_count(self.nodes.get(edge[0]),
                                        edge[1], path)
        return None

    def break_output_count(self, node):
        edge = self.edge_to(node.id, "group")
        if edge is None:
            return 1
        count = self.port_item_count(self.nodes.get(edge[0]),
                                     edge[1], set())
        if count is None:
            return 1
        return max(1, min(MAX_BREAK_PORTS, count))

    def sync_dynamic_ports(self):
        """Break 的输出数量跟着上游自动更新。"""
        for node in self.nodes.values():
            if node.type == "break":
                node.params["count"] = self.break_output_count(node)
        self.prune_edges()

    def to_dict(self):
        return {
            "name": self.name,
            "next_id": self.next_id,
            "nodes": [n.to_dict() for n in self.nodes.values()],
            "edges": [list(e) for e in self.edges],
        }

    @classmethod
    def from_dict(cls, d):
        wf = cls(d.get("name", "未命名"))
        wf.next_id = max(1, int(d.get("next_id", 1)))
        remap = {"archive": "export"}
        for nd in d.get("nodes", []):
            nd = dict(nd)
            nd["type"] = remap.get(nd.get("type"), nd.get("type", "source"))
            if nd["type"] not in NODE_TYPES:
                continue
            n = WfNode.from_dict(nd)
            wf.nodes[n.id] = n
            wf.next_id = max(wf.next_id, n.id + 1)
        raw_edges = []
        for e in d.get("edges", []):
            if len(e) == 2:
                raw_edges.append((e[0], "image", e[1], "image"))
            elif len(e) == 4:
                raw_edges.append(tuple(e))
        wf.edges = raw_edges
        wf.sync_dynamic_ports()
        return wf


def make_default_workflow(name, blueprint_name):
    wf = Workflow(name)
    src = wf.add_node("source", 0, 150, {"path": ""})
    pause = wf.add_node("pause", 300, 150, {
        "mode": "询问", "message": "输入这次结果的名字（可留空）", "default": ""})
    bp_node = wf.add_node("blueprint", 610, 110, {"name": blueprint_name})
    exp = wf.add_node("export", 920, 130, {
        "dir": "", "pattern": "", "overwrite": False})
    wf.connect(src.id, "image", pause.id, "image")
    wf.connect(pause.id, "image", bp_node.id, "image")
    wf.connect(pause.id, "answer", bp_node.id, "text")
    wf.connect(bp_node.id, "group", exp.id, "image")
    return wf


def load_workflow(name):
    path = WORKFLOWS_DIR / f"{sanitize_name(name)}.json"
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        wf = Workflow.from_dict(data)
        wf.name = name
        return wf
    except Exception:
        traceback.print_exc()
        return None


def save_workflow(wf):
    WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
    path = WORKFLOWS_DIR / f"{sanitize_name(wf.name)}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(wf.to_dict(), f, ensure_ascii=False, indent=2)
    return path


BUILTIN_FLOW_NAMES = {"头套有白边无眨眼", "头套有白边有眨眼"}


def is_builtin_flow(name):
    return str(name or "") in BUILTIN_FLOW_NAMES


def list_workflows():
    try:
        names = [p.stem for p in WORKFLOWS_DIR.glob("*.json")]
        return sorted(names, key=lambda n: (0 if is_builtin_flow(n) else 1, n))
    except Exception:
        return []


def resolve_out_dir(text):
    p = Path(str(text).strip())
    if not p.is_absolute():
        p = SCRIPT_DIR / p
    return p


def setting_dir(app, key, default_name):
    raw = str(app.settings.get(key, "") or "").strip()
    p = resolve_out_dir(raw) if raw else SCRIPT_DIR / default_name
    try:
        p.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return p


def initial_dir_for(text):
    raw = str(text or "").strip()
    if raw:
        p = Path(raw)
        if not p.is_absolute():
            p = SCRIPT_DIR / p
        if p.is_dir():
            return p
        if p.parent.is_dir():
            return p.parent
    return SCRIPT_DIR


# ====================================================================
# 流程执行器
# ====================================================================

class ProgressWindow:
    """右下角置顶进度窗：自绘、可拖动、只显示有旗帜的步骤。"""

    def __init__(self, app, runner, steps, flow_name):
        self.app = app
        self.runner = runner
        self.steps = steps
        self.flow_name = flow_name
        self.current = -1
        self.done = set()
        self.failed = set()
        self.finished = False
        self.success = False
        self.stopped = False
        T = app.T
        self.T = T

        self.win = tk.Toplevel(app.root)
        self.win.overrideredirect(True)
        self.win.configure(bg="#010203")
        try:
            self.win.attributes("-topmost", True)
            self.win.attributes("-alpha", 0.98)
            if sys.platform == "win32":
                self.win.attributes("-transparentcolor", "#010203")
        except Exception:
            pass
        self.canvas = tk.Canvas(self.win, bg="#010203",
                                highlightthickness=0, bd=0,
                                yscrollincrement=20)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._drag)
        self.canvas.bind("<ButtonRelease-1>", self._release)
        self._drag_off = None
        self._drag_start = None
        self._drag_moved = False
        self._size = (400, 10)
        self._ratio = 0.0
        self._target_ratio = 0.0
        self._anim_from = 0.0
        self._anim_start = 0.0
        self._anim_job = None
        self._pulse_phase = 0.0
        self._pulse_job = None
        self._prompt = None
        self._error = ""
        self._error_title = ""
        self.failed_node_id = None
        self._prompt_result = None
        self._prompt_wait = tk.BooleanVar(master=self.win, value=False)
        self._prompt_var = tk.StringVar(master=self.win, value="")
        self.prompt_entry = tk.Entry(
            self.canvas, textvariable=self._prompt_var,
            bg=T("CARD"), fg=T("FG"), insertbackground=T("FG"),
            relief="flat", highlightthickness=1,
            highlightbackground=T("ACCENT"), highlightcolor=T("ACCENT"),
            font=app.F(10))
        self.prompt_entry.bind("<Return>", lambda e: self._prompt_ok())
        self.prompt_entry.bind("<Escape>", lambda e: self._prompt_cancel())
        for _w in (self.canvas, self.win, self.prompt_entry):
            _w.bind("<MouseWheel>", self._on_mousewheel, add="+")
            _w.bind("<Button-4>", lambda e: self._on_mousewheel(e, up=True), add="+")
            _w.bind("<Button-5>", lambda e: self._on_mousewheel(e, up=False), add="+")
        self.win.bind("<Button-3>", self._context_menu)
        self._draw()
        self._pulse_job = self.win.after(80, self._pulse_tick)
        try:
            self.win.lift()
        except Exception:
            pass

    # ---------- 位置 ----------
    def _place(self):
        if getattr(self, "_drag_off", None) is not None:
            return
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        custom = bool(self.app.settings.get("progress_pos_custom", False))
        pos = self.app.settings.get("progress_pos", "") if custom else ""
        x = y = None
        if isinstance(pos, str) and "," in pos:
            try:
                x, y = [int(v) for v in pos.split(",", 1)]
            except Exception:
                x = y = None
        if x is None:
            # 默认右下角，离底部留出任务栏空间
            x = sw - self._size[0] - 24
            y = sh - self._size[1] - 64
        x = max(0, min(sw - self._size[0], x))
        y = max(0, min(sh - self._size[1] - 40, y))
        self.win.geometry(f"{self._size[0]}x{self._size[1]}+{x}+{y}")

    def _save_pos(self):
        try:
            self.app.settings["progress_pos"] = (
                f"{self.win.winfo_x()},{self.win.winfo_y()}")
            self.app.settings["progress_pos_custom"] = True
            self.app._save_settings()
        except Exception:
            pass

    def _reset_pos(self):
        self.app.settings.pop("progress_pos", None)
        self.app.settings["progress_pos_custom"] = False
        try:
            self.app._save_settings()
        except Exception:
            pass
        self._place()

    def _context_menu(self, event):
        menu = tk.Menu(self.win, tearoff=0)
        menu.add_command(label="重置到右下角", command=self._reset_pos)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _press(self, event):
        if self._hit_tag(event, "locate_failed"):
            self._locate_failed()
            return
        if self._prompt is not None:
            if self._hit_tag(event, "prompt_ok"):
                self._prompt_ok()
                return
            if self._hit_tag(event, "prompt_cancel"):
                self._prompt_cancel()
                return
            if self._hit_tag(event, "prompt_open"):
                folder = self._prompt.get("folder")
                if folder is not None:
                    open_in_file_manager(folder)
                return
        if self.canvas.find_withtag("stop") and self._hit_tag(event, "stop"):
            self._stop()
            return
        self._drag_off = (event.x_root - self.win.winfo_x(),
                          event.y_root - self.win.winfo_y())
        self._drag_start = (event.x_root, event.y_root)
        self._drag_moved = False

    def _locate_failed(self):
        nid = getattr(self, "failed_node_id", None)
        if nid is None:
            return
        try:
            self.win.attributes("-topmost", False)
        except Exception:
            pass
        try:
            self.app.open_flow_editor(focus_node=nid, highlight_failed=True)
        finally:
            try:
                if self.win.winfo_exists():
                    self.win.attributes("-topmost", True)
                    self.win.lift()
            except Exception:
                pass

    def _drag(self, event):
        if self._drag_off is None:
            return
        if not self._drag_moved:
            if abs(event.x_root - self._drag_start[0]) + abs(event.y_root - self._drag_start[1]) < 5:
                return
            self._drag_moved = True
        dx, dy = self._drag_off
        self.win.geometry(f"+{event.x_root - dx}+{event.y_root - dy}")

    def _release(self, _event=None):
        moved = self._drag_moved
        self._drag_off = None
        self._drag_start = None
        self._drag_moved = False
        if moved:
            self._save_pos()

    def _on_mousewheel(self, event=None, up=None):
        if getattr(self, "_content_height", 0) <= self._size[1]:
            return "break"
        if up is None:
            delta = getattr(event, "delta", 0)
            if not delta:
                return "break"
            up = delta > 0
        self.canvas.yview_scroll(-3 if up else 3, "units")
        return "break"

    def _scroll_to_prompt(self):
        if self._prompt_top is None:
            return
        H = getattr(self, "_content_height", 0)
        vh = self._size[1]
        if H <= vh:
            return
        bottom = self._prompt_bottom or self._prompt_top
        target = max(0, bottom - vh + 36)
        target = min(target, H - vh)
        try:
            self.canvas.yview_moveto(target / H)
        except Exception:
            pass

    def _hit_tag(self, event, tag):
        try:
            for item in self.canvas.find_overlapping(
                    event.x - 1, event.y - 1, event.x + 1, event.y + 1):
                if tag in self.canvas.gettags(item):
                    return True
        except Exception:
            pass
        return False

    def _hit_stop(self, event):
        return self._hit_tag(event, "stop")

    # ---------- 进度内询问 ----------
    def ask_pause(self, mode, message, default, folder):
        self._prompt = {
            "mode": mode, "message": str(message or ""),
            "folder": folder, "default": str(default or ""),
        }
        self._prompt_result = None
        self._prompt_var.set(str(default or ""))
        self._prompt_wait.set(False)
        self._draw()
        try:
            self.win.lift()
            self.win.update_idletasks()
            self._scroll_to_prompt()
            if mode != "提示":
                self.prompt_entry.focus_set()
                self.prompt_entry.select_range(0, "end")
        except Exception:
            pass
        self.win.wait_variable(self._prompt_wait)
        result = self._prompt_result or {"ok": False, "answer": ""}
        self._prompt = None
        try:
            self.prompt_entry.place_forget()
        except Exception:
            pass
        self._draw()
        return bool(result.get("ok")), str(result.get("answer", ""))

    def ask_export(self, summary, outdir):
        self._prompt = {
            "mode": "提示", "message": str(summary or ""), "folder": None,
            "default": "", "ok_label": "打开文件夹", "cancel_label": "关闭",
        }
        self._prompt_result = None
        self._prompt_wait.set(False)
        self._draw()
        try:
            self.win.lift()
            self.win.update_idletasks()
            self._scroll_to_prompt()
        except Exception:
            pass
        self.win.wait_variable(self._prompt_wait)
        result = self._prompt_result or {"ok": False}
        self._prompt = None
        self._draw()
        return bool(result.get("ok"))

    def _prompt_ok(self):
        if self._prompt is None or self._prompt_result is not None:
            return
        self._prompt_result = {"ok": True, "answer": self._prompt_var.get()}
        self._prompt_wait.set(True)

    def _prompt_cancel(self):
        if self._prompt is None or self._prompt_result is not None:
            return
        self._prompt_result = {"ok": False, "answer": ""}
        self._prompt_wait.set(True)

    # ---------- 数据 ----------
    def step_index(self, nid):
        for i, step in enumerate(self.steps):
            if step["nid"] == nid:
                return i
        return None

    def drop_step(self, nid):
        idx = self.step_index(nid)
        if idx is None:
            return
        del self.steps[idx]
        self.done = {i if i < idx else i - 1 for i in self.done if i != idx}
        self.failed = {i if i < idx else i - 1
                       for i in self.failed if i != idx}
        if self.current == idx:
            self.current = -1
        elif self.current > idx:
            self.current -= 1
        self._draw()

    def set_current(self, nid):
        idx = self.step_index(nid)
        if idx is None:
            return
        self.current = idx
        self._draw()

    def mark_done(self, nid):
        idx = self.step_index(nid)
        if idx is None:
            return
        self.done.add(idx)
        self._draw()

    def mark_failed(self, nid, message="", title="处理失败"):
        self.failed_node_id = nid
        idx = self.step_index(nid)
        if idx is not None:
            self.failed.add(idx)
        self.finished = True
        self.success = False
        self._error_title = str(title or "处理失败")
        self._error = str(message or "")
        self._draw()

    def show_error(self, title, message, node_id=None):
        if node_id is not None:
            self.failed_node_id = node_id
        self.finished = True
        self.success = False
        self.current = -1
        self._error_title = str(title or "处理失败")
        self._error = str(message or "")
        self._draw()

    def finish(self, success, message=""):
        self.finished = True
        self.success = bool(success)
        self._error = str(message or "")
        if not success and self._error in ("已停止", "已取消"):
            self.stopped = True
        if success:
            self.current = -1
            self._error = ""
            self._error_title = ""
        elif self.stopped:
            self._error = ""
            self._error_title = ""
        self._draw()
        if success:
            self.win.after(3200, self.close)

    def _stop(self):
        if self.finished:
            self.close()
            return
        if self._prompt is not None:
            self.stopped = True
            self._prompt_cancel()
            return
        self.stopped = True
        try:
            self.runner.stop()
        except Exception:
            pass
        self._draw()

    def close(self):
        for attr in ("_anim_job", "_pulse_job"):
            job = getattr(self, attr, None)
            if job is not None:
                try:
                    self.win.after_cancel(job)
                except Exception:
                    pass
                setattr(self, attr, None)
        try:
            self.win.destroy()
        except Exception:
            pass
        self.runner.progress = None

    # ---------- 绘制 ----------
    def _render_text(self, text, step):
        text = str(text or "")
        values = {
            "Skin": self.runner.ctx.get("skin", "") or "",
            "Text": self.runner.ctx.get("text", "") or "",
            "节点名": NODE_TYPES.get(step.get("type"), {}).get(
                "title", step.get("type", "")),
            "流程名": self.flow_name,
            "序号": str(self.step_index(step["nid"]) + 1),
            "总数": str(len(self.steps)),
        }
        for k, v in values.items():
            text = text.replace("{" + k + "}", v)
        return text

    def _short(self, text, limit=30):
        text = str(text or "")
        return text if len(text) <= limit else text[:limit - 1] + "…"

    def _step_title(self, step):
        raw_title = step.get("title") or step.get("node_title") or ""
        title = self._render_text(raw_title, step)
        if not title.strip():
            title = NODE_TYPES.get(step.get("type"), {}).get(
                "title", step.get("type", ""))
        return title

    def _queue_anim(self):
        if self._anim_job is not None:
            try:
                self.win.after_cancel(self._anim_job)
            except Exception:
                pass
        self._anim_job = self.win.after(16, self._anim_tick)

    def _anim_tick(self):
        self._anim_job = None
        try:
            if not self.win.winfo_exists():
                return
            t = min(1.0, (time.monotonic() - self._anim_start) / 0.32)
            eased = 1.0 - (1.0 - t) ** 3
            self._ratio = self._anim_from + (self._target_ratio - self._anim_from) * eased
            if t >= 1.0:
                self._ratio = self._target_ratio
            self._draw()
            if t < 1.0:
                self._anim_job = self.win.after(16, self._anim_tick)
        except Exception:
            pass

    def _pulse_tick(self):
        self._pulse_job = None
        try:
            if not self.win.winfo_exists():
                return
            self._pulse_phase = (self._pulse_phase + 0.65) % (2 * math.pi)
            if not self.finished:
                self._draw()
                self._pulse_job = self.win.after(80, self._pulse_tick)
        except Exception:
            pass

    def _prompt_height(self):
        p = self._prompt or {}
        msg = str(p.get("message", ""))
        lines = sum(max(1, (len(line) + 29) // 30)
                    for line in (msg.splitlines() or [""]))
        lines = max(1, min(6, lines))
        return (10 + lines * 20 + 4
                + (68 if p.get("folder") is not None else 0)
                + (34 if p.get("mode", "询问") != "提示" else 0) + 46)

    def _draw_prompt(self, c, y, W, T):
        p = self._prompt
        ph = self._prompt_height()
        py = y + 2
        round_rect(c, 12, py, W - 12, py + ph - 6, 10,
                   fill=T("BG2"), outline=T("ACCENT"), width=1)
        msg = str(p.get("message", ""))
        lines = sum(max(1, (len(line) + 29) // 30)
                    for line in (msg.splitlines() or [""]))
        lines = max(1, min(6, lines))
        tx = 22
        cur = py + 10
        c.create_text(tx, cur, text=msg, anchor="nw", width=W - 44,
                      fill=T("FG"), font=self.app.F(10))
        cur += lines * 20 + 4
        if p.get("folder") is not None:
            c.create_text(tx, cur, text="当前图片已导出到这里，改完点继续：",
                          anchor="nw", fill=T("MUTED"), font=self.app.F(8))
            cur += 16
            c.create_text(tx, cur, text=self._short(str(p["folder"]), 52),
                          anchor="nw", fill=T("ACCENT"), font=self.app.F(8))
            cur += 24
            bw, bh = 92, 24
            round_rect(c, tx, cur, tx + bw, cur + bh, 7,
                       fill=T("CARD"), outline=T("BORDER"), tags=("prompt_open",))
            c.create_text(tx + bw / 2, cur + bh / 2, text="打开文件夹",
                          fill=T("ACCENT"), font=self.app.F(8),
                          tags=("prompt_open",))
            cur += 34
        if p.get("mode", "询问") != "提示":
            self.prompt_entry.place(x=tx, y=cur, width=W - 44, height=27)
        else:
            try:
                self.prompt_entry.place_forget()
            except Exception:
                pass
        row_y = py + ph - 38
        ok_w, cancel_w, gap = 84, 64, 8
        ok_x = W - 22 - ok_w
        cancel_x = ok_x - gap - cancel_w
        ok_label = p.get("ok_label") or ("继续" if p.get("mode") == "提示" else "确定")
        cancel_label = p.get("cancel_label") or "取消"
        round_rect(c, ok_x, row_y, ok_x + ok_w, row_y + 28, 8,
                   fill=T("ACCENT"), outline="", tags=("prompt_ok",))
        c.create_text(ok_x + ok_w / 2, row_y + 14, text=ok_label,
                      fill=T("ACCENT_FG"), font=self.app.F(9, "bold"),
                      tags=("prompt_ok",))
        round_rect(c, cancel_x, row_y, cancel_x + cancel_w, row_y + 28, 8,
                   fill=T("CARD"), outline=T("BORDER"), tags=("prompt_cancel",))
        c.create_text(cancel_x + cancel_w / 2, row_y + 14, text="取消",
                      fill=T("FG"),
                      font=self.app.F(9), tags=("prompt_cancel",))
        return y + ph

    def _draw(self):
        c = self.canvas
        T = self.T
        try:
            old_scroll = c.yview()[0]
        except Exception:
            old_scroll = 0.0
        self._prompt_top = None
        self._prompt_bottom = None
        c.delete("all")
        W = 400
        row_h = 40
        header_h = 88
        total = max(1, len(self.steps))
        target = 1.0 if (self.finished and self.success) else len(self.done) / total
        target = max(target, self._ratio)  # 不回退
        if abs(target - self._target_ratio) > 1e-6:
            self._target_ratio = target
            self._anim_from = self._ratio
            self._anim_start = time.monotonic()
            self._queue_anim()
        error_text = getattr(self, "_error", "")
        error_title = getattr(self, "_error_title", "")
        err_lines = max(1, (len(error_text) + 38) // 39)
        error_h = ((18 if error_title else 0) + err_lines * 16 + 8) if (error_text or error_title) else 0
        current_content = ""
        if 0 <= self.current < len(self.steps):
            _cur = self.steps[self.current]
            current_content = self._render_text(_cur.get("content", ""), _cur)
        content_h = 54 if current_content else 0
        prompt_h = self._prompt_height() if self._prompt is not None else 0
        content_total = max(150, header_h + 10 + len(self.steps) * row_h
                            + content_h + prompt_h + error_h + 48)
        max_view = max(220, self.win.winfo_screenheight() - 96)
        view_h = min(content_total, max_view)
        self._size = (W, view_h)
        self._content_height = content_total
        try:
            self.win.geometry(f"{W}x{view_h}")
        except Exception:
            pass
        c.configure(width=W, height=view_h, scrollregion=(0, 0, W, content_total))
        self._place()

        # 卡片
        round_rect(c, 1, 1, W - 1, content_total - 1, 16,
                   fill=T("CARD"), outline=T("BORDER"), width=1)
        # 顶部色条
        round_rect(c, 1, 1, W - 1, 66, 16, fill=T("CARD_HEADER"), outline="")

        c.create_text(18, 18, text="BLUE · 进度", anchor="w",
                      fill=T("ACCENT"), font=self.app.F(10, "bold"))
        c.create_text(112, 18, text=self._short(self.flow_name, 18), anchor="w",
                      fill=T("MUTED"), font=self.app.F(8))
        pct = int(round(max(0.0, min(1.0, self._ratio)) * 100))
        if self.finished and not self.success:
            count_text = ("已停止" if self.stopped else
                          ("未启动" if not self.steps else f"{len(self.done)} / {len(self.steps)} 步"))
        else:
            count_text = f"{len(self.done)} / {len(self.steps)} 步  {pct}%"
        c.create_text(W - 18, 18, text=count_text, anchor="e",
                      fill=T("ACCENT") if not self.finished else (
                          T("OK") if self.success else T("MUTED")),
                      font=self.app.F(9, "bold"))

        if self.finished:
            head_title = ("处理完成" if self.success else
                          ("已停止" if self.stopped else (getattr(self, "_error_title", "") or "处理失败")))
        elif 0 <= self.current < len(self.steps):
            head_title = "正在 " + self._step_title(self.steps[self.current])
        else:
            head_title = "正在准备"
        current_fill = T("FG") if not self.finished else (
            T("DANGER") if (not self.success and not self.stopped) else T("MUTED"))
        c.create_text(18, 42, text=self._short(head_title, 29), anchor="w",
                      fill=current_fill, font=self.app.F(9, "bold"))

        # 进度条
        bar_y1, bar_y2 = 64, 70
        round_rect(c, 18, bar_y1, W - 18, bar_y2, 3, fill=T("BORDER"), outline="")
        ratio = max(0.0, min(1.0, self._ratio))
        if ratio > 0:
            fill = T("OK") if (self.finished and self.success) else (
                T("DANGER") if (self.finished and not self.success and not self.stopped)
                else (T("MUTED") if (self.finished and self.stopped) else T("ACCENT")))
            round_rect(c, 18, bar_y1, max(24, 18 + (W - 36) * ratio), bar_y2, 3,
                       fill=fill, outline="")

        y = header_h + 10
        for i, step in enumerate(self.steps):
            active = (i == self.current)
            done = i in self.done
            failed = i in self.failed
            if active:
                round_rect(c, 10, y - 4, W - 10, y + row_h - 6, 10,
                           fill=T("BG2"), outline=T("BORDER"))
            # 状态圆
            cx, cy = 28, y + 13
            color = T("DANGER") if failed else (
                T("OK") if done else (T("ACCENT") if active else T("MUTED")))
            if done:
                c.create_oval(cx - 9, cy - 9, cx + 9, cy + 9,
                              fill=color, outline="")
                c.create_line(cx - 4, cy, cx - 1, cy + 3, cx + 5, cy - 4,
                              fill=T("ACCENT_FG"), width=2)
            elif failed:
                c.create_oval(cx - 9, cy - 9, cx + 9, cy + 9,
                              outline=color, width=2)
                c.create_line(cx - 4, cy - 4, cx + 4, cy + 4,
                              fill=color, width=2)
                c.create_line(cx + 4, cy - 4, cx - 4, cy + 4,
                              fill=color, width=2)
            elif active:
                halo = 2.0 + 2.0 * (0.5 + 0.5 * math.sin(self._pulse_phase))
                c.create_oval(cx - 9 - halo, cy - 9 - halo, cx + 9 + halo, cy + 9 + halo,
                              outline=IconButton._mix(T("BG2"), T("ACCENT"), 0.55),
                              width=1)
                c.create_oval(cx - 9, cy - 9, cx + 9, cy + 9,
                              outline=color, width=2)
                c.create_oval(cx - 3, cy - 3, cx + 3, cy + 3,
                              fill=color, outline="")
            else:
                c.create_oval(cx - 8, cy - 8, cx + 8, cy + 8,
                              outline=color, width=1)

            title = self._step_title(step)
            c.create_text(46, cy, text=self._short(title, 32), anchor="w",
                          fill=T("FG") if (active or done) else T("MUTED"),
                          font=self.app.F(10, "bold" if active else "normal"))
            y += row_h
            if i == self.current:
                if current_content:
                    round_rect(c, 12, y + 2, W - 12, y + content_h - 8, 10,
                               fill=T("BG2"), outline=T("BORDER"))
                    c.create_text(22, y + 12, text=current_content, anchor="nw",
                                  fill=T("FG"), width=W - 44,
                                  font=self.app.F(9))
                    y += content_h
                if self._prompt is not None:
                    self._prompt_top = y
                    y = self._draw_prompt(c, y, W, T)
                    self._prompt_bottom = y

        if self._prompt is not None and self._prompt_top is None:
            self._prompt_top = y
            y = self._draw_prompt(c, y, W, T)
            self._prompt_bottom = y
        elif self._prompt is None:
            try:
                self.prompt_entry.place_forget()
            except Exception:
                pass

        if error_text or error_title:
            err_fill = T("MUTED") if self.stopped else T("DANGER")
            ey = y + 4
            if error_title and not self.stopped:
                c.create_text(20, ey, text=error_title, anchor="nw",
                              fill=err_fill, font=self.app.F(8, "bold"))
                ey += 18
            if error_text:
                c.create_text(20, ey, text=error_text, anchor="nw",
                              width=W - 40, fill=err_fill,
                              font=self.app.F(8))
            y += error_h

        # 失败后左下角从状态字变成一个快捷按钮，点一下跳到流程编辑器的失败节点。
        locate = (self.finished and not self.success and not self.stopped
                  and getattr(self, "failed_node_id", None) is not None)

        # 停止 / 关闭
        label = "关闭" if self.finished else ("正在停止…" if self.stopped
                                             else "停止流程")
        bw, bh = 92, 28
        bx1, by1 = W - 18 - bw, content_total - 38
        round_rect(c, bx1, by1, bx1 + bw, by1 + bh, 8,
                   fill=T("BG2"), outline=T("BORDER"), tags=("stop",))
        c.create_text(bx1 + bw / 2, by1 + bh / 2, text=label,
                      fill=T("DANGER") if not self.finished else T("FG"),
                      font=self.app.F(9, "bold"), tags=("stop",))
        if locate:
            lbw, lbh = 112, 28
            lx, ly = 18, content_total - 38
            round_rect(c, lx, ly, lx + lbw, ly + lbh, 8,
                       fill=T("BG2"), outline=T("DANGER"), tags=("locate_failed",))
            c.create_text(lx + lbw / 2, ly + lbh / 2, text="定位失败节点",
                          fill=T("DANGER"), font=self.app.F(8, "bold"),
                          tags=("locate_failed",))
        elif self.finished:
            status = "完成" if self.success else (
                "已停止" if self.stopped else "失败")
            status_color = T("OK") if self.success else (
                T("MUTED") if self.stopped else T("DANGER"))
        else:
            status = f"{len(self.done)} / {len(self.steps)} 步"
            status_color = T("MUTED")
        if not locate:
            c.create_text(18, content_total - 24, text=status, anchor="w",
                          fill=status_color, font=self.app.F(8))
        try:
            max_top = max(0, content_total - view_h)
            if max_top > 0:
                self.canvas.yview_moveto(min(max_top, old_scroll * content_total) / content_total)
            else:
                self.canvas.yview_moveto(0)
        except Exception:
            pass


# ====================================================================
# 捆绑包 / 整合包：解析、预览、导入
# ====================================================================

def _package_info_file(folder):
    for name in ("I.txt", "i.txt", "I.TXT"):
        p = folder / name
        if p.is_file():
            return p
    try:
        for p in folder.iterdir():
            if p.is_file() and p.name.lower() == "i.txt":
                return p
    except Exception:
        pass
    return None


def _parse_info_file(path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    data = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^\{?\s*([A-Za-z_]+)\s*\}?\s*=\s*(.*)$", line)
        if not m:
            continue
        key = m.group(1).strip().lower()
        val = m.group(2).strip().strip('"').strip("'")
        if key == "intor":
            key = "intro"
        data[key] = val
    return data


def _natural_intor_key(path):
    m = re.match(r"^intor(\d*)\.png$", path.name, re.I)
    if not m:
        return (1, 0, path.name.lower())
    return (0, int(m.group(1) or 1), path.name.lower())


def _intor_images(folder):
    out = []
    try:
        for p in folder.iterdir():
            if p.is_file() and re.fullmatch(r"intor\d*\.png", p.name, re.I):
                out.append(p)
    except Exception:
        pass
    return sorted(out, key=_natural_intor_key)


def _safe_extract(zip_path, dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            name = info.filename.replace("\\", "/")
            if name.startswith("/") or ".." in name.split("/"):
                raise RuntimeError("压缩包里有非法路径")
            z.extract(info, dest)
    return dest


def _zip_root_candidate(path):
    path = Path(path)
    if path.is_file() and path.suffix.lower() == ".zip":
        tmp = Path(tempfile.mkdtemp(prefix="blue_import_"))
        _safe_extract(path, tmp)
        return tmp
    if path.is_dir():
        return path
    raise RuntimeError("只能拖入文件夹或 zip")


def _find_package_root(path):
    root = path
    info = _package_info_file(root)
    if info is not None:
        return root, info
    try:
        dirs = [p for p in root.iterdir() if p.is_dir()]
    except Exception:
        dirs = []
    if len(dirs) == 1:
        info = _package_info_file(dirs[0])
        if info is not None:
            return dirs[0], info
    return root, None


def _load_package_json(folder):
    flows = []
    blueprints = []
    for p in sorted(folder.glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            raise RuntimeError(f"{p.name} 不是有效 JSON：{exc}")
        if not isinstance(data, dict):
            continue
        if "selections" in data:
            name = str(data.get("name") or p.stem)
            ref = None
            rn = str(data.get("ref_image") or "")
            candidates = []
            if rn:
                candidates.append(folder / rn)
            candidates.append(folder / f"{p.stem}_ref.png")
            candidates.append(folder / f"{name}_ref.png")
            for c in candidates:
                if c.is_file():
                    ref = c
                    break
            blueprints.append({"data": data, "stem": p.stem,
                               "name": name, "ref": ref})
        elif "nodes" in data and "edges" in data:
            flows.append({"data": data, "stem": p.stem,
                          "name": str(data.get("name") or p.stem)})
    return flows, blueprints


def _parse_bundle(folder):
    folder = Path(folder)
    root, info_path = _find_package_root(folder)
    if info_path is None:
        raise RuntimeError(f"{folder.name} 里没有 I.txt")
    info = _parse_info_file(info_path)
    for key in ("name", "m", "v"):
        if not info.get(key):
            raise RuntimeError(f"{info_path.name} 缺少 {key}")
    if info["m"].upper() != "K":
        raise RuntimeError(f"{folder.name} 不是捆绑包（M={info['m']}）")
    flows, bps = _load_package_json(root)
    if len(flows) != 1:
        raise RuntimeError(f"{folder.name} 必须且只能有一条流程，"
                           f"现在有 {len(flows)} 条")
    if not bps:
        raise RuntimeError(f"{folder.name} 里没有蓝图 JSON")
    bp_names = {b["name"] for b in bps}
    flow = flows[0]
    for node in flow["data"].get("nodes", []):
        if node.get("type") != "blueprint":
            continue
        ref_name = str((node.get("params") or {}).get("name") or "")
        if ref_name and ref_name not in bp_names:
            raise RuntimeError(
                f"流程 {flow['name']} 引用了蓝图“{ref_name}”，"
                "但包里没有这个蓝图")
    return {
        "kind": "bundle",
        "mode": "K",
        "name": info["name"],
        "intro": info.get("intro", ""),
        "version": info["v"],
        "images": _intor_images(root),
        "path": root,
        "flow": flow,
        "blueprints": bps,
    }


def _parse_package(path):
    """返回 (info, tempdir)；tempdir 不为 None 时需要清理。"""
    raw = _zip_root_candidate(path)
    tempdir = raw if raw != Path(path) else None
    try:
        root, info_path = _find_package_root(raw)
        if info_path is None:
            raise RuntimeError("拖入的文件夹/zip 根目录没有 I.txt")
        info = _parse_info_file(info_path)
        for key in ("name", "m", "v"):
            if not info.get(key):
                raise RuntimeError(f"{info_path.name} 缺少 {key}")
        mode = info["m"].upper()
        base = {
            "name": info["name"],
            "intro": info.get("intro", ""),
            "version": info["v"],
            "images": _intor_images(root),
            "path": root,
        }
        if mode == "K":
            b = _parse_bundle(root)
            b["images"] = base["images"]
            return b, tempdir
        if mode != "Z":
            raise RuntimeError("I.txt 里的 M 只能是 K（捆绑包）或 Z（整合包）")
        bundles = []
        for child in sorted(root.iterdir(), key=lambda p: p.name.lower()):
            if child.name.lower() == "i.txt":
                continue
            if child.is_dir():
                if _package_info_file(child) is not None:
                    bundles.append(_parse_bundle(child))
            elif child.is_file() and child.suffix.lower() == ".zip":
                sub = Path(tempfile.mkdtemp(prefix="blue_bundle_"))
                try:
                    _safe_extract(child, sub)
                    subroot, _ = _find_package_root(sub)
                    bundles.append(_parse_bundle(subroot))
                except Exception:
                    shutil.rmtree(sub, ignore_errors=True)
                    raise
        if not bundles:
            raise RuntimeError("整合包里没有找到捆绑包")
        base.update({"kind": "integration", "mode": "Z",
                     "bundles": bundles})
        return base, tempdir
    except Exception:
        if tempdir is not None:
            shutil.rmtree(tempdir, ignore_errors=True)
        raise


def _unique_json_name(folder, stem):
    folder = Path(folder)
    name = sanitize_name(stem) or "未命名"
    p = folder / f"{name}.json"
    if not p.exists():
        return name
    n = 2
    while (folder / f"{name} ({n}).json").exists():
        n += 1
    return f"{name} ({n})"


def _import_bundle(bundle):
    WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
    BLUEPRINTS_DIR.mkdir(parents=True, exist_ok=True)
    flow_data = copy.deepcopy(bundle["flow"]["data"])
    rename = {}
    bp_count = 0
    for bp in bundle["blueprints"]:
        old = bp["name"]
        new = _unique_json_name(BLUEPRINTS_DIR, old)
        if new != old:
            rename[old] = new
        bp_data = copy.deepcopy(bp["data"])
        bp_data["name"] = new
        if bp.get("ref") is not None and Path(bp["ref"]).is_file():
            ref_name = f"{new}_ref.png"
            shutil.copyfile(bp["ref"], BLUEPRINTS_DIR / ref_name)
            bp_data["ref_image"] = ref_name
        (BLUEPRINTS_DIR / f"{new}.json").write_text(
            json.dumps(bp_data, ensure_ascii=False, indent=1),
            encoding="utf-8")
        bp_count += 1
    for node in flow_data.get("nodes", []):
        if node.get("type") == "blueprint":
            params = node.setdefault("params", {})
            old = str(params.get("name") or "")
            if old in rename:
                params["name"] = rename[old]
    flow_new = _unique_json_name(WORKFLOWS_DIR, bundle["flow"]["name"])
    flow_data["name"] = flow_new
    (WORKFLOWS_DIR / f"{flow_new}.json").write_text(
        json.dumps(flow_data, ensure_ascii=False, indent=1),
        encoding="utf-8")
    return flow_new, bp_count


def import_package(info, selected_bundles=None):
    flows = []
    blueprints = 0
    if info["kind"] == "bundle":
        f, b = _import_bundle(info)
        flows.append(f)
        blueprints += b
    else:
        bundles = info.get("bundles", [])
        if selected_bundles is not None:
            chosen = [b for i, b in enumerate(bundles) if i in selected_bundles]
        else:
            chosen = bundles
        for b in chosen:
            f, n = _import_bundle(b)
            flows.append(f)
            blueprints += n
    try:
        BP_REPO._cache.clear()
    except Exception:
        pass
    return flows, blueprints


class ImagePreview(tk.Canvas):
    """按容器比例完整显示图片，不拉伸、不裁切。"""

    def __init__(self, parent, width=280, height=250, bg=None):
        super().__init__(parent, width=width, height=height,
                         bg=bg or "#20242c", highlightthickness=0, bd=0)
        self._paths = []
        self._index = 0
        self._photo = None
        self.bind("<Configure>", lambda e: self._draw())

    def set_paths(self, paths):
        self._paths = [p for p in paths if p]
        self._index = 0
        self._draw()

    def nav(self, delta):
        if not self._paths:
            return
        self._index = (self._index + delta) % len(self._paths)
        self._draw()

    def count_text(self):
        if not self._paths:
            return "无图"
        return f"{self._index + 1} / {len(self._paths)}"

    def _draw(self):
        self.delete("all")
        w = max(40, self.winfo_width())
        h = max(40, self.winfo_height())
        if not self._paths:
            self.create_text(w / 2, h / 2, text="没有介绍图",
                             fill="#8a94a6", font=("Microsoft YaHei", 9))
            self._photo = None
            return
        try:
            im = Image.open(self._paths[self._index]).convert("RGBA")
        except Exception:
            self.create_text(w / 2, h / 2, text="图片读取失败",
                             fill="#ff7b72", font=("Microsoft YaHei", 9))
            return
        pad = 8
        maxw, maxh = max(1, w - pad * 2), max(1, h - pad * 2)
        sw, sh = im.size
        scale = min(maxw / sw, maxh / sh)
        nw, nh = max(1, int(sw * scale)), max(1, int(sh * scale))
        try:
            resample = Image.LANCZOS if scale < 1 else Image.NEAREST
            im = im.resize((nw, nh), resample)
        except Exception:
            pass
        self._photo = ImageTk.PhotoImage(im)
        self.create_image(w / 2, h / 2, image=self._photo)
        self.create_rectangle(0, 0, w - 1, h - 1, outline="#3a4150")


def archive_imported_package(app, source, suggested_name):
    source = Path(source)
    if not source.exists():
        return None
    dest = setting_dir(app, "import_pkg_dir", "导入的包")
    try:
        if source.resolve().parent == dest.resolve():
            return None
    except Exception:
        pass
    stem = sanitize_name(suggested_name) or sanitize_name(source.stem) or "导入的包"
    if source.is_dir():
        target = dest / f"{stem}.zip"
    else:
        target = dest / f"{stem}{source.suffix or '.zip'}"
    n = 2
    base = target.stem
    while target.exists():
        target = dest / f"{base}_{n}{target.suffix}"
        n += 1
    try:
        if source.is_dir():
            with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
                for f in source.rglob("*"):
                    if f.is_file():
                        z.write(f, f"{source.name}/{f.relative_to(source)}")
        else:
            shutil.copy2(source, target)
        return target
    except Exception:
        try:
            target.unlink()
        except Exception:
            pass
        return None


class PackagePreview(tk.Toplevel):
    """拖入包后的紧凑预览卡片。"""

    def __init__(self, app, info, tempdir=None, source=None):
        super().__init__(app.root)
        self.app = app
        self.info = info
        self.tempdir = tempdir
        self.source = Path(source) if source else None
        self._bundle_vars = []
        T = app.T
        self.T = T
        self.title("导入捆绑包" if info["kind"] == "bundle" else "导入整合包")
        self.configure(bg=T("BG"))
        center_window(self, 700, 470)
        self.transient(app.root)
        self.resizable(False, False)
        try:
            self.grab_set()
        except Exception:
            pass
        self.protocol("WM_DELETE_WINDOW", self._cancel)

        head = tk.Frame(self, bg=T("BG"))
        head.pack(fill="x", padx=18, pady=(14, 4))
        mode = "捆绑包" if info["kind"] == "bundle" else "整合包"
        tk.Label(head, text=f"导入{mode}", bg=T("BG"), fg=T("ACCENT"),
                 font=app.F(14, "bold")).pack(side="left")
        tk.Label(head, text=f"  {info['version']}", bg=T("BG"),
                 fg=T("MUTED"), font=app.F(8)).pack(side="left", pady=(6, 0))
        tk.Label(head, text=mode, bg=T("CARD_HEADER"), fg=T("ACCENT"),
                 font=app.F(8, "bold"), padx=8, pady=2).pack(
                     side="right", pady=(3, 0))

        body = tk.Frame(self, bg=T("BG"))
        body.pack(fill="both", expand=True, padx=18, pady=(0, 4))

        left = tk.Frame(body, bg=T("CARD"), width=288,
                        highlightthickness=1, highlightbackground=T("BORDER"))
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        self.preview = ImagePreview(left, 270, 286, bg=T("BG2"))
        self.preview.pack(padx=8, pady=(8, 4))
        nav = tk.Frame(left, bg=T("CARD"))
        nav.pack(fill="x", padx=8, pady=(0, 6))
        ttk.Button(nav, text="‹", width=3,
                   command=lambda: self._nav(-1)).pack(side="left")
        self.img_count = tk.StringVar(value="")
        tk.Label(nav, textvariable=self.img_count, bg=T("CARD"),
                 fg=T("MUTED"), font=app.F(8)).pack(side="left", expand=True)
        ttk.Button(nav, text="›", width=3,
                   command=lambda: self._nav(1)).pack(side="right")

        right = tk.Frame(body, bg=T("BG"))
        right.pack(side="left", fill="both", expand=True, padx=(14, 0))
        tk.Label(right, text=info["name"], bg=T("BG"), fg=T("FG"),
                 font=app.F(13, "bold"), anchor="w").pack(fill="x")
        tk.Label(right, text="简介", bg=T("BG"), fg=T("MUTED"),
                 font=app.F(8), anchor="w").pack(fill="x", pady=(6, 2))
        intro = tk.Text(right, height=4, bg=T("CARD"), fg=T("FG"),
                        relief="flat", wrap="word", padx=8, pady=6,
                        highlightthickness=1,
                        highlightbackground=T("BORDER"), font=app.F(8))
        intro.pack(fill="x")
        intro.insert("1.0", info.get("intro", "") or "（没有简介）")
        intro.configure(state="disabled")

        if info["kind"] == "integration":
            tk.Label(right, text="包含的捆绑包（默认全选）", bg=T("BG"),
                     fg=T("MUTED"), font=app.F(8), anchor="w").pack(
                         fill="x", pady=(6, 2))
            box = tk.Frame(right, bg=T("CARD"), height=150,
                           highlightthickness=1,
                           highlightbackground=T("BORDER"))
            box.pack(fill="both", expand=True)
            box.pack_propagate(False)
            bc = tk.Canvas(box, bg=T("CARD"), highlightthickness=0, bd=0)
            sb = SlimScrollbar(box, command=bc.yview, bg=T("CARD"),
                               thumb=T("BORDER"), hover=T("ACCENT"))
            bc.configure(yscrollcommand=sb.set)
            sb.pack(side="right", fill="y")
            bc.pack(side="left", fill="both", expand=True)
            inner = tk.Frame(bc, bg=T("CARD"))
            win = bc.create_window((0, 0), window=inner, anchor="nw")
            inner.bind("<Configure>",
                       lambda e: bc.configure(scrollregion=bc.bbox("all")))
            bc.bind("<Configure>",
                    lambda e: bc.itemconfigure(win, width=e.width))
            for b in info.get("bundles", []):
                var = tk.BooleanVar(value=True)
                self._bundle_vars.append(var)
                row = tk.Frame(inner, bg=T("CARD"))
                row.pack(fill="x", padx=6, pady=1)
                tk.Checkbutton(
                    row, text=b["name"], variable=var, bg=T("CARD"),
                    fg=T("FG"), selectcolor=T("BG2"),
                    activebackground=T("CARD"), activeforeground=T("FG"),
                    highlightthickness=0, font=app.F(8),
                    anchor="w").pack(side="left")
                tk.Label(row, text=f"1 流程 · {len(b['blueprints'])} 蓝图",
                         bg=T("CARD"), fg=T("MUTED"),
                         font=app.F(7)).pack(side="right")
        else:
            f = info["flow"]
            tk.Label(right,
                     text=f"流程：{f['name']}\n蓝图：{len(info['blueprints'])} 个",
                     bg=T("CARD"), fg=T("FG"), font=app.F(8),
                     anchor="w", justify="left", padx=8, pady=6,
                     highlightthickness=1,
                     highlightbackground=T("BORDER")).pack(
                         fill="x", pady=(6, 0))

        foot = tk.Frame(self, bg=T("BG"))
        foot.pack(fill="x", padx=18, pady=(2, 12))
        ttk.Button(foot, text="取消", command=self._cancel).pack(side="right")
        ttk.Button(foot, text="导入", style="Accent.TButton",
                   command=self._confirm).pack(side="right", padx=(0, 8))
        tk.Label(foot, text="重名自动改名，不覆盖现有内容",
                 bg=T("BG"), fg=T("MUTED"), font=app.F(7)).pack(side="left")

        self.preview.set_paths(info.get("images", []))
        self._nav(0)

    def _nav(self, delta):
        self.preview.nav(delta)
        self.img_count.set(self.preview.count_text())

    def _confirm(self):
        selected = None
        if self.info["kind"] == "integration":
            selected = {i for i, v in enumerate(self._bundle_vars)
                        if v.get()}
            if not selected:
                messagebox.showinfo("导入", "至少选择一个捆绑包。", parent=self)
                return
        try:
            flows, bps = import_package(self.info, selected)
        except Exception as exc:
            messagebox.showerror("导入失败", str(exc), parent=self)
            return
        archived = archive_imported_package(
            self.app, self.source, self.info.get("name", "")) \
            if self.source is not None else None
        self._cleanup()
        self.destroy()
        self.app.refresh_workflow_list()
        msg = f"已导入 {len(flows)} 个流程、{bps} 个蓝图"
        if archived is not None:
            msg += f"，原始包已归档"
        self.app.toast(msg)

    def _cancel(self):
        self._cleanup()
        self.destroy()

    def _cleanup(self):
        if self.tempdir is not None:
            shutil.rmtree(self.tempdir, ignore_errors=True)
            self.tempdir = None
class ExportPackageDialog(tk.Toplevel):
    """把选中的流程导出成捆绑包 / 整合包。"""

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        T = app.T
        self.T = T
        self.title("导出包")
        self.configure(bg=T("BG"))
        center_window(self, 820, 720)
        self.transient(app.root)
        self.resizable(False, False)
        try:
            self.grab_set()
        except Exception:
            pass
        self.images = []
        self._meta_loading = False
        self._name_custom = False
        self._intro_custom = False

        head = tk.Frame(self, bg=T("BG"))
        head.pack(fill="x", padx=22, pady=(18, 6))
        tk.Label(head, text="导出包", bg=T("BG"), fg=T("ACCENT"),
                 font=app.F(16, "bold")).pack(side="left")
        tk.Label(head, text="  选 1 条流程 = 捆绑包；选多条 = 整合包",
                 bg=T("BG"), fg=T("MUTED"), font=app.F(8)).pack(
                     side="left", pady=(8, 0))
        tk.Label(head, text=f"v{APP_VERSION}", bg=T("BG"), fg=T("MUTED"),
                 font=app.F(9)).pack(side="right", pady=(6, 0))

        body = tk.Frame(self, bg=T("BG"))
        body.pack(fill="both", expand=True, padx=22, pady=(0, 8))
        left = tk.Frame(body, bg=T("CARD"), highlightthickness=1,
                        highlightbackground=T("BORDER"))
        left.pack(side="left", fill="both")
        tk.Label(left, text="选择流程（可多选）", bg=T("CARD"),
                 fg=T("MUTED"), font=app.F(8), anchor="w").pack(
                     fill="x", padx=10, pady=(8, 2))
        self.flow_list = tk.Listbox(
            left, bg=T("BG2"), fg=T("FG"), selectbackground=T("ACCENT"),
            selectforeground=T("ACCENT_FG"), relief="flat",
            highlightthickness=1, highlightbackground=T("BORDER"),
            activestyle="none", font=app.F(9), exportselection=False,
            selectmode="extended", width=30, height=18)
        self.flow_list.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        names = list_workflows()
        for n in names:
            self.flow_list.insert("end", n)
        cur = self.app.workflow_var.get()
        if cur in names:
            i = names.index(cur)
            self.flow_list.selection_set(i)
            self.flow_list.see(i)

        right = tk.Frame(body, bg=T("BG"))
        right.pack(side="left", fill="both", expand=True, padx=(16, 0))
        tk.Label(right, text="名称", bg=T("BG"), fg=T("MUTED"),
                 font=app.F(8), anchor="w").pack(fill="x")
        self.name_var = tk.StringVar(value=cur or "我的捆绑包")
        tk.Entry(right, textvariable=self.name_var, bg=T("CARD"),
                 fg=T("FG"), insertbackground=T("FG"), relief="flat",
                 highlightthickness=1, highlightbackground=T("BORDER"),
                 highlightcolor=T("ACCENT"), font=app.F(10)).pack(
                     fill="x", ipady=4, pady=(2, 10))
        tk.Label(right, text="简介", bg=T("BG"), fg=T("MUTED"),
                 font=app.F(8), anchor="w").pack(fill="x")
        self.intro = tk.Text(right, height=4, bg=T("CARD"), fg=T("FG"),
                             insertbackground=T("FG"), relief="flat",
                             wrap="word", highlightthickness=1,
                             highlightbackground=T("BORDER"),
                             highlightcolor=T("ACCENT"), font=app.F(9))
        self.intro.pack(fill="x", pady=(2, 8))
        self.flow_list.bind("<<ListboxSelect>>", self._on_flow_select)
        self._auto_name = ""
        self._auto_intro = ""
        self._apply_auto_meta(force=True)

        img_row = tk.Frame(right, bg=T("BG"))
        img_row.pack(fill="x", pady=(2, 4))
        self.img_var = tk.StringVar(value="介绍图：0 张")
        tk.Label(img_row, textvariable=self.img_var, bg=T("BG"),
                 fg=T("MUTED"), font=app.F(8)).pack(side="left")
        ttk.Button(img_row, text="选择图片…",
                   command=self._pick_images).pack(side="right")
        ttk.Button(img_row, text="›", width=2,
                   command=lambda: self._nav_img(1)).pack(
                       side="right", padx=(2, 4))
        ttk.Button(img_row, text="‹", width=2,
                   command=lambda: self._nav_img(-1)).pack(
                       side="right")

        prev_frame = tk.Frame(right, bg=T("BG2"), height=156,
                              highlightthickness=1,
                              highlightbackground=T("BORDER"))
        prev_frame.pack(fill="x", pady=(0, 4))
        prev_frame.pack_propagate(False)
        self.img_preview = ImagePreview(prev_frame, 330, 154,
                                        bg=T("BG2"))
        self.img_preview.pack(side="left", padx=4, pady=4)
        self.img_nav = tk.StringVar(value="0 / 0")
        tk.Label(prev_frame, textvariable=self.img_nav, bg=T("BG2"),
                 fg=T("MUTED"), font=app.F(7)).pack(side="bottom")

        fmt = tk.Frame(right, bg=T("BG"))
        fmt.pack(fill="x", pady=(2, 8))
        tk.Label(fmt, text="输出格式", bg=T("BG"), fg=T("MUTED"),
                 font=app.F(8)).pack(side="left")
        self.fmt_var = tk.StringVar(value="zip")
        tk.Radiobutton(fmt, text="zip", variable=self.fmt_var, value="zip",
                       bg=T("BG"), fg=T("FG"), selectcolor=T("BG2"),
                       activebackground=T("BG"), activeforeground=T("FG"),
                       font=app.F(9)).pack(side="left", padx=(8, 4))
        tk.Radiobutton(fmt, text="文件夹", variable=self.fmt_var,
                       value="folder", bg=T("BG"), fg=T("FG"),
                       selectcolor=T("BG2"), activebackground=T("BG"),
                       activeforeground=T("FG"), font=app.F(9)).pack(
                           side="left")
        tk.Label(right,
                 text="会自动带上流程引用到的蓝图和 _ref.png；同目录已有同名包时自动加序号。",
                 bg=T("BG"), fg=T("MUTED"), font=app.F(8), anchor="w",
                 justify="left", wraplength=380).pack(fill="x", pady=(4, 0))

        foot = tk.Frame(self, bg=T("BG"))
        foot.pack(fill="x", padx=22, pady=(4, 16))
        ttk.Button(foot, text="取消", command=self.destroy).pack(side="right")
        ttk.Button(foot, text="导出", style="Accent.TButton",
                   command=self._export).pack(side="right", padx=(0, 8))
        tk.Label(foot, text=f"输出到 {setting_dir(app, 'export_pkg_dir', '导出的包')}",
                 bg=T("BG"), fg=T("MUTED"), font=app.F(8)).pack(side="left")

    def _selected_flow_names(self):
        return [self.flow_list.get(i) for i in self.flow_list.curselection()]

    def _auto_meta(self, names):
        if not names:
            return "", ""
        if len(names) == 1:
            name = names[0]
            intro = f"流程：{names[0]}\n由 BLUE 图纸工坊导出。"
        else:
            name = " + ".join(names)
            if len(name) > 60:
                name = name[:59] + "…"
            intro = ("包含流程：\n" + "\n".join(f"- {n}" for n in names)
                     + "\n由 BLUE 图纸工坊导出。")
        return name, intro

    def _apply_auto_meta(self, force=False):
        names = self._selected_flow_names()
        if not names:
            return
        name, intro = self._auto_meta(names)
        old_name = getattr(self, "_auto_name", "")
        old_intro = getattr(self, "_auto_intro", "")
        cur_name = self.name_var.get()
        cur_intro = self.intro.get("1.0", "end-1c")
        # 只有字段仍然等于上一次自动生成的值时才覆盖；用户改过就保留。
        if force or not cur_name.strip() or cur_name == old_name:
            self.name_var.set(name)
        if force or not cur_intro.strip() or cur_intro == old_intro:
            self.intro.delete("1.0", "end")
            self.intro.insert("1.0", intro)
        self._auto_name = name
        self._auto_intro = intro

    def _on_flow_select(self, _event=None):
        self._apply_auto_meta()

    def _pick_images(self):
        paths = filedialog.askopenfilenames(
            parent=self, title="选择介绍图",
            filetypes=[("PNG 图片", "*.png")])
        if not paths:
            return
        for p in paths:
            if p.lower().endswith(".png") and p not in self.images:
                self.images.append(p)
        self.img_var.set(f"介绍图：{len(self.images)} 张")
        self.img_preview.set_paths(self.images)
        self.img_nav.set(self.img_preview.count_text())

    def _nav_img(self, delta):
        self.img_preview.nav(delta)
        self.img_nav.set(self.img_preview.count_text())

    def _export(self):
        idxs = list(self.flow_list.curselection())
        if not idxs:
            messagebox.showinfo("导出", "至少选择一条流程。", parent=self)
            return
        names = [self.flow_list.get(i) for i in idxs]
        name = sanitize_name(self.name_var.get())
        if not name:
            messagebox.showinfo("导出", "请填写包名称。", parent=self)
            return
        intro = self.intro.get("1.0", "end-1c").strip()
        base = setting_dir(self.app, "export_pkg_dir", "导出的包")
        base.mkdir(parents=True, exist_ok=True)
        out_dir = base / name
        out_zip = base / (name + ".zip")
        if out_dir.exists() or out_zip.exists():
            n = 2
            while ((base / f"{name} ({n})").exists()
                   or (base / f"{name} ({n}).zip").exists()):
                n += 1
            name = f"{name} ({n})"
            out_dir = base / name
            out_zip = base / (name + ".zip")
        build = base / f".blue_export_{uuid.uuid4().hex[:8]}"
        build.mkdir(parents=True, exist_ok=False)
        try:
            if len(names) == 1:
                self._make_bundle(build, names[0], name, intro, self.images)
            else:
                self._make_integration(build, names, name, intro, self.images)
            if self.fmt_var.get() == "zip":
                shutil.make_archive(str(base / name), "zip", root_dir=build)
                target = out_zip
            else:
                shutil.move(str(build), str(out_dir))
                target = out_dir
        except Exception as exc:
            shutil.rmtree(build, ignore_errors=True)
            messagebox.showerror("导出失败", str(exc), parent=self)
            return
        shutil.rmtree(build, ignore_errors=True)
        self.destroy()
        self.app.toast(f"已导出：{target.name}")
        open_in_file_manager(base)

    def _write_info(self, folder, name, intro, mode, version):
        intro = str(intro or "").replace("\r", " ").replace("\n", " ")
        text = (f"{{name}}={name}\n"
                f"{{intro}}={intro}\n"
                f"{{M}}={mode}\n"
                f"{{V}}={version}\n")
        (Path(folder) / "I.txt").write_text(text, encoding="utf-8")

    def _copy_images(self, folder, images):
        folder = Path(folder)
        for i, src in enumerate(images):
            if not Path(src).is_file():
                continue
            dst = folder / ("Intor.png" if i == 0 else f"Intor{i}.png")
            shutil.copyfile(src, dst)

    def _flow_and_blueprints(self, flow_name):
        wf = load_workflow(flow_name)
        if wf is None:
            raise RuntimeError(f"读不到流程：{flow_name}")
        data = wf.to_dict()
        refs = []
        for node in data.get("nodes", []):
            if node.get("type") != "blueprint":
                continue
            bn = str((node.get("params") or {}).get("name") or "").strip()
            if bn and bn not in refs:
                refs.append(bn)
        return data, refs

    def _make_bundle(self, folder, flow_name, bundle_name, intro, images):
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        flow_data, refs = self._flow_and_blueprints(flow_name)
        self._write_info(folder, bundle_name, intro, "K", APP_VERSION)
        self._copy_images(folder, images)
        for bp_name in refs:
            bp_path = BLUEPRINTS_DIR / f"{bp_name}.json"
            if not bp_path.is_file():
                raise RuntimeError(f"流程 {flow_name} 缺少蓝图：{bp_name}")
            try:
                bp_data = json.loads(bp_path.read_text(encoding="utf-8-sig"))
            except Exception as exc:
                raise RuntimeError(f"蓝图 {bp_name} 读取失败：{exc}")
            (folder / f"{bp_name}.json").write_text(
                json.dumps(bp_data, ensure_ascii=False, indent=1),
                encoding="utf-8")
            rn = str(bp_data.get("ref_image") or f"{bp_name}_ref.png")
            src_ref = BLUEPRINTS_DIR / rn
            if src_ref.is_file():
                bp_data["ref_image"] = src_ref.name
                (folder / f"{bp_name}.json").write_text(
                    json.dumps(bp_data, ensure_ascii=False, indent=1),
                    encoding="utf-8")
                shutil.copyfile(src_ref, folder / src_ref.name)
        (folder / f"{flow_name}.json").write_text(
            json.dumps(flow_data, ensure_ascii=False, indent=1),
            encoding="utf-8")

    def _make_integration(self, folder, flow_names, name, intro, images):
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        self._write_info(folder, name, intro, "Z", APP_VERSION)
        self._copy_images(folder, images)
        used = set()
        for flow_name in flow_names:
            sub = sanitize_name(flow_name) or "捆绑包"
            cand = sub
            n = 2
            while cand.lower() in used:
                cand = f"{sub} ({n})"
                n += 1
            used.add(cand.lower())
            self._make_bundle(folder / cand, flow_name, flow_name,
                              f"来自整合包「{name}」", images)


class FlowRunner:
    def __init__(self, app, wf, parent=None, main_source=None, status=None):
        self.app = app
        self.wf = wf
        self.parent = parent
        self.main_source = Path(main_source) if main_source else None
        self.status = status or (lambda s: None)
        self.bg = tuple(app.settings.get("bg_color", (255, 255, 255)))
        self.bg_fill = bool(app.settings.get("bg_fill", False))
        self.values = {}
        self.root = None
        self.reachable = set()
        self.start_id = None
        self.blocked_outputs = set()
        self.skipped_nodes = 0
        self.ctx = {
            "now": datetime.now(),
            "skin": "",
            "text": "",
        }
        self.exported = []
        self.run_log = []
        self.failed_node_id = None
        self.cancelled = False
        self.progress = None

    # ---------- 主流程 ----------
    def stop(self):
        self.cancelled = True
        self.status("正在停止…")

    def _ensure_progress(self):
        if self.progress is None:
            self.progress = ProgressWindow(self.app, self, [], self.wf.name)
        return self.progress

    def _show_progress_error(self, title, message, node_id=None):
        p = self._ensure_progress()
        if node_id is not None:
            p.mark_failed(node_id, message, title)
        else:
            p.show_error(title, message)

    def run(self):
        if self.main_source is not None:
            if not self.main_source.exists():
                self._show_progress_error(
                    "源文件无效", f"找不到文件：\n{self.main_source}")
                return False
            try:
                self.root = build_source_payload(self.main_source)
            except Exception as exc:
                self._show_progress_error("源文件读取失败", str(exc))
                return False
            self.ctx["skin"] = self.main_source.stem

        if not self.wf.nodes:
            self._show_progress_error("流程为空", "这个流程里还没有节点。")
            return False

        try:
            self.wf.sync_dynamic_ports()
            order = self._execution_order()
        except RuntimeError as exc:
            self._show_progress_error("无法执行", str(exc))
            return False

        # 启动后先检查明显缺少输入/参数的节点，不要让用户等到执行到一半才报错。
        issues = self._preflight_issues(order)
        if issues:
            import re as _re
            m = _re.search(r"#(\d+)", issues[0])
            if m:
                self.failed_node_id = int(m.group(1))
            self.status("流程未启动：缺少输入")
            self._show_progress_error(
                "流程缺少输入", "这些节点还不能开始：\n\n" + "\n".join(issues),
                node_id=self.failed_node_id)
            return False

        # 只把“在流程线上、会执行、带旗帜”的节点放进进度
        steps = []
        for nid in order:
            node = self.wf.nodes[nid]
            prog = getattr(node, "progress", {}) or {}
            if node.skip or not bool(prog.get("on")):
                continue
            steps.append({
                "nid": nid,
                "type": node.type,
                "node_title": NODE_TYPES.get(node.type, {}).get(
                    "title", node.type),
                "title": str(prog.get("title") or ""),
                "content": str(prog.get("content") or ""),
            })
        if steps:
            self.progress = ProgressWindow(self.app, self, steps, self.wf.name)

        current_nid = None
        for nid in order:
            if nid not in self.reachable:
                if self.progress is not None:
                    self.progress.drop_step(nid)
                continue
            if self.cancelled:
                if self.progress is not None:
                    self.progress.finish(False, "已停止")
                self.status("已停止")
                return False
            node = self.wf.nodes[nid]
            info = NODE_TYPES.get(node.type, {})
            try:
                if node.skip and node.type not in ("make", "break"):
                    self.status(f"跳过：{info.get('title', node.type)}")
                    self._passthrough(node)
                    continue
                self.status(f"执行：{info.get('title', node.type)}")
                if self.progress is not None:
                    self.progress.set_current(nid)
                current_nid = nid
                if self.parent is not None:
                    try:
                        self.parent.update_idletasks()
                    except Exception:
                        pass
                handler = getattr(self, "_run_" + node.type, None)
                if handler is None:
                    raise RuntimeError(f"未知节点类型：{node.type}")
                if handler(node) is False:
                    if self.progress is not None:
                        self.progress.finish(False, "已取消")
                    return False
                if self.cancelled:
                    if self.progress is not None:
                        self.progress.finish(False, "已停止")
                    self.status("已停止")
                    return False
                if self.progress is not None:
                    self.progress.mark_done(nid)
            except TemplateError as exc:
                self.failed_node_id = nid
                self._show_progress_error("命名模板出错", str(exc), nid)
                return False
            except RuntimeError as exc:
                self.failed_node_id = nid
                self._show_progress_error("执行失败", str(exc), nid)
                return False
            except Exception as exc:
                self.failed_node_id = nid
                traceback.print_exc()
                self._show_progress_error(
                    "执行失败", f"{node.type} 节点出错：\n{exc}", nid)
                return False
            current_nid = None

        self.status("完成")
        if self.progress is not None:
            self.progress.finish(True)
        return True

    def _refresh_reachable(self):
        if self.start_id is None:
            return
        adj = {}
        for a, ap, b, _bp in self.wf.edges:
            if (a, ap) in self.blocked_outputs:
                continue
            adj.setdefault(a, []).append(b)
        seen = {self.start_id}
        stack = [self.start_id]
        while stack:
            cur = stack.pop()
            for nxt in adj.get(cur, ()):
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        self.reachable = seen
        if self.progress is not None:
            for step in list(self.progress.steps):
                if step["nid"] not in seen:
                    self.progress.drop_step(step["nid"])

    # ---------- 只执行连在流程线上的节点 ----------
    def _execution_order(self):
        targets = {e[2] for e in self.wf.edges}
        roots = [nid for nid in self.wf.nodes if nid not in targets]
        if not roots:
            raise RuntimeError("流程是环形的，找不到起点")

        def has_out(nid):
            return any(e[0] == nid for e in self.wf.edges)

        cand = roots
        if self.main_source is not None:
            with_out = [n for n in roots if has_out(n)]
            if with_out:
                cand = with_out
        else:
            sources = [n for n in roots
                       if self.wf.nodes[n].type == "source"]
            with_out = [n for n in sources if has_out(n)]
            if with_out:
                cand = with_out
            elif sources:
                cand = sources

        start = min(cand, key=lambda n: (self.wf.nodes[n].x, n))
        self.start_id = start
        adj = {}
        for a, _ap, b, _bp in self.wf.edges:
            adj.setdefault(a, []).append(b)
        seen = {start}
        stack = [start]
        while stack:
            cur = stack.pop()
            for nxt in adj.get(cur, ()):
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        self.reachable = seen

        order = [nid for nid in self.wf.topo_order() if nid in seen]
        self.skipped_nodes = len(self.wf.nodes) - len(order)
        if self.skipped_nodes:
            self.status(f"跳过 {self.skipped_nodes} 个没连在流程线上的节点")
        return order

    # ---------- 取值 / 存值 ----------
    def _in(self, node, key, kind="image"):
        edge = self.wf.edge_to(node.id, key)
        if edge is not None:
            return self.values.get((edge[0], edge[1]))
        if kind == "image":
            return self.root
        return ""

    def _node_text_values(self, node):
        values = {}
        for tinfo in node_texts(node):
            val = self._in(node, tinfo["key"], "text")
            values[tinfo["name"]] = val
            values[tinfo["key"]] = val
            if tinfo["key"] == "text":
                values["Text"] = val
        return values

    def _out(self, node, key, value):
        self.values[(node.id, key)] = value

    def _passthrough(self, node):
        ins, outs = node_ports(node)
        for port in outs:
            if port.kind == "image":
                self._out(node, port.key, self._in(node, "image", "image"))
            else:
                self._out(node, port.key, self._in(node, port.key, "text"))

    def _preflight_issues(self, order):
        issues = []
        source_ready = self.root is not None
        for nid in order:
            node = self.wf.nodes.get(nid)
            if node is not None and not node.skip and node.type == "source":
                path = str((node.params or {}).get("path", "") or "").strip()
                if self.main_source is not None or (path and Path(path).exists()):
                    source_ready = True
        for nid in order:
            node = self.wf.nodes.get(nid)
            if node is None or node.skip:
                continue
            label = NODE_TYPES.get(node.type, {}).get("title", node.type)
            params = node.params or {}
            if node.type == "source":
                path = str(params.get("path", "") or "").strip()
                if not self.main_source and not path:
                    issues.append(f"#{nid} {label}：没有选择皮肤文件")
                elif not self.main_source and path and not Path(path).exists():
                    issues.append(f"#{nid} {label}：找不到文件 {path}")
            elif node.type == "blueprint":
                name = str(params.get("name", "") or "").strip()
                if not name:
                    issues.append(f"#{nid} {label}：没有选择蓝图")
                elif BP_REPO.load(name) is None:
                    issues.append(f"#{nid} {label}：蓝图不存在（{name}）")
            elif node.type == "condition":
                if not str(params.get("expr", "") or "").strip():
                    issues.append(f"#{nid} {label}：条件表达式为空")
            if node.type in ("blueprint", "autotrim", "autoborder", "autopack",
                             "upscale", "rename", "export"):
                if self.wf.edge_to(nid, "image") is None and not source_ready:
                    issues.append(f"#{nid} {label}：图像输入没有连接")
        return issues

    def _need_payload(self, node, key="image", label="图像"):
        payload = self._in(node, key)
        if not isinstance(payload, Payload) or not payload.items:
            raise RuntimeError(
                f"{NODE_TYPES.get(node.type, {}).get('title', node.type)}"
                f"节点没有“{label}”输入。")
        return payload

    # ---------- 各节点 ----------
    def _run_source(self, node):
        if self.root is not None:
            self._out(node, "image", self.root)
            return True
        path = str((node.params or {}).get("path", "") or "").strip()
        if not path:
            raise RuntimeError("源文件节点还没有选择皮肤 PNG。")
        p = Path(path)
        if not p.exists():
            raise RuntimeError(f"找不到皮肤文件：\n{p}")
        payload = build_source_payload(p)
        self.ctx["skin"] = p.stem
        self.root = payload
        self._out(node, "image", payload)
        return True

    def _run_pause(self, node):
        p = node.params or {}
        image = self._in(node, "image")
        mode = p.get("mode", "询问")
        message = str(p.get("message", "") or "完成后点继续")
        payload = image if isinstance(image, Payload) else None
        default_answer = str(p.get("default", "") or "")
        live_payload = None
        if payload is not None:
            live_payload = Payload([it for it in payload.items if not it.empty])
        # 没有有效图片：后续节点都跳过，不弹暂停。
        if payload is not None and not live_payload.items:
            self.ctx["text"] = default_answer
            self._out(node, "image", image)
            self._out(node, "answer", default_answer)
            return True
        folder = None
        if (self.wf.edge_to(node.id, "image") is not None
                and live_payload is not None and live_payload.items):
            try:
                folder = self._export_pause_images(node, live_payload)
            except Exception as exc:
                self.status(f"暂停图片导出失败：{exc}")
                folder = None
            if folder is not None and bool(p.get("open_folder", False)):
                open_in_file_manager(folder)
        if self.progress is None:
            self.progress = ProgressWindow(self.app, self, [], self.wf.name)
        ok, answer = self.progress.ask_pause(
            mode, message, default_answer, folder)
        if not ok:
            self.status("已取消")
            return False
        if folder is not None:
            live_image = self._reload_pause_images(folder, live_payload)
            if payload is not None:
                rebuilt = []
                live_iter = iter(live_image.items)
                for orig in payload.items:
                    if orig.empty:
                        rebuilt.append(orig.copy())
                    else:
                        rebuilt.append(next(live_iter, orig.copy()))
                image = Payload(rebuilt)
            else:
                image = live_image
        self.ctx["text"] = answer
        self._out(node, "image", image)
        self._out(node, "answer", answer)
        return True

    def _export_pause_images(self, node, payload):
        now = self.ctx.get("now") or datetime.now()
        base = SCRIPT_DIR / "临时"
        stem = sanitize_name(
            f"暂停_{self.wf.name}_{node.id}_{now.strftime('%H%M%S')}") or "暂停"
        folder = base / stem
        n = 2
        while folder.exists():
            folder = base / f"{stem}_{n}"
            n += 1
        folder.mkdir(parents=True, exist_ok=True)
        for i, item in enumerate(payload.items, 1):
            name = sanitize_name(item.name) or f"图{i}"
            item.image.convert("RGBA").save(folder / f"{i:02d}_{name}.png")
        return folder

    def _reload_pause_images(self, folder, payload):
        files = sorted(p for p in folder.glob("*.png") if p.is_file())
        if not files:
            self.status("暂停文件夹里没有 PNG，继续用原图")
            return payload
        items = []
        for i, path in enumerate(files):
            try:
                image = load_rgba(path)
            except Exception:
                continue
            old = payload.items[i] if i < len(payload.items) else None
            if old is not None:
                items.append(ImageItem(old.name, image, old.part,
                                       old.px_scale, old.result))
            else:
                items.append(ImageItem(path.stem, image))
        if not items:
            return payload
        return Payload(items)

    def _pause_dialog(self, mode, message, default, folder):
        T = self.app.T
        win = tk.Toplevel(self.parent)
        win.title("暂停")
        win.configure(bg=T("BG"))
        win.transient(self.parent)
        win.resizable(False, False)
        center_window(win, 560, 300 if folder is not None else 200)

        body = tk.Frame(win, bg=T("BG"))
        body.pack(fill="both", expand=True, padx=22, pady=18)
        tk.Label(body, text=message, bg=T("BG"), fg=T("FG"),
                 font=self.app.F(11), wraplength=500, justify="left",
                 anchor="w").pack(fill="x")
        if folder is not None:
            tk.Label(body, text="当前图片已导出到这里，改完点继续：",
                     bg=T("BG"), fg=T("MUTED"), font=self.app.F(9),
                     anchor="w").pack(fill="x", pady=(14, 2))
            tk.Label(body, text=str(folder), bg=T("BG"), fg=T("ACCENT"),
                     font=self.app.F(9), wraplength=500, justify="left",
                     anchor="w").pack(fill="x")
            ttk.Button(body, text="打开文件夹",
                       command=lambda: open_in_file_manager(folder)).pack(
                           anchor="w", pady=(6, 0))

        answer_var = tk.StringVar(value=default)
        if mode != "提示":
            entry = tk.Entry(body, textvariable=answer_var, bg=T("BG2"),
                             fg=T("FG"), insertbackground=T("FG"),
                             relief="flat", highlightthickness=1,
                             highlightbackground=T("BORDER"),
                             highlightcolor=T("ACCENT"), font=self.app.F(10))
            entry.pack(fill="x", pady=(12, 0), ipady=4)
            entry.focus_set()
            entry.select_range(0, "end")

        result = {"ok": False, "answer": ""}
        row = tk.Frame(body, bg=T("BG"))
        row.pack(side="bottom", fill="x", pady=(14, 0))

        def ok():
            result["ok"] = True
            result["answer"] = answer_var.get()
            win.destroy()

        ttk.Button(row, text="继续" if mode == "提示" else "确定",
                   style="Accent.TButton", command=ok).pack(side="right")
        ttk.Button(row, text="取消", command=win.destroy).pack(
            side="right", padx=(0, 8))
        win.bind("<Return>", lambda e: ok())
        win.bind("<Escape>", lambda e: win.destroy())
        win.protocol("WM_DELETE_WINDOW", win.destroy)
        win.grab_set()
        win.wait_window()
        return result["ok"], result["answer"]

    def _run_blueprint(self, node):
        name = str((node.params or {}).get("name", "") or "").strip()
        if not name:
            raise RuntimeError("蓝图节点还没有选择蓝图。")
        bp = BP_REPO.load(name, force=True)
        if bp is None:
            raise RuntimeError(f"蓝图不存在或读取失败：{name}")
        payload = self._need_payload(node)
        if len(payload.items) > 1:
            self.status("蓝图只取第一张图")
        item = payload.items[0]
        if item.empty:
            # 空图不进入蓝图，保留 delete_me 占位给后面的节点跳过。
            self._out(node, "group", Payload([item.copy()]))
            return True
        text = self._in(node, "text", "text") or ""
        if not isinstance(text, str):
            text = format_value(text)
        self.ctx["text"] = text
        if not self.ctx.get("skin"):
            self.ctx["skin"] = item.name
        ports, group = run_blueprint(
            bp, item.image, text, self.ctx,
            extra_text=self._node_text_values(node))
        for rid, result_payload in ports.items():
            self._out(node, f"res:{rid}", result_payload)
        self._out(node, "group", group)
        return True

    def _run_make(self, node):
        ins, _outs = node_ports(node)
        merged = Payload()
        for port in ins:
            if self.wf.edge_to(node.id, port.key) is None:
                continue
            value = self._in(node, port.key)
            if isinstance(value, Payload):
                merged.extend(value)
        self._out(node, "group", merged)
        return True

    def _run_break(self, node):
        payload = None
        if self.wf.edge_to(node.id, "group") is not None:
            payload = self._in(node, "group")
        items = list(payload.items) if isinstance(payload, Payload) else []
        _ins, outs = node_ports(node)
        for i, port in enumerate(outs):
            if i >= len(items):
                self._out(node, port.key, Payload([]))
            elif i == len(outs) - 1:
                self._out(node, port.key, Payload(items[i:]))
            else:
                self._out(node, port.key, Payload([items[i]]))
        return True

    def _run_condition(self, node):
        payload = self._in(node, "image")
        if not isinstance(payload, Payload):
            payload = Payload([])
        values = self._node_text_values(node)
        for tinfo in condition_texts(node):
            if tinfo["name"] and tinfo["name"].lower() not in values:
                values[tinfo["name"].lower()] = values.get(
                    tinfo["name"], "")
        expr = str((node.params or {}).get("expr", "") or "")
        if not any(not it.empty for it in payload.items):
            # 全部是空图：不计算条件，两边都带着占位继续（后续节点会跳过）。
            self._out(node, "if", payload)
            self._out(node, "else", payload)
            self.status("判断已跳过：没有有效图片")
            return True
        try:
            result = bool(eval_condition(expr, values))
        except ConditionError as exc:
            raise RuntimeError(f"判断条件出错：{exc}") from exc
        if node.skip:
            self._out(node, "if", payload)
            self._out(node, "else", payload)
            self.status(f"判断已跳过：{expr}")
            return True
        if_result = Payload([it for it in payload.items
                             if it.empty or result])
        else_result = Payload([it for it in payload.items
                               if it.empty or not result])
        self._out(node, "if", if_result)
        self._out(node, "else", else_result)
        blocked = "else" if result else "if"
        self.blocked_outputs.add((node.id, blocked))
        self._refresh_reachable()
        self.status(f"判断：{expr} → {'if' if result else 'else'}")
        return True

    def _run_autotrim(self, node):
        payload = self._need_payload(node)
        out = Payload()
        for item in payload.items:
            if item.empty:
                out.add(item.copy())
                continue
            old_size = item.image.size
            cropped = auto_trim_image(item.image, self.bg)
            if cropped is None:
                out.add(make_empty_item(item))
                self.run_log.append(f"自动裁白 #{node.id}：空图 → delete_me")
                continue
            new = item.copy()
            new.image = cropped
            out.add(new)
            if cropped.size == old_size:
                self.run_log.append(f"自动裁白 #{node.id}：无变化，保持 {old_size[0]}×{old_size[1]}")
            else:
                self.run_log.append(f"自动裁白 #{node.id}：{old_size[0]}×{old_size[1]} → {cropped.width}×{cropped.height}")
        self._out(node, "image", out)
        return True

    def _run_autopack(self, node):
        payload = self._need_payload(node)
        try:
            gap = max(0, int(float((node.params or {}).get("gap", 4))))
        except (TypeError, ValueError):
            gap = 4
        diag = bool((node.params or {}).get("diag", False))
        out = Payload()
        for item in payload.items:
            if item.empty:
                out.add(item.copy())
                continue
            old_size = item.image.size
            try:
                packed = auto_pack_image(item.image, self.bg, gap=gap,
                                         diag=diag,
                                         cancel=lambda: self.cancelled)
            except PackingCancelled:
                return False
            if self.cancelled:
                return False
            if packed is None:
                out.add(make_empty_item(item))
                self.run_log.append(f"自动装箱 #{node.id}：空图 → delete_me")
                continue
            new = item.copy()
            new.image = packed
            out.add(new)
            if packed.size == old_size:
                self.run_log.append(f"自动装箱 #{node.id}：无改善/装不下，保持 {old_size[0]}×{old_size[1]}")
            else:
                self.run_log.append(f"自动装箱 #{node.id}：{old_size[0]}×{old_size[1]} → {packed.width}×{packed.height}")
        self._out(node, "image", out)
        return True

    def _run_autoborder(self, node):
        payload = self._need_payload(node)
        try:
            thickness = max(0, int(float((node.params or {}).get("thickness", 4))))
        except (TypeError, ValueError):
            thickness = 4
        out = Payload()
        for item in payload.items:
            if item.empty:
                out.add(item.copy())
                continue
            new = item.copy()
            old_size = item.image.size
            if thickness > 0:
                src = item.image.convert("RGBA")
                w, h = src.size
                canvas = Image.new("RGBA", (w + thickness * 2, h + thickness * 2),
                                   _bg_rgb(self.bg) + (255,))
                canvas.alpha_composite(src, (thickness, thickness))
                new.image = canvas
                self.run_log.append(f"增加边缘 #{node.id}：{w}×{h} → {canvas.width}×{canvas.height}（厚度 {thickness}）")
            out.add(new)
        self._out(node, "image", out)
        return True

    def _run_upscale(self, node):
        try:
            factor = int(float((node.params or {}).get("factor", 4)))
        except (TypeError, ValueError):
            factor = 4
        factor = max(1, min(64, factor))
        payload = self._need_payload(node)
        scaled = Payload([it.copy() if it.empty else it.scaled(factor)
                          for it in payload.items])
        self._out(node, "image", scaled)
        return True

    def _run_rename(self, node):
        payload = self._need_payload(node)
        pattern = str((node.params or {}).get("pattern", "") or "{Skin}_{Name}")
        indexed = bool((node.params or {}).get("indexed", True))
        text = self._in(node, "text", "text") or ""
        if not isinstance(text, str):
            text = format_value(text)
        out = Payload()
        used = {}
        for idx, item in enumerate(payload.items, 1):
            if item.empty:
                out.add(item.copy(name=DELETE_ITEM_NAME))
                continue
            variables = item_variables(item, text, self.ctx, idx)
            variables.update(self._node_text_values(node))
            name = sanitize_name(render_template(pattern, variables)) or item.name
            if name in used:
                used[name] += 1
                if indexed:
                    name = f"{name}_{used[name]}"
            else:
                used[name] = 1
            out.add(item.copy(name=name))
        self._out(node, "image", out)
        return True

    def _run_export(self, node):
        payload = self._need_payload(node)
        p = node.params or {}
        text = self._in(node, "text", "text") or ""
        if not isinstance(text, str):
            text = format_value(text)
        skin = self.ctx.get("skin", "") or "结果"

        node_vars = self._node_text_values(node)
        try:
            text = render_template(text, node_vars)
        except Exception:
            pass
        dir_tpl = str(p.get("dir", "") or "").strip()
        base_vars = {
            "Skin": skin, "Text": text, "Name": skin,
            "Time": self.ctx["now"].strftime("%Y%m%d%H%M"),
            "Date": self.ctx["now"].strftime("%Y%m%d"),
        }
        base_vars.update(node_vars)
        if dir_tpl:
            base = resolve_out_dir(render_template(dir_tpl, base_vars))
        else:
            base = setting_dir(self.app, "export_dir", "导出")
        text_name = sanitize_name(text)
        if text_name:
            outdir = base / text_name
        elif dir_tpl:
            outdir = base
        else:
            outdir = base / (sanitize_name(skin) or "结果")
        outdir.mkdir(parents=True, exist_ok=True)

        pattern = str(p.get("pattern", "") or "").strip()
        overwrite = bool(p.get("overwrite", False))
        used = {}
        written = []
        skipped = 0

        dead_written = False
        for idx, item in enumerate(payload.items, 1):
            if item.empty:
                # 空图不参与文件和命名模板，最终只落一个 delete_me 占位。
                if dead_written:
                    continue
                dead_written = True
                target = outdir / "delete_me.png"
                if target.exists() and not overwrite:
                    skipped += 1
                    continue
                try:
                    image = item.image
                    if self.bg_fill:
                        image = flatten_on_bg(image, self.bg)
                    image.save(target)
                except Exception as exc:
                    raise RuntimeError(f"保存失败：{target}\n{exc}") from exc
                written.append(target)
                continue
            variables = item_variables(item, text, self.ctx, idx)
            variables.update(node_vars)
            if pattern:
                name = render_template(pattern, variables)
            elif item.part == "skin" and item.name == skin:
                name = default_image_name(item, skin, idx)
            else:
                name = item.name or default_image_name(item, skin, idx)
            name = sanitize_name(name) or f"result{idx}"
            if item.result and len({it.result for it in payload.items}) > 1:
                if name in used:
                    name = f"{sanitize_name(item.result)}_{name}"
            if name in used:
                used[name] += 1
                name = f"{name}_{used[name]}"
            else:
                used[name] = 1
            if not name.lower().endswith(".png"):
                name += ".png"
            target = outdir / name
            if target.exists() and not overwrite:
                skipped += 1
                continue
            try:
                image = item.image
                if self.bg_fill:
                    image = flatten_on_bg(image, self.bg)
                image.save(target)
            except Exception as exc:
                raise RuntimeError(f"保存失败：{target}\n{exc}") from exc
            written.append(target)

        summary = f"已导出 {len(written)} 张到：\n{outdir}"
        if skipped:
            summary += f"\n\n跳过已存在：{skipped} 张（导出节点里可开“同名覆盖”）"
        self.exported.extend(written)
        self.status(f"导出 {len(written)} 张")
        if self._ensure_progress().ask_export(summary, outdir):
            open_in_file_manager(outdir)
        return True



# ====================================================================
# 绘图小工具
# ====================================================================

def round_rect(canvas, x1, y1, x2, y2, r=10, **kw):
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [
        x1 + r, y1, x2 - r, y1, x2, y1,
        x2, y1 + r, x2, y2 - r, x2, y2,
        x2 - r, y2, x1 + r, y2, x1, y2,
        x1, y2 - r, x1, y1 + r, x1, y1,
    ]
    return canvas.create_polygon(pts, smooth=True, splinesteps=18, **kw)


class LayerList(tk.Canvas):
    """PS 风格的图层列表：每行都有拖动柄、图层名和缩略图。"""
    ROW_H = 56

    def __init__(self, parent, bg2, fg, muted, accent, accent_fg, border,
                 font, **kw):
        super().__init__(parent, bg=bg2, height=self.ROW_H * 3, width=360,
                         highlightthickness=1, highlightbackground=border,
                         bd=0, **kw)
        self._c = dict(bg2=bg2, fg=fg, muted=muted, accent=accent,
                       accent_fg=accent_fg, border=border, font=font)
        self.rows = []
        self.thumbs = []
        self.selected = -1
        self._photos = []
        self._drop_slot = None
        self._select_cb = None
        super().bind("<Button-1>", self._on_click, add="+")
        super().bind("<Configure>", lambda e: self._redraw(), add="+")

    def bind(self, sequence=None, function=None, add=None):
        if sequence == "<<ListboxSelect>>":
            self._select_cb = function
            return
        # Keep the internal click handler and user drag bindings alive together.
        super().bind(sequence, function, "+")

    def _on_click(self, event):
        if not self.rows:
            return
        idx = self.nearest(event.y)
        if 0 <= idx < len(self.rows):
            self.selected = idx
            self._redraw()
            if self._select_cb is not None:
                self._select_cb()

    def delete(self, start, end=None):
        self.rows = []
        self.thumbs = []
        self.selected = -1
        self._photos = []
        super().delete("all")

    def insert(self, where, text):
        self.rows.append(str(text))
        self._redraw()

    def set_thumbs(self, images):
        self.thumbs = list(images or [])
        self._redraw()

    def curselection(self):
        return (self.selected,) if 0 <= self.selected < len(self.rows) else ()

    def selection_clear(self, start, end=None):
        self.selected = -1
        self._redraw()

    def selection_set(self, index):
        if 0 <= int(index) < len(self.rows):
            self.selected = int(index)
            self._redraw()

    def see(self, index):
        pass

    def nearest(self, y):
        if not self.rows:
            return -1
        return max(0, min(len(self.rows) - 1, int(y // self.ROW_H)))

    def _redraw(self):
        super().delete("all")
        c = self._c
        w = max(240, self.winfo_width())
        self._photos = []
        for i, text in enumerate(self.rows):
            y = i * self.ROW_H
            sel = i == self.selected
            fill = c["accent"] if sel else c["bg2"]
            fg = c["accent_fg"] if sel else c["fg"]
            self.create_rectangle(1, y + 1, w - 1, y + self.ROW_H - 1,
                                  fill=fill, outline="")
            self.create_text(10, y + self.ROW_H // 2, text="⠿", anchor="w",
                             fill=fg, font=c["font"])
            self.create_text(28, y + self.ROW_H // 2 - 6, text=text, anchor="w",
                             fill=fg, font=c["font"])
            if i < len(self.thumbs) and self.thumbs[i] is not None:
                try:
                    im = self.thumbs[i].copy()
                    im.thumbnail((46, 46), Image.NEAREST)
                    photo = ImageTk.PhotoImage(im)
                    self._photos.append(photo)
                    self.create_image(w - 30, y + self.ROW_H // 2,
                                      image=photo, anchor="center")
                except Exception:
                    pass
        if self._drop_slot is not None:
            y = max(0, min(len(self.rows), int(self._drop_slot))) * self.ROW_H
            self.create_line(4, y, w - 4, y, fill=c["accent"], width=2)

    def drop_slot(self, y):
        if not self.rows:
            return 0
        return max(0, min(len(self.rows), int((y + self.ROW_H / 2) // self.ROW_H)))

    def set_drop_slot(self, slot):
        self._drop_slot = slot
        self._redraw()


class RoundedCard(tk.Canvas):
    """带圆角背景的容器；内容放在 .body 里，保留至少 8px 内边距。"""
    def __init__(self, parent, width, bg, border, radius=12, **kw):
        super().__init__(parent, bg=parent.cget("bg"), width=width,
                         highlightthickness=0, bd=0, **kw)
        self._card_bg = bg
        self._card_border = border
        self._card_radius = radius
        self.body = tk.Frame(self, bg=bg)
        self._body_win = self.create_window(8, 8, window=self.body, anchor="nw")
        self.bind("<Configure>", self._on_round_resize)
        self.bind("<Map>", self._on_round_resize, add="+")

    def _on_round_resize(self, _event=None):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 2 or h < 2:
            return
        self.delete("round_bg")
        round_rect(self, 1, 1, w - 1, h - 1, self._card_radius,
                   fill=self._card_bg, outline=self._card_border,
                   width=1, tags=("round_bg",))
        self.tag_lower("round_bg")
        self.coords(self._body_win, 8, 8)
        self.itemconfigure(self._body_win, width=max(1, w - 16),
                           height=max(1, h - 16))


def curve_points(x1, y1, x2, y2):
    dx = x2 - x1
    c = max(14.0, min(90.0, abs(dx) * 0.55))
    return (x1, y1, x1 + c, y1, x2 - c, y2, x2, y2)


def truncate(text, limit):
    text = str(text)
    return text if len(text) <= limit else text[:limit - 1] + "…"


def center_window(win, width, height):
    try:
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
    except Exception:
        return
    # 高 DPI / 小屏幕：别把窗口撑出屏幕。调用方仍可按需设置 minsize。
    width = min(int(width), max(320, sw - 24))
    height = min(int(height), max(240, sh - 56))
    x = max(0, (sw - width) // 2)
    y = max(0, min((sh - height) // 3, sh - height - 32))
    win.geometry(f"{width}x{height}+{x}+{y}")


# ====================================================================
# 通用：悬停提示与编辑历史
# ====================================================================

TERM_TIPS = {
    "blueprint": "蓝图：把示例图上的选区、矩形贴到画布，排好位置、图层顺序和命名。只决定拼成什么样。",
    "source": "源文件：整张皮肤 PNG。主界面选过源文件时，优先用主界面的那一张。",
    "pause": "暂停：在进度窗里问名字、提示或改图。有图输入时，当前图会写到 临时/。",
    "make": "Make 合并：把最多 16 个图像 / 图组输入合成一组。没接的输入跳过。",
    "break": "Break 拆分：把上游图组拆成多张图。输出口数量跟着上游自动变。",
    "autotrim": "自动裁白：裁掉四边和「设置 → 导出背景」相同的颜色。名字来自旧叫法，裁的不一定是白色。",
    "autoborder": "增加边缘：在四周加上「设置 → 导出背景」颜色，厚度可调；是自动裁白的反向操作。",
    "autopack": "自动装箱：把被导出背景色隔开的元素重新摆紧。不旋转、不合并多张图；装不下或没变好时保持原图。",
    "upscale": "放大：整张图按整数倍放大。放蓝图前会改变 L/W；放蓝图后不影响名字。",
    "rename": "重命名：按模板给这一组图改名。{Text} 只取本节点自己的 Text 输入。",
    "judge": "判断：按表达式走 if / else，只放行选中的分支。支持 Text 和图像输入。",
    "export": "导出：把图写到文件夹；字符输入是文件夹名，图片名默认用图自己的名字。",
    "input": "输入：示例皮肤和选区只用于设计时参照，运行时不读取这张示例图。",
    "canvas": "画布：输出图的尺寸。把选区或矩形贴上来，图层最上面的一行压在最上层。",
    "result": "Result：一张画布对应一张输出图；命名模板写在这里，例如 {Skin}_{L}x{W}。",
    "rect": "矩形：纯色块、描边或蒙版。可以作为画布素材，也可以只用来遮挡下层。",
}

HUB_LABELS = {
    "src": "源文件", "pick": "选择源文件", "edit": "编辑流程",
    "run": "启动流程", "flow": "流程下拉", "plus": "新建流程",
    "tool_bp": "蓝图编辑器", "tool_am": "资源管理器",
    "tool_export": "导出包", "tool_about": "关于",
    "tool_doc": "使用教程", "tool_set": "设置",
}

HUB_TIPS = {
    "src": "源文件：整张 Minecraft 皮肤 PNG。也可以把图片文件拖进来。\nCtrl+O 选择源文件。",
    "edit": "编辑流程：打开节点图，串起源文件、蓝图、处理和导出。\nCtrl+E 打开流程编辑器。",
    "run": "启动流程：用当前源文件和所选流程跑一遍。\nF5 启动。",
    "flow": "流程：决定这次按什么顺序处理。流程和蓝图分开保存，可以分享或导出成包。",
    "tool_bp": "蓝图编辑器：框选区、贴到画布、排图层顺序，并给每张 Result 写命名模板。\nCtrl+B 打开。",
    "tool_am": "资源管理器：浏览导出的 PNG、管理文件夹映射和文件。\nCtrl+M 打开。",
    "tool_export": "导出包：选一条流程是捆绑包，选多条是整合包；自动带上引用的蓝图。\nCtrl+Shift+E 打开。",
    "plus": "新建流程：创建一条新的流程 JSON。",
    "pick": "选择源文件；也可以把皮肤图片直接拖进窗口。",
    "tool_about": "关于 BLUE 的版本与项目说明。",
    "tool_doc": "打开内置使用教程。",
    "tool_set": "设置主题、导出背景（联动自动裁白 / 增加边缘 / 自动装箱）、文件夹位置和软件更新。",
}


class FloatingTip:
    """跟着鼠标 / 控件出现的只读提示，不接收焦点。"""

    def __init__(self, app, owner):
        self.app = app
        self.owner = owner
        self.win = None
        self.text = ""

    def show(self, text, x_root, y_root):
        if not text:
            self.hide()
            return
        try:
            if self.win is None or not self.win.winfo_exists():
                T = self.app.T
                self.win = tk.Toplevel(self.owner)
                self.win.overrideredirect(True)
                self.win.attributes("-topmost", True)
                self.win.configure(bg=self.app.T("BORDER"))
                self.label = tk.Label(
                    self.win, bg=T("CARD"), fg=T("FG"),
                    font=self.app.F(9), justify="left", anchor="w",
                    wraplength=310, padx=10, pady=7)
                self.label.pack(padx=1, pady=1)
            if text != self.text:
                self.label.configure(text=text)
                self.text = text
                self.win.update_idletasks()
            wid = self.win.winfo_reqwidth()
            hgt = self.win.winfo_reqheight()
            sw = self.win.winfo_screenwidth()
            sh = self.win.winfo_screenheight()
            x = min(max(8, int(x_root) + 14), sw - wid - 8)
            y = int(y_root) + 18
            if y + hgt > sh - 8:
                y = int(y_root) - hgt - 12
            self.win.geometry(f"+{max(0, x)}+{max(0, y)}")
            self.win.lift()
        except Exception:
            self.hide()

    def hide(self):
        try:
            if self.win is not None and self.win.winfo_exists():
                self.win.destroy()
        except Exception:
            pass
        self.win = None
        self.text = ""


class HoverTip:
    """给普通 Tk 控件加延迟悬停提示。"""

    def __init__(self, app, widget, text, delay=500):
        self.app = app
        self.widget = widget
        self.text = text
        self.delay = delay
        self.job = None
        self.tip = FloatingTip(app, widget)
        widget.bind("<Enter>", self._enter, add="+")
        widget.bind("<Leave>", self._leave, add="+")
        widget.bind("<ButtonPress>", self._leave, add="+")
        widget.bind("<Destroy>", self._leave, add="+")

    def _enter(self, _event=None):
        self._cancel()
        try:
            self.job = self.widget.after(self.delay, self._show)
        except Exception:
            pass

    def _show(self):
        self.job = None
        try:
            if not self.widget.winfo_exists():
                return
            self.tip.show(self.text, self.widget.winfo_rootx() + 12,
                          self.widget.winfo_rooty() + self.widget.winfo_height())
        except Exception:
            pass

    def _leave(self, _event=None):
        self._cancel()
        self.tip.hide()

    def _cancel(self):
        if self.job is not None:
            try:
                self.widget.after_cancel(self.job)
            except Exception:
                pass
            self.job = None


class EditHistoryMixin:
    """快照式撤销 / 重做。编辑器把 dirty 设回 True 时自动记一笔。"""

    HISTORY_LIMIT = 80
    HISTORY_DELAY = 220

    def _history_setup(self):
        self._dirty = False
        self._undo_stack = []
        self._redo_stack = []
        self._history_job = None
        self._history_applying = False
        self._history_ready = True
        self._history_current = self._history_snapshot()

    @property
    def dirty(self):
        return getattr(self, "_dirty", False)

    @dirty.setter
    def dirty(self, value):
        self._dirty = bool(value)
        if (value and getattr(self, "_history_ready", False)
                and not getattr(self, "_history_applying", False)):
            self._schedule_history()

    def _history_snapshot(self):
        raise NotImplementedError

    def _history_restore(self, state):
        raise NotImplementedError

    def _schedule_history(self):
        job = getattr(self, "_history_job", None)
        if job is not None:
            try:
                self.after_cancel(job)
            except Exception:
                pass
        self._history_job = self.after(self.HISTORY_DELAY,
                                       self._history_commit)

    def _history_commit(self):
        self._history_job = None
        if not getattr(self, "_history_ready", False):
            return
        if getattr(self, "_history_applying", False):
            return
        try:
            now = self._history_snapshot()
        except Exception:
            return
        if now == self._history_current:
            return
        self._undo_stack.append(self._history_current)
        if len(self._undo_stack) > self.HISTORY_LIMIT:
            del self._undo_stack[0]
        self._redo_stack.clear()
        self._history_current = now

    def _history_cancel_job(self):
        job = getattr(self, "_history_job", None)
        if job is not None:
            try:
                self.after_cancel(job)
            except Exception:
                pass
            self._history_job = None

    def _history_undo(self):
        self._history_cancel_job()
        self._history_commit()
        if not self._undo_stack:
            self.app.toast("没有可撤销的操作")
            return "break"
        prev = self._undo_stack.pop()
        self._redo_stack.append(self._history_current)
        self._history_current = prev
        self._history_applying = True
        try:
            self._history_restore(prev)
        finally:
            self._history_applying = False
        self._dirty = True
        self.app.toast("已撤销")
        return "break"

    def _history_redo(self):
        self._history_cancel_job()
        self._history_commit()
        if not self._redo_stack:
            self.app.toast("没有可重做的操作")
            return "break"
        nxt = self._redo_stack.pop()
        self._undo_stack.append(self._history_current)
        self._history_current = nxt
        self._history_applying = True
        try:
            self._history_restore(nxt)
        finally:
            self._history_applying = False
        self._dirty = True
        self.app.toast("已重做")
        return "break"

    def _history_reset(self):
        self._history_cancel_job()
        self._undo_stack = []
        self._redo_stack = []
        if getattr(self, "_history_ready", False):
            try:
                self._history_current = self._history_snapshot()
            except Exception:
                pass

    def _history_key(self, func):
        def handler(event=None):
            w = getattr(event, "widget", None)
            if isinstance(w, (tk.Entry, tk.Text, ttk.Combobox)):
                return None
            return func()
        return handler


# ====================================================================
# 流程编辑器（曲线连线）
# ====================================================================

class FlowEditor(EditHistoryMixin, tk.Toplevel):
    NODE_W = 266
    HEADER_H = 34
    PARAM_H = 19
    ROW_H = 25
    PAD = 12
    PORT_R = 6.5

    def __init__(self, app, flow_name, focus_node=None, highlight_failed=False):
        super().__init__(app.root)
        self.app = app
        self.flow_name = flow_name
        self.wf = load_workflow(flow_name)
        if self.wf is None:
            bp_name = BP_REPO.ensure_default()
            self.wf = make_default_workflow(flow_name, bp_name)
        self.failed_node_id = focus_node if highlight_failed else None
        self._hover_tip = None
        self._history_setup()
        self.dirty = False

        self.zoom = 1.0
        self.pan_x = -20.0
        self.pan_y = -20.0
        self.selected_id = None
        self.selected_ids = set()
        self.drag_mode = None
        self.drag_start = (0, 0)
        self.drag_node_id = None
        self.drag_offset = (0.0, 0.0)
        self.drag_origins = {}
        self.drag_start_world = (0.0, 0.0)
        self.pan_start = (0.0, 0.0)
        self.link_from = None       # (nid, port_key, kind)
        self.link_cursor = (0, 0)
        self.box_rect = None
        self.box_additive = False

        self.title(f"流程编辑器 — {flow_name}")
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        win_w = min(1440, max(860, sw - 32))
        win_h = min(900, max(520, sh - 96))
        center_window(self, win_w, win_h)
        self.minsize(min(820, sw - 32), min(520, sh - 80))
        self.configure(bg=app.T("BG"))
        self.transient(app.root)

        try:
            self._font_small = tkfont.Font(family=app._font_family, size=8)
            self._font_title = tkfont.Font(family=app._font_family, size=10,
                                           weight="bold")
        except Exception:
            self._font_small = self._font_title = None
        self._fit_cache = {}

        self._build()
        if focus_node is not None and focus_node in self.wf.nodes:
            self.selected_id = focus_node
            self.selected_ids = {focus_node}
            self._build_params()
        self.after(40, self._render)
        self.after(90, self._fit_view)

    def _fit_text(self, text, max_px, font=None):
        text = str(text)
        font = font or self._font_small
        if font is None:
            return truncate(text, 20)
        key = (text, max_px, id(font))
        cached = getattr(self, "_fit_cache", {}).get(key)
        if cached is not None:
            return cached
        if font.measure(text) <= max_px:
            fit = text
        else:
            cut = text
            while cut and font.measure(cut + "…") > max_px:
                cut = cut[:-1]
            fit = (cut + "…") if cut else ""
        cache = getattr(self, "_fit_cache", None)
        if cache is None:
            cache = self._fit_cache = {}
        if len(cache) > 2000:
            cache.clear()
        cache[key] = fit
        return fit

    def _history_snapshot(self):
        return json.dumps(self.wf.to_dict(), ensure_ascii=False,
                          sort_keys=True, separators=(",", ":"))

    def _history_restore(self, state):
        self.wf = Workflow.from_dict(json.loads(state))
        valid = set(self.wf.nodes)
        self.selected_ids &= valid
        if self.selected_id not in valid:
            self.selected_id = next(iter(self.selected_ids), None)
        if self.failed_node_id not in valid:
            self.failed_node_id = None
        self._fit_cache = {}
        self._build_params()
        self._render()

    # ---------- 基础 ----------
    def _build(self):
        T = self.app.T
        BG, CARD, BORDER = T("BG"), T("CARD"), T("BORDER")
        MUTED, ACCENT = T("MUTED"), T("ACCENT")

        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", side="top")

        self._posted_menu = None
        self._posted_mb = None
        self._menu_hover_job = None
        self._menu_close_job = None
        self._menu_watch_job = None

        def _cancel_close():
            job = getattr(self, "_menu_close_job", None)
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
                self._menu_close_job = None

        def _inside(widget):
            try:
                if widget is None or not widget.winfo_exists():
                    return False
                px, py = self.winfo_pointerxy()
                if widget.winfo_width() > 2 and widget.winfo_height() > 2:
                    x, y = widget.winfo_rootx(), widget.winfo_rooty()
                    if (x <= px < x + widget.winfo_width()
                            and y <= py < y + widget.winfo_height()):
                        return True
                if isinstance(widget, tk.Menu):
                    try:
                        active = widget.index("active")
                        if active is not None and str(active) not in ("", "none"):
                            return True
                    except Exception:
                        pass
                under = self.winfo_containing(px, py)
                if under is widget:
                    return True
                if under is not None:
                    up = str(under)
                    wp = str(widget)
                    if up == wp or up.startswith(wp + "."):
                        return True
                return False
            except Exception:
                return False

        def _check_close():
            self._menu_close_job = None
            menu = getattr(self, "_posted_menu", None)
            mb = getattr(self, "_posted_mb", None)
            if menu is None:
                return
            if _inside(mb) or _inside(menu):
                return
            try:
                menu.unpost()
            except Exception:
                pass
            self._posted_menu = None
            self._posted_mb = None

        def _schedule_close():
            _cancel_close()
            self._menu_close_job = self.after(170, _check_close)

        def _menu_watch():
            self._menu_watch_job = None
            menu = getattr(self, "_posted_menu", None)
            mb = getattr(self, "_posted_mb", None)
            if menu is None:
                return
            if _inside(mb) or _inside(menu):
                _cancel_close()
            elif getattr(self, "_menu_close_job", None) is None:
                _schedule_close()
            self._menu_watch_job = self.after(80, _menu_watch)

        def _post_menu(mb, menu):
            self._menu_hover_job = None
            try:
                if not mb.winfo_exists() or not mb.winfo_ismapped():
                    return
                old = getattr(self, "_posted_menu", None)
                if old is not None and old is not menu:
                    try:
                        old.unpost()
                    except Exception:
                        pass
                _cancel_close()
                self._posted_menu = menu
                self._posted_mb = mb
                if self._menu_watch_job is not None:
                    try:
                        self.after_cancel(self._menu_watch_job)
                    except Exception:
                        pass
                self._menu_watch_job = self.after(80, _menu_watch)
                menu.tk_popup(mb.winfo_rootx(), mb.winfo_rooty() + mb.winfo_height())
            except Exception:
                pass

        def _hover_open(mb, menu):
            _cancel_close()
            job = getattr(self, "_menu_hover_job", None)
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
            self._menu_hover_job = self.after(
                90, lambda: _post_menu(mb, menu))

        def _hover_cancel(_event=None):
            job = getattr(self, "_menu_hover_job", None)
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
                self._menu_hover_job = None
            if getattr(self, "_posted_menu", None) is not None:
                _schedule_close()

        def _menu_unmapped(menu):
            if getattr(self, "_posted_menu", None) is menu:
                self._posted_menu = None
                self._posted_mb = None
            job = getattr(self, "_menu_watch_job", None)
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
                self._menu_watch_job = None

        def add_menu(label, items):
            mb = tk.Menubutton(
                bar, text=label, bg=BG, fg=T("FG"),
                activebackground=T("HOVER"), activeforeground=T("FG"),
                relief="flat", bd=0, highlightthickness=0,
                font=self.app.F(9), cursor="hand2", padx=7, pady=4)
            menu = tk.Menu(mb, tearoff=0, bg=T("CARD"), fg=T("FG"),
                           activebackground=T("ACCENT"),
                           activeforeground=T("ACCENT_FG"))
            for text, cmd, accel in items:
                if text is None:
                    menu.add_separator()
                else:
                    menu.add_command(label=text, command=cmd, accelerator=accel)
            mb.configure(menu=menu)
            mb.pack(side="left", padx=(2, 0), pady=3)
            mb.bind("<Enter>", lambda e, b=mb, m=menu: _hover_open(b, m), add="+")
            mb.bind("<Leave>", _hover_cancel, add="+")
            menu.bind("<Enter>", lambda e: _cancel_close(), add="+")
            menu.bind("<Leave>", lambda e: _schedule_close(), add="+")
            menu.bind("<Unmap>", lambda e: _menu_unmapped(menu), add="+")
            return mb

        add_menu("文件(F)", [
            ("保存", self._on_save, "Ctrl+S"),
            ("另存为…", self._on_save_as, ""),
            ("打开…", self._open_external, ""),
            ("流程目录", lambda: open_in_file_manager(WORKFLOWS_DIR), ""),
            (None, None, ""),
            ("关闭", self._on_close, ""),
        ])
        add_menu("编辑(E)", [
            ("撤销", self._history_undo, "Ctrl+Z"),
            ("重做", self._history_redo, "Ctrl+Y"),
            (None, None, ""),
            ("删除选中节点", self._delete_selected, "Delete"),
            ("自动对齐", self._auto_align, "R"),
        ])
        add_menu("视图(V)", [
            ("适应画布", self._fit_view, ""),
            ("刷新蓝图端口", self._refresh_blueprints, ""),
        ])
        add_menu("帮助(H)", [
            ("快捷键", self._show_shortcuts, ""),
        ])
        tk.Label(bar, text="中键平移 · 滚轮缩放", bg=BG, fg=MUTED,
                 font=self.app.F(8)).pack(side="left", padx=(16, 0), pady=8)

        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(main, bg=T("BG2"), highlightthickness=0, bd=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        right = RoundedCard(main, width=330, bg=CARD, border=BORDER, radius=12)
        right.pack(side="right", fill="y")

        head = tk.Frame(right.body, bg=CARD)
        head.pack(fill="x", padx=14, pady=(12, 0))
        tk.Label(head, text="参数", bg=CARD, fg=ACCENT,
                 font=self.app.F(11, "bold"), anchor="w").pack(side="left")
        self.node_name_var = tk.StringVar(value="")
        tk.Label(head, textvariable=self.node_name_var, bg=CARD, fg=MUTED,
                 font=self.app.F(8), anchor="e").pack(side="right")

        self.params_body = tk.Frame(right.body, bg=CARD)
        self.params_body.pack(fill="both", expand=True, padx=14, pady=(8, 12))

        c = self.canvas
        c.bind("<Button-1>", self._on_press)
        c.bind("<B1-Motion>", self._on_motion)
        c.bind("<ButtonRelease-1>", self._on_release)
        c.bind("<Button-2>", self._middle_press)
        c.bind("<B2-Motion>", self._middle_motion)
        c.bind("<ButtonRelease-2>", self._middle_release)
        c.bind("<MouseWheel>", self._on_wheel)
        c.bind("<Button-4>", lambda e: self._on_wheel(e, up=True))
        c.bind("<Button-5>", lambda e: self._on_wheel(e, down=True))
        c.bind("<Button-3>", self._on_right_click)
        c.bind("<Motion>", self._hover_motion)
        c.bind("<Leave>", lambda e: self._hover_clear())
        if sys.platform == "darwin":
            c.bind("<Control-Button-1>", self._on_right_click)
        c.bind("<Configure>", lambda e: self._render())
        self.bind("<Delete>", lambda e: self._delete_selected())
        self.bind("<Control-s>", lambda e: self._on_save())
        self.bind("<Control-z>", self._history_key(self._history_undo))
        self.bind("<Control-Z>", self._history_key(self._history_undo))
        self.bind("<Control-y>", self._history_key(self._history_redo))
        self.bind("<Control-Y>", self._history_key(self._history_redo))
        self.bind("<Key-r>", self._key_align)
        self.bind("<Key-R>", self._key_align)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_params()

    def _show_shortcuts(self):
        messagebox.showinfo(
            "流程编辑器快捷键",
            "中键拖动：平移画布\n"
            "滚轮：缩放\n"
            "左键拖空白：框选节点\n"
            "Ctrl / Shift + 左键：加选 / 减选\n"
            "Alt + 左键点端口圆点：删除连线\n"
            "右键空白：添加节点 / 自动对齐\n"
            "右键节点：跳过 / 删除\n"
            "Ctrl+Z：撤销   Ctrl+Y：重做\n"
            "R：自动对齐\n"
            "Delete：删除选中节点\n"
            "悬停节点：查看节点术语说明",
            parent=self)

    def _key_align(self, event=None):
        w = getattr(event, "widget", None)
        if isinstance(w, (tk.Entry, tk.Text, ttk.Combobox)):
            return None
        self._auto_align()
        return "break"

    def _hover_motion(self, event=None):
        if event is None or self.drag_mode is not None:
            self._hover_clear()
            return
        try:
            nid = self._hit_node(event.x, event.y)
        except Exception:
            nid = None
        node = self.wf.nodes.get(nid) if nid is not None else None
        if node is None:
            self._hover_clear()
            return
        if self._hover_tip is None:
            self._hover_tip = FloatingTip(self.app, self)
        title = NODE_TYPES.get(node.type, {}).get("title", node.type)
        tip = TERM_TIPS.get(node.type, "")
        self._hover_tip.show(f"{title}\n{tip}" if tip else title,
                             event.x_root, event.y_root)

    def _hover_clear(self):
        if self._hover_tip is not None:
            self._hover_tip.hide()

    def w2s(self, x, y):
        return ((x - self.pan_x) * self.zoom,
                (y - self.pan_y) * self.zoom)

    def s2w(self, x, y):
        return (x / self.zoom + self.pan_x,
                y / self.zoom + self.pan_y)

    def _is_alt(self, event):
        state = getattr(event, "state", 0)
        if sys.platform.startswith("win"):
            return bool(state & 0x20000)
        return bool(state & 0x8)

    # ---------- 节点几何 ----------
    def _node_layout(self, node):
        cache = getattr(self, "_layout_frame_cache", None)
        if cache is not None and node.id in cache:
            return cache[node.id]
        ins, outs = node_ports(node)
        params = node_param_lines(node)
        if node.type == "source" and getattr(self.app, "source_path", None) and params:
            params[0] = "皮肤文件：主界面优先"
        rows = max(1, len(ins), len(outs))
        h = (self.HEADER_H + len(params) * self.PARAM_H
             + rows * self.ROW_H + self.PAD)
        top = node.y + self.HEADER_H + len(params) * self.PARAM_H + 6
        result = (self.NODE_W, h, params, ins, outs, top)
        if cache is not None:
            cache[node.id] = result
        return result

    def _port_world(self, node, side, key):
        w, h, params, ins, outs, top = self._node_layout(node)
        ports = ins if side == "in" else outs
        for i, p in enumerate(ports):
            if p.key == key:
                cy = top + i * self.ROW_H + self.ROW_H / 2
                x = node.x if side == "in" else node.x + w
                return x, cy, p
        return None

    def _hit_node(self, sx, sy):
        wx, wy = self.s2w(sx, sy)
        for nid in reversed(list(self.wf.nodes.keys())):
            node = self.wf.nodes[nid]
            w, h, *_ = self._node_layout(node)
            if node.x <= wx <= node.x + w and node.y <= wy <= node.y + h:
                return nid
        return None

    def _hit_flag(self, sx, sy):
        wx, wy = self.s2w(sx, sy)
        r = max(10 / max(self.zoom, 0.3), 8)
        for nid in reversed(list(self.wf.nodes.keys())):
            node = self.wf.nodes[nid]
            fx = node.x + self.NODE_W - 20
            fy = node.y + 9
            if (wx - fx) ** 2 + (wy - fy) ** 2 <= r ** 2:
                return nid
        return None

    def _hit_port(self, sx, sy):
        wx, wy = self.s2w(sx, sy)
        radius = max(self.PORT_R + 4, 10 / max(self.zoom, 0.3))
        for nid, node in self.wf.nodes.items():
            ins, outs = node_ports(node)
            for side, ports in (("in", ins), ("out", outs)):
                for p in ports:
                    pos = self._port_world(node, side, p.key)
                    if pos is None:
                        continue
                    px, py, _ = pos
                    if (wx - px) ** 2 + (wy - py) ** 2 <= radius ** 2:
                        return side, nid, p
        return None

    # ---------- 渲染 ----------
    def _render(self):
        try:
            self._render_inner()
        except Exception:
            traceback.print_exc()

    def _render_inner(self):
        c = self.canvas
        c.delete("all")
        self._photos = []
        self._layout_frame_cache = {}
        self._draw_grid()
        for idx, (a, ap, b, bp) in enumerate(self.wf.edges):
            self._draw_edge(a, ap, b, bp, idx)
        if self.drag_mode == "link" and self.link_from is not None:
            nid, key, _kind = self.link_from
            node = self.wf.nodes.get(nid)
            if node is not None:
                pos = self._port_world(node, "out", key)
                if pos is not None:
                    x1, y1 = self.w2s(pos[0], pos[1])
                    c.create_line(*curve_points(x1, y1, *self.link_cursor),
                                  smooth=True, width=2,
                                  fill=self.app.T("ACCENT"), dash=(5, 4),
                                  tags=("flow_link",))
                    x, y = self.link_cursor
                    c.create_oval(x - 4, y - 4, x + 4, y + 4,
                                  outline=self.app.T("ACCENT"), width=2,
                                  tags=("flow_link",))
        for node in self.wf.nodes.values():
            before = set(c.find_all())
            self._draw_node(node)
            for item in set(c.find_all()) - before:
                c.addtag_withtag("flow_node", item)
                c.addtag_withtag(f"flow_node_{node.id}", item)
        if self.box_rect is not None:
            x0, y0, x1, y1 = self.box_rect
            c.create_rectangle(min(x0, x1), min(y0, y1),
                               max(x0, x1), max(y0, y1),
                               outline=self.app.T("ACCENT"), dash=(5, 3),
                               width=1.5, tags=("flow_box",))

    def _draw_grid(self):
        c = self.canvas
        step = 34 * self.zoom
        if step < 14:
            return
        w = c.winfo_width()
        h = c.winfo_height()
        if w < 4 or h < 4:
            return
        color = self.app.T("GRID")
        ox = (-self.pan_x * self.zoom) % step
        oy = (-self.pan_y * self.zoom) % step
        x = ox
        while x < w:
            c.create_line(x, 0, x, h, fill=color, tags=("flow_grid",))
            x += step
        y = oy
        while y < h:
            c.create_line(0, y, w, y, fill=color, tags=("flow_grid",))
            y += step

    def _edge_color(self, from_node, port_key):
        _ins, outs = node_ports(from_node)
        for p in outs:
            if p.key == port_key:
                return self.app.T("PORT_TXT" if p.kind == "text" else "PORT_IMG")
        return self.app.T("BORDER")

    def _draw_edge(self, a, ap, b, bp, idx=None):
        na = self.wf.nodes.get(a)
        nb = self.wf.nodes.get(b)
        if na is None or nb is None:
            return
        p1 = self._port_world(na, "out", ap)
        p2 = self._port_world(nb, "in", bp)
        if p1 is None or p2 is None:
            return
        x1, y1 = self.w2s(p1[0], p1[1])
        x2, y2 = self.w2s(p2[0], p2[1])
        color = self._edge_color(na, ap)
        tags = ("flow_edge",) if idx is None else ("flow_edge", f"flow_edge_{idx}")
        self.canvas.create_line(*curve_points(x1, y1, x2, y2),
                                smooth=True, width=max(1.6, 2.2 * self.zoom),
                                fill=color, tags=tags)
        self.canvas.create_oval(x2 - 3, y2 - 3, x2 + 3, y2 + 3,
                                fill=color, outline="", tags=tags)

    def _draw_node(self, node):
        c = self.canvas
        T = self.app.T
        x, y = self.w2s(node.x, node.y)
        w, h, params, ins, outs, top = self._node_layout(node)
        w *= self.zoom
        h *= self.zoom
        top_px = (top - node.y) * self.zoom

        selected = node.id in self.selected_ids
        primary = (node.id == self.selected_id)
        failed = (node.id == getattr(self, "failed_node_id", None))
        border = T("DANGER") if failed else (T("ACCENT") if selected else T("BORDER"))
        body = T("CARD")
        if node.skip:
            border = T("MUTED")

        z = self.zoom
        type_color = NODE_COLORS.get(node.type, T("ACCENT"))
        if self.app.settings.get("theme") in ("dark", "forest"):
            type_color = IconButton._mix(type_color, "#ffffff", 0.24)
        title = NODE_TYPES.get(node.type, {}).get("title", node.type)

        # 卡片：抗锯齿圆角 + 柔和投影 + 极淡的类型色描边
        if selected or node.skip:
            edge = border
        else:
            edge = IconButton._mix(T("BORDER"), type_color, 0.28)
        bw = 2.4 if primary else (1.8 if selected else 1.0)
        if failed:
            bw = max(bw, 2.4)
            c.create_rectangle(x - 4 * z, y - 4 * z,
                               x + w + 4 * z, y + h + 4 * z,
                               outline=T("DANGER"), width=max(1.0, 1.3 * z),
                               dash=(4, 3))
        # Canvas 形状卡片在每次缩放时不用重建抗锯齿位图，拖动和滚轮更顺。
        round_rect(c, x, y, x + w, y + h, 12 * z, fill=body,
                   outline=edge, width=bw)
        # 左侧圆头色条
        if h > 28 * z:
            c.create_line(x + 3.5 * z, y + 13 * z, x + 3.5 * z, y + h - 13 * z,
                          fill=type_color, width=max(2.0, 3.0 * z),
                          capstyle="round")

        fam = self.app._font_family
        title_size = max(1, int(10 * self.zoom))
        title_text = title + ("（跳过）" if node.skip else "")
        c.create_text(x + 16 * self.zoom, y + (self.HEADER_H / 2) * self.zoom,
                      text=self._fit_text(title_text, self.NODE_W - 90,
                                          self._font_title),
                      fill=T("MUTED") if node.skip else type_color,
                      anchor="w", font=(fam, title_size, "bold"))

        c.create_line(x + 12 * self.zoom, y + self.HEADER_H * self.zoom,
                      x + w - 12 * self.zoom, y + self.HEADER_H * self.zoom,
                      fill=T("BORDER"))

        # 进度小圆点：实心 = 进入进度，空心 = 未标记
        prog = getattr(node, "progress", {}) or {}
        on = bool(prog.get("on"))
        fx = x + w - 19 * self.zoom
        fy = y + 10 * self.zoom
        fr = 5.2 * self.zoom
        flag_color = T("ACCENT") if on else T("MUTED")
        c.create_oval(fx - fr, fy - fr, fx + fr, fy + fr,
                      fill=flag_color if on else T("CARD"),
                      outline=flag_color, width=1.6)
        if failed:
            c.create_text(x + w - 34 * self.zoom, y + 11 * self.zoom,
                          text="失败", anchor="e", fill=T("DANGER"),
                          font=(self.app._font_family,
                                max(1, int(8 * self.zoom)), "bold"))

        psize = max(1, int(8 * self.zoom))
        for i, line in enumerate(params):
            c.create_text(
                x + 14 * self.zoom,
                y + (self.HEADER_H + 6 + i * self.PARAM_H) * self.zoom,
                text=self._fit_text(line, self.NODE_W - 28),
                fill=T("FG"), anchor="nw", font=(fam, psize))

        r = max(3.0, self.PORT_R * self.zoom)
        for i, p in enumerate(ins):
            cy = y + top_px + (i * self.ROW_H + self.ROW_H / 2) * self.zoom
            color = T("PORT_TXT" if p.kind == "text" else "PORT_IMG")
            c.create_oval(x - r, cy - r, x + r, cy + r,
                          fill=T("CARD"), outline=color, width=1.8)
            c.create_text(x + 14 * self.zoom, cy,
                          text=self._fit_text(p.label, self.NODE_W / 2 - 24),
                          fill=color, anchor="w", font=(fam, psize))
        for i, p in enumerate(outs):
            cy = y + top_px + (i * self.ROW_H + self.ROW_H / 2) * self.zoom
            color = T("PORT_TXT" if p.kind == "text" else "PORT_IMG")
            c.create_oval(x + w - r, cy - r, x + w + r, cy + r,
                          fill=T("CARD"), outline=color, width=1.8)
            c.create_text(x + w - 14 * self.zoom, cy,
                          text=self._fit_text(p.label, self.NODE_W / 2 - 24),
                          fill=color, anchor="e", font=(fam, psize))

    # ---------- 鼠标 ----------
    def _on_press(self, event):
        try:
            self._handle_press(event)
        except Exception:
            traceback.print_exc()

    def _ctrl_down(self, event):
        return bool(getattr(event, "state", 0) & 0x0004)

    def _handle_press(self, event):
        sx, sy = event.x, event.y
        self._hover_clear()
        port = self._hit_port(sx, sy)
        if port is not None and self._is_alt(event):
            side, nid, p = port
            if side == "in":
                self.wf.disconnect_input(nid, p.key)
            else:
                self.wf.disconnect_output(nid, p.key)
            self.dirty = True
            self._render()
            return

        if port is not None and port[0] == "out":
            _side, nid, p = port
            self.drag_mode = "link"
            self.link_from = (nid, p.key, p.kind)
            self.link_cursor = (sx, sy)
            self._render()
            return

        flag_nid = self._hit_flag(sx, sy)
        if flag_nid is not None:
            node = self.wf.nodes.get(flag_nid)
            if node is not None:
                self._toggle_progress(node)
            return

        nid = self._hit_node(sx, sy)
        if nid is not None:
            ctrl = self._ctrl_down(event)
            if ctrl:
                if nid in self.selected_ids:
                    self.selected_ids.discard(nid)
                    self.selected_id = next(iter(self.selected_ids), None)
                else:
                    self.selected_ids.add(nid)
                    self.selected_id = nid
            else:
                if nid not in self.selected_ids:
                    self.selected_ids = {nid}
                self.selected_id = nid
            self._build_params()
            if self.selected_ids:
                self.drag_mode = "node"
                self.drag_node_id = nid
                self.drag_start_world = self.s2w(sx, sy)
                self.drag_origins = {
                    i: (self.wf.nodes[i].x, self.wf.nodes[i].y)
                    for i in self.selected_ids if i in self.wf.nodes}
            self._render()
            return

        self.box_additive = self._ctrl_down(event)
        if not self.box_additive:
            self.selected_ids = set()
            self.selected_id = None
            self._build_params()
        self.drag_mode = "box"
        self.box_rect = (sx, sy, sx, sy)
        self._render()

    def _toggle_progress(self, node):
        prog = getattr(node, "progress", None)
        if not isinstance(prog, dict):
            prog = {"on": False, "title": "", "content": ""}
            node.progress = prog
        prog["on"] = not bool(prog.get("on"))
        if prog["on"] and not str(prog.get("title") or "").strip():
            prog["title"] = NODE_TYPES.get(node.type, {}).get(
                "title", node.type)
        self.dirty = True
        self._render()

    def _edit_progress(self, node):
        T = self.app.T
        win = tk.Toplevel(self)
        win.title("进度步骤")
        win.configure(bg=T("BG"))
        win.transient(self)
        win.resizable(False, False)
        try:
            win.grab_set()
        except Exception:
            pass
        center_window(win, 430, 330)

        card = tk.Frame(win, bg=T("CARD"), highlightthickness=1,
                        highlightbackground=T("BORDER"))
        card.pack(fill="both", expand=True, padx=14, pady=14)
        prog = getattr(node, "progress", {}) or {}
        on_var = tk.BooleanVar(value=bool(prog.get("on")))
        tk.Checkbutton(card, text="在进度中显示这个步骤", variable=on_var,
                       bg=T("CARD"), fg=T("FG"),
                       selectcolor=T("BG2"), activebackground=T("CARD"),
                       activeforeground=T("FG"), highlightthickness=0,
                       font=self.app.F(9)).pack(anchor="w", padx=12, pady=(12, 8))
        tk.Label(card, text="标题", bg=T("CARD"), fg=T("MUTED"),
                 font=self.app.F(8), anchor="w").pack(fill="x", padx=12)
        title_var = tk.StringVar(value=prog.get("title", "") or NODE_TYPES.get(
            node.type, {}).get("title", node.type))
        tk.Entry(card, textvariable=title_var, bg=T("BG2"), fg=T("FG"),
                 insertbackground=T("FG"), relief="flat",
                 highlightthickness=1, highlightbackground=T("BORDER"),
                 highlightcolor=T("ACCENT"), font=self.app.F(10)).pack(
                     fill="x", padx=12, pady=(2, 10), ipady=4)
        tk.Label(card, text="内容", bg=T("CARD"), fg=T("MUTED"),
                 font=self.app.F(8), anchor="w").pack(fill="x", padx=12)
        text = tk.Text(card, height=4, bg=T("BG2"), fg=T("FG"),
                       insertbackground=T("FG"), relief="flat", wrap="word",
                       highlightthickness=1, highlightbackground=T("BORDER"),
                       highlightcolor=T("ACCENT"), font=self.app.F(9))
        text.pack(fill="both", expand=True, padx=12, pady=(2, 6))
        text.insert("1.0", prog.get("content", "") or "")
        tk.Label(card, text="可用变量：{Skin}  {Text}  {节点名}  {流程名}",
                 bg=T("CARD"), fg=T("MUTED"), font=self.app.F(8),
                 anchor="w").pack(fill="x", padx=12)

        bar = tk.Frame(card, bg=T("CARD"))
        bar.pack(fill="x", padx=12, pady=(6, 10))
        def save():
            node.progress = {
                "on": bool(on_var.get()),
                "title": title_var.get().strip(),
                "content": text.get("1.0", "end-1c").strip(),
            }
            self.dirty = True
            self._render()
            win.destroy()
        ttk.Button(bar, text="取消", command=win.destroy).pack(side="right")
        ttk.Button(bar, text="保存", style="Accent.TButton",
                   command=save).pack(side="right", padx=(0, 8))

    def _fast_move_nodes(self, old_positions):
        c = self.canvas
        moved = False
        cache = getattr(self, "_layout_frame_cache", None)
        for nid, (ox, oy) in old_positions.items():
            node = self.wf.nodes.get(nid)
            if node is None:
                continue
            dx = (node.x - ox) * self.zoom
            dy = (node.y - oy) * self.zoom
            if not dx and not dy:
                continue
            tag = f"flow_node_{nid}"
            if not c.find_withtag(tag):
                self._render()
                return
            c.move(tag, dx, dy)
            if cache is not None:
                cache.pop(nid, None)
            moved = True
        if moved:
            moved_ids = set(self.drag_origins)
            for idx, (a, ap, b, bp) in enumerate(self.wf.edges):
                if a not in moved_ids and b not in moved_ids:
                    continue
                c.delete(f"flow_edge_{idx}")
                self._draw_edge(a, ap, b, bp, idx)
            # 边保持在网格上方、卡片下方
            if c.find_withtag("flow_node"):
                c.tag_lower("flow_edge", "flow_node")

    def _fast_pan(self, old_pan_x, old_pan_y):
        c = self.canvas
        dx = (old_pan_x - self.pan_x) * self.zoom
        dy = (old_pan_y - self.pan_y) * self.zoom
        if dx or dy:
            c.move("all", dx, dy)
        c.delete("flow_grid")
        self._draw_grid()
        c.tag_lower("flow_grid")

    def _on_motion(self, event):
        sx, sy = event.x, event.y
        if self.drag_mode == "node":
            old_positions = {nid: (self.wf.nodes[nid].x, self.wf.nodes[nid].y)
                             for nid in self.drag_origins if nid in self.wf.nodes}
            wx, wy = self.s2w(sx, sy)
            dx = wx - self.drag_start_world[0]
            dy = wy - self.drag_start_world[1]
            for nid, (x0, y0) in self.drag_origins.items():
                node = self.wf.nodes.get(nid)
                if node is None:
                    continue
                node.x = round((x0 + dx) / 4) * 4
                node.y = round((y0 + dy) / 4) * 4
            self.dirty = True
            self._fast_move_nodes(old_positions)
        elif self.drag_mode == "box":
            if self.box_rect is not None:
                self.box_rect = (self.box_rect[0], self.box_rect[1], sx, sy)
                c = self.canvas
                c.delete("flow_box")
                x0, y0, x1, y1 = self.box_rect
                c.create_rectangle(min(x0, x1), min(y0, y1),
                                   max(x0, x1), max(y0, y1),
                                   outline=self.app.T("ACCENT"), dash=(5, 3),
                                   width=1.5, tags=("flow_box",))
        elif self.drag_mode == "pan":
            old_x, old_y = self.pan_x, self.pan_y
            self.pan_x = self.pan_start[0] - (sx - self.drag_start[0]) / self.zoom
            self.pan_y = self.pan_start[1] - (sy - self.drag_start[1]) / self.zoom
            self._fast_pan(old_x, old_y)
        elif self.drag_mode == "link":
            self.link_cursor = (sx, sy)
            self._fast_link_preview()

    def _fast_link_preview(self):
        c = self.canvas
        c.delete("flow_link")
        if self.link_from is None:
            return
        nid, key, _kind = self.link_from
        node = self.wf.nodes.get(nid)
        if node is None:
            return
        pos = self._port_world(node, "out", key)
        if pos is None:
            return
        x1, y1 = self.w2s(pos[0], pos[1])
        x, y = self.link_cursor
        c.create_line(*curve_points(x1, y1, x, y), smooth=True, width=2,
                      fill=self.app.T("ACCENT"), dash=(5, 4),
                      tags=("flow_link",))
        c.create_oval(x - 4, y - 4, x + 4, y + 4,
                      outline=self.app.T("ACCENT"), width=2,
                      tags=("flow_link",))

    def _finish_box(self):
        if self.box_rect is None:
            return
        x0, y0, x1, y1 = self.box_rect
        if abs(x1 - x0) < 3 and abs(y1 - y0) < 3:
            return
        wx0, wy0 = self.s2w(min(x0, x1), min(y0, y1))
        wx1, wy1 = self.s2w(max(x0, x1), max(y0, y1))
        hit = set()
        for nid, node in self.wf.nodes.items():
            w, h = self._node_layout(node)[:2]
            if (node.x < wx1 and node.x + w > wx0
                    and node.y < wy1 and node.y + h > wy0):
                hit.add(nid)
        if self.box_additive:
            self.selected_ids |= hit
        else:
            self.selected_ids = hit
        if self.selected_id not in self.selected_ids:
            self.selected_id = next(iter(hit), None)
        self._build_params()

    def _on_release(self, event):
        if self.drag_mode == "link" and self.link_from is not None:
            nid, key, kind = self.link_from
            port = self._hit_port(event.x, event.y)
            if port is not None and port[0] == "in":
                _side, target, p = port
                ok = (p.kind == kind and target != nid
                      and not self._would_cycle(nid, target))
                if ok:
                    self.wf.connect(nid, key, target, p.key)
                    self.dirty = True
                else:
                    self.app.toast("连不上：端口类型不同，或会绕成环")
        elif self.drag_mode == "box":
            self._finish_box()
        self.drag_mode = None
        self.link_from = None
        self.drag_origins = {}
        self.box_rect = None
        self._render()

    # ---------- 中键平移 ----------
    def _middle_press(self, event):
        self.drag_mode = "pan"
        self.drag_start = (event.x, event.y)
        self.pan_start = (self.pan_x, self.pan_y)
        self.canvas.configure(cursor="fleur")

    def _middle_motion(self, event):
        if self.drag_mode != "pan":
            return
        old_x, old_y = self.pan_x, self.pan_y
        self.pan_x = self.pan_start[0] - (event.x - self.drag_start[0]) / self.zoom
        self.pan_y = self.pan_start[1] - (event.y - self.drag_start[1]) / self.zoom
        self._fast_pan(old_x, old_y)

    def _middle_release(self, _event):
        if self.drag_mode == "pan":
            self.drag_mode = None
        self.canvas.configure(cursor="")

    def _would_cycle(self, a, b):
        stack = [b]
        seen = set()
        while stack:
            cur = stack.pop()
            if cur == a:
                return True
            if cur in seen:
                continue
            seen.add(cur)
            for x, _xp, y, _yp in self.wf.edges:
                if x == cur:
                    stack.append(y)
        return False

    def _on_wheel(self, event, up=None, down=None):
        if up is None and down is None:
            delta = getattr(event, "delta", 0)
            if delta > 0:
                up = True
            elif delta < 0:
                down = True
            else:
                return
        old = self.zoom
        factor = 1.12 if up else 1 / 1.12
        new = max(ZOOM_MIN, min(ZOOM_MAX, old * factor))
        wx, wy = self.s2w(event.x, event.y)
        self.zoom = new
        self.pan_x = wx - event.x / new
        self.pan_y = wy - event.y / new
        self._render()

    def _on_right_click(self, event):
        flag_nid = self._hit_flag(event.x, event.y)
        if flag_nid is not None:
            node = self.wf.nodes.get(flag_nid)
            if node is not None:
                self._edit_progress(node)
            return
        nid = self._hit_node(event.x, event.y)
        menu = tk.Menu(self, tearoff=0)
        if nid is not None:
            if nid not in self.selected_ids:
                self.selected_ids = {nid}
                self.selected_id = nid
            node = self.wf.nodes[nid]
            self._build_params()
            self._render()
            menu.add_command(label="自动对齐", command=self._auto_align)
            menu.add_separator()
            menu.add_command(label="编辑进度步骤…",
                             command=lambda n=node: self._edit_progress(n))
            menu.add_command(label="取消跳过" if node.skip else "跳过此节点",
                             command=lambda: self._toggle_skip(nid))
            menu.add_separator()
            menu.add_command(label="断开全部输入",
                             command=lambda: self._disconnect(nid, "in"))
            menu.add_command(label="断开全部输出",
                             command=lambda: self._disconnect(nid, "out"))
            menu.add_separator()
            if len(self.selected_ids) > 1:
                menu.add_command(
                    label=f"删除选中的 {len(self.selected_ids)} 个节点",
                    command=self._delete_selected)
            else:
                menu.add_command(label="删除节点",
                                 command=lambda: self._delete_node(nid))
        else:
            menu.add_command(label="自动对齐", command=self._auto_align)
            menu.add_separator()
            wx, wy = self.s2w(event.x, event.y)
            for nt in NODE_ORDER:
                info = NODE_TYPES[nt]
                menu.add_command(
                    label=f"添加：{info['title']}",
                    command=lambda t=nt, x=wx, y=wy: self._add_node(t, x, y))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _toggle_skip(self, nid):
        node = self.wf.nodes.get(nid)
        if node is not None:
            node.skip = not node.skip
            self.dirty = True
            self._build_params()
            self._render()

    def _disconnect(self, nid, side):
        if side == "in":
            self.wf.disconnect_input(nid)
        else:
            self.wf.disconnect_output(nid)
        self.dirty = True
        self._render()

    def _delete_selected(self):
        ids = set(self.selected_ids)
        if not ids and self.selected_id is not None:
            ids = {self.selected_id}
        if ids and not messagebox.askyesno(
                "删除节点", f"删除选中的 {len(ids)} 个节点？\n相关连线也会一起删除。",
                parent=self):
            return
        for nid in ids:
            self.wf.remove_node(nid)
        self.selected_ids -= ids
        if self.selected_id in ids:
            self.selected_id = next(iter(self.selected_ids), None)
        self._build_params()
        if ids:
            self.dirty = True
            self._render()

    def _delete_node(self, nid):
        node = self.wf.nodes.get(nid)
        if node is None:
            return
        title = NODE_TYPES.get(node.type, {}).get("title", node.type)
        if not messagebox.askyesno(
                "删除节点", f"删除节点「{title}」？\n相关连线也会一起删除。",
                parent=self):
            return
        self.wf.remove_node(nid)
        self.selected_ids.discard(nid)
        if self.selected_id == nid:
            self.selected_id = next(iter(self.selected_ids), None)
            self._build_params()
        self.dirty = True
        self._render()

    def _add_node(self, ntype, x, y):
        node = self.wf.add_node(ntype, x, y, node_defaults(ntype))
        if ntype == "blueprint" and not node.params.get("name"):
            names = BP_REPO.list()
            if names:
                node.params["name"] = names[0]
        self.selected_id = node.id
        self.selected_ids = {node.id}
        self.dirty = True
        self._build_params()
        self._render()

    def _refresh_blueprints(self):
        for node in self.wf.nodes.values():
            if node.type == "blueprint":
                BP_REPO.load(node.params.get("name", ""), force=True)
        self.wf.sync_dynamic_ports()
        self._build_params()
        self._render()
        self.app.toast("蓝图端口已刷新")

    # ---------- 视图 ----------
    def _auto_align(self):
        nodes = self.wf.nodes
        if not nodes:
            return
        targets = {e[2] for e in self.wf.edges}
        roots = [nid for nid in nodes if nid not in targets]
        if not roots:
            self.app.toast("流程是环形的，无法自动对齐")
            return

        def has_out(nid):
            return any(e[0] == nid for e in self.wf.edges)

        cand = [nid for nid in roots if has_out(nid)] or roots
        sources = [nid for nid in cand if nodes[nid].type == "source"]
        if sources:
            cand = sources
        start = min(cand, key=lambda n: (nodes[n].x, n))

        adj = {}
        for a, _ap, b, _bp in self.wf.edges:
            adj.setdefault(a, []).append(b)
        reachable = {start}
        stack = [start]
        while stack:
            cur = stack.pop()
            for nxt in adj.get(cur, ()):
                if nxt not in reachable:
                    reachable.add(nxt)
                    stack.append(nxt)

        depth = {start: 0}
        changed = True
        while changed:
            changed = False
            for a, _ap, b, _bp in self.wf.edges:
                if a in reachable and b in reachable and a in depth:
                    nd = depth[a] + 1
                    if b not in depth or nd > depth[b]:
                        depth[b] = nd
                        changed = True

        order = {nid: i for i, nid in enumerate(self.wf.topo_order())}
        cols = {}
        for nid in reachable:
            cols.setdefault(depth.get(nid, 0), []).append(nid)
        for col in cols.values():
            col.sort(key=lambda n: (order.get(n, 9999),
                                    nodes[n].y, n))

        base_x = min(nodes[n].x for n in reachable)
        base_y = min(nodes[n].y for n in reachable)
        gap_x = self.NODE_W + 86
        gap_y = 34
        for d in sorted(cols):
            x = base_x + d * gap_x
            y = base_y
            for nid in cols[d]:
                node = nodes[nid]
                node.x = x
                node.y = y
                y += self._node_layout(node)[1] + gap_y

        self.dirty = True
        self._render()
        self._fit_view()
        self.app.toast("已按执行顺序自动对齐")

    def _fit_view(self):
        nodes = list(self.wf.nodes.values())
        if not nodes:
            self.zoom = 1.0
            self.pan_x = self.pan_y = 0
            self._render()
            return
        min_x = min(n.x for n in nodes)
        min_y = min(n.y for n in nodes)
        max_x = max(n.x + self._node_layout(n)[0] for n in nodes)
        max_y = max(n.y + self._node_layout(n)[1] for n in nodes)
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        if cw < 120 or ch < 120:
            self.after(60, self._fit_view)
            return
        span_x = max(max_x - min_x, 1)
        span_y = max(max_y - min_y, 1)
        self.zoom = max(ZOOM_MIN,
                        min(1.4, min(cw / span_x, ch / span_y) * 0.94))
        self.pan_x = min_x - (cw / self.zoom - span_x) / 2
        self.pan_y = min_y - (ch / self.zoom - span_y) / 2
        self._render()

    # ---------- 保存 ----------
    def _on_save(self):
        self.wf.sync_dynamic_ports()
        try:
            save_workflow(self.wf)
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc), parent=self)
            return False
        self.dirty = False
        self.app.refresh_workflow_list()
        self.app.toast(f"已保存流程：{self.wf.name}")
        return True

    def _on_save_as(self):
        name = simpledialog.askstring("另存为", "新的流程名称：", parent=self)
        if not name:
            return
        name = sanitize_name(name)
        if not name:
            return
        self.wf.name = name
        self.flow_name = name
        self.title(f"流程编辑器 — {name}")
        self._on_save()
        self._history_reset()

    def _open_external(self):
        path = filedialog.askopenfilename(
            title="打开流程文件",
            filetypes=[("流程 JSON", "*.json"), ("所有文件", "*.*")],
            parent=self)
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            wf = Workflow.from_dict(data)
        except Exception as exc:
            messagebox.showerror(
                "打开失败", f"这个文件不是有效的流程：\n{exc}", parent=self)
            return
        name = ask_import_name(self, WORKFLOWS_DIR,
                               wf.name or Path(path).stem)
        if not name:
            return
        wf.name = name
        try:
            save_workflow(wf)
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc), parent=self)
            return
        self.wf = wf
        self.flow_name = name
        self.title(f"流程编辑器 — {name}")
        self.dirty = False
        self.selected_ids = set()
        self.selected_id = None
        self._history_reset()
        self._build_params()
        self.app.refresh_workflow_list()
        self._fit_view()
        self.app.toast(f"已导入流程：{name}")

    def _on_close(self):
        if self.dirty:
            choice = messagebox.askyesnocancel(
                "还没保存", "流程有改动，要保存吗？", parent=self)
            if choice is None:
                return
            if choice and not self._on_save():
                return
        self.destroy()

    # ---------- 参数面板 ----------
    def _build_params(self):
        for w in self.params_body.winfo_children():
            w.destroy()
        T = self.app.T
        CARD, FG, MUTED, BORDER = T("CARD"), T("FG"), T("MUTED"), T("BORDER")
        ACCENT, BG2 = T("ACCENT"), T("BG2")

        node = self.wf.nodes.get(self.selected_id)
        if node is None:
            self.node_name_var.set("")
            tk.Label(self.params_body, text="选择一个节点查看参数",
                     bg=CARD, fg=MUTED, font=self.app.F(9)).pack(anchor="w")
            tk.Label(self.params_body,
                     text="\n小提示：\n"
                          "· 中键拖动 = 平移，左键拖空白 = 框选\n"
                          "· 左键拖节点 = 移动（多选整组移动）\n"
                          "· 右键空白加节点，右键节点跳过 / 删除\n"
                          "· Alt+左键点圆点 = 删线\n"
                          "· 蓝图节点有几个 Result，就有几个输出点\n"
                          "· 导出根目录留空会写到 程序目录/导出/…",
                     bg=CARD, fg=MUTED, font=self.app.F(8),
                     justify="left", wraplength=280).pack(anchor="w", pady=(6, 0))
            return

        info = NODE_TYPES.get(node.type, {})
        self.node_name_var.set(
            f"已选 {len(self.selected_ids)} 个" if len(self.selected_ids) > 1
            else f"#{node.id}")

        if len(self.selected_ids) > 1:
            tk.Label(self.params_body,
                     text=f"已选 {len(self.selected_ids)} 个节点：拖动其中任意一个会整组移动，Delete 一起删除。",
                     bg=CARD, fg=ACCENT, font=self.app.F(8),
                     justify="left", wraplength=300).pack(fill="x", pady=(0, 8))

        title_row = tk.Frame(self.params_body, bg=CARD)
        title_row.pack(fill="x", pady=(0, 2))
        tk.Label(title_row, text="●", bg=CARD,
                 fg=NODE_COLORS.get(node.type, ACCENT),
                 font=self.app.F(11)).pack(side="left")
        tk.Label(title_row, text=info.get("title", node.type), bg=CARD,
                 fg=FG, font=self.app.F(11, "bold")).pack(side="left", padx=(4, 0))
        tk.Label(self.params_body, text=info.get("desc", ""), bg=CARD, fg=MUTED,
                 font=self.app.F(8), wraplength=290, justify="left",
                 anchor="w").pack(fill="x", pady=(0, 8))

        skip_var = tk.BooleanVar(value=node.skip)
        tk.Checkbutton(self.params_body, text="跳过此节点", variable=skip_var,
                       bg=CARD, fg=FG, selectcolor=BG2, activebackground=CARD,
                       activeforeground=FG, highlightthickness=0,
                       font=self.app.F(9),
                       command=lambda nid=node.id, v=skip_var:
                       self._set_skip(nid, v.get())).pack(anchor="w", pady=(0, 8))

        for p in info.get("params", []):
            pname = p[0]
            plabel = p[1]
            pdefault = p[2]
            ptype = p[3] if len(p) > 3 else "text"
            options = p[4] if len(p) > 4 else ()
            value = node.params.get(pname, pdefault)

            row = tk.Frame(self.params_body, bg=CARD)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=plabel, bg=CARD, fg=FG, font=self.app.F(9),
                     width=8, anchor="w").pack(side="left")

            def inline_field(slot, var, widget):
                """Show plain value; click it to turn into an editable widget."""
                lab = tk.Label(slot, textvariable=var, bg=BG2, fg=FG,
                               font=self.app.F(9), anchor="w", padx=5, pady=2,
                               cursor="hand2")
                lab.pack(side="left", fill="x", expand=True)

                def begin(_e=None):
                    lab.pack_forget()
                    widget.pack(side="left", fill="x", expand=True)
                    widget.focus_set()

                def maybe_end(_e=None):
                    self.after(120, _check)

                def _check():
                    try:
                        f = self.focus_get()
                        if f is not None and str(f).startswith(str(widget)):
                            return
                    except Exception:
                        pass
                    if widget.winfo_exists():
                        widget.pack_forget()
                    if lab.winfo_exists():
                        lab.pack(side="left", fill="x", expand=True)

                lab.bind("<Button-1>", begin)
                widget.bind("<FocusOut>", maybe_end, add="+")
                return lab, widget

            if ptype == "bool":
                var = tk.BooleanVar(value=bool(value))
                tk.Checkbutton(
                    row, variable=var, bg=CARD, fg=FG, selectcolor=BG2,
                    activebackground=CARD, highlightthickness=0,
                    command=lambda nid=node.id, pn=pname, vv=var:
                    self._set_param(nid, pn, vv.get())).pack(side="left")
            elif ptype == "choice":
                var = tk.StringVar(value=str(value))
                slot = tk.Frame(row, bg=CARD)
                slot.pack(side="left", fill="x", expand=True)
                combo = ttk.Combobox(slot, textvariable=var, values=list(options),
                                     state="readonly", width=12)
                inline_field(slot, var, combo)
                combo.bind("<<ComboboxSelected>>",
                           lambda e, nid=node.id, pn=pname, vv=var:
                           self._set_param(nid, pn, vv.get()))
            elif ptype == "file":
                var = tk.StringVar(value=str(value))
                slot = tk.Frame(row, bg=CARD)
                slot.pack(side="left", fill="x", expand=True)
                entry = tk.Entry(slot, textvariable=var, bg=BG2, fg=FG,
                                 insertbackground=FG, relief="flat",
                                 highlightthickness=1, highlightbackground=BORDER,
                                 highlightcolor=ACCENT, font=self.app.F(9))
                inline_field(slot, var, entry)

                def browse(v=var):
                    path = filedialog.askopenfilename(
                        title="选择皮肤 PNG",
                        filetypes=[("PNG 图片", "*.png"), ("所有文件", "*.*")],
                        parent=self)
                    if path:
                        v.set(path)

                ttk.Button(row, text="…", width=3,
                           command=browse).pack(side="left", padx=(4, 0))
                var.trace_add("write",
                              lambda *a, nid=node.id, pn=pname, vv=var:
                              self._set_param(nid, pn, vv.get()))
            elif ptype == "dir":
                var = tk.StringVar(value=str(value))
                slot = tk.Frame(row, bg=CARD)
                slot.pack(side="left", fill="x", expand=True)
                entry = tk.Entry(slot, textvariable=var, bg=BG2, fg=FG,
                                 insertbackground=FG, relief="flat",
                                 highlightthickness=1, highlightbackground=BORDER,
                                 highlightcolor=ACCENT, font=self.app.F(9))
                inline_field(slot, var, entry)

                def browse_dir(v=var):
                    path = filedialog.askdirectory(
                        title="选择导出文件夹", parent=self,
                        initialdir=str(initial_dir_for(v.get())))
                    if path:
                        v.set(path)

                ttk.Button(row, text="…", width=3,
                           command=browse_dir).pack(side="left", padx=(4, 0))
                var.trace_add("write",
                              lambda *a, nid=node.id, pn=pname, vv=var:
                              self._set_param(nid, pn, vv.get()))
            elif ptype == "blueprint":
                names = BP_REPO.list()
                var = tk.StringVar(value=str(value))
                slot = tk.Frame(row, bg=CARD)
                slot.pack(side="left", fill="x", expand=True)
                combo = ttk.Combobox(slot, textvariable=var, values=names,
                                     state="readonly", width=12)
                inline_field(slot, var, combo)

                def pick_blueprint(_e=None, nid=node.id, vv=var):
                    self._set_param(nid, "name", vv.get())
                    self._build_params()

                combo.bind("<<ComboboxSelected>>", pick_blueprint)
                ttk.Button(row, text="编辑…", width=5,
                           command=lambda nid=node.id:
                           self._edit_blueprint(nid)).pack(side="left", padx=(4, 0))
            elif ptype in ("int", "float"):
                var = tk.StringVar(value=str(value))
                slot = tk.Frame(row, bg=CARD)
                slot.pack(side="left", fill="x", expand=True)
                entry = tk.Entry(slot, textvariable=var, bg=BG2, fg=FG,
                                 insertbackground=FG, relief="flat",
                                 highlightthickness=1, highlightbackground=BORDER,
                                 highlightcolor=ACCENT, font=self.app.F(9))
                inline_field(slot, var, entry)
                var.trace_add("write",
                              lambda *a, nid=node.id, pn=pname, vv=var, t=ptype:
                              self._set_number(nid, pn, vv.get(), t))
            else:
                var = tk.StringVar(value=str(value))
                slot = tk.Frame(row, bg=CARD)
                slot.pack(side="left", fill="x", expand=True)
                entry = tk.Entry(slot, textvariable=var, bg=BG2, fg=FG,
                                 insertbackground=FG, relief="flat",
                                 highlightthickness=1, highlightbackground=BORDER,
                                 highlightcolor=ACCENT, font=self.app.F(9))
                inline_field(slot, var, entry)
                var.trace_add("write",
                              lambda *a, nid=node.id, pn=pname, vv=var:
                              self._set_param(nid, pn, vv.get()))

        if node.type in TEXT_NODE_TYPES:
            self._build_node_texts(node)
        if node.type == "blueprint":
            bp = blueprint_of(node)
            count = f"{len(bp.result_ports())} 个有效 Result" if bp else "蓝图未选择"
            tk.Label(self.params_body, text=count, bg=CARD, fg=ACCENT,
                     font=self.app.F(9, "bold"), anchor="w").pack(
                         fill="x", pady=(10, 0))
        if node.type == "break":
            n = len(node_ports(node)[1])
            tk.Label(self.params_body, text=f"当前输出：{n} 个（自动）",
                     bg=CARD, fg=ACCENT, font=self.app.F(9, "bold"),
                     anchor="w").pack(fill="x", pady=(10, 0))
        if node.type == "make":
            n = len(node_ports(node)[0])
            tk.Label(self.params_body, text=f"当前输入：{n} 个",
                     bg=CARD, fg=ACCENT, font=self.app.F(9, "bold"),
                     anchor="w").pack(fill="x", pady=(10, 0))

        hint = info.get("hint", "")
        if hint:
            tk.Label(self.params_body, text=hint, bg=CARD, fg=MUTED,
                     font=self.app.F(8), wraplength=290, justify="left",
                     anchor="w").pack(fill="x", pady=(10, 0))
        if node.type in ("autotrim", "autopack", "autoborder"):
            bg_hint = tk.Label(
                self.params_body,
                text=f"当前背景色：{self.app.settings.get('bg_color_hex', '#ffffff')}（设置里可改）",
                bg=CARD, fg=ACCENT, font=self.app.F(8),
                wraplength=290, justify="left", anchor="w")
            bg_hint.pack(fill="x", pady=(6, 0))
            HoverTip(
                self.app, bg_hint,
                "导出背景与节点联动：自动裁白 / 自动装箱按这个颜色识别背景；"
                "增加边缘用这个颜色补边；导出也用它填充或作为背景。")

    def _edit_blueprint(self, nid):
        node = self.wf.nodes.get(nid)
        if node is None:
            return
        name = node.params.get("name", "") or (BP_REPO.list() or [""])[0]
        if not name:
            self.app.toast("还没有蓝图，先在主界面打开蓝图编辑器新建一个")
            return
        editor = BlueprintEditor(self.app, name)
        self.wait_window(editor)
        BP_REPO.load(name, force=True)
        self._build_params()
        self._render()

    def _build_node_texts(self, node):
        T = self.app.T
        CARD, FG, MUTED = T("CARD"), T("FG"), T("MUTED")
        BG2, BORDER, ACCENT = T("BG2"), T("BORDER"), T("ACCENT")
        texts = node_texts(node)
        tk.Label(self.params_body, text="Text 输入", bg=CARD, fg=FG,
                 font=self.app.F(9, "bold"), anchor="w").pack(
                     fill="x", pady=(10, 2))
        tk.Label(self.params_body,
                 text="可以给这个节点增加 Text 输入；表达式里用 {名字} 调用。",
                 bg=CARD, fg=MUTED, font=self.app.F(7),
                 anchor="w", wraplength=290).pack(fill="x", pady=(0, 4))
        for tinfo in texts:
            row = tk.Frame(self.params_body, bg=CARD)
            row.pack(fill="x", pady=2)
            var = tk.StringVar(value=tinfo["name"])
            entry = tk.Entry(row, textvariable=var, bg=BG2, fg=FG,
                             insertbackground=FG, relief="flat",
                             highlightthickness=1, highlightbackground=BORDER,
                             highlightcolor=ACCENT, font=self.app.F(9))
            entry.pack(side="left", fill="x", expand=True, ipady=3)
            native = NATIVE_TEXT.get(node.type)
            if native is None or tinfo["key"] != native[0]:
                tk.Button(row, text="×", bg=CARD, fg=MUTED, bd=0,
                          activebackground=CARD, activeforeground="#e06c75",
                          font=self.app.F(10), cursor="hand2",
                          command=lambda nid=node.id, key=tinfo["key"]:
                          self._remove_node_text(nid, key)).pack(
                              side="left", padx=(4, 0))
            entry.bind("<Return>",
                       lambda e, nid=node.id, key=tinfo["key"], vv=var:
                       self._rename_node_text(nid, key, vv.get(), vv))
            entry.bind("<FocusOut>",
                       lambda e, nid=node.id, key=tinfo["key"], vv=var:
                       self._rename_node_text(nid, key, vv.get(), vv))
        ttk.Button(self.params_body, text="＋ 添加 Text",
                   command=lambda nid=node.id:
                   self._add_node_text(nid)).pack(
                       anchor="w", pady=(4, 0))

    def _add_node_text(self, nid):
        node = self.wf.nodes.get(nid)
        if node is None:
            return
        texts = node_texts(node)
        used_keys = {t["key"] for t in texts}
        used_names = {t["name"] for t in texts}
        n = 1
        while f"text{n}" in used_keys or f"text{n}" in used_names:
            n += 1
        key = name = f"text{n}"
        texts.append({"key": key, "name": name})
        self.dirty = True
        self._build_params()
        self._render()

    def _remove_node_text(self, nid, key):
        node = self.wf.nodes.get(nid)
        if node is None:
            return
        texts = node_texts(node)
        target = next((t for t in texts if t["key"] == key), None)
        if target is None:
            return
        native = NATIVE_TEXT.get(node.type)
        if native is not None and key == native[0]:
            self.app.toast("原生 Text 不能删除")
            return
        node.params["texts"] = [t for t in texts if t["key"] != key]
        self.wf.edges = [e for e in self.wf.edges
                         if not (e[2] == nid and e[3] == key)]
        self.dirty = True
        self._build_params()
        self._render()

    def _rename_node_text(self, nid, key, new_name, var=None):
        node = self.wf.nodes.get(nid)
        if node is None:
            return
        texts = node_texts(node)
        target = next((t for t in texts if t["key"] == key), None)
        if target is None:
            return
        old = target["name"]
        name = re.sub(r"[^\w\u4e00-\u9fff]", "", str(new_name or ""))
        if not name:
            name = old
        others = {t["name"] for t in texts if t["key"] != key}
        base = name
        n = 2
        while name in others:
            name = f"{base}_{n}"
            n += 1
        if name == old:
            if var is not None:
                try:
                    var.set(old)
                except Exception:
                    pass
            return
        target["name"] = name
        if var is not None:
            try:
                var.set(name)
            except Exception:
                pass
        expr = str((node.params or {}).get("expr", "") or "")
        if old and expr:
            node.params["expr"] = expr.replace("{" + old + "}",
                                               "{" + name + "}")
        self.dirty = True
        self._render()

    def _set_skip(self, nid, value):
        node = self.wf.nodes.get(nid)
        if node is not None:
            node.skip = bool(value)
            self.dirty = True
            self._render()

    def _set_param(self, nid, pname, value):
        node = self.wf.nodes.get(nid)
        if node is None:
            return
        node.params[pname] = value
        if node.type == "pause" and pname == "mode":
            self.wf.prune_edges()
        self.dirty = True
        self._render()

    def _set_number(self, nid, pname, text, ptype):
        try:
            value = int(text) if ptype == "int" else float(text)
        except (TypeError, ValueError):
            return
        node = self.wf.nodes.get(nid)
        if (node is not None and node.type == "make"
                and pname == "count"):
            value = max(1, min(MAX_MAKE_INPUTS, int(value)))
        self._set_param(nid, pname, value)
        if node is not None and node.type == "make" and pname == "count":
            self.wf.sync_dynamic_ports()
            self._render()


# 流程图里的节点颜色（蓝图编辑器里用同一套）
BP_NODE_COLORS = {
    "input": "#3E6DB0",
    "canvas": "#2F8E78",
    "result": "#C0683A",
    "rect": "#B55A7C",
}

BP_SELECT_COLORS = ("#6cb4ff", "#ffb86c", "#7ee787", "#f78fb3",
                    "#b48ead", "#56cfe1", "#ffd166", "#c3a6ff")


class BlueprintEditor(EditHistoryMixin, tk.Toplevel):
    """输入（示例图）→ 画布（贴图排版）→ Result（命名）。"""

    def __init__(self, app, name=None):
        super().__init__(app.root)
        self.app = app
        names = BP_REPO.list()
        self.bp_name = name or (names[0] if names else "基础")
        bp = BP_REPO.load(self.bp_name)
        if bp is None:
            bp = make_default_blueprint(self.bp_name)
            try:
                BP_REPO.save(bp)
            except Exception:
                pass
        self.bp = bp
        self.ref_image = self._load_ref_image()

        self._hover_tip = None
        self._history_setup()
        self.dirty = False
        self.selected_id = None
        self.selected_ids = set()
        self.sel_selection_id = None
        self.sel_mapping_id = None
        self._loading = False
        self._drag = None
        self._input_view = None      # (ox, oy, scale)
        self._board_view = None      # (ox, oy, scale)
        self._input_photo = None
        self._board_photo = None
        self._map_drag = None
        self._box_rect = None
        self._box_additive = False
        self._drag_origins = {}
        self._drag_start_world = (0.0, 0.0)

        self.zoom = 1.0
        self.pan_x = 20.0
        self.pan_y = 20.0
        self.drag_mode = None
        self.drag_start = (0, 0)
        self.drag_node_id = None
        self.drag_offset = (0.0, 0.0)
        self.pan_start = (0.0, 0.0)
        self.link_from = None
        self.link_cursor = (0, 0)

        self.title(f"蓝图编辑器 — {self.bp.name}")
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        center_window(self, min(1440, max(900, sw - 32)),
                      min(900, max(560, sh - 86)))
        self.minsize(min(900, sw - 32), min(560, sh - 80))
        self.configure(bg=app.T("BG"))
        self.transient(app.root)

        try:
            self._font_small = tkfont.Font(family=app._font_family, size=8)
            self._font_title = tkfont.Font(family=app._font_family, size=10,
                                           weight="bold")
        except Exception:
            self._font_small = self._font_title = None

        self._build()
        self.after(40, self._render)
        self.after(90, self._fit_view)

    # ---------- 数据辅助 ----------
    def _fit_text(self, text, max_px, font=None):
        text = str(text)
        font = font or self._font_small
        if font is None:
            return truncate(text, 20)
        if font.measure(text) <= max_px:
            return text
        cut = text
        while cut and font.measure(cut + "…") > max_px:
            cut = cut[:-1]
        return (cut + "…") if cut else ""

    def _load_ref_image(self):
        if not self.bp.ref_image:
            return None
        path = BP_REPO.folder / self.bp.ref_image
        if not path.exists():
            return None
        try:
            return load_rgba(path)
        except Exception:
            return None

    def _history_snapshot(self):
        return json.dumps(self.bp.to_dict(), ensure_ascii=False,
                          sort_keys=True, separators=(",", ":"))

    def _history_restore(self, state):
        self.bp = Blueprint.from_dict(json.loads(state))
        self.bp_name = self.bp.name
        self.ref_image = self._load_ref_image()
        valid = set(self.bp.nodes)
        self.selected_ids &= valid
        if self.selected_id not in valid:
            self.selected_id = next(iter(self.selected_ids), None)
        sel_ids = {s.id for s in self.bp.selections}
        if self.sel_selection_id not in sel_ids:
            self.sel_selection_id = next(iter(sel_ids), None)
        canvas = self._current_canvas()
        if canvas is None or self.bp.mapping(canvas, self.sel_mapping_id) is None:
            self.sel_mapping_id = None
        self._build_input_panel()
        self._build_canvas_panel()
        self._update_summary()
        self._render()

    def _auto_align(self):
        nodes = list(self.bp.nodes.values())
        if not nodes:
            return
        groups = {
            "input": sorted((n for n in nodes if n.kind == "input"),
                            key=lambda n: (n.y, n.id)),
            "rect": sorted((n for n in nodes if n.kind == "rect"),
                           key=lambda n: (n.y, n.id)),
            "canvas": sorted((n for n in nodes if n.kind == "canvas"),
                             key=lambda n: (n.y, n.id)),
            "result": sorted((n for n in nodes if n.kind == "result"),
                             key=lambda n: (n.y, n.id)),
        }
        for i, n in enumerate(groups["input"]):
            n.x, n.y = 40.0, 140.0 + i * 170.0
        for i, n in enumerate(groups["rect"]):
            n.x, n.y = 40.0, 270.0 + i * 190.0
        for i, n in enumerate(groups["canvas"]):
            n.x, n.y = 330.0, 110.0 + i * 180.0
        for i, n in enumerate(groups["result"]):
            n.x, n.y = 700.0, 110.0 + i * 180.0
        self.dirty = True
        self._render()
        self._fit_view()
        self.app.toast("已按类型对齐节点")

    def _key_align(self, event=None):
        w = getattr(event, "widget", None)
        if isinstance(w, (tk.Entry, tk.Text, ttk.Combobox)):
            return None
        self._auto_align()
        return "break"

    def _hover_motion(self, event=None):
        if event is None or self.drag_mode or self._drag or self._box_rect is not None:
            self._hover_clear()
            return
        try:
            nid = self._node_at(event.x, event.y)
        except Exception:
            nid = None
        node = self.bp.nodes.get(nid) if nid is not None else None
        if node is None or node.kind not in ("input", "canvas", "result", "rect"):
            self._hover_clear()
            return
        if self._hover_tip is None:
            self._hover_tip = FloatingTip(self.app, self)
        titles = {"input": "输入与示例图", "canvas": "画布", "result": "Result",
                  "rect": "矩形"}
        self._hover_tip.show(f"{titles[node.kind]}\n{TERM_TIPS[node.kind]}",
                             event.x_root, event.y_root)

    def _hover_clear(self):
        if self._hover_tip is not None:
            self._hover_tip.hide()

    def _current_canvas(self):
        node = self.bp.nodes.get(self.selected_id)
        if node is not None and node.kind == "canvas":
            return node
        return None

    def _current_mapping(self):
        canvas = self._current_canvas()
        if canvas is None:
            return None
        return self.bp.mapping(canvas, self.sel_mapping_id)

    def _select_node(self, nid):
        changed = self.selected_id != nid
        self.selected_id = nid
        if changed:
            self.sel_mapping_id = None
            self._build_canvas_panel()
        self._render()

    # ---------- 构建 ----------
    def _build(self):
        T = self.app.T
        BG, BORDER, MUTED = T("BG"), T("BORDER"), T("MUTED")

        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", side="top")

        tk.Label(bar, text="蓝图", bg=BG, fg=MUTED,
                 font=self.app.F(9)).pack(side="left", padx=(14, 6), pady=8)
        self.bp_var = tk.StringVar(value=self.bp_name)
        self.bp_combo = ttk.Combobox(bar, textvariable=self.bp_var, width=16,
                                     state="readonly",
                                     postcommand=self._refresh_bp_list)
        self.bp_combo.pack(side="left", pady=8)
        self.bp_combo.bind("<<ComboboxSelected>>", self._on_pick_blueprint)

        self._posted_menu = None
        self._posted_mb = None
        self._menu_hover_job = None
        self._menu_close_job = None
        self._menu_watch_job = None

        def _cancel_close():
            job = getattr(self, "_menu_close_job", None)
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
                self._menu_close_job = None

        def _inside(widget):
            try:
                if widget is None or not widget.winfo_exists():
                    return False
                px, py = self.winfo_pointerxy()
                if widget.winfo_width() > 2 and widget.winfo_height() > 2:
                    x, y = widget.winfo_rootx(), widget.winfo_rooty()
                    if (x <= px < x + widget.winfo_width()
                            and y <= py < y + widget.winfo_height()):
                        return True
                if isinstance(widget, tk.Menu):
                    try:
                        active = widget.index("active")
                        if active is not None and str(active) not in ("", "none"):
                            return True
                    except Exception:
                        pass
                under = self.winfo_containing(px, py)
                if under is widget:
                    return True
                if under is not None:
                    up = str(under)
                    wp = str(widget)
                    if up == wp or up.startswith(wp + "."):
                        return True
                return False
            except Exception:
                return False

        def _check_close():
            self._menu_close_job = None
            menu = getattr(self, "_posted_menu", None)
            mb = getattr(self, "_posted_mb", None)
            if menu is None:
                return
            if _inside(mb) or _inside(menu):
                return
            try:
                menu.unpost()
            except Exception:
                pass
            self._posted_menu = None
            self._posted_mb = None

        def _schedule_close():
            _cancel_close()
            self._menu_close_job = self.after(170, _check_close)

        def _menu_watch():
            self._menu_watch_job = None
            menu = getattr(self, "_posted_menu", None)
            mb = getattr(self, "_posted_mb", None)
            if menu is None:
                return
            if _inside(mb) or _inside(menu):
                _cancel_close()
            elif getattr(self, "_menu_close_job", None) is None:
                _schedule_close()
            self._menu_watch_job = self.after(80, _menu_watch)

        def _post_menu(mb, menu):
            self._menu_hover_job = None
            try:
                if not mb.winfo_exists() or not mb.winfo_ismapped():
                    return
                old = getattr(self, "_posted_menu", None)
                if old is not None and old is not menu:
                    try:
                        old.unpost()
                    except Exception:
                        pass
                _cancel_close()
                self._posted_menu = menu
                self._posted_mb = mb
                if self._menu_watch_job is not None:
                    try:
                        self.after_cancel(self._menu_watch_job)
                    except Exception:
                        pass
                self._menu_watch_job = self.after(80, _menu_watch)
                menu.tk_popup(mb.winfo_rootx(), mb.winfo_rooty() + mb.winfo_height())
            except Exception:
                pass

        def _hover_open(mb, menu):
            _cancel_close()
            job = getattr(self, "_menu_hover_job", None)
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
            self._menu_hover_job = self.after(
                90, lambda: _post_menu(mb, menu))

        def _hover_cancel(_event=None):
            job = getattr(self, "_menu_hover_job", None)
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
                self._menu_hover_job = None
            if getattr(self, "_posted_menu", None) is not None:
                _schedule_close()

        def _menu_unmapped(menu):
            if getattr(self, "_posted_menu", None) is menu:
                self._posted_menu = None
                self._posted_mb = None
            job = getattr(self, "_menu_watch_job", None)
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
                self._menu_watch_job = None

        def add_menu(label, items):
            mb = tk.Menubutton(
                bar, text=label, bg=BG, fg=T("FG"),
                activebackground=T("HOVER"), activeforeground=T("FG"),
                relief="flat", bd=0, highlightthickness=0,
                font=self.app.F(9), cursor="hand2", padx=7, pady=4)
            menu = tk.Menu(mb, tearoff=0, bg=T("CARD"), fg=T("FG"),
                           activebackground=T("ACCENT"),
                           activeforeground=T("ACCENT_FG"))
            for text, cmd, accel in items:
                if text is None:
                    menu.add_separator()
                else:
                    menu.add_command(label=text, command=cmd, accelerator=accel)
            mb.configure(menu=menu)
            mb.pack(side="left", padx=(2, 0), pady=3)
            mb.bind("<Enter>", lambda e, b=mb, m=menu: _hover_open(b, m), add="+")
            mb.bind("<Leave>", _hover_cancel, add="+")
            menu.bind("<Enter>", lambda e: _cancel_close(), add="+")
            menu.bind("<Leave>", lambda e: _schedule_close(), add="+")
            menu.bind("<Unmap>", lambda e: _menu_unmapped(menu), add="+")
            return mb

        add_menu("文件(F)", [
            ("保存", self._save, ""),
            ("另存为…", self._save_as, ""),
            ("打开…", self._open_external, ""),
            ("蓝图目录", lambda: open_in_file_manager(BLUEPRINTS_DIR), ""),
            (None, None, ""),
            ("关闭", self._on_close, ""),
        ])
        add_menu("蓝图(B)", [
            ("新建", self._new_blueprint, ""),
            ("删除", self._delete_blueprint, ""),
            ("导入示例图…", self._import_ref, ""),
        ])
        add_menu("编辑(E)", [
            ("撤销", self._history_undo, "Ctrl+Z"),
            ("重做", self._history_redo, "Ctrl+Y"),
            (None, None, ""),
            ("删除选中节点", self._delete_selected, "Delete"),
            ("自动对齐", self._auto_align, "R"),
        ])
        add_menu("视图(V)", [
            ("适应画布", self._fit_view, ""),
            ("放大输入预览", self.open_input_fullscreen, "F"),
            ("放大画布预览", self.open_board_fullscreen, ""),
        ])
        add_menu("帮助(H)", [
            ("快捷键", self._show_shortcuts, ""),
            ("使用教程", self.app.open_tutorial, ""),
        ])
        self.summary_var = tk.StringVar(value="")
        tk.Label(bar, textvariable=self.summary_var, bg=BG, fg=MUTED,
                 font=self.app.F(9)).pack(side="left", padx=(14, 0), pady=8)
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=2)
        body.grid_columnconfigure(1, weight=0, minsize=474)

        self.canvas = tk.Canvas(body, bg=T("BG2"), highlightthickness=0, bd=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")

        right = RoundedCard(body, width=474, bg=T("CARD"), border=BORDER, radius=12)
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        # 右侧可滚动（窗口小的时候也能看到全部内容）
        self.panel_scroll = tk.Canvas(right.body, bg=T("CARD"),
                                      highlightthickness=0, bd=0)
        pscroll = SlimScrollbar(right.body, command=self.panel_scroll.yview,
                                bg=T("CARD"), thumb=T("BORDER"),
                                hover=T("ACCENT"))
        self.panel_scroll.configure(yscrollcommand=pscroll.set)
        pscroll.pack(side="right", fill="y")
        self.panel_scroll.pack(side="left", fill="both", expand=True)

        self.panel = tk.Frame(self.panel_scroll, bg=T("CARD"))
        self.panel_window = self.panel_scroll.create_window(
            (0, 0), window=self.panel, anchor="nw", width=450)
        self.panel.bind(
            "<Configure>",
            lambda e: self.panel_scroll.configure(
                scrollregion=self.panel_scroll.bbox("all")))
        self.panel_scroll.bind(
            "<Configure>",
            lambda e: self.panel_scroll.itemconfigure(
                self.panel_window, width=e.width))
        self.panel_scroll.bind(
            "<MouseWheel>",
            lambda e: self.panel_scroll.yview_scroll(int(-e.delta / 120),
                                                     "units"))
        self.panel.bind(
            "<MouseWheel>",
            lambda e: self.panel_scroll.yview_scroll(int(-e.delta / 120),
                                                     "units"))

        top = tk.Frame(self.panel, bg=T("CARD"))
        top.pack(fill="x", padx=14, pady=(12, 2))
        tk.Label(top, text="输入与选区", bg=T("CARD"), fg=T("ACCENT"),
                 font=self.app.F(10, "bold"), anchor="w").pack(side="left")
        self.img_info_var = tk.StringVar(value="")
        tk.Label(top, textvariable=self.img_info_var, bg=T("CARD"),
                 fg=MUTED, font=self.app.F(8)).pack(side="right")
        self.grid_var = tk.BooleanVar(
            value=bool(self.app.settings.get("grid", True)))
        # 放大按钮保留为预览图右下角蓝色图标；网格/放大改用快捷键 W / F。

        self.input_panel = tk.Frame(self.panel, bg=T("CARD"))
        self.input_panel.pack(fill="x", padx=14)

        sep = tk.Frame(self.panel, bg=BORDER, height=1)
        sep.pack(fill="x", padx=14, pady=8)

        bot = tk.Frame(self.panel, bg=T("CARD"))
        bot.pack(fill="x", padx=14, pady=(0, 14))
        bot_head = tk.Frame(bot, bg=T("CARD"))
        bot_head.pack(fill="x")
        self.bot_title_var = tk.StringVar(value="画布与映射")
        tk.Label(bot_head, textvariable=self.bot_title_var, bg=T("CARD"),
                 fg=T("ACCENT"), font=self.app.F(10, "bold"),
                 anchor="w").pack(side="left")
        ttk.Button(bot_head, text="放大编辑", width=7,
                   command=self.open_board_fullscreen).pack(side="right")
        self.canvas_panel = tk.Frame(bot, bg=T("CARD"))
        self.canvas_panel.pack(fill="x", pady=(4, 0))

        c = self.canvas
        c.bind("<Button-1>", self._on_press)
        c.bind("<B1-Motion>", self._on_motion)
        c.bind("<ButtonRelease-1>", self._on_release)
        c.bind("<Button-2>", self._middle_press)
        c.bind("<B2-Motion>", self._middle_motion)
        c.bind("<ButtonRelease-2>", self._middle_release)
        c.bind("<MouseWheel>", self._on_wheel)
        c.bind("<Button-4>", lambda e: self._on_wheel(e, up=True))
        c.bind("<Button-5>", lambda e: self._on_wheel(e, down=True))
        c.bind("<Button-3>", self._on_right_click)
        if sys.platform == "darwin":
            c.bind("<Control-Button-1>", self._on_right_click)
        c.bind("<Configure>", lambda e: self._render())
        self.bind("<Delete>", lambda e: self._delete_selected())
        self.bind("<Control-s>", lambda e: self._save())
        c.bind("<Motion>", self._hover_motion)
        c.bind("<Leave>", lambda e: self._hover_clear())
        self.bind("<Control-z>", self._history_key(self._history_undo))
        self.bind("<Control-Z>", self._history_key(self._history_undo))
        self.bind("<Control-y>", self._history_key(self._history_redo))
        self.bind("<Control-Y>", self._history_key(self._history_redo))
        self.bind("<Key-r>", self._key_align)
        self.bind("<Key-R>", self._key_align)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._hot_image = None

        def _hotkey(event, action):
            if isinstance(event.widget, (tk.Entry, tk.Text, ttk.Combobox)):
                return "break"
            action()

        def _hotkey_f(event):
            if isinstance(event.widget, (tk.Entry, tk.Text, ttk.Combobox)):
                return "break"
            target = getattr(self, "_hot_image", None) or "input"
            if target == "board":
                self.open_board_fullscreen()
            else:
                self.open_input_fullscreen()

        self.bind("<Key-w>", lambda e: _hotkey(e, self._toggle_grid))
        self.bind("<Key-W>", lambda e: _hotkey(e, self._toggle_grid))
        self.bind("<Key-f>", _hotkey_f)
        self.bind("<Key-F>", _hotkey_f)
        self._build_input_panel()
        self._build_canvas_panel()
        self._update_summary()

    def _refresh_bp_list(self):
        self.bp_combo["values"] = BP_REPO.list()

    def _update_summary(self):
        ports = self.bp.result_ports()
        self.summary_var.set(
            f"{len(ports)}R · {len(self.bp.canvas_nodes())} 画布"
            f" · {len(self.bp.selections)} 选区"
            f" · 流程里蓝图节点有 {len(ports) + 1} 个输出点")
        self.title(f"蓝图编辑器 — {self.bp.name}")

    # ================= 右侧：输入与选区 =================
    def _build_input_panel(self):
        T = self.app.T
        CARD, FG, MUTED, BORDER = T("CARD"), T("FG"), T("MUTED"), T("BORDER")
        BG2, ACCENT, DANGER = T("BG2"), T("ACCENT"), T("DANGER")
        F = self.app.F

        for w in self.input_panel.winfo_children():
            w.destroy()

        row = tk.Frame(self.input_panel, bg=CARD)
        row.pack(fill="x", pady=(6, 4))
        ttk.Button(row, text="导入示例图…",
                   command=self._import_ref).pack(side="left")
        if self.ref_image is not None:
            tk.Label(row, text=f"{self.ref_image.width}×{self.ref_image.height}"
                               "  ·  只在设计时参照",
                     bg=CARD, fg=MUTED, font=F(8)).pack(side="left", padx=(8, 0))

        self.input_canvas = tk.Canvas(self.input_panel, bg=T("BG2"),
                                      height=142, highlightthickness=1,
                                      highlightbackground=BORDER)
        self.input_canvas.pack(fill="x", pady=(2, 4))
        self.input_canvas.bind("<Button-1>", self._input_press)
        self.input_canvas.bind("<B1-Motion>", self._input_motion)
        self.input_canvas.bind("<ButtonRelease-1>", self._input_release)
        self.input_canvas.bind("<Button-3>", self._input_right_click)
        self.input_canvas.bind("<Configure>",
                               lambda e: self._render_input_preview())
        self.input_canvas.bind("<Enter>", lambda e: setattr(self, "_hot_image", "input"), add="+")
        self.input_zoom_btn = tk.Button(
            self.input_canvas, text="⤢", command=self.open_input_fullscreen,
            bg=T("ACCENT"), fg=T("ACCENT_FG"), activebackground=T("ACCENT"),
            activeforeground=T("ACCENT_FG"), relief="flat", bd=0,
            font=self.app.F(12, "bold"), cursor="hand2", padx=4, pady=0)
        self.input_zoom_btn.place(relx=1.0, rely=1.0, anchor="se",
                                  x=-6, y=-6)

        list_head = tk.Frame(self.input_panel, bg=CARD)
        list_head.pack(fill="x")
        tk.Label(list_head, text="在图上拖框新建选区", bg=CARD, fg=MUTED,
                 font=F(8)).pack(side="left")
        self.sel_count_var = tk.StringVar(value="")
        tk.Label(list_head, textvariable=self.sel_count_var, bg=CARD,
                 fg=MUTED, font=F(8)).pack(side="right")

        self.sel_list = tk.Listbox(
            self.input_panel, bg=BG2, fg=FG, selectbackground=ACCENT,
            selectforeground=T("ACCENT_FG"), relief="flat", height=3,
            highlightthickness=1, highlightbackground=BORDER,
            activestyle="none", font=F(9), exportselection=False)
        self.sel_list.pack(fill="x", pady=(2, 2))
        self.sel_list.bind("<<ListboxSelect>>", self._on_sel_list_select)

        btns = tk.Frame(self.input_panel, bg=CARD)
        btns.pack(fill="x", pady=(0, 4))
        ttk.Button(btns, text="删除选区",
                   command=self._delete_selection).pack(side="left")

        self.sel_anchor = tk.Frame(self.input_panel, bg=CARD, height=1)
        self.sel_anchor.pack(fill="x")
        self.sel_summary_var = tk.StringVar(value="")
        self.sel_summary = tk.Label(
            self.input_panel, textvariable=self.sel_summary_var, bg=BG2,
            fg=FG, font=F(9), anchor="w", padx=6, pady=4, cursor="hand2")
        self.sel_summary.bind("<Button-1>", lambda e: self._sel_begin_edit())
        form = tk.Frame(self.input_panel, bg=CARD)
        self.sel_form = form
        self.sel_x_var = tk.StringVar()
        self.sel_y_var = tk.StringVar()
        self.sel_w_var = tk.StringVar()
        self.sel_h_var = tk.StringVar()
        tk.Label(form, text="名称", bg=CARD, fg=MUTED, font=F(8),
                 anchor="w").grid(row=0, column=0, sticky="w")
        self.sel_name_var = tk.StringVar(value="")
        e_name = tk.Entry(form, textvariable=self.sel_name_var, bg=BG2, fg=FG,
                          insertbackground=FG, relief="flat", width=10,
                          highlightthickness=1, highlightbackground=BORDER,
                          highlightcolor=ACCENT, font=F(9))
        e_name.grid(row=0, column=1, sticky="ew", ipady=2, padx=(2, 8))
        self.sel_entries = [e_name]
        form.columnconfigure(1, weight=1)
        self.sel_name_var.trace_add("write", lambda *a: self._apply_sel_name())
        for i, (label, var) in enumerate((("X", self.sel_x_var),
                                          ("Y", self.sel_y_var),
                                          ("W", self.sel_w_var),
                                          ("H", self.sel_h_var))):
            tk.Label(form, text=label, bg=CARD, fg=MUTED,
                     font=F(8)).grid(row=0, column=2 + i * 2, sticky="w",
                                     padx=(0, 2))
            e = tk.Entry(form, textvariable=var, bg=BG2, fg=FG, width=3,
                         insertbackground=FG, relief="flat",
                         highlightthickness=1, highlightbackground=BORDER,
                         highlightcolor=ACCENT, font=F(9))
            e.grid(row=0, column=3 + i * 2, sticky="w", ipady=2,
                   padx=(0, 4))
            self.sel_entries.append(e)
            var.trace_add("write", lambda *a: self._apply_sel_geom())
        for _w in self.sel_entries:
            _w.bind("<FocusOut>", lambda e: self.after(120, self._sel_maybe_end))
            _w.bind("<Return>", lambda e: self._sel_end_edit())
            _w.bind("<Escape>", lambda e: self._sel_end_edit())

        self.img_info_var.set(
            f"{self.ref_image.width}×{self.ref_image.height}"
            if self.ref_image is not None else "未导入示例图")
        self._refresh_selection_list()
        self._load_selection_vars()
        self.after(10, self._render_input_preview)

    def _refresh_selection_list(self):
        if not hasattr(self, "sel_list"):
            return
        self.sel_list.delete(0, "end")
        for sel in self.bp.selections:
            self.sel_list.insert(
                "end", f"{sel.name}   ({sel.x},{sel.y}) {sel.w}×{sel.h}")
        for i, sel in enumerate(self.bp.selections):
            if sel.id == self.sel_selection_id:
                self.sel_list.selection_set(i)
        self.sel_count_var.set(f"{len(self.bp.selections)} 个" if
                               self.bp.selections else "还没有选区")

    def _load_selection_vars(self):
        sel = self.bp.selection(self.sel_selection_id) if self.sel_selection_id else None
        self._loading = True
        try:
            if sel is None:
                self.sel_name_var.set("")
                self.sel_x_var.set("")
                self.sel_y_var.set("")
                self.sel_w_var.set("")
                self.sel_h_var.set("")
            else:
                self.sel_name_var.set(sel.name)
                self.sel_x_var.set(str(sel.x))
                self.sel_y_var.set(str(sel.y))
                self.sel_w_var.set(str(sel.w))
                self.sel_h_var.set(str(sel.h))
        finally:
            self._loading = False
        if sel is None or sel.id != getattr(self, "_sel_last_id", None):
            self._sel_editing = False
            self._sel_last_id = sel.id if sel is not None else None
        if hasattr(self, "sel_form"):
            self.sel_form.pack_forget()
            self.sel_summary.pack_forget()
            if sel is not None:
                self.sel_summary_var.set(
                    f"名称：{sel.name}    X：{sel.x}    Y：{sel.y}    "
                    f"W：{sel.w}    H：{sel.h}")
                if getattr(self, "_sel_editing", False):
                    self.sel_form.pack(fill="x", pady=(0, 2), before=self.sel_anchor)
                else:
                    self.sel_summary.pack(fill="x", pady=(0, 2), before=self.sel_anchor)

    def _sel_begin_edit(self):
        if self.sel_selection_id is None:
            return
        self._sel_editing = True
        self.sel_summary.pack_forget()
        self.sel_form.pack(fill="x", pady=(0, 2), before=self.sel_anchor)
        if self.sel_entries:
            self.sel_entries[0].focus_set()

    def _sel_end_edit(self):
        self._sel_editing = False
        self._load_selection_vars()

    def _sel_maybe_end(self):
        if not getattr(self, "_sel_editing", False):
            return
        try:
            f = self.focus_get()
            if f is not None and str(f).startswith(str(self.sel_form)):
                return
        except Exception:
            pass
        self._sel_end_edit()

    def _on_sel_list_select(self, _e=None):
        cur = self.sel_list.curselection()
        if not cur:
            return
        idx = int(cur[0])
        if 0 <= idx < len(self.bp.selections):
            self.sel_selection_id = self.bp.selections[idx].id
            self._load_selection_vars()
            self._render_input_preview()
            self._render_board()
            self._render()

    def _apply_sel_name(self):
        if self._loading:
            return
        sel = self.bp.selection(self.sel_selection_id) if self.sel_selection_id else None
        if sel is None:
            return
        sel.name = self.sel_name_var.get().strip() or sel.name
        self._refresh_selection_list()
        self._render_input_preview()
        self._render_board()
        self.dirty = True

    def _apply_sel_geom(self):
        if self._loading:
            return
        sel = self.bp.selection(self.sel_selection_id) if self.sel_selection_id else None
        if sel is None:
            return
        try:
            x = int(float(self.sel_x_var.get()))
            y = int(float(self.sel_y_var.get()))
            w = int(float(self.sel_w_var.get()))
            h = int(float(self.sel_h_var.get()))
        except ValueError:
            return
        iw = self.ref_image.width if self.ref_image else 64
        ih = self.ref_image.height if self.ref_image else 64
        w = max(1, min(iw, w))
        h = max(1, min(ih, h))
        x = max(0, min(iw - w, x))
        y = max(0, min(ih - h, y))
        sel.x, sel.y, sel.w, sel.h = x, y, w, h
        self.dirty = True
        self._render_input_preview()
        self._render_board()
        self._refresh_selection_list()

    def _rename_selection(self):
        sel = self.bp.selection(self.sel_selection_id) if self.sel_selection_id else None
        if sel is None:
            return
        name = simpledialog.askstring("重命名选区", "选区名字：",
                                      initialvalue=sel.name, parent=self)
        if not name:
            return
        sel.name = sanitize_name(name) or sel.name
        self._load_selection_vars()
        self._refresh_selection_list()
        self._render_input_preview()
        self._render_board()
        self.dirty = True

    def _delete_selection(self):
        sel = self.bp.selection(self.sel_selection_id) if self.sel_selection_id else None
        if sel is None:
            return
        if not messagebox.askyesno(
                "删除选区",
                f"删除选区「{sel.name}」？\n使用它的映射也会一起删除。",
                parent=self):
            return
        self.bp.remove_selection(sel.id)
        self.sel_selection_id = None
        self.sel_mapping_id = None
        self.dirty = True
        self._refresh_selection_list()
        self._load_selection_vars()
        self._render_input_preview()
        self._build_canvas_panel()
        self._render()

    def _import_ref(self):
        path = filedialog.askopenfilename(
            title="选择示例皮肤 PNG",
            filetypes=[("PNG 图片", "*.png"), ("所有文件", "*.*")],
            parent=self)
        if not path:
            return
        try:
            im = load_rgba(path)
        except Exception as exc:
            messagebox.showerror("读取失败", str(exc), parent=self)
            return
        target = BP_REPO.ref_path(self.bp.name)
        try:
            im.save(target)
        except Exception as exc:
            messagebox.showerror("保存失败", f"复制示例图失败：\n{exc}",
                                 parent=self)
            return
        self.ref_image = im
        self.bp.ref_image = target.name
        self.bp.image_w, self.bp.image_h = im.size
        for sel in self.bp.selections:
            sel.w = min(sel.w, im.width)
            sel.h = min(sel.h, im.height)
            sel.x = max(0, min(im.width - sel.w, sel.x))
            sel.y = max(0, min(im.height - sel.h, sel.y))
        self.dirty = True
        self._build_input_panel()
        self._render_board()
        self._render()
        self._update_summary()

    # ---------- 示例图画布交互 ----------
    def _render_input_preview(self):
        if not hasattr(self, "input_canvas"):
            return
        c = self.input_canvas
        if not c.winfo_exists():
            return
        T = self.app.T
        cw = c.winfo_width()
        ch = c.winfo_height()
        if cw < 20 or ch < 20:
            return
        if self.ref_image is None:
            c.delete("all")
            c.create_text(cw / 2, ch / 2,
                          text="还没有示例图\n点上面「导入示例图…」",
                          fill=T("MUTED"), justify="center",
                          font=self.app.F(9))
            self._input_view = None
            self._input_base_key = None
            return
        iw, ih = self.ref_image.size
        scale = max(0.2, min((cw - 12) / iw, (ch - 12) / ih))
        dw, dh = max(1, int(iw * scale)), max(1, int(ih * scale))
        ox = (cw - dw) // 2
        oy = (ch - dh) // 2
        key = (id(self.ref_image), cw, ch, self.grid_var.get(),
               self.app.settings.get("theme", ""))
        if getattr(self, "_input_base_key", None) != key or not c.find_withtag("input_base"):
            c.delete("all")
            photo = ImageTk.PhotoImage(
                self.ref_image.resize((dw, dh), Image.NEAREST))
            self._input_photo = photo
            c.create_image(ox, oy, image=photo, anchor="nw", tags=("input_base",))
            c.create_rectangle(ox, oy, ox + dw, oy + dh,
                               outline=T("BORDER"), tags=("input_base",))
            self._draw_pixel_grid(c, ox, oy, scale, iw, ih, T)
            self._input_base_key = key
        self._input_view = (ox, oy, scale)
        c.delete("input_overlay")

        for sel in self.bp.selections:
            x1 = ox + sel.x * scale
            y1 = oy + sel.y * scale
            x2 = x1 + sel.w * scale
            y2 = y1 + sel.h * scale
            selected = sel.id == self.sel_selection_id
            color = T("ACCENT") if selected else T("PORT_TXT")
            c.create_rectangle(x1, y1, x2, y2, outline=color,
                               width=2 if selected else 1,
                               tags=("input_overlay",))
            if selected:
                font = self._font_small
                tw = (font.measure(sel.name) if font is not None
                      else len(sel.name) * 8) + 8
                c.create_rectangle(x1, y1, x1 + tw, y1 + 15,
                                   fill=color, outline="",
                                   tags=("input_overlay",))
                c.create_text(x1 + 4, y1 + 2, text=sel.name, fill=T("BG"),
                              anchor="nw", font=self.app.F(8),
                              tags=("input_overlay",))
                c.create_rectangle(x2 - 6, y2 - 6, x2 + 1, y2 + 1,
                                   fill=color, outline="",
                                   tags=("input_overlay",))

        drag = self._drag
        if drag and drag.get("mode") == "create" and drag.get("rect"):
            x1, y1, x2, y2 = drag["rect"]
            c.create_rectangle(x1, y1, x2, y2, outline=T("ACCENT"),
                               dash=(4, 3), width=2,
                               tags=("input_overlay",))

    def _to_image_xy(self, sx, sy):
        if self._input_view is None:
            return None
        ox, oy, s = self._input_view
        return (sx - ox) / s, (sy - oy) / s

    def _selection_hit(self, ix, iy):
        for sel in reversed(self.bp.selections):
            if (sel.x <= ix <= sel.x + sel.w
                    and sel.y <= iy <= sel.y + sel.h):
                return sel
        return None

    def _input_press(self, event):
        if self.ref_image is None or self._input_view is None:
            return
        pos = self._to_image_xy(event.x, event.y)
        if pos is None:
            return
        ix, iy = pos
        sel = self._selection_hit(ix, iy)
        if sel is not None:
            self.sel_selection_id = sel.id
            self._load_selection_vars()
            self._refresh_selection_list()
            x2 = sel.x + sel.w
            y2 = sel.y + sel.h
            ox, oy, s = self._input_view
            near = (abs(event.x - (ox + x2 * s)) <= 9
                    and abs(event.y - (oy + y2 * s)) <= 9)
            self._drag = {
                "mode": "resize" if near else "move",
                "sel": sel,
                "ix": ix, "iy": iy,
                "orig": (sel.x, sel.y, sel.w, sel.h),
            }
        else:
            ox, oy, s = self._input_view
            self._drag = {
                "mode": "create",
                "start": (ix, iy),
                "origin": (ox, oy),
                "scale": s,
                "rect": None,
            }
        self._render_input_preview()

    def _input_motion(self, event):
        drag = self._drag
        if drag is None:
            return
        iw = self.ref_image.width if self.ref_image else 64
        ih = self.ref_image.height if self.ref_image else 64
        pos = self._to_image_xy(event.x, event.y)
        if pos is None:
            return
        ix = max(0, min(iw, pos[0]))
        iy = max(0, min(ih, pos[1]))
        if drag["mode"] == "create":
            x0, y0 = drag["start"]
            ox, oy, s = self._input_view
            x0, x1 = int(round(min(x0, ix))), int(round(max(x0, ix)))
            y0, y1 = int(round(min(y0, iy))), int(round(max(y0, iy)))
            drag["rect"] = (ox + x0 * s, oy + y0 * s,
                            ox + x1 * s, oy + y1 * s)
            drag["box"] = (x0, y0, x1, y1)
            self._render_input_preview()
        elif drag["mode"] == "move":
            sel = drag["sel"]
            dx = int(round(ix - drag["ix"]))
            dy = int(round(iy - drag["iy"]))
            ox0, oy0, w0, h0 = drag["orig"]
            sel.x = max(0, min(iw - w0, ox0 + dx))
            sel.y = max(0, min(ih - h0, oy0 + dy))
            self.dirty = True
            self._render_input_preview()
            self._render_board()
            self._load_selection_vars()
        elif drag["mode"] == "resize":
            sel = drag["sel"]
            ox0, oy0, w0, h0 = drag["orig"]
            nx2 = max(ox0 + 1, min(iw, int(round(ix))))
            ny2 = max(oy0 + 1, min(ih, int(round(iy))))
            sel.w = max(1, nx2 - sel.x)
            sel.h = max(1, ny2 - sel.y)
            self.dirty = True
            self._render_input_preview()
            self._render_board()
            self._load_selection_vars()

    def _input_release(self, event):
        drag = self._drag
        self._drag = None
        if drag is None:
            return
        if drag.get("mode") == "create" and drag.get("box"):
            x0, y0, x1, y1 = drag["box"]
            w = int(round(x1 - x0))
            h = int(round(y1 - y0))
            if w >= 1 and h >= 1:
                sel = self.bp.add_selection(int(round(x0)), int(round(y0)),
                                            w, h)
                self.sel_selection_id = sel.id
                self.dirty = True
                self._refresh_selection_list()
                self._load_selection_vars()
                self._render_input_preview()
                self._update_summary()
        else:
            self._refresh_selection_list()
            self._load_selection_vars()
            self._render_input_preview()
            self._render_board()
        self._render()

    def _input_right_click(self, event):
        if self.ref_image is None or self._input_view is None:
            return
        pos = self._to_image_xy(event.x, event.y)
        if pos is None:
            return
        sel = self._selection_hit(*pos)
        menu = tk.Menu(self, tearoff=0)
        if sel is None:
            menu.add_command(label="导入示例图…", command=self._import_ref)
        else:
            self.sel_selection_id = sel.id
            self._load_selection_vars()
            self._refresh_selection_list()
            self._render_input_preview()
            menu.add_command(label="重命名…", command=self._rename_selection)
            menu.add_separator()
            menu.add_command(label="删除选区",
                             command=self._delete_selection)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    # ================= 右侧：画布与映射 =================
    def _build_canvas_panel(self):
        T = self.app.T
        CARD, FG, MUTED, BORDER = T("CARD"), T("FG"), T("MUTED"), T("BORDER")
        BG2, ACCENT, OK, DANGER = T("BG2"), T("ACCENT"), T("OK"), T("DANGER")
        F = self.app.F

        for w in self.canvas_panel.winfo_children():
            w.destroy()
        node = self.bp.nodes.get(self.selected_id)
        if hasattr(self, "bot_title_var"):
            self.bot_title_var.set({
                "canvas": "画布与映射",
                "rect": "矩形与颜色",
                "result": "Result 命名",
            }.get(node.kind if node is not None else None, "画布与映射"))

        if node is None:
            tk.Label(self.canvas_panel,
                     text="选中画布，这里能改尺寸、贴图位置和叠放顺序。\n"
                          "选中 Result，这里能改它的命名模板。",
                     bg=CARD, fg=MUTED, font=F(9), justify="left",
                     anchor="w", wraplength=430).pack(fill="x", pady=(6, 0))
            return

        if node.kind == "input":
            tk.Label(self.canvas_panel,
                     text="输入节点代表上面那张示例图。\n"
                          "画布从这里取选区素材，运行时会套到真实皮肤上。",
                     bg=CARD, fg=MUTED, font=F(9), justify="left",
                     anchor="w", wraplength=430).pack(fill="x", pady=(6, 0))
            return

        if node.kind == "result":
            self._build_result_panel(node)
            return

        if node.kind == "rect":
            self._build_rect_panel(node)
            return

        # ---- 画布：默认只读摘要，点击才进入编辑态 ----
        self.cv_summary_var = tk.StringVar(
            value=f"名称：{node.name}    尺寸：{node.width} × {node.height} px")
        self.cv_summary = tk.Label(
            self.canvas_panel, textvariable=self.cv_summary_var, bg=BG2,
            fg=FG, font=F(9), anchor="w", padx=6, pady=4, cursor="hand2")
        self.cv_anchor = tk.Frame(self.canvas_panel, bg=CARD, height=1)
        self.cv_anchor.pack(fill="x")
        self.cv_summary.pack(fill="x", pady=(4, 4), before=self.cv_anchor)
        self.cv_summary.bind("<Button-1>", lambda e: self._cv_begin_edit())
        self._cv_editing = False
        row = tk.Frame(self.canvas_panel, bg=CARD)
        self.cv_edit_row = row
        tk.Label(row, text="名称", bg=CARD, fg=MUTED, font=F(8),
                 width=4, anchor="w").pack(side="left")
        self.cv_name_var = tk.StringVar(value=node.name)
        self.cv_name_entry = tk.Entry(
            row, textvariable=self.cv_name_var, bg=BG2, fg=FG, width=12,
            insertbackground=FG, relief="flat", highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=ACCENT, font=F(9))
        self.cv_name_entry.pack(side="left", fill="x", expand=True, ipady=2,
                                padx=(0, 8))
        self.cv_name_var.trace_add(
            "write", lambda *a: self._apply_canvas_name(node))
        tk.Label(row, text="尺寸", bg=CARD, fg=MUTED, font=F(8)).pack(
            side="left")
        self.cv_w_var = tk.StringVar(value=str(node.width))
        self.cv_h_var = tk.StringVar(value=str(node.height))
        self.cv_w_entry = tk.Entry(
            row, textvariable=self.cv_w_var, bg=BG2, fg=FG, width=4,
            insertbackground=FG, relief="flat", highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=ACCENT, font=F(9))
        self.cv_w_entry.pack(side="left", ipady=2, padx=(4, 0))
        tk.Label(row, text="×", bg=CARD, fg=MUTED,
                 font=F(8)).pack(side="left", padx=3)
        self.cv_h_entry = tk.Entry(
            row, textvariable=self.cv_h_var, bg=BG2, fg=FG, width=4,
            insertbackground=FG, relief="flat", highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=ACCENT, font=F(9))
        self.cv_h_entry.pack(side="left", ipady=2)
        tk.Label(row, text="px", bg=CARD, fg=MUTED, font=F(8)).pack(
            side="left", padx=(3, 0))
        self.cv_entries = [self.cv_name_entry, self.cv_w_entry, self.cv_h_entry]
        for _w in self.cv_entries:
            _w.bind("<FocusOut>", lambda e: self.after(120, self._cv_maybe_end))
            _w.bind("<Return>", lambda e: self._cv_end_edit())
            _w.bind("<Escape>", lambda e: self._cv_end_edit())
        self.cv_w_var.trace_add("write", lambda *a: self._apply_canvas_size(node))
        self.cv_h_var.trace_add("write", lambda *a: self._apply_canvas_size(node))

        self.board_canvas = tk.Canvas(self.canvas_panel, bg=T("BG2"),
                                      height=160, highlightthickness=1,
                                      highlightbackground=BORDER)
        self.board_canvas.pack(fill="x", pady=(2, 4))
        self.board_canvas.bind("<Button-1>", self._board_press)
        self.board_canvas.bind("<B1-Motion>", self._board_motion)
        self.board_canvas.bind("<ButtonRelease-1>", self._board_release)
        self.board_canvas.bind("<Configure>",
                               lambda e: self._render_board())
        self.board_canvas.bind("<Enter>", lambda e: setattr(self, "_hot_image", "board"), add="+")
        self.board_zoom_btn = tk.Button(
            self.board_canvas, text="⤢", command=self.open_board_fullscreen,
            bg=T("ACCENT"), fg=T("ACCENT_FG"), activebackground=T("ACCENT"),
            activeforeground=T("ACCENT_FG"), relief="flat", bd=0,
            font=self.app.F(12, "bold"), cursor="hand2", padx=4, pady=0)
        self.board_zoom_btn.place(relx=1.0, rely=1.0, anchor="se",
                                  x=-6, y=-6)

        head = tk.Frame(self.canvas_panel, bg=CARD)
        head.pack(fill="x")
        tk.Label(head, text="图层（上面 = 最上层；拖动 ⠿ 调整顺序）",
                 bg=CARD, fg=MUTED, font=F(8)).pack(side="left")
        self.map_count_var = tk.StringVar(value="")
        tk.Label(head, textvariable=self.map_count_var, bg=CARD,
                 fg=MUTED, font=F(8)).pack(side="right")

        mats_row = tk.Frame(self.canvas_panel, bg=CARD)
        mats_row.pack(fill="x", pady=(4, 2))
        tk.Label(mats_row, text="素材", bg=CARD, fg=MUTED,
                 font=F(8)).pack(side="left")
        self._material_choices = self.bp.materials_for(node)
        labels = [m[2] for m in self._material_choices]
        self.material_combo = ttk.Combobox(mats_row, values=labels,
                                           state="readonly")
        self.material_combo.pack(side="left", fill="x", expand=True,
                                 padx=(4, 4))
        if labels:
            chosen = 0
            for i, (kind, rid, *_rest) in enumerate(self._material_choices):
                if kind == "selection" and rid == self.sel_selection_id:
                    chosen = i
                    break
            self.material_combo.current(chosen)
        else:
            self.material_combo.set("（没有素材）")
            self.material_combo.configure(state="disabled")
        ttk.Button(mats_row, text="添加映射",
                   command=self._add_mapping).pack(side="left")

        self.map_list = LayerList(
            self.canvas_panel, bg2=BG2, fg=FG, muted=MUTED, accent=ACCENT,
            accent_fg=T("ACCENT_FG"), border=BORDER, font=F(9))
        self.map_list.pack(fill="x", pady=(2, 2))
        self.map_list.bind("<<ListboxSelect>>", self._on_map_list_select)
        self.map_list.bind("<Button-1>", self._map_list_press)
        self.map_list.bind("<B1-Motion>", self._map_list_motion)
        self.map_list.bind("<ButtonRelease-1>", self._map_list_release)

        btns = tk.Frame(self.canvas_panel, bg=CARD)
        btns.pack(fill="x", pady=(0, 4))
        ttk.Button(btns, text="删除",
                   command=self._delete_mapping).pack(side="left")
        ttk.Button(btns, text="旋转 90°",
                   command=self._rotate_mapping_90).pack(side="left",
                                                         padx=(10, 0))

        row3 = tk.Frame(self.canvas_panel, bg=CARD)
        row3.pack(fill="x", pady=(2, 0))
        self.mp_x_var = tk.StringVar()
        self.mp_y_var = tk.StringVar()
        tk.Label(row3, text="定位", bg=CARD, fg=MUTED, font=F(8),
                 width=4, anchor="w").pack(side="left")
        tk.Label(row3, text="X", bg=CARD, fg=MUTED,
                 font=F(8)).pack(side="left")
        tk.Entry(row3, textvariable=self.mp_x_var, bg=BG2, fg=FG, width=6,
                 insertbackground=FG, relief="flat", highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=ACCENT,
                 font=F(9)).pack(side="left", padx=(3, 8), ipady=2)
        tk.Label(row3, text="Y", bg=CARD, fg=MUTED,
                 font=F(8)).pack(side="left")
        tk.Entry(row3, textvariable=self.mp_y_var, bg=BG2, fg=FG, width=6,
                 insertbackground=FG, relief="flat", highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=ACCENT,
                 font=F(9)).pack(side="left", padx=(3, 8), ipady=2)
        tk.Label(row3, text="旋转", bg=CARD, fg=MUTED,
                 font=F(8)).pack(side="left")
        self.mp_rot_var = tk.StringVar(value="0°")
        self.mp_rot_combo = ttk.Combobox(
            row3, textvariable=self.mp_rot_var, width=4, state="readonly",
            values=("0°", "90°", "180°", "270°"))
        self.mp_rot_combo.pack(side="left", padx=(3, 0))
        self.mp_rot_combo.bind("<<ComboboxSelected>>",
                               lambda e: self._apply_mapping_rotation())
        self.mp_x_var.trace_add("write", lambda *a: self._apply_mapping_xy())
        self.mp_y_var.trace_add("write", lambda *a: self._apply_mapping_xy())

        self.map_hint_var = tk.StringVar(value="")
        tk.Label(self.canvas_panel, textvariable=self.map_hint_var, bg=CARD,
                 fg=MUTED, font=F(8), anchor="w", justify="left",
                 wraplength=430).pack(fill="x", pady=(6, 0))
        result = self.bp.result_of_canvas(node.id)
        self.map_hint_var.set(
            f"接到 Result：{result.name}" if result else
            "注意：这个画布还没连到 Result，不会产生输出。")

        self._refresh_mapping_list()
        self._load_mapping_vars()
        self.after(10, self._render_board)

    def _build_result_panel(self, node):
        T = self.app.T
        CARD, FG, MUTED, BORDER = T("CARD"), T("FG"), T("MUTED"), T("BORDER")
        BG2, ACCENT, OK, DANGER = T("BG2"), T("ACCENT"), T("OK"), T("DANGER")
        F = self.app.F

        row = tk.Frame(self.canvas_panel, bg=CARD)
        row.pack(fill="x", pady=(4, 4))
        tk.Label(row, text="名称", bg=CARD, fg=MUTED, font=F(8),
                 width=4, anchor="w").pack(side="left")
        self.rs_name_var = tk.StringVar(value=node.name)
        tk.Entry(row, textvariable=self.rs_name_var, bg=BG2, fg=FG,
                 insertbackground=FG, relief="flat", highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=ACCENT,
                 font=F(9)).pack(side="left", fill="x", expand=True, ipady=2)

        def apply_name(*_a):
            node.name = self.rs_name_var.get() or node.name
            self.dirty = True
            self._update_summary()
            self._render()

        self.rs_name_var.trace_add("write", apply_name)

        tk.Label(self.canvas_panel, text="命名模板（结果图按这个命名）",
                 bg=CARD, fg=MUTED, font=F(8), anchor="w",
                 justify="left").pack(fill="x", pady=(4, 2))
        self.rs_tpl_var = tk.StringVar(value=node.template)
        tk.Entry(self.canvas_panel, textvariable=self.rs_tpl_var, bg=BG2,
                 fg=FG, insertbackground=FG, relief="flat",
                 highlightthickness=1, highlightbackground=BORDER,
                 highlightcolor=ACCENT, font=F(10)).pack(fill="x", ipady=4)
        self.rs_sample_var = tk.StringVar(value="")
        self.rs_sample_lbl = tk.Label(
            self.canvas_panel, textvariable=self.rs_sample_var, bg=CARD,
            fg=MUTED, font=F(8), anchor="w", justify="left", wraplength=430)
        self.rs_sample_lbl.pack(fill="x", pady=(3, 0))

        def update_sample():
            try:
                sample = render_template(self.rs_tpl_var.get(),
                                         template_sample_vars())
                self.rs_sample_var.set(f"示例（64×64 画布）：{sample}")
                self.rs_sample_lbl.configure(fg=MUTED)
            except TemplateError as exc:
                self.rs_sample_var.set(str(exc))
                self.rs_sample_lbl.configure(fg=DANGER)

        def apply_tpl(*_a):
            node.template = self.rs_tpl_var.get()
            self.dirty = True
            update_sample()

        self.rs_tpl_var.trace_add("write", apply_tpl)
        update_sample()

        tk.Label(self.canvas_panel,
                 text="变量：L / W（结果图像素）、Time、Text、Skin、"
                      "Canvas、Result、Index",
                 bg=CARD, fg=MUTED, font=F(8), anchor="w",
                 justify="left", wraplength=430).pack(fill="x", pady=(4, 8))

        canvas = self.bp.canvas_of_result(node.id)
        if canvas is None:
            tk.Label(self.canvas_panel,
                     text="这个 Result 还没接画布，流程里不会出现输出点。",
                     bg=CARD, fg=DANGER, font=F(8), anchor="w",
                     justify="left", wraplength=430).pack(fill="x")
        else:
            tk.Label(self.canvas_panel,
                     text=f"接入画布：{canvas.name}  ({canvas.width}×{canvas.height})",
                     bg=CARD, fg=OK, font=F(8), anchor="w",
                     justify="left", wraplength=430).pack(fill="x")

    def _build_rect_panel(self, node):
        T = self.app.T
        CARD, FG, MUTED, BORDER = T("CARD"), T("FG"), T("MUTED"), T("BORDER")
        BG2, ACCENT, DANGER = T("BG2"), T("ACCENT"), T("DANGER")
        F = self.app.F

        row = tk.Frame(self.canvas_panel, bg=CARD)
        row.pack(fill="x", pady=(4, 4))
        tk.Label(row, text="名称", bg=CARD, fg=MUTED, font=F(8),
                 width=4, anchor="w").pack(side="left")
        self.rn_name_var = tk.StringVar(value=node.name)
        tk.Entry(row, textvariable=self.rn_name_var, bg=BG2, fg=FG,
                 insertbackground=FG, relief="flat", highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=ACCENT,
                 font=F(9)).pack(side="left", fill="x", expand=True, ipady=2)

        def apply_name(*_a):
            node.name = self.rn_name_var.get() or node.name
            self.dirty = True
            self._render()
            self._update_summary()

        self.rn_name_var.trace_add("write", apply_name)

        head = tk.Frame(self.canvas_panel, bg=CARD)
        head.pack(fill="x", pady=(2, 0))
        tk.Label(head, text="矩形（连到画布后，在画布素材里选）",
                 bg=CARD, fg=MUTED, font=F(8)).pack(side="left")
        self.rr_count_var = tk.StringVar()
        tk.Label(head, textvariable=self.rr_count_var, bg=CARD, fg=MUTED,
                 font=F(8)).pack(side="right")

        self.rr_list = tk.Listbox(
            self.canvas_panel, bg=BG2, fg=FG, selectbackground=ACCENT,
            selectforeground=T("ACCENT_FG"), relief="flat", height=4,
            highlightthickness=1, highlightbackground=BORDER,
            activestyle="none", font=F(9), exportselection=False)
        self.rr_list.pack(fill="x", pady=(2, 2))
        self.rr_list.bind("<<ListboxSelect>>", self._on_rect_list_select)

        btns = tk.Frame(self.canvas_panel, bg=CARD)
        btns.pack(fill="x", pady=(0, 4))
        ttk.Button(btns, text="添加矩形",
                   command=lambda: self._add_rect(node)).pack(side="left")
        ttk.Button(btns, text="删除",
                   command=lambda: self._delete_rect(node)).pack(
                       side="left", padx=(4, 0))

        form = tk.Frame(self.canvas_panel, bg=CARD)
        form.pack(fill="x", pady=(2, 0))
        self.rr_name_var = tk.StringVar()
        self.rr_w_var = tk.StringVar()
        self.rr_h_var = tk.StringVar()
        self.rr_color_var = tk.StringVar(value="#6cb4ff")
        self.rr_mode_var = tk.StringVar(value="颜色")
        self.rr_fill_var = tk.BooleanVar(value=True)
        self.rr_border_var = tk.BooleanVar(value=False)
        self.rr_border_w_var = tk.StringVar(value="1")
        self.rr_border_color_var = tk.StringVar(value="#000000")
        tk.Label(form, text="名称", bg=CARD, fg=MUTED, font=F(8)).grid(
            row=0, column=0, sticky="w")
        tk.Entry(form, textvariable=self.rr_name_var, bg=BG2, fg=FG, width=8,
                 insertbackground=FG, relief="flat", highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=ACCENT,
                 font=F(9)).grid(row=0, column=1, sticky="w", ipady=2,
                                 padx=(2, 6))
        form.columnconfigure(1, weight=1)
        for i, (label, var) in enumerate((("W", self.rr_w_var),
                                          ("H", self.rr_h_var))):
            tk.Label(form, text=label, bg=CARD, fg=MUTED, font=F(8)).grid(
                row=0, column=2 + i * 2, sticky="w")
            tk.Entry(form, textvariable=var, bg=BG2, fg=FG, width=4,
                     insertbackground=FG, relief="flat", highlightthickness=1,
                     highlightbackground=BORDER, highlightcolor=ACCENT,
                     font=F(9)).grid(row=0, column=3 + i * 2, sticky="w",
                                     ipady=2, padx=(2, 6))
        self.rr_swatch = tk.Label(form, bg="#6cb4ff", width=3, height=1,
                                  relief="solid", bd=1)
        self.rr_swatch.grid(row=0, column=6, sticky="w", padx=(0, 4))
        ttk.Button(form, text="颜色…", width=5,
                   command=self._pick_rect_color).grid(row=0, column=7,
                                                       sticky="w")

        tk.Label(form, text="模式", bg=CARD, fg=MUTED, font=F(8)).grid(
            row=1, column=0, sticky="w", pady=(4, 0))
        mode_combo = ttk.Combobox(form, textvariable=self.rr_mode_var,
                                  values=("颜色", "蒙版"), state="readonly",
                                  width=7, font=F(8))
        mode_combo.grid(row=1, column=1, sticky="w", padx=(2, 6),
                        pady=(4, 0))
        mode_combo.bind("<<ComboboxSelected>>",
                        lambda e: self._apply_rect_fields())
        tk.Checkbutton(form, text="填充", variable=self.rr_fill_var,
                       bg=CARD, fg=FG, selectcolor=BG2,
                       activebackground=CARD, activeforeground=FG,
                       highlightthickness=0, font=F(8),
                       command=self._apply_rect_fields).grid(
                           row=1, column=2, columnspan=2, sticky="w",
                           pady=(4, 0))
        tk.Checkbutton(form, text="边缘", variable=self.rr_border_var,
                       bg=CARD, fg=FG, selectcolor=BG2,
                       activebackground=CARD, activeforeground=FG,
                       highlightthickness=0, font=F(8),
                       command=self._apply_rect_fields).grid(
                           row=1, column=4, columnspan=2, sticky="w",
                           pady=(4, 0))

        tk.Label(form, text="厚度", bg=CARD, fg=MUTED, font=F(8)).grid(
            row=2, column=0, sticky="w", pady=(2, 0))
        tk.Entry(form, textvariable=self.rr_border_w_var, bg=BG2, fg=FG,
                 width=4, insertbackground=FG, relief="flat",
                 highlightthickness=1, highlightbackground=BORDER,
                 highlightcolor=ACCENT, font=F(9)).grid(
                     row=2, column=1, sticky="w", ipady=2, padx=(2, 6),
                     pady=(2, 0))
        tk.Label(form, text="边缘颜色", bg=CARD, fg=MUTED, font=F(8)).grid(
            row=2, column=2, columnspan=2, sticky="w", pady=(2, 0))
        self.rr_border_swatch = tk.Label(form,
                                         bg="#000000", width=3, height=1,
                                         relief="solid", bd=1)
        self.rr_border_swatch.grid(row=2, column=4, sticky="w",
                                   pady=(2, 0))
        ttk.Button(form, text="选…", width=4,
                   command=self._pick_border_color).grid(
                       row=2, column=5, sticky="w", padx=(3, 0),
                       pady=(2, 0))

        for var in (self.rr_name_var, self.rr_w_var, self.rr_h_var,
                    self.rr_border_w_var):
            var.trace_add("write", lambda *a: self._apply_rect_fields())
        self.rr_color_var.trace_add("write",
                                    lambda *a: self._apply_rect_fields())
        self.rr_mode_var.trace_add("write",
                                   lambda *a: self._apply_rect_fields())
        self.rr_fill_var.trace_add("write",
                                   lambda *a: self._apply_rect_fields())
        self.rr_border_var.trace_add("write",
                                     lambda *a: self._apply_rect_fields())
        self.rr_border_color_var.trace_add(
            "write", lambda *a: self._apply_rect_fields())

        tk.Label(self.canvas_panel,
                 text="提示：颜色模式可单独开关填充/边缘；蒙版只扣下层，不使用边缘。",
                 bg=CARD, fg=MUTED, font=F(8), anchor="w",
                 justify="left", wraplength=430).pack(fill="x", pady=(4, 0))

        self.rr_sel_rect_id = (node.rects[0].id if node.rects else None)
        self._refresh_rect_list(node)
        self._load_rect_fields(node)

    def _refresh_rect_list(self, node):
        if not hasattr(self, "rr_list"):
            return
        self.rr_list.delete(0, "end")
        for rect in node.rects:
            mode = "蒙版" if rect.mode == "mask" else "颜色"
            self.rr_list.insert(
                "end", f"{rect.name}  {rect.w}×{rect.h}  {mode}  {rect.color}")
        for i, rect in enumerate(node.rects):
            if rect.id == self.rr_sel_rect_id:
                self.rr_list.selection_set(i)
        self.rr_count_var.set(f"{len(node.rects)} 个")

    def _load_rect_fields(self, node):
        rect = next((r for r in node.rects
                     if r.id == self.rr_sel_rect_id), None)
        self._loading = True
        try:
            if rect is None:
                self.rr_name_var.set("")
                self.rr_w_var.set("")
                self.rr_h_var.set("")
            else:
                self.rr_name_var.set(rect.name)
                self.rr_w_var.set(str(rect.w))
                self.rr_h_var.set(str(rect.h))
                self.rr_color_var.set(rect.color)
                self.rr_swatch.configure(bg=rect.color)
                self.rr_mode_var.set("蒙版" if rect.mode == "mask"
                                     else "颜色")
                self.rr_fill_var.set(rect.fill)
                self.rr_border_var.set(rect.border)
                self.rr_border_w_var.set(str(rect.border_width))
                self.rr_border_color_var.set(rect.border_color)
                self.rr_border_swatch.configure(bg=rect.border_color)
        finally:
            self._loading = False

    def _on_rect_list_select(self, _e=None):
        node = self.bp.nodes.get(self.selected_id)
        if node is None or node.kind != "rect":
            return
        cur = self.rr_list.curselection()
        if not cur:
            return
        idx = int(cur[0])
        if 0 <= idx < len(node.rects):
            self.rr_sel_rect_id = node.rects[idx].id
            self._load_rect_fields(node)

    def _add_rect(self, node):
        rect = self.bp.add_rect(
            node, 8, 8,
            self.rr_color_var.get() if hasattr(self, "rr_color_var")
            else "#6cb4ff")
        self.rr_sel_rect_id = rect.id
        self.dirty = True
        self._refresh_rect_list(node)
        self._load_rect_fields(node)
        self._build_canvas_panel()
        self._render()

    def _delete_rect(self, node):
        if self.rr_sel_rect_id is None:
            return
        rect = next((r for r in node.rects if r.id == self.rr_sel_rect_id), None)
        if rect is None:
            return
        if not messagebox.askyesno(
                "删除矩形",
                f"删除矩形「{rect.name}」？\n使用它的映射也会一起删除。",
                parent=self):
            return
        self.bp.remove_rect(node, self.rr_sel_rect_id)
        self.rr_sel_rect_id = (node.rects[0].id if node.rects else None)
        self.dirty = True
        self._refresh_rect_list(node)
        self._load_rect_fields(node)
        self._build_canvas_panel()
        self._render()

    def _pick_rect_color(self):
        initial = self.rr_color_var.get() or "#6cb4ff"
        result = colorchooser.askcolor(color=initial, title="选择矩形颜色",
                                       parent=self)
        if result and result[1]:
            self.rr_color_var.set(result[1])
            self.rr_swatch.configure(bg=result[1])

    def _pick_border_color(self):
        initial = self.rr_border_color_var.get() or "#000000"
        result = colorchooser.askcolor(color=initial, title="选择边缘颜色",
                                       parent=self)
        if result and result[1]:
            self.rr_border_color_var.set(result[1])
            self.rr_border_swatch.configure(bg=result[1])

    def _apply_rect_fields(self):
        if self._loading:
            return
        node = self.bp.nodes.get(self.selected_id)
        if node is None or node.kind != "rect":
            return
        rect = next((r for r in node.rects
                     if r.id == self.rr_sel_rect_id), None)
        if rect is None:
            return
        name = self.rr_name_var.get().strip()
        if name:
            rect.name = name
        try:
            rect.w = max(1, min(1024, int(float(self.rr_w_var.get()))))
            rect.h = max(1, min(1024, int(float(self.rr_h_var.get()))))
        except ValueError:
            pass
        color = self.rr_color_var.get()
        if re.fullmatch(r"#[0-9a-fA-F]{6}", color or ""):
            rect.color = color
        rect.mode = "mask" if self.rr_mode_var.get() == "蒙版" else "color"
        rect.fill = bool(self.rr_fill_var.get())
        rect.border = bool(self.rr_border_var.get())
        try:
            rect.border_width = max(0, min(64, int(float(
                self.rr_border_w_var.get() or 0))))
        except ValueError:
            pass
        bcolor = self.rr_border_color_var.get()
        if re.fullmatch(r"#[0-9a-fA-F]{6}", bcolor or ""):
            rect.border_color = bcolor
        self.dirty = True
        self._refresh_rect_list(node)
        self._render_board()
        self._render()

    def _cv_begin_edit(self):
        self._cv_editing = True
        self.cv_summary.pack_forget()
        self.cv_edit_row.pack(fill="x", pady=(4, 4), before=self.cv_anchor)
        self.cv_name_entry.focus_set()

    def _cv_end_edit(self):
        self._cv_editing = False
        if hasattr(self, "cv_edit_row"):
            self.cv_edit_row.pack_forget()
        if hasattr(self, "cv_summary"):
            self._update_cv_summary()
            self.cv_summary.pack(fill="x", pady=(4, 4), before=self.cv_anchor)

    def _cv_maybe_end(self):
        if not getattr(self, "_cv_editing", False):
            return
        try:
            f = self.focus_get()
            if f is not None and str(f).startswith(str(self.cv_edit_row)):
                return
        except Exception:
            pass
        self._cv_end_edit()

    def _update_cv_summary(self):
        if hasattr(self, "cv_summary_var") and hasattr(self, "cv_name_var"):
            self.cv_summary_var.set(
                f"名称：{self.cv_name_var.get() or '未命名'}    "
                f"尺寸：{self.cv_w_var.get()} × {self.cv_h_var.get()} px")

    def _apply_canvas_name(self, node):
        if self._loading:
            return
        node.name = self.cv_name_var.get() or node.name
        self.dirty = True
        self._update_cv_summary()
        self._render()
        self._update_summary()

    def _apply_canvas_size(self, node):
        if self._loading:
            return
        try:
            w = max(1, min(1024, int(float(self.cv_w_var.get()))))
            h = max(1, min(1024, int(float(self.cv_h_var.get()))))
        except ValueError:
            return
        node.width, node.height = w, h
        self.dirty = True
        self._update_cv_summary()
        self._render_board()
        self._render()
        self._update_summary()

    # ---------- 选区列表 / 映射列表 ----------
    def _material_label(self, mp):
        if mp.kind == "rect":
            node, rect = self.bp.find_rect(mp.ref_id)
            if rect is None:
                return "（矩形已删）"
            return f"矩形 {node.name}/{rect.name}" if node else f"矩形 {rect.name}"
        sel = self.bp.selection(mp.ref_id)
        return f"选区 {sel.name}" if sel is not None else "（选区已删）"

    def _refresh_mapping_list(self):
        if not hasattr(self, "map_list"):
            return
        canvas = self._current_canvas()
        if canvas is None:
            return
        self.map_list.delete(0, "end")
        n = len(canvas.mappings)
        selected = 0
        for actual in range(n - 1, -1, -1):
            mp = canvas.mappings[actual]
            rot = f"  {mp.rotation}°" if getattr(mp, "rotation", 0) else ""
            self.map_list.insert(
                "end",
                f"{self._material_label(mp)}"
                f"   @ {mp.x},{mp.y}{rot}")
            if mp.id == self.sel_mapping_id:
                selected = n - 1 - actual
        if n and self.sel_mapping_id is not None:
            self.map_list.selection_set(selected)
        self.map_count_var.set(f"{n} 条")
        thumbs = []
        for actual in range(n - 1, -1, -1):
            thumbs.append(self._mapping_thumbnail(canvas.mappings[actual]))
        self.map_list.set_thumbs(thumbs)
        self._render_mapping_thumb()

    def _mapping_thumbnail(self, mp):
        if mp is None or self.ref_image is None:
            return None
        try:
            if mp.kind == "selection":
                sel = self.bp.selection(mp.ref_id)
                if sel is None:
                    return None
                im = self.ref_image.crop((sel.x, sel.y,
                                          sel.x + sel.w, sel.y + sel.h)).convert("RGBA")
            else:
                _node, rect = self.bp.find_rect(mp.ref_id)
                if rect is None:
                    return None
                if rect.mode == "mask":
                    im = Image.new("RGBA", (max(1, rect.w), max(1, rect.h)),
                                   (0, 0, 0, 0))
                else:
                    im = Image.new("RGBA", (max(1, rect.w), max(1, rect.h)),
                                   parse_hex_color(rect.color))
            thumb = im.copy()
            thumb.thumbnail((46, 46), Image.NEAREST)
            return thumb
        except Exception:
            return None

    def _render_mapping_thumb(self):
        c = getattr(self, "map_thumb", None)
        if c is None:
            return
        c.delete("all")
        mp = self._current_mapping()
        if mp is None or self.ref_image is None:
            c.create_text(34, 34, text="图层预览", fill=self.app.T("MUTED"),
                          font=self.app.F(8))
            return
        try:
            if mp.kind == "selection":
                sel = self.bp.selection(mp.ref_id)
                if sel is None:
                    raise ValueError
                im = self.ref_image.crop((sel.x, sel.y,
                                          sel.x + sel.w, sel.y + sel.h)).convert("RGBA")
            else:
                _node, rect = self.bp.find_rect(mp.ref_id)
                if rect is None:
                    raise ValueError
                im = Image.new("RGBA", (max(1, rect.w), max(1, rect.h)),
                               parse_hex_color(rect.color))
                if rect.mode == "mask":
                    im = Image.new("RGBA", (max(1, rect.w), max(1, rect.h)),
                                   (0, 0, 0, 0))
            thumb = im.copy()
            thumb.thumbnail((60, 60), Image.NEAREST)
            canvas = Image.new("RGBA", (60, 60), (235, 233, 228, 255))
            canvas.alpha_composite(thumb, ((60 - thumb.width) // 2,
                                           (60 - thumb.height) // 2))
            self._map_thumb_photo = ImageTk.PhotoImage(canvas)
            c.create_image(34, 34, image=self._map_thumb_photo)
        except Exception:
            c.create_text(34, 34, text="无预览", fill=self.app.T("MUTED"),
                          font=self.app.F(8))

    def _load_mapping_vars(self):
        mp = self._current_mapping()
        self._loading = True
        try:
            self.mp_x_var.set(str(mp.x) if mp else "")
            self.mp_y_var.set(str(mp.y) if mp else "")
            if hasattr(self, "mp_rot_var"):
                self.mp_rot_var.set(f"{mp.rotation}°" if mp else "0°")
        finally:
            self._loading = False

    def _on_map_list_select(self, _e=None):
        if not hasattr(self, "map_list"):
            return
        cur = self.map_list.curselection()
        if not cur:
            return
        canvas = self._current_canvas()
        if canvas is None:
            return
        display_idx = int(cur[0])
        actual = len(canvas.mappings) - 1 - display_idx
        if 0 <= actual < len(canvas.mappings):
            self.sel_mapping_id = canvas.mappings[actual].id
            self._load_mapping_vars()
            self._render_mapping_thumb()
            self._render_board()

    def _map_list_press(self, event):
        if not hasattr(self, "map_list"):
            return
        cur = self.map_list.curselection()
        if not cur and self.map_list.nearest(event.y) >= 0:
            self.map_list.selection_set(self.map_list.nearest(event.y))
            self._on_map_list_select()
            cur = self.map_list.curselection()
        self._map_drag = {"source": int(cur[0]) if cur else None,
                          "start": (event.x_root, event.y_root),
                          "active": False}
        try:
            if getattr(self, "_map_ghost", None) is not None:
                self._map_ghost.destroy()
            self._map_ghost = None
        except Exception:
            self._map_ghost = None

    def _map_list_motion(self, event):
        drag = getattr(self, "_map_drag", None)
        if not drag:
            return
        try:
            if not drag.get("active"):
                dx = event.x_root - drag["start"][0]
                dy = event.y_root - drag["start"][1]
                if dx * dx + dy * dy < 16:
                    return
                drag["active"] = True
                self._map_ghost = tk.Toplevel(self)
                self._map_ghost.overrideredirect(True)
                try:
                    self._map_ghost.attributes("-topmost", True)
                except Exception:
                    pass
                tk.Label(self._map_ghost, text="⠿  图层",
                         bg=self.app.T("ACCENT"), fg=self.app.T("ACCENT_FG"),
                         padx=10, pady=4, font=self.app.F(9)).pack()
            if getattr(self, "_map_ghost", None) is not None:
                self._map_ghost.geometry(f"+{event.x_root + 14}+{event.y_root + 10}")
            slot = self.map_list.drop_slot(event.y)
            drag["target_slot"] = slot
            self.map_list.set_drop_slot(slot)
        except Exception:
            pass

    def _map_list_release(self, _event=None):
        drag = getattr(self, "_map_drag", None)
        self._map_drag = None
        self.map_list.set_drop_slot(None)
        try:
            if getattr(self, "_map_ghost", None) is not None:
                self._map_ghost.destroy()
                self._map_ghost = None
        except Exception:
            pass
        if not drag or not drag.get("active") or drag.get("source") is None:
            return
        canvas = self._current_canvas()
        cur = self.map_list.curselection()
        if canvas is None or not cur:
            return
        n = len(canvas.mappings)
        src_display = int(cur[0])
        slot = drag.get("target_slot")
        if slot is None or not (0 <= slot <= n):
            return
        new_display = slot if slot <= src_display else slot - 1
        new_display = max(0, min(n - 1, new_display))
        if new_display == src_display:
            return
        actual_cur = n - 1 - src_display
        actual_target = n - 1 - new_display
        mp = canvas.mappings[actual_cur]
        if self.bp.move_mapping(canvas, mp.id, actual_target - actual_cur):
            self.dirty = True
            self._refresh_mapping_list()
            self.map_list.selection_clear(0, "end")
            self.map_list.selection_set(new_display)
            self.sel_mapping_id = mp.id
            self._render_mapping_thumb()
            self._render_board()
            self._render()

    def _add_mapping(self):
        canvas = self._current_canvas()
        if canvas is None:
            return
        choices = getattr(self, "_material_choices", [])
        if not choices:
            self.app.toast("这个画布还没有素材：连上输入图，或者接一个矩形节点")
            return
        idx = self.material_combo.current()
        if not (0 <= idx < len(choices)):
            idx = 0
        kind, ref_id = choices[idx][0], choices[idx][1]
        mp = self.bp.add_mapping(canvas, kind, ref_id, 0, 0)
        self.sel_mapping_id = mp.id
        self.dirty = True
        self._refresh_mapping_list()
        self._load_mapping_vars()
        self._render_board()
        self._render()

    def _delete_mapping(self):
        canvas = self._current_canvas()
        mp = self._current_mapping()
        if canvas is None or mp is None:
            return
        if not messagebox.askyesno(
                "删除映射",
                f"删除「{canvas.name}」上的这个映射？\n之后可以用 Ctrl+Z 撤销。",
                parent=self):
            return
        self.bp.remove_mapping(canvas, mp.id)
        self.sel_mapping_id = None
        self.dirty = True
        self._refresh_mapping_list()
        self._load_mapping_vars()
        self._render_board()
        self._render()

    def _on_map_slider(self, value):
        if getattr(self, "_map_slider_loading", False):
            return
        canvas = self._current_canvas()
        mp = self._current_mapping()
        if canvas is None or mp is None:
            return
        try:
            target = int(float(value)) - 1
        except (TypeError, ValueError):
            return
        target = max(0, min(len(canvas.mappings) - 1, target))
        cur = next((i for i, m in enumerate(canvas.mappings)
                    if m.id == mp.id), None)
        if cur is None or cur == target:
            return
        if self.bp.move_mapping(canvas, mp.id, target - cur):
            self.dirty = True
            self._refresh_mapping_list()
            self.map_list.selection_clear(0, "end")
            self.map_list.selection_set(target)
            self.map_list.see(target)
            self.sel_mapping_id = mp.id
            self._render_board()
            self._render()

    def _on_order_slider(self, value):
        if self.mode == "input" or getattr(self, "_order_loading", False):
            return
        canvas = self._current_canvas()
        mp = self._current_mapping()
        if canvas is None or mp is None:
            return
        try:
            target = int(float(value)) - 1
        except (TypeError, ValueError):
            return
        target = max(0, min(len(canvas.mappings) - 1, target))
        cur = next((i for i, m in enumerate(canvas.mappings)
                    if m.id == mp.id), None)
        if cur is None or cur == target:
            return
        if self.editor.bp.move_mapping(canvas, mp.id, target - cur):
            self.editor.dirty = True
            self._refresh_list()
            self.listbox.selection_clear(0, "end")
            self.listbox.selection_set(target)
            self.listbox.see(target)
            self.map_id = mp.id
            self._render()

    def _move_mapping(self, delta):
        canvas = self._current_canvas()
        mp = self._current_mapping()
        if canvas is None or mp is None:
            return
        if self.bp.move_mapping(canvas, mp.id, delta):
            self.dirty = True
            self._refresh_mapping_list()
            self._render_board()
            self._render()

    def _apply_mapping_xy(self):
        if self._loading:
            return
        canvas = self._current_canvas()
        mp = self._current_mapping()
        if canvas is None or mp is None:
            return
        try:
            x = int(float(self.mp_x_var.get()))
            y = int(float(self.mp_y_var.get()))
        except ValueError:
            return
        mp.x = max(0, min(canvas.width, x))
        mp.y = max(0, min(canvas.height, y))
        self.dirty = True
        self._refresh_mapping_list()
        self._render_board()

    def _rotate_mapping_90(self):
        mp = self._current_mapping()
        if mp is None or not hasattr(self, "mp_rot_var"):
            return
        self.mp_rot_var.set(f"{(mp.rotation + 90) % 360}°")
        self._apply_mapping_rotation()

    def _apply_mapping_rotation(self):
        if self._loading or not hasattr(self, "mp_rot_var"):
            return
        canvas = self._current_canvas()
        mp = self._current_mapping()
        if canvas is None or mp is None:
            return
        try:
            rot = int(self.mp_rot_var.get().rstrip("°")) % 360
        except ValueError:
            return
        mp.rotation = rot if rot in (90, 180, 270) else 0
        w, h = self.bp.material_size(mp.kind, mp.ref_id, mp.rotation)
        mp.x = max(0, min(max(0, canvas.width - w), mp.x))
        mp.y = max(0, min(max(0, canvas.height - h), mp.y))
        self.dirty = True
        self._render_board()
        self._refresh_mapping_list()
        self._load_mapping_vars()
        self._render()

    # ---------- 画布预览交互 ----------
    def _render_board(self):
        if not hasattr(self, "board_canvas"):
            return
        c = self.board_canvas
        if not c.winfo_exists():
            return
        c.delete("all")
        T = self.app.T
        canvas = self._current_canvas()
        cw = c.winfo_width()
        ch = c.winfo_height()
        if cw < 20 or ch < 20:
            return
        if canvas is None:
            self._board_view = None
            c.create_text(cw / 2, ch / 2, text="选中画布后在这里排版",
                          fill=T("MUTED"), font=self.app.F(9))
            return

        s = min((cw - 16) / max(1, canvas.width),
                (ch - 16) / max(1, canvas.height))
        s = max(0.05, s)
        dw = max(1, int(canvas.width * s))
        dh = max(1, int(canvas.height * s))
        ox = (cw - dw) // 2
        oy = (ch - dh) // 2
        self._board_view = (ox, oy, s)

        c1, c2 = CHECKER_PRESETS[self.app.settings.get(
            "checker", self.app.settings.get("theme", "dark"))]
        checker = make_checker(dw, dh, c1, c2, cell=max(4, int(6 * s)))
        board = render_result_image(self.bp, canvas, self.ref_image, 1.0)
        board = board.resize((dw, dh), Image.NEAREST)
        checker = checker.convert("RGBA")
        checker.alpha_composite(board, (0, 0))
        photo = ImageTk.PhotoImage(checker)
        self._board_photo = photo
        c.create_image(ox, oy, image=photo, anchor="nw")
        c.create_rectangle(ox, oy, ox + dw, oy + dh, outline=T("BORDER"))
        self._draw_pixel_grid(c, ox, oy, s, canvas.width, canvas.height, T)

        for i, mp in enumerate(canvas.mappings, 1):
            w, h = self.bp.material_size(mp.kind, mp.ref_id, mp.rotation)
            if w <= 0 or h <= 0:
                continue
            x1 = ox + mp.x * s
            y1 = oy + mp.y * s
            x2 = x1 + w * s
            y2 = y1 + h * s
            selected = mp.id == self.sel_mapping_id
            color = T("ACCENT") if selected else T("PORT_TXT")
            c.create_rectangle(x1, y1, x2, y2, outline=color,
                               width=2 if selected else 1, dash=None)
            c.create_text(x1 + 2, y1 + 2, text=str(i), fill=color,
                          anchor="nw", font=self.app.F(8, "bold"))

    def _board_press(self, event):
        canvas = self._current_canvas()
        if canvas is None or self._board_view is None:
            return
        ox, oy, s = self._board_view
        bx = (event.x - ox) / s
        by = (event.y - oy) / s
        hit = None
        for mp in reversed(canvas.mappings):
            w, h = self.bp.material_size(mp.kind, mp.ref_id, mp.rotation)
            if w <= 0 or h <= 0:
                continue
            if mp.x <= bx <= mp.x + w and mp.y <= by <= mp.y + h:
                hit = mp
                break
        if hit is None:
            return
        self.sel_mapping_id = hit.id
        self._load_mapping_vars()
        self._refresh_mapping_list()
        self._drag = {"mode": "mapping", "mp": hit,
                      "bx": bx, "by": by, "orig": (hit.x, hit.y),
                      "canvas": canvas}
        self._render_board()

    def _board_motion(self, event):
        drag = self._drag
        if drag is None or drag.get("mode") != "mapping":
            return
        canvas = drag["canvas"]
        ox, oy, s = self._board_view
        bx = (event.x - ox) / s
        by = (event.y - oy) / s
        mp = drag["mp"]
        w, h = self.bp.material_size(mp.kind, mp.ref_id, mp.rotation)
        dx = int(round(bx - drag["bx"]))
        dy = int(round(by - drag["by"]))
        x0, y0 = drag["orig"]
        max_x = max(0, canvas.width - w)
        max_y = max(0, canvas.height - h)
        mp.x = max(0, min(max_x, x0 + dx))
        mp.y = max(0, min(max_y, y0 + dy))
        self.dirty = True
        self._load_mapping_vars()
        self._render_board()

    def _board_release(self, _event=None):
        if self._drag and self._drag.get("mode") == "mapping":
            self._refresh_mapping_list()
            self._render()
        self._drag = None

    # ================= 左侧节点图 =================
    def w2s(self, x, y):
        return ((x - self.pan_x) * self.zoom,
                (y - self.pan_y) * self.zoom)

    def s2w(self, x, y):
        return (x / self.zoom + self.pan_x,
                y / self.zoom + self.pan_y)

    def _node_size(self, node):
        if node.kind == "input":
            return 222, 122
        if node.kind == "canvas":
            return 252, 152
        if node.kind == "rect":
            return 232, 150
        return 236, 136

    def _port_world(self, node, side):
        w, h = self._node_size(node)
        if node.kind == "input":
            return node.x + w, node.y + h / 2
        if node.kind == "result":
            return node.x, node.y + h / 2
        if node.kind == "rect":
            return node.x + w, node.y + h / 2
        return (node.x if side == "in" else node.x + w), node.y + h / 2

    def _node_at(self, sx, sy):
        wx, wy = self.s2w(sx, sy)
        for nid in reversed(list(self.bp.nodes.keys())):
            node = self.bp.nodes[nid]
            w, h = self._node_size(node)
            if node.x <= wx <= node.x + w and node.y <= wy <= node.y + h:
                return nid
        return None

    def _port_at(self, sx, sy):
        wx, wy = self.s2w(sx, sy)
        radius = max(11.0, 10 / max(self.zoom, 0.3))
        for nid, node in self.bp.nodes.items():
            if node.kind == "result":
                sides = ("in",)
            elif node.kind in ("input", "rect"):
                sides = ("out",)
            else:
                sides = ("in", "out")
            for side in sides:
                px, py = self._port_world(node, side)
                if (wx - px) ** 2 + (wy - py) ** 2 <= radius ** 2:
                    return side, nid
        return None

    def _render(self):
        try:
            self._render_inner()
        except Exception:
            traceback.print_exc()

    def _render_inner(self):
        c = self.canvas
        c.delete("all")
        self._photos = []
        self._draw_grid()
        for a, b in self.bp.edges:
            self._draw_edge(a, b)
        if self.drag_mode == "link" and self.link_from is not None:
            node = self.bp.nodes.get(self.link_from)
            if node is not None:
                px, py = self._port_world(node, "out")
                x1, y1 = self.w2s(px, py)
                c.create_line(x1, y1, *self.link_cursor, arrow="last",
                              arrowshape=(9, 11, 4), width=2,
                              fill=self.app.T("ACCENT"), dash=(5, 4))
        for node in self.bp.nodes.values():
            self._draw_node(node)
        if self._box_rect is not None:
            x0, y0, x1, y1 = self._box_rect
            c.create_rectangle(min(x0, x1), min(y0, y1),
                               max(x0, x1), max(y0, y1),
                               outline=self.app.T("ACCENT"), dash=(5, 3),
                               width=1.5)

    def _draw_grid(self):
        c = self.canvas
        step = 32 * self.zoom
        if step < 14:
            return
        w = c.winfo_width()
        h = c.winfo_height()
        if w < 4 or h < 4:
            return
        color = self.app.T("GRID")
        ox = (-self.pan_x * self.zoom) % step
        oy = (-self.pan_y * self.zoom) % step
        x = ox
        while x < w:
            c.create_line(x, 0, x, h, fill=color)
            x += step
        y = oy
        while y < h:
            c.create_line(0, y, w, y, fill=color)
            y += step

    def _edge_color(self, a):
        node = self.bp.nodes.get(a)
        if node is None:
            return self.app.T("BORDER")
        if node.kind == "input":
            return self.app.T("PORT_IMG")
        if node.kind == "rect":
            return self.app.T("PORT_TXT")
        return self.app.T("OK")

    def _draw_edge(self, a, b):
        na = self.bp.nodes.get(a)
        nb = self.bp.nodes.get(b)
        if na is None or nb is None:
            return
        x1, y1 = self._port_world(na, "out")
        x2, y2 = self._port_world(nb, "in")
        sx1, sy1 = self.w2s(x1, y1)
        sx2, sy2 = self.w2s(x2, y2)
        color = self._edge_color(a)
        self.canvas.create_line(sx1, sy1, sx2, sy2, arrow="last",
                                arrowshape=(10, 12, 4),
                                width=max(1.6, 2.0 * self.zoom), fill=color)

    def _draw_node(self, node):
        c = self.canvas
        T = self.app.T
        fam = self.app._font_family
        z = self.zoom
        x, y = self.w2s(node.x, node.y)
        w, h = self._node_size(node)
        w *= z
        h *= z
        selected = node.id in self.selected_ids
        primary = (node.id == self.selected_id)
        color = BP_NODE_COLORS.get(node.kind, T("ACCENT"))
        if self.app.settings.get("theme") in ("dark", "forest"):
            color = IconButton._mix(color, "#ffffff", 0.24)

        connected = True
        if node.kind == "canvas":
            connected = bool([
                1 for a, b in self.bp.edges
                if a == node.id and self.bp.nodes.get(b) is not None
                and self.bp.nodes[b].kind == "result"])
        elif node.kind == "result":
            connected = self.bp.canvas_of_result(node.id) is not None
        elif node.kind == "rect":
            connected = any(a == node.id and self.bp.nodes.get(b) is not None
                            and self.bp.nodes[b].kind == "canvas"
                            for a, b in self.bp.edges)
        border = (T("ACCENT") if selected
                  else (T("BORDER") if connected else T("MUTED")))

        if selected or not connected:
            edge = border
        else:
            edge = IconButton._mix(T("BORDER"), color, 0.28)
        bw = 2.4 if primary else (1.8 if selected else 1.0)
        photo, pad = aa_card_photo(w, h, 12 * z, T("CARD"), edge, outline_w=bw,
                                   shadow=T("SHADOW"), shadow_dy=3,
                                   shadow_blur=9, shadow_alpha=95)
        self._photos.append(photo)
        c.create_image(x - pad, y - pad, image=photo, anchor="nw")
        if h > 28 * z:
            c.create_line(x + 3.5 * z, y + 13 * z, x + 3.5 * z, y + h - 13 * z,
                          fill=color, width=max(2.0, 3.0 * z),
                          capstyle="round")

        title = {"input": "输入", "canvas": "画布", "result": "Result",
                 "rect": "矩形"}[node.kind]
        c.create_text(x + 16 * z, y + 18 * z, text=title, fill=color,
                      anchor="w", font=(fam, max(1, int(10 * z)), "bold"))
        c.create_text(
            x + 16 * z, y + 40 * z,
            text=self._fit_text(node.name or "未命名", (w / z) - 32 if z else 200),
            fill=T("FG"), anchor="w",
            font=(fam, max(1, int(9 * z)), "bold"))
        c.create_line(x + 12 * z, y + 52 * z, x + w - 12 * z, y + 52 * z,
                      fill=T("BORDER"))

        line_size = max(1, int(8 * z))
        body_y = y + 64 * z
        lines = []
        if node.kind == "input":
            size = (f"{self.ref_image.width}×{self.ref_image.height}"
                    if self.ref_image is not None else "未导入示例图")
            lines.append(f"示例：{size}")
            lines.append(f"选区：{len(self.bp.selections)} 个")
        elif node.kind == "canvas":
            lines.append(f"尺寸：{node.width}×{node.height}")
            lines.append(f"映射：{len(node.mappings)} 条")
            res = self.bp.result_of_canvas(node.id)
            lines.append(f"Result：{res.name if res else '未接'}")
        elif node.kind == "rect":
            lines.append(f"矩形：{len(node.rects)} 个")
            if node.rects:
                r0 = node.rects[0]
                lines.append(f"例：{r0.w}×{r0.h} {r0.color}")
        else:
            lines.append(self._fit_text(node.template or "(空模板)",
                                        (w / z) - 32 if z else 200))
            canvas = self.bp.canvas_of_result(node.id)
            lines.append(f"画布：{canvas.name if canvas else '未接'}")

        for i, line in enumerate(lines):
            c.create_text(x + 16 * z, body_y + i * 20 * z, text=line,
                          fill=T("MUTED"), anchor="nw",
                          font=(fam, line_size))
        if node.kind == "rect" and node.rects:
            for i, rect in enumerate(node.rects[:4]):
                bx = x + 16 * z + i * 18 * z
                by = y + h - 24 * z
                c.create_rectangle(bx, by, bx + 14 * z, by + 14 * z,
                                   fill=rect.color, outline=T("BORDER"))
        if not connected:
            c.create_text(x + 16 * z, y + h - 16 * z, text="未接通",
                          fill=T("DANGER"), anchor="w",
                          font=(fam, line_size))

        r = max(3.0, 6.5 * z)
        if node.kind != "result":
            px, py = self._port_world(node, "out")
            sx, sy = self.w2s(px, py)
            col = (T("PORT_IMG") if node.kind == "input"
                   else (T("PORT_TXT") if node.kind == "rect" else T("OK")))
            c.create_oval(sx - r, sy - r, sx + r, sy + r,
                          fill=T("CARD"), outline=col, width=1.8)
        if node.kind not in ("input", "rect"):
            px, py = self._port_world(node, "in")
            sx, sy = self.w2s(px, py)
            col = T("PORT_IMG") if node.kind == "canvas" else T("OK")
            c.create_oval(sx - r, sy - r, sx + r, sy + r,
                          fill=T("CARD"), outline=col, width=1.8)

    # ---------- 节点图交互 ----------
    def _select_node(self, nid, additive=False):
        if additive and nid is not None:
            if nid in self.selected_ids:
                self.selected_ids.discard(nid)
            else:
                self.selected_ids.add(nid)
        elif nid is not None:
            if nid not in self.selected_ids:
                self.selected_ids = {nid}
        self.selected_id = (nid if nid in self.selected_ids
                            else next(iter(self.selected_ids), None))
        self.sel_mapping_id = None
        self._build_canvas_panel()
        self._render()

    def _on_press(self, event):
        port = self._port_at(event.x, event.y)
        if port is not None and port[0] == "out":
            self.drag_mode = "link"
            self.link_from = port[1]
            self.link_cursor = (event.x, event.y)
            self._render()
            return
        nid = self._node_at(event.x, event.y)
        if nid is not None:
            ctrl = bool(getattr(event, "state", 0) & 0x0004)
            self._select_node(nid, additive=ctrl)
            if self.selected_ids:
                self.drag_mode = "node"
                self.drag_node_id = nid
                self._drag_start_world = self.s2w(event.x, event.y)
                self._drag_origins = {
                    i: (self.bp.nodes[i].x, self.bp.nodes[i].y)
                    for i in self.selected_ids if i in self.bp.nodes}
            self._render()
            return
        self._box_additive = bool(getattr(event, "state", 0) & 0x0004)
        if not self._box_additive:
            self.selected_ids = set()
            self.selected_id = None
            self.sel_mapping_id = None
            self._build_canvas_panel()
        self.drag_mode = "box"
        self._box_rect = (event.x, event.y, event.x, event.y)
        self._render()

    def _on_motion(self, event):
        if self.drag_mode == "node":
            wx, wy = self.s2w(event.x, event.y)
            dx = wx - self._drag_start_world[0]
            dy = wy - self._drag_start_world[1]
            for nid, (x0, y0) in self._drag_origins.items():
                node = self.bp.nodes.get(nid)
                if node is None:
                    continue
                node.x = round((x0 + dx) / 4) * 4
                node.y = round((y0 + dy) / 4) * 4
            self.dirty = True
            self._render()
        elif self.drag_mode == "box":
            if self._box_rect is not None:
                self._box_rect = (self._box_rect[0], self._box_rect[1],
                                  event.x, event.y)
            self._render()
        elif self.drag_mode == "pan":
            self.pan_x = self.pan_start[0] - (event.x - self.drag_start[0]) / self.zoom
            self.pan_y = self.pan_start[1] - (event.y - self.drag_start[1]) / self.zoom
            self._render()
        elif self.drag_mode == "link":
            self.link_cursor = (event.x, event.y)
            self._render()

    def _finish_box(self):
        if self._box_rect is None:
            return
        x0, y0, x1, y1 = self._box_rect
        if abs(x1 - x0) < 3 and abs(y1 - y0) < 3:
            return
        wx0, wy0 = self.s2w(min(x0, x1), min(y0, y1))
        wx1, wy1 = self.s2w(max(x0, x1), max(y0, y1))
        hit = set()
        for nid, node in self.bp.nodes.items():
            w, h = self._node_size(node)
            if (node.x < wx1 and node.x + w > wx0
                    and node.y < wy1 and node.y + h > wy0):
                hit.add(nid)
        if self._box_additive:
            self.selected_ids |= hit
        else:
            self.selected_ids = hit
        if self.selected_id not in self.selected_ids:
            self.selected_id = next(iter(hit), None)
        self.sel_mapping_id = None
        self._build_canvas_panel()

    def _on_release(self, event):
        if self.drag_mode == "link" and self.link_from is not None:
            port = self._port_at(event.x, event.y)
            if port is not None and port[0] == "in":
                target = port[1]
                src = self.bp.nodes.get(self.link_from)
                dst = self.bp.nodes.get(target)
                if src is not None and dst is not None:
                    ok = ((src.kind in ("input", "rect") and dst.kind == "canvas")
                          or (src.kind == "canvas" and dst.kind == "result"))
                    if ok and self.bp.connect(self.link_from, target):
                        self.dirty = True
                        self._build_canvas_panel()
                        self._update_summary()
                    else:
                        self.app.toast("连不上：请输入/矩形 → 画布 → Result")
        elif self.drag_mode == "box":
            self._finish_box()
        self.drag_mode = None
        self.link_from = None
        self._drag_origins = {}
        self._box_rect = None
        self._render()

    # ---------- 中键平移 ----------
    def _middle_press(self, event):
        self.drag_mode = "pan"
        self.drag_start = (event.x, event.y)
        self.pan_start = (self.pan_x, self.pan_y)
        self.canvas.configure(cursor="fleur")

    def _middle_motion(self, event):
        if self.drag_mode != "pan":
            return
        self.pan_x = self.pan_start[0] - (event.x - self.drag_start[0]) / self.zoom
        self.pan_y = self.pan_start[1] - (event.y - self.drag_start[1]) / self.zoom
        self._render()

    def _middle_release(self, _event):
        if self.drag_mode == "pan":
            self.drag_mode = None
        self.canvas.configure(cursor="")

    def _on_wheel(self, event, up=None, down=None):
        if up is None and down is None:
            delta = getattr(event, "delta", 0)
            if delta > 0:
                up = True
            elif delta < 0:
                down = True
            else:
                return
        old = self.zoom
        factor = 1.12 if up else 1 / 1.12
        new = max(ZOOM_MIN, min(ZOOM_MAX, old * factor))
        wx, wy = self.s2w(event.x, event.y)
        self.zoom = new
        self.pan_x = wx - event.x / new
        self.pan_y = wy - event.y / new
        self._render()

    def _on_right_click(self, event):
        nid = self._node_at(event.x, event.y)
        menu = tk.Menu(self, tearoff=0)
        if nid is not None:
            if nid not in self.selected_ids:
                self.selected_ids = {nid}
                self.selected_id = nid
                self.sel_mapping_id = None
                self._build_canvas_panel()
            node = self.bp.nodes[nid]
            if node.kind == "input":
                menu.add_command(label="导入示例图…", command=self._import_ref)
            else:
                if len(self.selected_ids) > 1:
                    menu.add_command(
                        label=f"删除选中的 {len(self.selected_ids)} 个节点",
                        command=self._delete_selected)
                else:
                    menu.add_command(label="删除节点",
                                     command=lambda: self._delete_node(nid))
        else:
            wx, wy = self.s2w(event.x, event.y)
            menu.add_command(label="添加：画布",
                             command=lambda: self._add_node("canvas", wx, wy))
            menu.add_command(label="添加：Result",
                             command=lambda: self._add_node("result", wx, wy))
            menu.add_command(label="添加：矩形",
                             command=lambda: self._add_node("rect", wx, wy))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _delete_selected(self):
        ids = set(self.selected_ids)
        if not ids and self.selected_id is not None:
            ids = {self.selected_id}
        removable = [nid for nid in ids
                     if (self.bp.nodes.get(nid) is not None
                         and self.bp.nodes.get(nid).kind != "input")]
        if removable and not messagebox.askyesno(
                "删除节点", f"删除选中的 {len(removable)} 个节点？\n相关连线也会一起删除。",
                parent=self):
            return
        removed = False
        for nid in list(ids):
            node = self.bp.nodes.get(nid)
            if node is None or node.kind == "input":
                continue
            self.bp.remove_node(nid)
            self.selected_ids.discard(nid)
            removed = True
        if self.selected_id not in self.selected_ids:
            self.selected_id = next(iter(self.selected_ids), None)
        if removed:
            self.dirty = True
            self._build_canvas_panel()
            self._update_summary()
            self._render()

    def _add_node(self, kind, x, y):
        if kind == "canvas":
            node = self.bp.add_canvas(x, y)
            inp = self.bp.input_node()
            if inp is not None:
                self.bp.connect(inp.id, node.id)
        elif kind == "rect":
            node = self.bp.add_rect_node(x, y)
        else:
            node = self.bp.add_result(x, y)
        self.selected_id = node.id
        self.selected_ids = {node.id}
        self.dirty = True
        self._build_canvas_panel()
        self._update_summary()
        self._render()

    def _delete_node(self, nid):
        node = self.bp.nodes.get(nid)
        if node is None:
            return
        if node.kind == "input":
            self.app.toast("输入节点不能删除")
            return
        if not messagebox.askyesno(
                "删除节点",
                f"删除节点「{node.name}」？\n相关连线和它里面的素材也会一起删掉。",
                parent=self):
            return
        self.bp.remove_node(nid)
        self.selected_ids.discard(nid)
        if self.selected_id == nid:
            self.selected_id = next(iter(self.selected_ids), None)
        self.dirty = True
        self._build_canvas_panel()
        self._update_summary()
        self._render()

    def _fit_view(self):
        nodes = list(self.bp.nodes.values())
        if not nodes:
            self.zoom = 1.0
            self.pan_x = self.pan_y = 0
            self._render()
            return
        min_x = min(n.x for n in nodes)
        min_y = min(n.y for n in nodes)
        max_x = max(n.x + self._node_size(n)[0] for n in nodes)
        max_y = max(n.y + self._node_size(n)[1] for n in nodes)
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        if cw < 120 or ch < 120:
            self.after(60, self._fit_view)
            return
        span_x = max(max_x - min_x, 1)
        span_y = max(max_y - min_y, 1)
        self.zoom = max(ZOOM_MIN, min(1.2, min(cw / span_x, ch / span_y) * 0.9))
        self.pan_x = min_x - (cw / self.zoom - span_x) / 2
        self.pan_y = min_y - (ch / self.zoom - span_y) / 2
        self._render()

    # ---------- 蓝图管理 ----------
    def _on_pick_blueprint(self, _e=None):
        name = self.bp_var.get()
        if name == self.bp.name:
            return
        if not self._maybe_save():
            self.bp_var.set(self.bp.name)
            return
        if not self._switch_to(name):
            self.bp_var.set(self.bp.name)

    def _switch_to(self, name):
        bp = BP_REPO.load(name)
        if bp is None:
            messagebox.showerror("读取失败", f"打不开蓝图：{name}", parent=self)
            return False
        self.bp = bp
        self.bp_name = name
        self.bp_var.set(name)
        self.ref_image = self._load_ref_image()
        self.selected_id = None
        self.sel_selection_id = None
        self.sel_mapping_id = None
        self.dirty = False
        self._build_input_panel()
        self._build_canvas_panel()
        self._update_summary()
        self._render()
        self._fit_view()
        self._history_reset()
        return True

    def _maybe_save(self):
        if not self.dirty:
            return True
        choice = messagebox.askyesnocancel(
            "还没保存", "蓝图有改动，要保存吗？", parent=self)
        if choice is None:
            return False
        if choice:
            return self._save()
        self.dirty = False
        return True

    def _save(self):
        self.bp.prune_edges()
        self.bp.name = self.bp_name
        try:
            BP_REPO.save(self.bp)
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc), parent=self)
            return False
        self.dirty = False
        self._refresh_bp_list()
        self._update_summary()
        self.app.toast(f"已保存蓝图：{self.bp.name}")
        return True

    def _new_blueprint(self):
        if not self._maybe_save():
            return
        name = simpledialog.askstring("新建蓝图", "蓝图名称：", parent=self)
        if not name:
            return
        name = sanitize_name(name)
        if not name:
            return
        if BP_REPO.path_of(name).exists():
            messagebox.showwarning("已存在", f"蓝图 {name} 已经存在。",
                                   parent=self)
            return
        bp = make_default_blueprint(name)
        try:
            BP_REPO.save(bp)
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc), parent=self)
            return
        self._refresh_bp_list()
        self._switch_to(name)

    def _save_as(self):
        name = simpledialog.askstring("另存为", "新的蓝图名称：", parent=self)
        if not name:
            return
        name = sanitize_name(name)
        if not name:
            return
        if BP_REPO.path_of(name).exists():
            messagebox.showwarning("已存在", f"蓝图 {name} 已经存在。",
                                   parent=self)
            return
        old_ref = self.bp.ref_image
        if self.ref_image is not None:
            target = BP_REPO.ref_path(name)
            try:
                self.ref_image.save(target)
                self.bp.ref_image = target.name
            except Exception as exc:
                messagebox.showerror("保存失败", f"复制示例图失败：\n{exc}",
                                     parent=self)
                return
            if old_ref and old_ref != self.bp.ref_image:
                try:
                    (BP_REPO.folder / old_ref).unlink()
                except OSError:
                    pass
        self.bp_name = name
        self.bp.name = name
        self.bp_var.set(name)
        self._save()
        self._refresh_bp_list()
        self._history_reset()

    def _open_external(self):
        path = filedialog.askopenfilename(
            title="打开蓝图文件",
            filetypes=[("蓝图 JSON", "*.json"), ("所有文件", "*.*")],
            parent=self)
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            bp = Blueprint.from_dict(data)
        except Exception as exc:
            messagebox.showerror(
                "打开失败", f"这个文件不是有效的蓝图：\n{exc}", parent=self)
            return
        name = ask_import_name(self, BLUEPRINTS_DIR,
                               bp.name or Path(path).stem)
        if not name:
            return

        # 示例图：优先从 JSON 旁边的同名文件带过来
        ref_name = bp.ref_image
        new_ref = ""
        if ref_name:
            candidate = Path(path).parent / ref_name
            if candidate.exists():
                try:
                    image = load_rgba(candidate)
                    target = BP_REPO.ref_path(name)
                    image.save(target)
                    new_ref = target.name
                    bp.image_w, bp.image_h = image.size
                except Exception:
                    new_ref = ""
            elif (BLUEPRINTS_DIR / ref_name).exists():
                new_ref = ref_name
        bp.ref_image = new_ref
        bp.name = name
        try:
            BP_REPO.save(bp)
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc), parent=self)
            return
        self._refresh_bp_list()
        self._switch_to(name)
        self.app.toast(f"已导入蓝图：{name}")

    def _delete_blueprint(self):
        name = self.bp_name
        if not messagebox.askyesno(
                "删除蓝图",
                f"确定删除蓝图“{name}”？\n（引用它的流程节点会失效）",
                parent=self):
            return
        BP_REPO.delete(name)
        self.dirty = False
        self._refresh_bp_list()
        names = BP_REPO.list()
        if names:
            self._switch_to(names[0])
        else:
            bp = make_default_blueprint("基础")
            BP_REPO.save(bp)
            self._refresh_bp_list()
            self._switch_to("基础")

    # ---------- 全屏编辑 ----------
    def _draw_pixel_grid(self, c, ox, oy, scale, iw, ih, T):
        if not self.app.settings.get("grid", True):
            return
        step = 1
        while (iw // step + ih // step) > 32:
            step *= 2
        for gx in range(step, iw, step):
            x = ox + gx * scale
            c.create_line(x, oy, x, oy + ih * scale,
                          fill=T("GRID"), dash=(1, 3))
        for gy in range(step, ih, step):
            y = oy + gy * scale
            c.create_line(ox, y, ox + iw * scale, y,
                          fill=T("GRID"), dash=(1, 3))

    def _toggle_grid(self):
        self.app.settings["grid"] = bool(self.grid_var.get())
        self.app._save_settings()
        self._render_input_preview()
        self._render_board()
        for win in (getattr(self, "_fs_input", None),
                    getattr(self, "_fs_board", None)):
            if win is not None and win.winfo_exists():
                win.render()

    def open_input_fullscreen(self):
        win = getattr(self, "_fs_input", None)
        if win is not None and win.winfo_exists():
            win.lift()
            win.focus_force()
            return
        self._fs_input = FullscreenPreview(self, "input")

    def open_board_fullscreen(self):
        if self._current_canvas() is None:
            self.app.toast("先选中一个画布，再放大编辑")
            return
        win = getattr(self, "_fs_board", None)
        if win is not None and win.winfo_exists():
            win.lift()
            win.focus_force()
            return
        self._fs_board = FullscreenPreview(self, "board")

    def _show_shortcuts(self):
        messagebox.showinfo(
            "蓝图编辑器快捷键",
            "中键拖动：平移画布\n"
            "滚轮：缩放\n"
            "左键拖空白：框选节点\n"
            "Delete：删除选中节点\n"
            "Ctrl+Z：撤销   Ctrl+Y：重做\n"
            "R：自动对齐节点\n"
            "W：开关网格（鼠标在输入图上）\n"
            "F：放大编辑当前预览\n"
            "Esc：退出放大预览\n"
            "悬停节点：查看术语说明",
            parent=self)

    def _on_close(self):
        if not self._maybe_save():
            return
        self.destroy()




# ====================================================================
# 全屏编辑（示例图选区 / 画布映射）
# ====================================================================

class FullscreenPreview(tk.Toplevel):
    """把示例图或画布放大到整个窗口来编辑。"""

    def __init__(self, editor, mode):
        super().__init__(editor)
        self.editor = editor
        self.app = editor.app
        self.mode = mode          # input / board
        self.view = None
        self.drag = None
        self._photo = None
        self._loading = False
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._pan_start = None
        self._pan_orig = (0.0, 0.0)
        self.sel_id = editor.sel_selection_id
        self.map_id = editor.sel_mapping_id

        T = self.app.T
        self.title("选区编辑 — 放大" if mode == "input" else "画布编辑 — 放大")
        try:
            self.state("zoomed")
        except Exception:
            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight()
            self.geometry(f"{sw - 40}x{sh - 80}+10+10")
        self.configure(bg=T("BG"))
        self.transient(editor)
        self.bind("<Escape>", lambda e: self.close())
        self.bind("<Key-f>", lambda e: self.close())
        self.bind("<Key-F>", lambda e: self.close())
        self.bind("<Key-w>", lambda e: self.editor._toggle_grid())
        self.bind("<Key-W>", lambda e: self.editor._toggle_grid())
        self.protocol("WM_DELETE_WINDOW", self.close)

        body = tk.Frame(self, bg=T("BG"))
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, bg=T("BG2"), highlightthickness=0, bd=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.panel = tk.Frame(body, bg=T("CARD"), width=340,
                              highlightthickness=1,
                              highlightbackground=T("BORDER"))
        self.panel.pack(side="right", fill="y", padx=(10, 0))
        self.panel.pack_propagate(False)

        self.canvas.bind("<Button-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_motion)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Button-2>", self._middle_press)
        self.canvas.bind("<B2-Motion>", self._middle_motion)
        self.canvas.bind("<ButtonRelease-2>", self._middle_release)
        self.canvas.bind("<MouseWheel>", self._on_wheel)
        self.canvas.bind("<Button-4>", lambda e: self._on_wheel(e, up=True))
        self.canvas.bind("<Button-5>", lambda e: self._on_wheel(e, down=True))
        self.canvas.bind("<Configure>", lambda e: self.render())

        if mode == "input":
            self._build_input_panel()
        else:
            self._build_board_panel()
        self.after(60, self.render)

    # ---------- 面板 ----------
    def _entry(self, parent, var, width=6):
        T = self.app.T
        return tk.Entry(parent, textvariable=var, bg=T("BG2"), fg=T("FG"),
                        insertbackground=T("FG"), relief="flat", width=width,
                        highlightthickness=1,
                        highlightbackground=T("BORDER"),
                        highlightcolor=T("ACCENT"), font=self.app.F(9))

    def _build_input_panel(self):
        T = self.app.T
        CARD, MUTED, FG = T("CARD"), T("MUTED"), T("FG")
        F = self.app.F

        tk.Label(self.panel, text="选区", bg=CARD, fg=T("ACCENT"),
                 font=F(11, "bold"), anchor="w").pack(fill="x", padx=16,
                                                      pady=(14, 6))
        self.listbox = tk.Listbox(
            self.panel, bg=T("BG2"), fg=FG, selectbackground=T("ACCENT"),
            selectforeground=T("ACCENT_FG"), relief="flat", height=14,
            highlightthickness=1, highlightbackground=T("BORDER"),
            activestyle="none", font=F(9), exportselection=False)
        self.listbox.pack(fill="both", expand=True, padx=16)
        self.listbox.bind("<<ListboxSelect>>", self._on_list_select)
        self.listbox.bind("<Button-1>", self._order_press)
        self.listbox.bind("<B1-Motion>", self._order_motion)
        self.listbox.bind("<ButtonRelease-1>", self._order_release)

        row = tk.Frame(self.panel, bg=CARD)
        row.pack(fill="x", padx=16, pady=(8, 4))
        ttk.Button(row, text="删除选区", command=self._delete_selection).pack(
            side="left")
        ttk.Button(row, text="重命名…", command=self._rename_selection).pack(
            side="left", padx=(6, 0))

        form = tk.Frame(self.panel, bg=CARD)
        form.pack(fill="x", padx=16, pady=(4, 0))
        self.name_var = tk.StringVar()
        tk.Label(form, text="名称", bg=CARD, fg=MUTED, font=F(8)).grid(
            row=0, column=0, sticky="w")
        self._entry(form, self.name_var, 12).grid(row=0, column=1,
                                                 columnspan=3, sticky="ew",
                                                 ipady=2, padx=(2, 0))
        form.columnconfigure(1, weight=1)
        tk.Label(form, text="X", bg=CARD, fg=MUTED, font=F(8)).grid(
            row=1, column=0, sticky="w", pady=(4, 0))
        self.x_var = tk.StringVar()
        self._entry(form, self.x_var, 4).grid(row=1, column=1, sticky="w",
                                              ipady=2, padx=(2, 10))
        tk.Label(form, text="Y", bg=CARD, fg=MUTED, font=F(8)).grid(
            row=1, column=2, sticky="w")
        self.y_var = tk.StringVar()
        self._entry(form, self.y_var, 4).grid(row=1, column=3, sticky="w",
                                              ipady=2, padx=(2, 0))
        tk.Label(form, text="W", bg=CARD, fg=MUTED, font=F(8)).grid(
            row=2, column=0, sticky="w", pady=(4, 0))
        self.w_var = tk.StringVar()
        self._entry(form, self.w_var, 4).grid(row=2, column=1, sticky="w",
                                              ipady=2, padx=(2, 10))
        tk.Label(form, text="H", bg=CARD, fg=MUTED, font=F(8)).grid(
            row=2, column=2, sticky="w")
        self.h_var = tk.StringVar()
        self._entry(form, self.h_var, 4).grid(row=2, column=3, sticky="w",
                                              ipady=2, padx=(2, 0))
        for var in (self.name_var, self.x_var, self.y_var,
                    self.w_var, self.h_var):
            var.trace_add("write", lambda *a: self._apply_selection())

        tk.Label(self.panel,
                 text="在图上拖 = 新建选区；按住选区拖动；拖右下角改大小。\n"
                      "滚轮缩放，中键拖动画面。Esc 关闭。",
                 bg=CARD, fg=MUTED, font=F(8), anchor="w",
                 justify="left").pack(fill="x", padx=16, pady=(8, 0))
        ttk.Button(self.panel, text="关闭", command=self.close).pack(
            side="bottom", pady=14)
        self._refresh_list()

    def _build_board_panel(self):
        T = self.app.T
        CARD, MUTED, FG = T("CARD"), T("MUTED"), T("FG")
        F = self.app.F
        canvas = self.editor._current_canvas()

        tk.Label(self.panel, text="画布", bg=CARD, fg=T("ACCENT"),
                 font=F(11, "bold"), anchor="w").pack(fill="x", padx=16,
                                                      pady=(14, 6))
        size = tk.Frame(self.panel, bg=CARD)
        size.pack(fill="x", padx=16)
        tk.Label(size, text="尺寸", bg=CARD, fg=MUTED,
                 font=F(8)).pack(side="left")
        self.cw_var = tk.StringVar(
            value=str(canvas.width) if canvas else "")
        self.ch_var = tk.StringVar(
            value=str(canvas.height) if canvas else "")
        self._entry(size, self.cw_var, 4).pack(side="left", ipady=2,
                                               padx=(4, 0))
        tk.Label(size, text="×", bg=CARD, fg=MUTED,
                 font=F(8)).pack(side="left", padx=3)
        self._entry(size, self.ch_var, 4).pack(side="left", ipady=2)
        self.cw_var.trace_add("write", lambda *a: self._apply_size())
        self.ch_var.trace_add("write", lambda *a: self._apply_size())

        mats = tk.Frame(self.panel, bg=CARD)
        mats.pack(fill="x", padx=16, pady=(8, 2))
        tk.Label(mats, text="素材", bg=CARD, fg=MUTED,
                 font=F(8)).pack(side="left")
        self.material_combo = ttk.Combobox(mats, state="readonly")
        self.material_combo.pack(side="left", fill="x", expand=True,
                                 padx=(4, 4))
        ttk.Button(mats, text="添加映射",
                   command=self._add_mapping).pack(side="left")

        self.listbox = tk.Listbox(
            self.panel, bg=T("BG2"), fg=FG, selectbackground=T("ACCENT"),
            selectforeground=T("ACCENT_FG"), relief="flat", height=12,
            highlightthickness=1, highlightbackground=T("BORDER"),
            activestyle="none", font=F(9), exportselection=False)
        self.listbox.pack(fill="both", expand=True, padx=16, pady=(4, 4))
        self.listbox.bind("<<ListboxSelect>>", self._on_list_select)

        row = tk.Frame(self.panel, bg=CARD)
        row.pack(fill="x", padx=16)
        ttk.Button(row, text="删除", command=self._delete_mapping).pack(
            side="left")

        xy = tk.Frame(self.panel, bg=CARD)
        xy.pack(fill="x", padx=16, pady=(6, 0))
        tk.Label(xy, text="X", bg=CARD, fg=MUTED, font=F(8)).pack(side="left")
        self.mx_var = tk.StringVar()
        self._entry(xy, self.mx_var, 5).pack(side="left", ipady=2, padx=(3, 8))
        tk.Label(xy, text="Y", bg=CARD, fg=MUTED, font=F(8)).pack(side="left")
        self.my_var = tk.StringVar()
        self._entry(xy, self.my_var, 5).pack(side="left", ipady=2, padx=(3, 0))
        self.mx_var.trace_add("write", lambda *a: self._apply_xy())
        self.my_var.trace_add("write", lambda *a: self._apply_xy())

        tk.Label(self.panel,
                 text="在画布上拖动映射摆位置；列表顺序 = 叠放顺序。\n"
                      "滚轮缩放，中键拖动画面。Esc 关闭。",
                 bg=CARD, fg=MUTED, font=F(9), anchor="w",
                 justify="left").pack(fill="x", padx=16, pady=(8, 0))
        ttk.Button(self.panel, text="关闭", command=self.close).pack(
            side="bottom", pady=14)
        self._refresh_materials()
        self._refresh_list()

    # ---------- 数据同步 ----------
    def _current_canvas(self):
        return self.editor._current_canvas()

    def _current_mapping(self):
        canvas = self._current_canvas()
        if canvas is None:
            return None
        return self.editor.bp.mapping(canvas, self.map_id)

    def _refresh_list(self):
        if not hasattr(self, "listbox"):
            return
        self.listbox.delete(0, "end")
        if self.mode == "input":
            for sel in self.editor.bp.selections:
                self.listbox.insert(
                    "end", f"{sel.name}  ({sel.x},{sel.y}) {sel.w}×{sel.h}")
            for i, sel in enumerate(self.editor.bp.selections):
                if sel.id == self.sel_id:
                    self.listbox.selection_set(i)
        else:
            canvas = self._current_canvas()
            if canvas is None:
                return
            n = len(canvas.mappings)
            selected = 0
            for actual in range(n - 1, -1, -1):
                mp = canvas.mappings[actual]
                self.listbox.insert(
                    "end", f"{actual + 1}. {self.editor._material_label(mp)}"
                           f"   @ {mp.x},{mp.y}")
                if mp.id == self.map_id:
                    selected = n - 1 - actual
            if n and self.map_id is not None:
                self.listbox.selection_set(selected)
        self._load_fields()

    def _load_fields(self):
        self._loading = True
        try:
            if self.mode == "input":
                sel = self.editor.bp.selection(self.sel_id)
                if sel is None:
                    for var in (self.name_var, self.x_var, self.y_var,
                                self.w_var, self.h_var):
                        var.set("")
                else:
                    self.name_var.set(sel.name)
                    self.x_var.set(str(sel.x))
                    self.y_var.set(str(sel.y))
                    self.w_var.set(str(sel.w))
                    self.h_var.set(str(sel.h))
            else:
                mp = self._current_mapping()
                if mp is None:
                    self.mx_var.set("")
                    self.my_var.set("")
                else:
                    self.mx_var.set(str(mp.x))
                    self.my_var.set(str(mp.y))
        finally:
            self._loading = False

    def _apply_selection(self):
        if self._loading:
            return
        bp = self.editor.bp
        sel = bp.selection(self.sel_id)
        if sel is None:
            return
        name = self.name_var.get().strip()
        if name:
            sel.name = name
        try:
            x = int(float(self.x_var.get() or 0))
            y = int(float(self.y_var.get() or 0))
            w = int(float(self.w_var.get() or 1))
            h = int(float(self.h_var.get() or 1))
        except ValueError:
            return
        iw = (self.editor.ref_image.width if self.editor.ref_image else 64)
        ih = (self.editor.ref_image.height if self.editor.ref_image else 64)
        w = max(1, min(iw, w))
        h = max(1, min(ih, h))
        sel.x = max(0, min(iw - w, x))
        sel.y = max(0, min(ih - h, y))
        sel.w, sel.h = w, h
        self._refresh_list()
        self._sync_editor()

    def _apply_size(self):
        if self._loading:
            return
        canvas = self._current_canvas()
        if canvas is None:
            return
        try:
            canvas.width = max(1, min(1024, int(float(self.cw_var.get()))))
            canvas.height = max(1, min(1024, int(float(self.ch_var.get()))))
        except ValueError:
            return
        self._sync_editor()

    def _apply_xy(self):
        if self._loading:
            return
        mp = self._current_mapping()
        canvas = self._current_canvas()
        if mp is None or canvas is None:
            return
        try:
            x = int(float(self.mx_var.get() or 0))
            y = int(float(self.my_var.get() or 0))
        except ValueError:
            return
        mp.x = max(0, min(canvas.width, x))
        mp.y = max(0, min(canvas.height, y))
        self.render()
        self.editor._render_board()
        self._refresh_list()

    def _sync_editor(self):
        self.render()
        self.editor._build_canvas_panel()
        self.editor._render_input_preview()
        self.editor._render_board()
        self.editor._render()
        self.editor.dirty = True

    def _on_list_select(self, _e=None):
        cur = self.listbox.curselection()
        if not cur:
            return
        idx = int(cur[0])
        if self.mode == "input":
            if 0 <= idx < len(self.editor.bp.selections):
                self.sel_id = self.editor.bp.selections[idx].id
                self.editor.sel_selection_id = self.sel_id
                self.editor._load_selection_vars()
                self.editor._refresh_selection_list()
        else:
            canvas = self._current_canvas()
            if canvas is not None:
                actual = len(canvas.mappings) - 1 - idx
                if 0 <= actual < len(canvas.mappings):
                    self.map_id = canvas.mappings[actual].id
                    self.editor.sel_mapping_id = self.map_id
                    self.editor._load_mapping_vars()
        self._load_fields()
        self.render()
        self.editor._render_input_preview()
        self.editor._render_board()

    def _delete_selection(self):
        if self.mode != "input" or self.sel_id is None:
            return
        sel = self.editor.bp.selection(self.sel_id)
        if sel is None:
            return
        if not messagebox.askyesno(
                "删除选区",
                f"删除选区「{sel.name}」？\n使用它的映射也会一起删除。",
                parent=self):
            return
        self.editor.bp.remove_selection(self.sel_id)
        self.sel_id = None
        self.editor.sel_selection_id = None
        self.editor._refresh_selection_list()
        self.editor._load_selection_vars()
        self._refresh_list()
        self._sync_editor()

    def _rename_selection(self):
        if self.mode != "input":
            return
        sel = self.editor.bp.selection(self.sel_id)
        if sel is None:
            return
        name = simpledialog.askstring("重命名选区", "选区名字：",
                                      initialvalue=sel.name, parent=self)
        if not name:
            return
        sel.name = sanitize_name(name) or sel.name
        self._refresh_list()
        self._sync_editor()

    def _refresh_materials(self):
        canvas = self._current_canvas()
        if canvas is None:
            return
        choices = self.editor.bp.materials_for(canvas)
        self._choices = choices
        labels = [c[2] for c in choices]
        self.material_combo["values"] = labels
        if labels:
            self.material_combo.current(0)
        else:
            self.material_combo.set("（没有素材）")

    def _add_mapping(self):
        canvas = self._current_canvas()
        if canvas is None:
            return
        choices = getattr(self, "_choices", [])
        if not choices:
            return
        idx = self.material_combo.current()
        if not (0 <= idx < len(choices)):
            idx = 0
        kind, ref_id = choices[idx][0], choices[idx][1]
        mp = self.editor.bp.add_mapping(canvas, kind, ref_id, 0, 0)
        self.map_id = mp.id
        self.editor.sel_mapping_id = mp.id
        self.editor.dirty = True
        self.editor._refresh_mapping_list()
        self.editor._load_mapping_vars()
        self._refresh_list()
        self._sync_editor()

    def _delete_mapping(self):
        canvas = self._current_canvas()
        mp = self._current_mapping()
        if canvas is None or mp is None:
            return
        if not messagebox.askyesno(
                "删除映射",
                f"删除「{canvas.name}」上的这个映射？",
                parent=self):
            return
        self.editor.bp.remove_mapping(canvas, mp.id)
        self.map_id = None
        self.editor.sel_mapping_id = None
        self.editor.dirty = True
        self.editor._refresh_mapping_list()
        self.editor._load_mapping_vars()
        self._refresh_list()
        self._sync_editor()

    def _order_press(self, event):
        if self.mode != "board":
            return
        self._order_drag = self.listbox.nearest(event.y)

    def _order_motion(self, event):
        if self.mode != "board" or getattr(self, "_order_drag", None) is None:
            return
        canvas = self._current_canvas()
        if canvas is None:
            return
        n = len(canvas.mappings)
        display_target = max(0, min(n - 1, self.listbox.nearest(event.y)))
        if display_target == self._order_drag:
            return
        cur = self.listbox.curselection()
        if not cur:
            return
        display_cur = int(cur[0])
        actual_cur = n - 1 - display_cur
        actual_target = n - 1 - display_target
        if not (0 <= actual_cur < n):
            return
        mp = canvas.mappings[actual_cur]
        if self.editor.bp.move_mapping(canvas, mp.id, actual_target - actual_cur):
            self._order_drag = display_target
            self.editor.dirty = True
            self.editor._refresh_mapping_list()
            self._refresh_list()
            self.listbox.selection_clear(0, "end")
            self.listbox.selection_set(display_target)
            self.listbox.see(display_target)
            self.map_id = mp.id
            self._sync_editor()

    def _order_release(self, _event=None):
        self._order_drag = None

    def _move_mapping(self, delta):
        canvas = self._current_canvas()
        mp = self._current_mapping()
        if canvas is None or mp is None:
            return
        if self.editor.bp.move_mapping(canvas, mp.id, delta):
            self.editor.dirty = True
            self.editor._refresh_mapping_list()
            self._refresh_list()
            self._sync_editor()

    # ---------- 渲染 ----------
    def render(self):
        if not self.canvas.winfo_exists():
            return
        c = self.canvas
        c.delete("all")
        T = self.app.T
        cw = c.winfo_width()
        ch = c.winfo_height()
        if cw < 30 or ch < 30:
            return
        if self.mode == "input":
            self._render_input(c, cw, ch, T)
        else:
            self._render_board(c, cw, ch, T)

    def _render_input(self, c, cw, ch, T):
        image = self.editor.ref_image
        if image is None:
            c.create_text(cw / 2, ch / 2,
                          text="还没有示例图\n回编辑器导入一张",
                          fill=T("MUTED"), justify="center",
                          font=self.app.F(11))
            self.view = None
            return
        iw, ih = image.size
        base = min((cw - 40) / iw, (ch - 40) / ih)
        scale = max(0.05, base * self.zoom)
        dw, dh = max(1, int(iw * scale)), max(1, int(ih * scale))
        ox = int((cw - dw) / 2 + self.pan_x)
        oy = int((ch - dh) / 2 + self.pan_y)
        photo = ImageTk.PhotoImage(image.resize((dw, dh), Image.NEAREST))
        self._photo = photo
        c.create_image(ox, oy, image=photo, anchor="nw")
        c.create_rectangle(ox, oy, ox + dw, oy + dh, outline=T("BORDER"))
        self.view = (ox, oy, scale)
        if self.app.settings.get("grid", True) and scale >= 7 and iw <= 256 and ih <= 256:
            for gx in range(1, iw):
                x = int(round(ox + gx * scale))
                c.create_line(x, oy, x, oy + dh, fill=T("GRID"), dash=(1, 3))
            for gy in range(1, ih):
                y = int(round(oy + gy * scale))
                c.create_line(ox, y, ox + dw, y, fill=T("GRID"), dash=(1, 3))
        for sel in self.editor.bp.selections:
            x1 = ox + sel.x * scale
            y1 = oy + sel.y * scale
            x2 = x1 + sel.w * scale
            y2 = y1 + sel.h * scale
            selected = sel.id == self.sel_id
            color = T("ACCENT") if selected else T("PORT_TXT")
            c.create_rectangle(x1, y1, x2, y2, outline=color,
                               width=2 if selected else 1)
            if selected:
                tw = (self.editor._font_small.measure(sel.name)
                      if self.editor._font_small else len(sel.name) * 8) + 8
                c.create_rectangle(x1, y1, x1 + tw, y1 + 16,
                                   fill=color, outline="")
                c.create_text(x1 + 4, y1 + 2, text=sel.name, fill=T("BG"),
                              anchor="nw", font=self.app.F(8))
                c.create_rectangle(x2 - 7, y2 - 7, x2 + 1, y2 + 1,
                                   fill=color, outline="")
        drag = self.drag
        if drag and drag.get("mode") == "create" and drag.get("rect"):
            x1, y1, x2, y2 = drag["rect"]
            c.create_rectangle(x1, y1, x2, y2, outline=T("ACCENT"),
                               dash=(5, 3), width=2)

    def _render_board(self, c, cw, ch, T):
        canvas = self._current_canvas()
        if canvas is None:
            c.create_text(cw / 2, ch / 2, text="没有选中画布",
                          fill=T("MUTED"), font=self.app.F(11))
            self.view = None
            return
        scale = min((cw - 60) / max(1, canvas.width),
                    (ch - 60) / max(1, canvas.height))
        scale = max(0.05, scale * self.zoom)
        dw = max(1, int(canvas.width * scale))
        dh = max(1, int(canvas.height * scale))
        ox = int((cw - dw) / 2 + self.pan_x)
        oy = int((ch - dh) / 2 + self.pan_y)
        self.view = (ox, oy, scale)
        c1, c2 = CHECKER_PRESETS[self.app.settings.get(
            "theme", "dark")]
        checker = make_checker(dw, dh, c1, c2, cell=max(6, int(8 * scale)))
        board = render_result_image(self.editor.bp, canvas,
                                    self.editor.ref_image, 1.0)
        board = board.resize((dw, dh), Image.NEAREST)
        checker = checker.convert("RGBA")
        checker.alpha_composite(board, (0, 0))
        photo = ImageTk.PhotoImage(checker)
        self._photo = photo
        c.create_image(ox, oy, image=photo, anchor="nw")
        c.create_rectangle(ox, oy, ox + dw, oy + dh, outline=T("BORDER"))
        if self.app.settings.get("grid", True) and scale >= 7 and canvas.width <= 256 and canvas.height <= 256:
            for gx in range(1, canvas.width):
                x = int(round(ox + gx * scale))
                c.create_line(x, oy, x, oy + dh, fill=T("GRID"), dash=(1, 3))
            for gy in range(1, canvas.height):
                y = int(round(oy + gy * scale))
                c.create_line(ox, y, ox + dw, y, fill=T("GRID"), dash=(1, 3))
        for i, mp in enumerate(canvas.mappings, 1):
            w, h = self.editor.bp.material_size(mp.kind, mp.ref_id, mp.rotation)
            if w <= 0 or h <= 0:
                continue
            x1 = ox + mp.x * scale
            y1 = oy + mp.y * scale
            x2 = x1 + w * scale
            y2 = y1 + h * scale
            selected = mp.id == self.map_id
            color = T("ACCENT") if selected else T("PORT_TXT")
            c.create_rectangle(x1, y1, x2, y2, outline=color,
                               width=2 if selected else 1)
            c.create_text(x1 + 3, y1 + 3, text=str(i), fill=color,
                          anchor="nw", font=self.app.F(9, "bold"))

    # ---------- 交互 ----------
    def _on_wheel(self, event, up=None, down=None):
        if self.view is None:
            return
        if up is None and down is None:
            delta = getattr(event, "delta", 0)
            if delta > 0:
                up = True
            elif delta < 0:
                down = True
            else:
                return
        if self.mode == "input":
            if self.editor.ref_image is None:
                return
            iw, ih = self.editor.ref_image.size
            margin = 40
        else:
            canvas = self._current_canvas()
            if canvas is None:
                return
            iw, ih = canvas.width, canvas.height
            margin = 60
        ox, oy, s = self.view
        px = (event.x - ox) / s
        py = (event.y - oy) / s
        factor = 1.12 if up else 1 / 1.12
        new_zoom = max(0.3, min(16.0, self.zoom * factor))
        if abs(new_zoom - self.zoom) < 1e-9:
            return
        self.zoom = new_zoom
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        base = min((cw - margin) / max(1, iw), (ch - margin) / max(1, ih))
        s2 = base * self.zoom
        self.pan_x = (event.x - px * s2) - (cw - iw * s2) / 2
        self.pan_y = (event.y - py * s2) - (ch - ih * s2) / 2
        self.render()

    def _middle_press(self, event):
        self._pan_start = (event.x, event.y)
        self._pan_orig = (self.pan_x, self.pan_y)
        self.canvas.configure(cursor="fleur")

    def _middle_motion(self, event):
        if self._pan_start is None:
            return
        self.pan_x = self._pan_orig[0] + (event.x - self._pan_start[0])
        self.pan_y = self._pan_orig[1] + (event.y - self._pan_start[1])
        self.render()

    def _middle_release(self, _event):
        self._pan_start = None
        self.canvas.configure(cursor="")

    def _to_image(self, x, y):
        if self.view is None:
            return None
        ox, oy, s = self.view
        return (x - ox) / s, (y - oy) / s

    def _on_press(self, event):
        if self.mode == "input":
            self._input_press(event)
        else:
            self._board_press(event)

    def _on_motion(self, event):
        if self.mode == "input":
            self._input_motion(event)
        else:
            self._board_motion(event)

    def _on_release(self, event):
        if self.mode == "input":
            self._input_release(event)
        else:
            self._board_release(event)

    def _input_press(self, event):
        if self.editor.ref_image is None or self.view is None:
            return
        pos = self._to_image(event.x, event.y)
        if pos is None:
            return
        ix, iy = pos
        hit = None
        for sel in reversed(self.editor.bp.selections):
            if (sel.x <= ix <= sel.x + sel.w
                    and sel.y <= iy <= sel.y + sel.h):
                hit = sel
                break
        if hit is not None:
            self.sel_id = hit.id
            self.editor.sel_selection_id = hit.id
            self.editor._load_selection_vars()
            self.editor._refresh_selection_list()
            ox, oy, s = self.view
            near = (abs(event.x - (ox + (hit.x + hit.w) * s)) <= 10
                    and abs(event.y - (oy + (hit.y + hit.h) * s)) <= 10)
            self.drag = {"mode": "resize" if near else "move", "sel": hit,
                         "ix": ix, "iy": iy,
                         "orig": (hit.x, hit.y, hit.w, hit.h)}
        else:
            self.drag = {"mode": "create", "start": (ix, iy)}
        self._refresh_list()
        self.render()

    def _input_motion(self, event):
        drag = self.drag
        if drag is None or self.view is None:
            return
        pos = self._to_image(event.x, event.y)
        if pos is None:
            return
        iw = self.editor.ref_image.width
        ih = self.editor.ref_image.height
        ix = max(0, min(iw, pos[0]))
        iy = max(0, min(ih, pos[1]))
        if drag["mode"] == "create":
            x0, y0 = drag["start"]
            ox, oy, s = self.view
            x0, x1 = int(round(min(x0, ix))), int(round(max(x0, ix)))
            y0, y1 = int(round(min(y0, iy))), int(round(max(y0, iy)))
            drag["rect"] = (ox + x0 * s, oy + y0 * s,
                            ox + x1 * s, oy + y1 * s)
            drag["box"] = (x0, y0, x1, y1)
            self.render()
        elif drag["mode"] == "move":
            sel = drag["sel"]
            x0, y0, w0, h0 = drag["orig"]
            dx = int(round(ix - drag["ix"]))
            dy = int(round(iy - drag["iy"]))
            sel.x = max(0, min(iw - w0, x0 + dx))
            sel.y = max(0, min(ih - h0, y0 + dy))
            self._load_fields()
            self.render()
        elif drag["mode"] == "resize":
            sel = drag["sel"]
            x0, y0, w0, h0 = drag["orig"]
            nx = max(sel.x + 1, min(iw, int(round(ix))))
            ny = max(sel.y + 1, min(ih, int(round(iy))))
            sel.w = max(1, nx - sel.x)
            sel.h = max(1, ny - sel.y)
            self._load_fields()
            self.render()

    def _input_release(self, event):
        drag = self.drag
        self.drag = None
        if drag is None:
            return
        if drag.get("mode") == "create" and drag.get("box"):
            x0, y0, x1, y1 = drag["box"]
            if x1 - x0 >= 1 and y1 - y0 >= 1:
                sel = self.editor.bp.add_selection(
                    int(round(x0)), int(round(y0)),
                    int(round(x1 - x0)), int(round(y1 - y0)))
                self.sel_id = sel.id
                self.editor.sel_selection_id = sel.id
        self._refresh_list()
        self.render()
        self._sync_editor()

    def _board_press(self, event):
        canvas = self._current_canvas()
        if canvas is None or self.view is None:
            return
        pos = self._to_image(event.x, event.y)
        if pos is None:
            return
        bx, by = pos
        hit = None
        for mp in reversed(canvas.mappings):
            w, h = self.editor.bp.material_size(mp.kind, mp.ref_id, mp.rotation)
            if w <= 0 or h <= 0:
                continue
            if mp.x <= bx <= mp.x + w and mp.y <= by <= mp.y + h:
                hit = mp
                break
        if hit is None:
            return
        self.map_id = hit.id
        self.editor.sel_mapping_id = hit.id
        self.editor._load_mapping_vars()
        self.editor._refresh_mapping_list()
        self.drag = {"mode": "mapping", "mp": hit, "bx": bx, "by": by,
                     "orig": (hit.x, hit.y), "canvas": canvas}
        self._refresh_list()
        self.render()

    def _board_motion(self, event):
        drag = self.drag
        if drag is None or drag.get("mode") != "mapping" or self.view is None:
            return
        pos = self._to_image(event.x, event.y)
        if pos is None:
            return
        canvas = drag["canvas"]
        mp = drag["mp"]
        w, h = self.editor.bp.material_size(mp.kind, mp.ref_id, mp.rotation)
        dx = int(round(pos[0] - drag["bx"]))
        dy = int(round(pos[1] - drag["by"]))
        x0, y0 = drag["orig"]
        mp.x = max(0, min(max(0, canvas.width - w), x0 + dx))
        mp.y = max(0, min(max(0, canvas.height - h), y0 + dy))
        self._load_fields()
        self.render()

    def _board_release(self, _event):
        if self.drag and self.drag.get("mode") == "mapping":
            self._refresh_list()
            self._sync_editor()
        self.drag = None

    def close(self):
        self.editor._build_canvas_panel()
        self.editor._build_input_panel()
        self.editor._render_input_preview()
        self.editor._render_board()
        self.editor._render()
        self.destroy()


# ====================================================================
# 资源管理器
# ====================================================================

class AssetManager(tk.Toplevel):
    """资源管理器：文件夹映射 + 文件网格 + 文件操作。"""

    THUMB_W = 104
    THUMB_H = 82
    CELL_W = 128
    CELL_H = 126

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("资源管理器")
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        center_window(self, min(1180, max(820, sw - 32)),
                      min(780, max(500, sh - 96)))
        self.minsize(min(760, sw - 32), min(480, sh - 80))
        self.configure(bg=app.T("BG"))
        self.transient(app.root)

        self.current_path = None
        self.history = []
        self.mappings = []
        self._items = []
        self._all_items = []
        self._thumbs = []
        self._icon_cache = {}
        self.selected = set()
        self.clipboard = []
        self.clip_mode = None
        self.undo_stack = []
        self._box_start = None
        self._box_id = None
        self._menu_targets = []
        self.search_var = tk.StringVar(master=self)
        self.sort_var = tk.StringVar(master=self, value="名称 A→Z")
        self._build()
        self.reload_mappings()
        defaults = [m for m in self.mappings if m.get("default")]
        if defaults:
            self.navigate(defaults[0]["path"], record=False)
        self.bind("<Control-a>", lambda e: self._select_all())
        self.bind("<Control-c>", lambda e: self._copy())
        self.bind("<Control-x>", lambda e: self._cut())
        self.bind("<Control-v>", lambda e: self._paste())
        self.bind("<Control-z>", lambda e: self._undo())
        self.bind("<Delete>", lambda e: self._delete_selected())
        self.bind("<F2>", lambda e: self._rename_selected())
        self.bind("<Escape>", lambda e: self._clear_selection())
        self.bind("<Control-f>", self._focus_search)

    # ---------- UI ----------
    def _build(self):
        T = self.app.T
        BG, CARD = T("BG"), T("CARD")
        CARD_HEADER, FG = T("CARD_HEADER"), T("FG")
        ACCENT, MUTED, BORDER = T("ACCENT"), T("MUTED"), T("BORDER")
        BG2 = T("BG2")

        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", padx=14, pady=(12, 6))
        tk.Label(head, text="资源管理器", bg=BG, fg=FG,
                 font=self.app.F(15, "bold")).pack(side="left")
        tk.Button(head, text="添加文件夹映射", bg=ACCENT,
                  fg=T("ACCENT_FG"), bd=0, activebackground=T("ACCENT_HOVER"),
                  activeforeground=T("ACCENT_FG"), padx=14, pady=6,
                  cursor="hand2", font=self.app.F(9, "bold"),
                  command=self._add_mapping).pack(side="right", padx=(0, 2))

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)

        left = tk.Frame(body, bg=CARD, width=228,
                        highlightthickness=1, highlightbackground=BORDER)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.grid_propagate(False)
        tk.Label(left, text="文件夹映射", bg=CARD_HEADER, fg=ACCENT,
                 font=self.app.F(10, "bold"), anchor="w").pack(
                     fill="x", padx=10, pady=7)
        self.map_list = tk.Listbox(
            left, bg=BG2, fg=FG, selectbackground=ACCENT,
            selectforeground=T("ACCENT_FG"), relief="flat",
            highlightthickness=1, highlightbackground=BORDER,
            activestyle="none", font=self.app.F(9),
            exportselection=False)
        self.map_list.pack(fill="both", expand=True, padx=8, pady=(0, 6))
        self.map_list.bind("<<ListboxSelect>>", self._on_map_select)
        self.map_list.bind("<Button-3>", self._map_menu)
        tk.Label(left, text="右键映射可删除；默认映射也能删掉。",
                 bg=CARD, fg=MUTED, font=self.app.F(7),
                 justify="left", wraplength=205).pack(
                     fill="x", padx=10, pady=(0, 4))
        tk.Button(left, text="恢复默认映射", bg=CARD, fg=MUTED, bd=0,
                  activebackground=T("HOVER"), activeforeground=FG,
                  cursor="hand2", font=self.app.F(7),
                  command=self._restore_defaults).pack(
                      fill="x", padx=10, pady=(0, 8))

        right = tk.Frame(body, bg=CARD,
                         highlightthickness=1, highlightbackground=BORDER)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(2, weight=1)
        right.grid_columnconfigure(0, weight=1)

        bar = tk.Frame(right, bg=CARD_HEADER)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew")
        tk.Button(bar, text="←", bg=CARD_HEADER, fg=FG, bd=0,
                  activebackground=T("HOVER"), cursor="hand2",
                  font=self.app.F(10), command=self._back).pack(side="left")
        tk.Button(bar, text="↑", bg=CARD_HEADER, fg=FG, bd=0,
                  activebackground=T("HOVER"), cursor="hand2",
                  font=self.app.F(10), command=self._up).pack(side="left")
        tk.Button(bar, text="刷新", bg=CARD_HEADER, fg=FG, bd=0,
                  activebackground=T("HOVER"), cursor="hand2",
                  font=self.app.F(8), command=self._refresh).pack(
                      side="left", padx=(4, 0))
        self.path_var = tk.StringVar(value="")
        tk.Label(bar, textvariable=self.path_var, bg=CARD_HEADER, fg=FG,
                 anchor="w", font=self.app.F(8)).pack(
                     side="left", fill="x", expand=True, padx=8, pady=7)
        self.sel_var = tk.StringVar(value="未选择")
        tk.Label(bar, textvariable=self.sel_var, bg=CARD_HEADER,
                 fg=MUTED, font=self.app.F(8)).pack(side="right", padx=8)

        tools = tk.Frame(right, bg=CARD)
        tools.grid(row=1, column=0, columnspan=2, sticky="ew",
                   padx=8, pady=(8, 6))
        tk.Label(tools, text="搜索", bg=CARD, fg=MUTED,
                 font=self.app.F(8)).pack(side="left")
        self.search_entry = tk.Entry(
            tools, textvariable=self.search_var, bg=BG2, fg=FG,
            insertbackground=FG, relief="flat", highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=ACCENT,
            font=self.app.F(9))
        self.search_entry.pack(side="left", fill="x", expand=True,
                               padx=(6, 10), ipady=2)
        self.search_entry.bind("<Escape>", self._clear_search)
        self.search_var.trace_add("write", lambda *_: self._on_search_changed())
        tk.Label(tools, text="排序", bg=CARD, fg=MUTED,
                 font=self.app.F(8)).pack(side="left")
        self.sort_combo = ttk.Combobox(
            tools, textvariable=self.sort_var, state="readonly", width=12,
            values=("名称 A→Z", "名称 Z→A", "最新修改", "文件大小", "类型"),
            font=self.app.F(9))
        self.sort_combo.pack(side="left", padx=(6, 0))
        self.sort_combo.bind("<<ComboboxSelected>>",
                             lambda e: self._render_grid())
        self.sort_var.trace_add("write", lambda *_: self._render_grid())

        self.grid_canvas = tk.Canvas(right, bg=BG2,
                                     highlightthickness=0, bd=0)
        self.grid_canvas.grid(row=2, column=0, sticky="nsew")
        sb = SlimScrollbar(right, command=self.grid_canvas.yview,
                           bg=BG2, thumb=BORDER, hover=ACCENT)
        sb.grid(row=2, column=1, sticky="ns")
        self.grid_canvas.configure(yscrollcommand=sb.set)
        self.grid_canvas.bind("<Configure>", lambda e: self._render_grid())
        self.grid_canvas.bind("<Button-1>", self._grid_press)
        self.grid_canvas.bind("<B1-Motion>", self._grid_motion)
        self.grid_canvas.bind("<ButtonRelease-1>", self._grid_release)
        self.grid_canvas.bind("<Double-Button-1>", self._grid_double)
        self.grid_canvas.bind("<Button-3>", self._grid_menu)
        self.grid_canvas.bind("<MouseWheel>", self._wheel)
        self.grid_canvas.bind("<Control-a>", lambda e: self._select_all())
        self.grid_canvas.bind("<Control-c>", lambda e: self._copy())
        self.grid_canvas.bind("<Control-x>", lambda e: self._cut())
        self.grid_canvas.bind("<Control-v>", lambda e: self._paste())
        self.grid_canvas.bind("<Control-z>", lambda e: self._undo())
        self.grid_canvas.bind("<Delete>", lambda e: self._delete_selected())
        self.grid_canvas.bind("<F2>", lambda e: self._rename_selected())

        foot = tk.Frame(right, bg=CARD)
        foot.grid(row=3, column=0, columnspan=2, sticky="ew")
        tk.Label(foot, text="单击选择 · Ctrl 多选 · 拖空白框选 · 双击打开 · Ctrl+F 搜索 · Ctrl+C/X/V/Z",
                 bg=CARD, fg=MUTED, font=self.app.F(7), anchor="w").pack(
                     side="left", padx=8, pady=6)
        self.grid_canvas.focus_set()

    # ---------- 映射 ----------
    def _default_mappings(self):
        temp_dir = SCRIPT_DIR / "临时"
        try:
            temp_dir.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        defaults = [
            {"name": "导出", "path": setting_dir(
                self.app, "export_dir", "导出"), "default": True},
            {"name": "蓝图文件夹", "path": BLUEPRINTS_DIR, "default": True},
            {"name": "流程文件夹", "path": WORKFLOWS_DIR, "default": True},
            {"name": "导入的包", "path": setting_dir(
                self.app, "import_pkg_dir", "导入的包"), "default": True},
            {"name": "导出的包", "path": setting_dir(
                self.app, "export_pkg_dir", "导出的包"), "default": True},
            {"name": "临时", "path": temp_dir, "default": True},
        ]
        hidden = set(self.app.settings.get("hidden_mappings", []) or [])
        return [m for m in defaults if m["name"] not in hidden]

    def reload_mappings(self):
        custom = []
        for item in self.app.settings.get("folder_mappings", []):
            if not isinstance(item, dict):
                continue
            p = Path(str(item.get("path", "") or ""))
            if not p.is_absolute():
                p = SCRIPT_DIR / p
            name = str(item.get("name", "") or p.name)
            if name and p.exists():
                custom.append({"name": name, "path": p, "default": False})
        self.mappings = self._default_mappings() + custom
        self.map_list.delete(0, "end")
        for m in self.mappings:
            self.map_list.insert(
                "end", f"{m['name']}  ·  {m['path'].name or m['path']}")
            if self.current_path is not None:
                try:
                    if Path(m["path"]).resolve() == Path(
                            self.current_path).resolve():
                        self.map_list.selection_set("end")
                except Exception:
                    pass

    def _on_map_select(self, _e=None):
        cur = self.map_list.curselection()
        if not cur:
            return
        idx = int(cur[0])
        if 0 <= idx < len(self.mappings):
            self.navigate(self.mappings[idx]["path"])

    def _map_menu(self, event):
        idx = self.map_list.nearest(event.y)
        if not (0 <= idx < len(self.mappings)):
            return
        self.map_list.selection_clear(0, "end")
        self.map_list.selection_set(idx)
        m = self.mappings[idx]
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(
            label="在资源管理器中打开",
            command=lambda: open_in_file_manager(m["path"]))
        menu.add_separator()
        menu.add_command(label="删除映射",
                         command=lambda: self._remove_mapping(m))
        menu.tk_popup(event.x_root, event.y_root)

    def _selected_mapping(self):
        cur = self.map_list.curselection()
        if not cur:
            return None
        idx = int(cur[0])
        return self.mappings[idx] if 0 <= idx < len(self.mappings) else None

    def _open_mapping_explorer(self, _e=None):
        m = self._selected_mapping()
        if m is not None:
            open_in_file_manager(m["path"])
        return "break"

    def _add_mapping(self):
        path = filedialog.askdirectory(parent=self,
                                       title="选择要映射的文件夹")
        if not path:
            return
        name = simpledialog.askstring(
            "添加映射", "给这个文件夹起个名字：", parent=self,
            initialvalue=Path(path).name)
        if not name:
            return
        custom = self.app.settings.setdefault("folder_mappings", [])
        custom.append({"name": name.strip(), "path": path})
        self.app._save_settings()
        self.reload_mappings()

    def _remove_mapping(self, mapping):
        if not messagebox.askyesno(
                "删除映射", f"只删除映射，不会删除文件夹。\n\n{mapping['name']}",
                parent=self):
            return
        if mapping.get("default"):
            hidden = set(self.app.settings.get("hidden_mappings", []) or [])
            hidden.add(mapping["name"])
            self.app.settings["hidden_mappings"] = sorted(hidden)
        else:
            custom = []
            for item in self.app.settings.get("folder_mappings", []):
                try:
                    same = (Path(str(item.get("path", ""))).resolve()
                            == Path(mapping["path"]).resolve())
                except Exception:
                    same = str(item.get("path", "")) == str(mapping["path"])
                if not same:
                    custom.append(item)
            self.app.settings["folder_mappings"] = custom
        self.app._save_settings()
        self.reload_mappings()
        if self.current_path is not None and self.current_path == mapping["path"]:
            self.current_path = None
            self.path_var.set("")
            self._render_grid()

    def _restore_defaults(self):
        self.app.settings["hidden_mappings"] = []
        self.app._save_settings()
        self.reload_mappings()

    # ---------- 导航 ----------
    def navigate(self, path, record=True):
        path = Path(path)
        if not path.is_dir():
            self.app.toast(f"文件夹不存在：{path}")
            return
        if record and self.current_path is not None:
            self.history.append(Path(self.current_path))
        self.current_path = path
        self.selected.clear()
        if self.search_var.get():
            self.search_var.set("")
        self.path_var.set(str(path))
        self.reload_mappings()
        self._render_grid()
        # 更换目录后从顶部开始；否则浏览过长目录后再进子文件夹，
        # Canvas 会保留原来的滚动比例，只剩最后一行出现在底部。
        try:
            self.grid_canvas.yview_moveto(0)
        except Exception:
            pass

    def _back(self):
        if self.history:
            path = self.history.pop()
            self.navigate(path, record=False)

    def _up(self):
        if self.current_path is None:
            return
        parent = self.current_path.parent
        if parent != self.current_path:
            self.navigate(parent)

    def _refresh(self):
        if self.current_path is not None:
            self._render_grid()

    def _open_current(self):
        if self.current_path is not None:
            open_in_file_manager(self.current_path)

    # ---------- 网格 ----------
    def _focus_search(self, _event=None):
        try:
            self.search_entry.focus_set()
            self.search_entry.selection_range(0, "end")
        except Exception:
            pass
        return "break"

    def _clear_search(self, _event=None):
        if self.search_var.get():
            self.search_var.set("")
        self.grid_canvas.focus_set()
        return "break"

    def _on_search_changed(self):
        if self.current_path is not None:
            self.selected.clear()
            self._render_grid()

    def _filtered_sorted(self, raw):
        query = self.search_var.get().strip().casefold()
        tokens = query.split()
        entries = [p for p in raw
                   if all(t in p.name.casefold() for t in tokens)]
        mode = self.sort_var.get()

        def stat_attr(p, name):
            try:
                return getattr(p.stat(), name)
            except Exception:
                return 0

        dirs = [p for p in entries if p.is_dir()]
        files = [p for p in entries if not p.is_dir()]
        if mode == "名称 Z→A":
            dirs.sort(key=lambda p: p.name.casefold(), reverse=True)
            files.sort(key=lambda p: p.name.casefold(), reverse=True)
        elif mode == "最新修改":
            dirs.sort(key=lambda p: (stat_attr(p, "st_mtime"), p.name.casefold()),
                      reverse=True)
            files.sort(key=lambda p: (stat_attr(p, "st_mtime"), p.name.casefold()),
                       reverse=True)
        elif mode == "文件大小":
            dirs.sort(key=lambda p: p.name.casefold())
            files.sort(key=lambda p: (-stat_attr(p, "st_size"), p.name.casefold()))
        elif mode == "类型":
            dirs.sort(key=lambda p: p.name.casefold())
            files.sort(key=lambda p: (p.suffix.lower(), p.name.casefold()))
        else:
            dirs.sort(key=lambda p: p.name.casefold())
            files.sort(key=lambda p: p.name.casefold())
        return dirs + files

    def _render_grid(self):
        c = self.grid_canvas
        c.delete("all")
        self._thumbs = []
        self._items = []
        self._all_items = []
        if self.current_path is None:
            self._update_selection_label()
            return
        try:
            raw = list(self.current_path.iterdir())
        except Exception as exc:
            self.app.toast(f"读取文件夹失败：{exc}")
            return
        self._all_items = raw
        entries = self._filtered_sorted(raw)
        self._items = entries
        cw = max(300, c.winfo_width())
        cols = max(1, (cw - 8) // self.CELL_W)
        if not entries:
            query = self.search_var.get().strip()
            c.create_text(cw / 2, 56,
                          text=f"没有匹配「{query}」的文件" if query
                          else "这个文件夹是空的",
                          fill=self.app.T("MUTED"), font=self.app.F(9))
        for i, p in enumerate(entries):
            row, col = divmod(i, cols)
            x = 8 + col * self.CELL_W
            y = 8 + row * self.CELL_H
            tag = f"item{i}"
            selected = p in self.selected
            accent = self.app.T("ACCENT")
            accent2 = self.app.T("ACCENT_HOVER")
            if selected:
                bg = IconButton._mix(self.app.T("CARD"), accent, 0.07)
                edge = accent
            else:
                bg = self.app.T("CARD")
                edge = self.app.T("BORDER")
            photo, pad = aa_card_photo(self.CELL_W - 8, self.CELL_H - 8, 11,
                                       bg, edge,
                                       outline_w=1.5 if selected else 1.0,
                                       shadow=self.app.T("SHADOW"),
                                       shadow_dy=2, shadow_blur=6,
                                       shadow_alpha=85)
            self._thumbs.append(photo)
            c.create_image(x - pad, y - pad, image=photo, anchor="nw",
                           tags=(tag,))
            if p.is_dir():
                ph = self._shell_icon(p, True, True)
                if ph is not None:
                    c.create_image(x + 52, y + 35, image=ph, tags=(tag,))
                else:
                    round_rect(c, x + 30, y + 20, x + 54, y + 32, 4,
                               fill=accent2, outline="", tags=(tag,))
                    round_rect(c, x + 26, y + 27, x + 78, y + 53, 7,
                               fill=accent, outline="", tags=(tag,))
                label = p.name
            else:
                thumb = self._thumbnail(p)
                if thumb is not None:
                    c.create_image(x + 52, y + 36, image=thumb,
                                   tags=(tag,))
                else:
                    tint = p.suffix.lower() not in self.SHELL_ICON_EXTS
                    icon = self._shell_icon(p, False, tint)
                    if icon is not None:
                        c.create_image(x + 52, y + 35, image=icon,
                                       tags=(tag,))
                    else:
                        round_rect(c, x + 31, y + 15, x + 73, y + 55, 6,
                                   fill=self.app.T("BG2"),
                                   outline=self.app.T("BORDER"), tags=(tag,))
                        c.create_text(x + 52, y + 35,
                                      text=(p.suffix.lstrip(".").upper()
                                            or "FILE")[:5],
                                      fill=self.app.T("MUTED"),
                                      font=self.app.F(7, "bold"), tags=(tag,))
                label = p.name
            c.create_text(x + 8, y + self.THUMB_H + 12, anchor="w",
                          text=self.app._fit(label, self.CELL_W - 20, "f8"),
                          fill=accent if selected else self.app.T("FG"),
                          font=self.app.F(8), tags=(tag,))
        rows = max(1, (len(entries) + cols - 1) // cols)
        content_h = rows * self.CELL_H + 16
        c.configure(scrollregion=(0, 0, cols * self.CELL_W + 16, content_h))
        if content_h <= c.winfo_height():
            # 内容缩到一屏内时回到顶部，避免旧滚动比例留下大片空白。
            c.yview_moveto(0)
        self._update_selection_label()

    SHELL_ICON_EXTS = {
        ".exe", ".lnk", ".ico", ".url", ".msi",
        ".appref-ms", ".scr", ".com", ".pdf", ".zip", ".rar", ".7z",
        ".mp4", ".mp3", ".wav", ".psd", ".ai",
    }

    def _shell_icon(self, path, is_dir, tint):
        key = (is_dir, "" if is_dir else path.suffix.lower(),
               str(path) if (not is_dir and path.suffix.lower()
                             in self.SHELL_ICON_EXTS) else "",
               tint)
        if key in self._icon_cache:
            return self._icon_cache[key]
        source = path
        if not is_dir and path.suffix.lower() not in self.SHELL_ICON_EXTS:
            source = Path("file" + path.suffix.lower())
        im = shell_icon_image(source, is_dir, 48)
        if im is not None and tint:
            im = tint_shell_icon(im, self.app.T("ACCENT"),
                                 self.app.T("CARD"))
        ph = None
        if im is not None:
            try:
                ph = ImageTk.PhotoImage(im)
            except Exception:
                ph = None
        self._icon_cache[key] = ph
        return ph

    def _thumbnail(self, path):
        if path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp",
                                       ".gif", ".bmp"):
            return None
        try:
            im = Image.open(path)
            im.thumbnail((self.THUMB_W, self.THUMB_H - 12))
            ph = ImageTk.PhotoImage(im)
            self._thumbs.append(ph)
            return ph
        except Exception:
            return None

    def _wheel(self, event):
        delta = getattr(event, "delta", 0)
        if delta:
            step = -int(delta / 120)
            if step == 0:
                step = -1 if delta > 0 else 1
            self.grid_canvas.yview_scroll(step, "units")
        return "break"

    def _item_at(self, event):
        c = self.grid_canvas
        ex, ey = c.canvasx(event.x), c.canvasy(event.y)
        # 后面的格子先画、在上面；相邻格子的卡片阴影/文字 bbox 会重叠，
        # 所以从后往前找，点到谁就返回谁。
        for i in range(len(self._items) - 1, -1, -1):
            bbox = c.bbox(f"item{i}")
            if bbox and bbox[0] <= ex <= bbox[2] and \
                    bbox[1] <= ey <= bbox[3]:
                return i
        return None

    def _grid_press(self, event):
        self.grid_canvas.focus_set()
        idx = self._item_at(event)
        ctrl = bool(event.state & 0x4)
        shift = bool(event.state & 0x1)
        if idx is None:
            if not ctrl:
                self.selected.clear()
                self._render_grid()
            self._box_start = (self.grid_canvas.canvasx(event.x),
                               self.grid_canvas.canvasy(event.y))
            self._box_id = None
            return
        path = self._items[idx]
        if shift and self.selected:
            order = self._items
            selected_idx = [i for i, p in enumerate(order)
                            if p in self.selected]
            if selected_idx:
                a, b = min(selected_idx[-1], idx), max(selected_idx[-1], idx)
                self.selected.update(order[a:b + 1])
        elif ctrl:
            if path in self.selected:
                self.selected.discard(path)
            else:
                self.selected.add(path)
        else:
            if path not in self.selected:
                self.selected = {path}
        self._render_grid()

    def _grid_motion(self, event):
        if self._box_start is None:
            return
        c = self.grid_canvas
        if self._box_id is not None:
            c.delete(self._box_id)
        x0, y0 = self._box_start
        ex, ey = c.canvasx(event.x), c.canvasy(event.y)
        self._box_id = c.create_rectangle(
            x0, y0, ex, ey, outline=self.app.T("ACCENT"),
            dash=(4, 3), width=1.5)

    def _grid_release(self, event):
        if self._box_start is None:
            return
        if self._box_id is not None:
            c = self.grid_canvas
            x0, y0 = self._box_start
            x1, y1 = c.canvasx(event.x), c.canvasy(event.y)
            self.selected = set()
            for i, p in enumerate(self._items):
                bbox = c.bbox(f"item{i}")
                if bbox and not (bbox[2] < min(x0, x1)
                                 or bbox[0] > max(x0, x1)
                                 or bbox[3] < min(y0, y1)
                                 or bbox[1] > max(y0, y1)):
                    self.selected.add(p)
            c.delete(self._box_id)
        self._box_start = None
        self._box_id = None
        self._render_grid()

    def _grid_double(self, event):
        idx = self._item_at(event)
        if idx is None:
            return
        p = self._items[idx]
        if p.is_dir():
            self.navigate(p)
        else:
            self._open_path(p)

    TEXT_EXTS = {".txt", ".md", ".json", ".log", ".csv", ".xml",
                 ".yaml", ".yml", ".ini", ".py", ".js", ".css", ".html"}
    IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}

    def _open_path(self, p):
        ext = p.suffix.lower()
        if ext in self.IMAGE_EXTS:
            try:
                if sys.platform.startswith("win"):
                    os.startfile(str(p))
                else:
                    subprocess.Popen(["xdg-open", str(p)])
            except Exception as exc:
                self.app.toast(f"打不开图片：{exc}")
            return
        if ext in self.TEXT_EXTS:
            self._preview_text(p)
            return
        self.app.toast("双击只打开图片和文本；其他文件请右键选择操作")

    def _preview_text(self, path):
        T = self.app.T
        win = tk.Toplevel(self)
        win.title(f"预览 — {path.name}")
        win.configure(bg=T("BG"))
        center_window(win, 760, 620)
        win.transient(self)
        head = tk.Frame(win, bg=T("BG"))
        head.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(head, text=path.name, bg=T("BG"), fg=T("FG"),
                 font=self.app.F(11, "bold"), anchor="w").pack(
                     side="left")
        tk.Label(head, text=str(path), bg=T("BG"), fg=T("MUTED"),
                 font=self.app.F(7)).pack(side="right")
        box = tk.Frame(win, bg=T("CARD"), highlightthickness=1,
                       highlightbackground=T("BORDER"))
        box.pack(fill="both", expand=True, padx=16, pady=(0, 10))
        text = tk.Text(box, bg=T("BG2"), fg=T("FG"), relief="flat",
                       wrap="none", font=("Consolas", 10),
                       insertbackground=T("FG"), padx=10, pady=8)
        ys = SlimScrollbar(box, command=text.yview, bg=T("BG2"),
                           thumb=T("BORDER"), hover=T("ACCENT"))
        text.configure(yscrollcommand=ys.set)
        ys.pack(side="right", fill="y")
        text.pack(side="left", fill="both", expand=True)
        try:
            data = path.read_bytes()[:512000]
            content = data.decode("utf-8", errors="replace")
        except Exception as exc:
            content = f"读取失败：{exc}"
        text.insert("1.0", content)
        text.configure(state="disabled")
        ttk.Button(win, text="关闭", command=win.destroy).pack(
            side="bottom", pady=(0, 14))

    def _update_selection_label(self):
        n = len(self.selected)
        self.sel_var.set("未选择" if not n else f"已选择 {n} 个")

    def _clear_selection(self):
        self.selected.clear()
        self._render_grid()

    def _select_all(self):
        self.selected = set(self._items)
        self._render_grid()
        return "break"

    # ---------- 右键菜单 ----------
    def _grid_menu(self, event):
        idx = self._item_at(event)
        if idx is not None:
            p = self._items[idx]
            if p not in self.selected:
                self.selected = {p}
                self._render_grid()
            self._menu_targets = [x for x in self._items
                                  if x in self.selected]
        else:
            self._menu_targets = []
        menu = tk.Menu(self, tearoff=0)
        if self._menu_targets:
            menu.add_command(label="打开",
                             command=lambda: self._open_targets())
            menu.add_separator()
            menu.add_command(label="剪切  Ctrl+X", command=self._cut)
            menu.add_command(label="复制  Ctrl+C", command=self._copy)
            menu.add_command(label="重命名  F2", command=self._rename_selected)
            menu.add_command(label="删除  Delete",
                             command=self._delete_selected)
            menu.add_separator()
            menu.add_command(label="在资源管理器中显示",
                             command=lambda: open_in_file_manager(
                                 self._menu_targets[0].parent))
        else:
            menu.add_command(label="粘贴  Ctrl+V", command=self._paste)
            menu.add_command(label="全选  Ctrl+A", command=self._select_all)
            menu.add_command(label="刷新", command=self._refresh)
            menu.add_separator()
            menu.add_command(label="打开当前文件夹", command=self._open_current)
        menu.tk_popup(event.x_root, event.y_root)

    def _open_targets(self):
        for p in self._menu_targets:
            if p.is_dir():
                self.navigate(p)
                break
            self._open_path(p)

    # ---------- 文件操作 ----------
    def _targets(self):
        return list(self.selected) or list(self._menu_targets)

    def _copy(self):
        targets = self._targets()
        if targets:
            self.clipboard = targets
            self.clip_mode = "copy"
            self.app.toast(f"已复制 {len(targets)} 项")
        return "break"

    def _cut(self):
        targets = self._targets()
        if targets:
            self.clipboard = targets
            self.clip_mode = "cut"
            self.app.toast(f"已剪切 {len(targets)} 项")
        return "break"

    def _paste(self):
        if not self.clipboard or self.current_path is None:
            return "break"
        created = []
        moved = []
        for src in self.clipboard:
            if not Path(src).exists():
                continue
            dest = self._unique_path(self.current_path / Path(src).name)
            try:
                if Path(src).resolve() == dest.resolve():
                    continue
                if self.clip_mode == "cut":
                    shutil.move(str(src), str(dest))
                    moved.append((Path(src), dest))
                else:
                    if Path(src).is_dir():
                        shutil.copytree(str(src), str(dest))
                    else:
                        shutil.copy2(str(src), str(dest))
                    created.append(dest)
            except Exception as exc:
                self.app.toast(f"粘贴失败：{exc}")
                return "break"
        if moved:
            self.undo_stack.append(("move", moved))
        if created:
            self.undo_stack.append(("copy", created))
        if self.clip_mode == "cut":
            self.clipboard = []
        self._render_grid()
        self.app.toast("粘贴完成")
        return "break"

    def _delete_selected(self):
        targets = self._targets()
        if not targets:
            return "break"
        if not messagebox.askyesno(
                "删除", f"删除选中的 {len(targets)} 项？\n\n"
                        "会先移到程序目录的「回收站」，可以用 Ctrl+Z 恢复。",
                parent=self):
            return "break"
        pairs = []
        for src in targets:
            if not Path(src).exists():
                continue
            trash = SCRIPT_DIR / "回收站" / self._trash_name(Path(src).name)
            trash.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.move(str(src), str(trash))
                pairs.append((Path(src), trash))
            except Exception as exc:
                self.app.toast(f"删除失败：{exc}")
        if pairs:
            self.undo_stack.append(("delete", pairs))
        self.selected.clear()
        self._render_grid()
        self.app.toast("已移到回收站，Ctrl+Z 可撤销")
        return "break"

    def _trash_name(self, name):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        return f"{stamp}_{name}"

    def _rename_selected(self):
        targets = self._targets()
        if len(targets) != 1:
            self.app.toast("一次只能重命名一个")
            return "break"
        src = Path(targets[0])
        new = simpledialog.askstring("重命名", "新名字：", parent=self,
                                     initialvalue=src.name)
        if not new or new == src.name:
            return "break"
        dest = self._unique_path(self.current_path / new.strip())
        try:
            src.rename(dest)
            self.undo_stack.append(("rename", src, dest))
            self.selected = {dest}
            self._render_grid()
        except Exception as exc:
            self.app.toast(f"重命名失败：{exc}")
        return "break"

    def _unique_path(self, path):
        path = Path(path)
        if not path.exists():
            return path
        stem, suffix = path.stem, path.suffix
        n = 2
        while True:
            cand = path.with_name(f"{stem}_{n}{suffix}")
            if not cand.exists():
                return cand
            n += 1

    def _undo(self):
        if not self.undo_stack:
            self.app.toast("没有可撤销的操作")
            return "break"
        action = self.undo_stack.pop()
        try:
            kind = action[0]
            if kind == "rename":
                _, old, new = action
                if new.exists() and not old.exists():
                    new.rename(old)
            elif kind == "delete":
                _, pairs = action
                for orig, trash in pairs:
                    if trash.exists() and not orig.exists():
                        orig.parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(trash), str(orig))
            elif kind == "copy":
                _, paths = action
                for p in paths:
                    if p.is_dir():
                        shutil.rmtree(p, ignore_errors=True)
                    elif p.exists():
                        p.unlink()
            elif kind == "move":
                _, pairs = action
                for old, new in pairs:
                    if new.exists() and not old.exists():
                        old.parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(new), str(old))
            self._render_grid()
            self.app.toast("已撤销")
        except Exception as exc:
            self.app.toast(f"撤销失败：{exc}")
        return "break"

    def _open_in_explorer(self, path):
        open_in_file_manager(path)


def _looks_like_update_zip(path):
    """A BLUE update archive contains BLUE.exe plus its _internal folder."""
    try:
        if not str(path).lower().endswith(".zip"):
            return False
        with zipfile.ZipFile(path) as z:
            names = [n.filename.replace("\\", "/").lower()
                     for n in z.infolist()]
        has_exe = any(n == "blue.exe" or n.endswith("/blue.exe") for n in names)
        has_internal = any(n.startswith("_internal/")
                           or "/_internal/" in n for n in names)
        return bool(has_exe and has_internal)
    except Exception:
        return False


def install_update_zip(app, path, parent=None):
    dlg_parent = parent if parent is not None else app.root
    if not getattr(sys, "frozen", False):
        messagebox.showinfo(
            "更新", "当前是源码运行，不能自动替换程序。\n"
                    "请用打包后的 BLUE.exe，或直接更新源码。",
            parent=dlg_parent)
        return
    cache = SCRIPT_DIR / "更新缓存"
    try:
        shutil.rmtree(cache, ignore_errors=True)
        cache.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                name = info.filename.replace("\\", "/")
                if name.startswith("/") or ".." in name.split("/"):
                    raise ValueError("更新包里有非法路径")
                z.extract(info, cache)
        base = cache
        if (base / "BLUE").is_dir() and (base / "BLUE" / "BLUE.exe").exists():
            base = base / "BLUE"
        if not (base / "BLUE.exe").exists():
            raise ValueError("更新包里没有找到 BLUE.exe")
        if not (base / "_internal").is_dir():
            raise ValueError("更新包不完整：缺少 _internal 文件夹")
    except Exception as exc:
        shutil.rmtree(cache, ignore_errors=True)
        messagebox.showerror("更新包无效", str(exc), parent=dlg_parent)
        return
    if not messagebox.askyesno(
            "确认更新",
            "更新会关闭当前 BLUE，然后替换程序文件。\n\n"
            "blueprints、workflows、skin_head_settings.json、"
            "导出、临时 都会保留。\n\n继续？",
            parent=dlg_parent):
        shutil.rmtree(cache, ignore_errors=True)
        return
    src = "更新缓存\\BLUE" if base.name == "BLUE" else "更新缓存"
    bat = SCRIPT_DIR / "更新.bat"
    bat.write_text(
        "@echo off\r\n"
        "chcp 65001 >nul\r\n"
        "cd /d \"%~dp0\"\r\n"
        "timeout /t 2 /nobreak >nul\r\n"
        "taskkill /f /im BLUE.exe >nul 2>nul\r\n"
        f"robocopy \"{src}\" \".\" /E /XD blueprints workflows 导出 临时 "
        "/XF skin_head_settings.json 更新.bat >nul\r\n"
        "start \"\" \"BLUE.exe\"\r\n"
        "rd /s /q \"更新缓存\"\r\n"
        "del \"%~f0\"\r\n",
        encoding="utf-8")
    try:
        app._save_settings()
        subprocess.Popen(
            ["cmd.exe", "/c", str(bat)],
            cwd=str(SCRIPT_DIR),
            creationflags=getattr(subprocess, "DETACHED_PROCESS", 8))
    except Exception as exc:
        messagebox.showerror("启动更新失败", str(exc), parent=dlg_parent)
        return
    try:
        if (dlg_parent is not None and dlg_parent is not app.root
                and dlg_parent.winfo_exists()):
            dlg_parent.destroy()
    except Exception:
        pass
    app.on_close()



def open_settings_window(app):
    T = app.T
    BG, BG2, CARD = T("BG"), T("BG2"), T("CARD")
    CARD_HEADER, FG, ACCENT = T("CARD_HEADER"), T("FG"), T("ACCENT")
    ACCENT_FG, ACCENT_H = T("ACCENT_FG"), T("ACCENT_HOVER")
    HOVER, MUTED, BORDER = T("HOVER"), T("MUTED"), T("BORDER")

    win = tk.Toplevel(app.root)
    win.title("设置")
    win.configure(bg=BG)
    center_window(win, 600, 900)
    win.resizable(True, True)
    win.transient(app.root)
    win.grab_set()
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    win.minsize(min(500, max(360, sw - 40)), min(420, max(280, sh - 80)))

    # 高 DPI / 小屏幕：内容放进可滚动区域，底部按钮固定留在窗口里。
    btns = tk.Frame(win, bg=BG)
    btns.pack(side="bottom", fill="x", padx=18, pady=(8, 16))
    scroll_wrap = tk.Frame(win, bg=BG)
    scroll_wrap.pack(side="top", fill="both", expand=True)
    settings_canvas = tk.Canvas(scroll_wrap, bg=BG, highlightthickness=0,
                                bd=0, yscrollincrement=24)
    settings_scroll = SlimScrollbar(
        scroll_wrap, command=settings_canvas.yview, bg=BG,
        thumb=BORDER, hover=ACCENT)
    settings_canvas.configure(yscrollcommand=settings_scroll.set)
    settings_scroll.pack(side="right", fill="y")
    settings_canvas.pack(side="left", fill="both", expand=True)
    content = tk.Frame(settings_canvas, bg=BG)
    content_window = settings_canvas.create_window(
        (0, 0), window=content, anchor="nw")
    content.bind("<Configure>", lambda e: settings_canvas.configure(
        scrollregion=settings_canvas.bbox("all")))
    settings_canvas.bind("<Configure>", lambda e: settings_canvas.itemconfigure(
        content_window, width=e.width))

    def _settings_wheel(event):
        try:
            if settings_canvas.winfo_exists():
                delta = getattr(event, "delta", 0)
                if delta:
                    settings_canvas.yview_scroll(-1 if delta > 0 else 1, "units")
        except Exception:
            pass
        return "break"
    win.bind("<MouseWheel>", _settings_wheel)
    win.bind("<Escape>", lambda e: win.destroy())
    tk.Frame(content, bg=BG, height=18).pack(fill="x")

    def make_card(title, tip=None):
        card = tk.Frame(content, bg=CARD, highlightthickness=1,
                        highlightbackground=BORDER)
        card.pack(fill="x", padx=18, pady=(0, 10))
        hdr = tk.Frame(card, bg=CARD_HEADER)
        hdr.pack(fill="x")
        hdr_label = tk.Label(hdr, text=title, bg=CARD_HEADER, fg=ACCENT,
                             font=app.F(10, "bold"), anchor="w")
        hdr_label.pack(fill="x", padx=14, pady=6)
        if tip:
            HoverTip(app, hdr_label, tip)
        body = tk.Frame(card, bg=CARD)
        body.pack(fill="x", padx=14, pady=12)
        return body

    def make_segment(parent, options, current, on_change):
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x")
        buttons = {}

        def refresh(val):
            for v, b in buttons.items():
                if v == val:
                    b.configure(bg=ACCENT, fg=ACCENT_FG,
                                activebackground=ACCENT_H,
                                activeforeground=ACCENT_FG)
                else:
                    b.configure(bg=BG2, fg=FG, activebackground=HOVER,
                                activeforeground=FG)

        def click(val):
            refresh(val)
            on_change(val)

        for val, label in options:
            b = tk.Button(row, text=label, relief="flat", bd=0, padx=16,
                          pady=6, cursor="hand2", font=app.F(9),
                          command=lambda v=val: click(v))
            b.pack(side="left", padx=(0, 8))
            buttons[val] = b
        refresh(current)

    body1 = make_card("界面主题", "主题只改变窗口、画布和图标配色，不影响导出的图片。")
    theme_var = tk.StringVar(value=app.settings["theme"])
    theme_row = tk.Frame(body1, bg=CARD)
    theme_row.pack(fill="x")
    tk.Label(theme_row, text="主题", bg=CARD, fg=MUTED,
             font=app.F(8), width=8, anchor="w").pack(side="left")
    make_segment(theme_row, (("dark", "墨夜"), ("light", "墨白"),
                             ("sand", "暖沙"), ("forest", "森林"),
                             ("sakura", "樱粉")),
                 app.settings["theme"], lambda v: theme_var.set(v))

    body2 = make_card(
        "导出背景",
        "这个颜色会联动：自动裁白、增加边缘、自动装箱和导出。\n"
        "自动裁白 / 自动装箱会把它当成背景色；增加边缘用它填边。")
    fill_var = tk.StringVar(value="fill" if app.settings.get("bg_fill")
                            else "none")
    state = {"hex": app.settings["bg_color_hex"]}
    row = tk.Frame(body2, bg=CARD)
    row.pack(fill="x", pady=(0, 8))
    tk.Label(row, text="颜色", bg=CARD, fg=MUTED,
             font=app.F(8), width=8, anchor="w").pack(side="left")
    swatch = tk.Canvas(row, bg=state["hex"], width=30, height=30,
                       highlightthickness=1, highlightbackground=BORDER,
                       highlightcolor=ACCENT, bd=0)
    swatch.pack(side="left")
    hex_text = tk.Label(row, text=state["hex"], bg=CARD, fg=MUTED,
                        font=("Consolas", 9))
    hex_text.pack(side="left", padx=(10, 0))

    def pick_color():
        result = colorchooser.askcolor(color=state["hex"],
                                       title="选择导出背景色", parent=win)
        if result and result[1]:
            state["hex"] = result[1]
            swatch.configure(bg=state["hex"])
            hex_text.configure(text=state["hex"])

    ttk.Button(row, text="选择颜色…", command=pick_color).pack(side="right")
    bg_row = tk.Frame(body2, bg=CARD)
    bg_row.pack(fill="x", pady=(0, 8))
    tk.Label(bg_row, text="导出方式", bg=CARD, fg=MUTED,
             font=app.F(8), width=8, anchor="w").pack(side="left")
    make_segment(bg_row, (("none", "透明背景"), ("fill", "填充颜色")),
                 fill_var.get(), lambda v: fill_var.set(v))
    bg_hint = tk.Label(
        body2,
        text="只在导出时生效；透明背景会保留 PNG 透明区域。\n"
             "联动节点：自动裁白 · 增加边缘 · 自动装箱 · 导出",
        bg=CARD, fg=MUTED, font=app.F(8), anchor="w",
        justify="left", wraplength=430)
    bg_hint.pack(fill="x", pady=(2, 0))
    HoverTip(app, bg_hint,
             "设置里的背景色不是只给导出用：自动裁白和自动装箱按它找背景，"
             "增加边缘用它在四周补边。修改后新运行的流程会使用新颜色。")

    body_paths = make_card("文件夹位置", "图像导出、导入的包、导出的包分别放在哪里。")
    path_vars = {}
    for key, label in (
            ("export_dir", "图像导出"),
            ("import_pkg_dir", "导入的包"),
            ("export_pkg_dir", "导出的包")):
        r = tk.Frame(body_paths, bg=CARD)
        r.pack(fill="x", pady=4)
        tk.Label(r, text=label, bg=CARD, fg=FG, font=app.F(8),
                 width=8, anchor="w").pack(side="left")
        var = tk.StringVar(value=app.settings.get(key, ""))
        path_vars[key] = var
        tk.Entry(r, textvariable=var, bg=BG2, fg=FG,
                 insertbackground=FG, relief="flat", highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=ACCENT,
                 font=app.F(8)).pack(side="left", fill="x", expand=True,
                                      padx=(6, 6), ipady=3)

        def browse(v=var):
            path = filedialog.askdirectory(parent=win)
            if path:
                v.set(path)

        ttk.Button(r, text="…", width=3, command=browse).pack(side="left")
    tk.Label(body_paths,
             text="可以填绝对路径；留空或相对路径会按程序目录处理。目录不存在会自动创建。",
             bg=CARD, fg=MUTED, font=app.F(8), anchor="w",
             justify="left", wraplength=460).pack(fill="x", pady=(8, 0))

    body3 = make_card("软件更新", "只替换程序文件；蓝图、流程、设置和导出都会保留。")
    tk.Label(body3, text=f"当前版本  {APP_VERSION}", bg=CARD, fg=FG,
             font=app.F(10, "bold"), anchor="w").pack(fill="x")

    repo_row = tk.Frame(body3, bg=CARD)
    repo_row.pack(fill="x", pady=(6, 4))
    tk.Label(repo_row, text="更新源", bg=CARD, fg=MUTED,
             font=app.F(8), width=8, anchor="w").pack(side="left")
    repo_var = tk.StringVar(value=app.settings.get(
        "update_repo", "Tuenztoo/BLUE_"))
    tk.Entry(repo_row, textvariable=repo_var, bg=BG2, fg=FG,
             insertbackground=FG, relief="flat", highlightthickness=1,
             highlightbackground=BORDER, highlightcolor=ACCENT,
             font=app.F(9)).pack(side="left", fill="x", expand=True,
                                  padx=(6, 6), ipady=3)
    tk.Label(body3,
             text="软件会从这个仓库检查新版本；保持默认即可。",
             bg=CARD, fg=MUTED, font=app.F(8), anchor="w",
             justify="left", wraplength=460).pack(fill="x", pady=(0, 6))

    def install_zip(path):
        return install_update_zip(app, path, parent=win)

    def import_update():
        path = filedialog.askopenfilename(
            parent=win, title="选择 BLUE 更新包",
            filetypes=[("BLUE 更新包", "*.zip")])
        if path:
            install_zip(path)

    def check_update():
        repo = repo_var.get().strip().strip("/")
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            messagebox.showinfo(
                "检查更新",
                "更新源不能为空。",
                parent=win)
            return
        app.settings["update_repo"] = repo
        app._save_settings()
        check_btn.configure(state="disabled", text="检查中…")

        def alive():
            try:
                return win.winfo_exists()
            except Exception:
                return False

        def restore():
            if alive():
                check_btn.configure(state="normal", text="检查更新")

        def fail(title, message):
            def show():
                restore()
                if alive():
                    messagebox.showerror(title, message, parent=win)
            app.root.after(0, show)

        def vtuple(s):
            nums = re.findall(r"\d+", str(s))[:3]
            return tuple(int(x) for x in nums) + (0,) * (3 - len(nums))

        def handle(data):
            restore()
            if not alive():
                return
            tag = data.get("tag_name", "")
            if vtuple(tag) <= vtuple(APP_VERSION):
                messagebox.showinfo(
                    "检查更新", f"已经是最新版本 {APP_VERSION}。", parent=win)
                return
            asset = None
            for item in data.get("assets", []):
                name = (item.get("name") or "").lower()
                if name.endswith(".zip") and (
                        "blue" in name or "win64" in name):
                    asset = item
                    break
            if asset is None:
                messagebox.showinfo(
                    "检查更新",
                    f"发现 {tag}，但没有找到可用的 win64 zip 更新包。\n\n"
                    "请稍后再试，或到发布页下载完整压缩包。",
                    parent=win)
                return
            if not messagebox.askyesno(
                    "发现新版本",
                    f"当前 {APP_VERSION}，最新 {tag}。\n\n"
                    f"下载 {asset.get('name')} 并更新？\n"
                    "蓝图、流程、设置都会保留。",
                    parent=win):
                return
            start_download(asset)

        def start_download(asset):
            tmp = SCRIPT_DIR / "更新包.zip"
            try:
                tmp.unlink()
            except Exception:
                pass
            check_btn.configure(state="disabled", text="下载 0%")

            def dl():
                try:
                    req = urllib.request.Request(
                        asset["browser_download_url"],
                        headers={"User-Agent": "BLUE-updater"})
                    with urllib.request.urlopen(req, timeout=120) as resp:
                        total = int(resp.headers.get("Content-Length") or 0)
                        got = 0
                        with open(tmp, "wb") as f:
                            while True:
                                chunk = resp.read(262144)
                                if not chunk:
                                    break
                                f.write(chunk)
                                got += len(chunk)
                                if total:
                                    pct = min(99, int(got * 100 / total))
                                    txt = f"下载 {pct}%"
                                else:
                                    txt = f"下载 {got // 1048576} MB"
                                app.root.after(
                                    0, lambda t=txt: (
                                        check_btn.configure(text=t)
                                        if alive() else None))
                    app.root.after(0, lambda: finish(tmp))
                except Exception as exc:
                    try:
                        tmp.unlink()
                    except Exception:
                        pass

                    def show():
                        restore()
                        if alive():
                            messagebox.showerror(
                                "下载失败",
                                f"{exc}\n\n可以点「导入本地更新包…」"
                                "手动选择 zip。",
                                parent=win)
                    app.root.after(0, show)

            threading.Thread(target=dl, daemon=True).start()

        def finish(tmp):
            restore()
            if alive():
                install_zip(str(tmp))

        def worker():
            api = (f"https://api.github.com/repos/{repo}"
                   "/releases/latest")
            try:
                req = urllib.request.Request(
                    api, headers={"User-Agent": "BLUE-updater",
                                  "Accept": "application/vnd.github+json"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            except Exception as exc:
                fail("检查更新失败",
                     f"连不上更新服务器，请检查网络后重试。\n\n{exc}")
                return
            app.root.after(0, lambda: handle(data))

        threading.Thread(target=worker, daemon=True).start()

    check_btn = ttk.Button(body3, text="检查更新", width=12,
                           command=check_update)
    check_btn.pack(side="left", pady=(2, 0))
    ttk.Button(body3, text="导入本地更新包…", width=16,
               command=import_update).pack(
        side="left", padx=(10, 0), pady=(2, 0))

    def apply_and_close():
        old_theme = app.settings["theme"]
        app.settings["theme"] = theme_var.get()
        app.settings["bg_fill"] = (fill_var.get() == "fill")
        hx = state["hex"]
        if re.fullmatch(r"#[0-9a-fA-F]{6}", hx or ""):
            app.settings["bg_color_hex"] = hx.lower()
            app.settings["bg_color"] = tuple(
                int(hx[i:i + 2], 16) for i in (1, 3, 5))
        for key, var in path_vars.items():
            app.settings[key] = var.get().strip()
        app._save_settings()
        win.destroy()
        if app.settings["theme"] != old_theme:
            app.rebuild_ui()
        else:
            app.toast("设置已保存")

    ttk.Button(btns, text="应用并关闭", style="Accent.TButton",
               command=apply_and_close).pack(side="right")
    ttk.Button(btns, text="取消", command=win.destroy).pack(
        side="right", padx=(0, 8))


# ====================================================================
# 主界面
# ====================================================================

class SkinHeadApp:
    def __init__(self, root):
        self.root = root
        self.source_path = None
        self._layout_job = None
        self._status_reset_job = None
        self._running = False
        self._combo_window = None
        self._drop_overlay = None
        self._drop_frames = None
        self._drop_photo = None
        self._drop_index = 0
        self._drop_job = None
        self._drop_hide_job = None
        self._drop_visible = False
        self._drop_size = None
        self._hub_commands = {}
        self._kb_focus = None
        self._hub_tip = None
        self._hub_tip_job = None

        try:
            families = set(tkfont.families(root))
        except Exception:
            families = set()
        self._font_family = "TkDefaultFont"
        for cand in ("Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC",
                     "Hiragino Sans GB", "Noto Sans CJK SC",
                     "Source Han Sans SC", "WenQuanYi Micro Hei",
                     "Segoe UI", "Helvetica"):
            if cand in families:
                self._font_family = cand
                break

        self._fonts = {}
        for name, size, weight in (("f8", 8, "normal"), ("f9", 9, "normal"),
                                   ("f9b", 9, "bold"),
                                   ("f10", 10, "normal"),
                                   ("f10b", 10, "bold"),
                                   ("f11b", 11, "bold"),
                                   ("f12b", 12, "bold"),
                                   ("f16b", 16, "bold"),
                                   ("f20b", 20, "bold")):
            try:
                self._fonts[name] = tkfont.Font(
                    family=self._font_family, size=size, weight=weight)
            except Exception:
                self._fonts[name] = None

        self.settings = {
            "theme": "light",
            "bg_color": (255, 255, 255),
            "bg_color_hex": "#ffffff",
            "bg_fill": False,
            "grid": True,
            "update_repo": "Tuenztoo/BLUE_",
            "export_dir": str(SCRIPT_DIR / "导出"),
            "import_pkg_dir": str(SCRIPT_DIR / "导入的包"),
            "export_pkg_dir": str(SCRIPT_DIR / "导出的包"),
            "folder_mappings": [],
            "hidden_mappings": [],
            "progress_pos": "",
            "last_flow": "",
            "last_source": "",
        }
        self._load_settings()

        self.workflow_var = tk.StringVar(value="")
        self.status_var = tk.StringVar(value="就绪")
        self.source_var = tk.StringVar(value="")
        self.flow_hint_var = tk.StringVar(value="")

        root.title(APP_TITLE)
        self._fullscreen = False
        self._chrome_offset = None
        self._hwnd = None
        self._round_job = None
        root.bind("<Escape>", self._exit_fullscreen)
        center_window(root, 940, 444)
        _sw, _sh = root.winfo_screenwidth(), root.winfo_screenheight()
        root.minsize(min(880, max(600, _sw - 32)),
                     min(420, max(320, _sh - 80)))
        self._base_geometry = root.geometry()

        path = self.settings.get("last_source", "")
        if path and Path(path).exists():
            self.source_path = Path(path)
            self._update_source_label()

        self._ensure_builtin_workflows()
        self._ensure_first_workflow()
        self.build_ui()
        self.root.after(80, self._apply_native_chrome)

    # ---------- 主题 / 字体 ----------
    def T(self, key):
        return THEMES[self.settings["theme"]][key]

    def F(self, size=10, weight="normal"):
        return (self._font_family, size, weight)

    def _measure(self, text, font_name="f9"):
        font = self._fonts.get(font_name)
        if font is None:
            return len(str(text)) * 8
        return font.measure(str(text))

    def _fit(self, text, max_px, font_name="f9"):
        text = str(text)
        if self._measure(text, font_name) <= max_px:
            return text
        cut = text
        while cut and self._measure(cut + "…", font_name) > max_px:
            cut = cut[:-1]
        return (cut + "…") if cut else ""

    def toast(self, message):
        self.status_var.set(message)
        self._status_glow(True)
        if self._status_reset_job is not None:
            try:
                self.root.after_cancel(self._status_reset_job)
            except Exception:
                pass
        self._status_reset_job = self.root.after(6000, self._reset_status)

    def _reset_status(self):
        self._status_reset_job = None
        self.status_var.set("就绪")
        self._status_glow(False)

    def _status_glow(self, on, step=None):
        """状态栏小圆点：有新消息时亮起，随后缓慢退回静默色。"""
        job = getattr(self, "_status_fade_job", None)
        if job is not None:
            try:
                self.root.after_cancel(job)
            except Exception:
                pass
            self._status_fade_job = None
        dot = getattr(self, "_status_dot", None)
        item = getattr(self, "_status_dot_id", None)
        if dot is None or item is None:
            return
        try:
            if not dot.winfo_exists():
                return
        except Exception:
            return
        idle = self.T("BORDER")
        hot = self.T("ACCENT")
        if on:
            try:
                dot.itemconfigure(item, fill=hot)
            except Exception:
                pass
            return
        if step is None:
            self._status_fade_job = self.root.after(
                1600, lambda: self._status_glow(False, 0))
            return
        steps = 10
        t = min(1.0, step / float(steps))
        e = 1 - (1 - t) ** 3
        try:
            dot.itemconfigure(item, fill=IconButton._mix(hot, idle, e))
        except Exception:
            pass
        if step < steps:
            self._status_fade_job = self.root.after(
                24, lambda: self._status_glow(False, step + 1))

    # ---------- 设置存取 ----------
    def _load_settings(self):
        try:
            if SETTINGS_FILE.exists():
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
            else:
                data = {}
        except Exception:
            data = {}
        if data.get("theme") in THEMES:
            self.settings["theme"] = data["theme"]
        hx = data.get("bg_color_hex")
        if isinstance(hx, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", hx):
            self.settings["bg_color_hex"] = hx.lower()
            self.settings["bg_color"] = tuple(
                int(hx[i:i + 2], 16) for i in (1, 3, 5))
        self.settings["bg_fill"] = bool(data.get("bg_fill", False))
        self.settings["grid"] = bool(data.get("grid", True))
        repo = data.get("update_repo", "") or ""
        if repo.strip().lower() in ("", "tuenztoo/blue"):
            repo = "Tuenztoo/BLUE_"
        self.settings["update_repo"] = repo
        self.settings["export_dir"] = data.get(
            "export_dir", "") or str(SCRIPT_DIR / "导出")
        self.settings["import_pkg_dir"] = data.get(
            "import_pkg_dir", "") or str(SCRIPT_DIR / "导入的包")
        self.settings["export_pkg_dir"] = data.get(
            "export_pkg_dir", "") or str(SCRIPT_DIR / "导出的包")
        fm = data.get("folder_mappings", [])
        self.settings["folder_mappings"] = fm if isinstance(fm, list) else []
        hm = data.get("hidden_mappings", [])
        self.settings["hidden_mappings"] = hm if isinstance(hm, list) else []
        self.settings["progress_pos"] = data.get("progress_pos", "") or ""
        self.settings["last_flow"] = data.get("last_flow", "") or ""
        self.settings["last_source"] = data.get("last_source", "") or ""

    def _save_settings(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "theme": self.settings["theme"],
                    "bg_color_hex": self.settings["bg_color_hex"],
                    "bg_fill": self.settings["bg_fill"],
                    "grid": self.settings.get("grid", True),
                    "update_repo": self.settings.get("update_repo", ""),
                    "export_dir": self.settings.get("export_dir", ""),
                    "import_pkg_dir": self.settings.get("import_pkg_dir", ""),
                    "export_pkg_dir": self.settings.get("export_pkg_dir", ""),
                    "folder_mappings": self.settings.get("folder_mappings", []),
                    "hidden_mappings": self.settings.get("hidden_mappings", []),
                    "progress_pos": self.settings.get("progress_pos", ""),
                    "progress_pos_custom": bool(self.settings.get("progress_pos_custom", False)),
                    "last_flow": self.workflow_var.get(),
                    "last_source": str(self.source_path or ""),
                }, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _setup_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        bg2 = self.T("BG2")
        card = self.T("CARD")
        fg = self.T("FG")
        border = self.T("BORDER")
        accent = self.T("ACCENT")
        accent_h = self.T("ACCENT_HOVER")
        accent_fg = self.T("ACCENT_FG")
        muted = self.T("MUTED")
        hover = self.T("HOVER")
        fam = self._font_family

        style.configure("TButton", background=card, foreground=fg,
                        bordercolor=border, focuscolor=card, borderwidth=1,
                        relief="flat", padding=(12, 7), font=(fam, 9))
        style.map("TButton",
                  background=[("disabled", card), ("pressed", hover),
                              ("active", hover)],
                  foreground=[("disabled", muted), ("pressed", fg),
                              ("active", fg)],
                  bordercolor=[("active", accent), ("pressed", accent)])
        style.configure("Accent.TButton", background=accent,
                        foreground=accent_fg, bordercolor=accent,
                        focuscolor=accent, borderwidth=1, relief="flat",
                        padding=(14, 8), font=(fam, 9, "bold"))
        style.map("Accent.TButton",
                  background=[("disabled", bg2), ("pressed", accent_h),
                              ("active", accent_h)],
                  foreground=[("disabled", muted), ("pressed", accent_fg),
                              ("active", accent_fg)],
                  bordercolor=[("disabled", border), ("active", accent_h)])
        style.configure("TCombobox", fieldbackground=card, background=card,
                        foreground=fg, arrowcolor=muted, bordercolor=border,
                        lightcolor=card, darkcolor=card,
                        selectbackground=card, selectforeground=fg,
                        padding=(10, 4), relief="flat", arrowsize=13,
                        font=(fam, 10))
        style.map("TCombobox",
                  fieldbackground=[("readonly", card), ("disabled", bg2)],
                  foreground=[("readonly", fg), ("disabled", muted)],
                  arrowcolor=[("active", accent), ("pressed", accent)],
                  bordercolor=[("focus", accent), ("active", border)])
        try:
            self.root.option_add("*TCombobox*Listbox.background", card)
            self.root.option_add("*TCombobox*Listbox.foreground", fg)
            self.root.option_add("*TCombobox*Listbox.selectBackground", accent)
            self.root.option_add("*TCombobox*Listbox.selectForeground", accent_fg)
            self.root.option_add("*TCombobox*Listbox.font", (fam, 10))
        except Exception:
            pass
        try:
            for pat, val in (("*Menu.background", card),
                             ("*Menu.foreground", fg),
                             ("*Menu.activeBackground", accent),
                             ("*Menu.activeForeground", accent_fg),
                             ("*Menu.disabledForeground", muted),
                             ("*Menu.relief", "flat"),
                             ("*Menu.borderWidth", 1),
                             ("*Menu.activeBorderWidth", 0),
                             ("*Menu.selectColor", fg)):
                self.root.option_add(pat, val)
        except Exception:
            pass

    # ---------- 首次运行 ----------
    def _ensure_builtin_workflows(self):
        """把随软件附带的流程包安装到用户数据目录；已有同名文件时不覆盖。"""
        roots = [SCRIPT_DIR / "builtin_flows"]
        try:
            roots.append(Path(getattr(sys, "_MEIPASS", "")) / "builtin_flows")
        except Exception:
            pass
        root = next((x for x in roots if x.is_dir()), None)
        if root is None:
            return
        try:
            WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
            BLUEPRINTS_DIR.mkdir(parents=True, exist_ok=True)
            for folder in sorted(root.iterdir()):
                if not folder.is_dir():
                    continue
                for asset in folder.glob("*_ref.png"):
                    dest = BLUEPRINTS_DIR / asset.name
                    if not dest.exists():
                        shutil.copyfile(asset, dest)
                for js in folder.glob("*.json"):
                    try:
                        data = json.loads(js.read_text(encoding="utf-8-sig"))
                    except Exception:
                        continue
                    if "selections" in data:
                        dest = BLUEPRINTS_DIR / js.name
                    elif "nodes" in data and "edges" in data:
                        dest = WORKFLOWS_DIR / js.name
                    else:
                        continue
                    if not dest.exists():
                        shutil.copyfile(js, dest)
            BP_REPO._cache.clear()
        except Exception:
            traceback.print_exc()

    def _ensure_first_workflow(self):
        bp_name = BP_REPO.ensure_default()
        if list_workflows():
            return
        try:
            data = json.loads(DEFAULT_WORKFLOW_JSON)
            for node in data.get("nodes", []):
                if node.get("type") == "blueprint":
                    node.setdefault("params", {})["name"] = bp_name
            wf = Workflow.from_dict(data)
            wf.name = "默认流程"
            save_workflow(wf)
        except Exception:
            traceback.print_exc()
            wf = make_default_workflow("默认流程", bp_name)
            try:
                save_workflow(wf)
            except Exception:
                traceback.print_exc()

    # ---------- 构建界面 ----------
    # ---------- 自绘窗口控制 ----------
    def _apply_native_chrome(self):
        """Windows：无边框 + 任务栏入口 + 圆角。"""
        if sys.platform != "win32":
            try:
                self.root.overrideredirect(True)
            except Exception:
                pass
            return
        try:
            geo = self.root.geometry()
            if geo.startswith("0x0") or geo.startswith("1x1"):
                geo = getattr(self, "_base_geometry", "940x444")
            if not self.root.overrideredirect():
                self.root.overrideredirect(True)
            self.root.geometry(geo)
            self.root.update_idletasks()
            u = ctypes.windll.user32
            u.GetParent.restype = ctypes.c_void_p
            u.GetParent.argtypes = [ctypes.c_void_p]
            hwnd = u.GetParent(ctypes.c_void_p(self.root.winfo_id()))
            if not hwnd:
                hwnd = self.root.winfo_id()
            self._hwnd = hwnd
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080
            ex = u.GetWindowLongW(ctypes.c_void_p(hwnd), GWL_EXSTYLE)
            u.SetWindowLongW(ctypes.c_void_p(hwnd), GWL_EXSTYLE,
                             (ex | WS_EX_APPWINDOW) & ~WS_EX_TOOLWINDOW)
            self._apply_round_region()
            if not getattr(self, "_chrome_ready", False):
                self._chrome_ready = True
                self.root.bind("<Configure>", self._schedule_round, add="+")
                self.root.bind(
                    "<Map>",
                    lambda e: self.root.after(60, self._apply_native_chrome),
                    add="+")
        except Exception:
            try:
                self.root.overrideredirect(True)
            except Exception:
                pass

    def _schedule_round(self, event=None):
        if event is not None and event.widget is not self.root:
            return
        if self._round_job is not None:
            try:
                self.root.after_cancel(self._round_job)
            except Exception:
                pass
        self._round_job = self.root.after(80, self._apply_round_region)

    def _apply_round_region(self):
        self._round_job = None
        if not self._hwnd:
            return
        try:
            w = max(1, self.root.winfo_width())
            h = max(1, self.root.winfo_height())
            r = 0 if self._fullscreen else 18
            g = ctypes.windll.gdi32
            u = ctypes.windll.user32
            g.CreateRoundRectRgn.restype = ctypes.c_void_p
            rgn = g.CreateRoundRectRgn(0, 0, w + 1, h + 1, r, r)
            u.SetWindowRgn(ctypes.c_void_p(self._hwnd),
                           ctypes.c_void_p(rgn), True)
        except Exception:
            pass

    def _chrome_press(self, event):
        if self._fullscreen:
            return
        self._chrome_offset = (event.x_root - self.root.winfo_x(),
                               event.y_root - self.root.winfo_y())

    def _chrome_drag(self, event):
        if self._chrome_offset is None or self._fullscreen:
            return
        dx, dy = self._chrome_offset
        self.root.geometry(f"+{event.x_root - dx}+{event.y_root - dy}")

    def _minimize(self):
        try:
            if self._hwnd:
                ctypes.windll.user32.ShowWindow(
                    ctypes.c_void_p(self._hwnd), 6)
            else:
                self.root.iconify()
        except Exception:
            pass

    def _restore_chrome(self):
        try:
            if self.root.state() == "normal":
                self.root.overrideredirect(True)
            else:
                self.root.after(120, self._restore_chrome)
        except Exception:
            pass

    def _toggle_fullscreen(self):
        if not self._fullscreen:
            self._prev_geom = (
                f"{self.root.winfo_width()}x{self.root.winfo_height()}"
                f"+{self.root.winfo_x()}+{self.root.winfo_y()}")
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            self.root.geometry(f"{sw}x{sh}+0+0")
            self._fullscreen = True
        else:
            self.root.geometry(getattr(self, "_prev_geom", "940x444"))
            self._fullscreen = False
        if hasattr(self, "_max_btn"):
            self._max_btn.kind = "restore" if self._fullscreen else "max"
            self._max_btn._draw(self._max_btn.fg, self._max_btn.bg)

    def _exit_fullscreen(self, _event=None):
        if self._fullscreen:
            self._toggle_fullscreen()

    def build_ui(self):
        for job in list(getattr(self, "_hub_jobs", {}).values()):
            try:
                self.root.after_cancel(job)
            except Exception:
                pass
        self._hub_jobs = {}
        self._hub_commands = {}
        try:
            self._hub_tip_cancel_hide()
        except Exception:
            pass
        self._hub_tip = None
        for job in (getattr(self, "_intro_job", None),
                    getattr(self, "_status_fade_job", None)):
            if job is not None:
                try:
                    self.root.after_cancel(job)
                except Exception:
                    pass
        self._intro_job = None
        self._status_fade_job = None
        for w in self.root.winfo_children():
            if isinstance(w, tk.Toplevel):
                continue
            w.destroy()
        self._drop_overlay = None
        self._drop_frames = None
        self._drop_visible = False
        self._setup_style()
        root = self.root
        root.configure(bg=self.T("BG"))
        BG = self.T("BG")
        FG = self.T("FG")
        MUTED = self.T("MUTED")
        HOVER = self.T("HOVER")
        DANGER = self.T("DANGER")

        # 自绘标题栏：与纸面同色，去掉系统标题栏；最小化/全屏/退出都自己画
        tb = tk.Frame(root, bg=BG, height=40)
        tb.pack(side="top", fill="x")
        tb.pack_propagate(False)

        def drag_bind(w):
            w.bind("<Button-1>", self._chrome_press)
            w.bind("<B1-Motion>", self._chrome_drag)
            w.bind("<Double-Button-1>", lambda e: self._toggle_fullscreen())

        drag_bind(tb)
        left = tk.Frame(tb, bg=BG)
        left.pack(side="left", padx=(14, 0))
        drag_bind(left)
        try:
            ico = ImageTk.PhotoImage(
                Image.open(SCRIPT_DIR / "app_icon.png").resize(
                    (18, 18), Image.LANCZOS))
            self._title_icon = ico
            il = tk.Label(left, image=ico, bg=BG, bd=0)
            il.pack(side="left", padx=(0, 8))
            drag_bind(il)
        except Exception:
            pass
        name = tk.Label(left, text=APP_NAME, bg=BG, fg=FG,
                        font=(self._font_family, 10, "bold"))
        name.pack(side="left")
        drag_bind(name)
        ver = tk.Label(left, text=f"v{APP_VERSION}", bg=BG, fg=MUTED,
                       font=(self._font_family, 8))
        ver.pack(side="left", padx=(7, 0))
        drag_bind(ver)
        dot = tk.Label(left, text="·", bg=BG, fg=MUTED,
                       font=(self._font_family, 9))
        dot.pack(side="left", padx=(6, 6))
        drag_bind(dot)
        sub = tk.Label(left, text="图纸工坊", bg=BG, fg=MUTED,
                       font=(self._font_family, 8))
        sub.pack(side="left")
        drag_bind(sub)

        IconButton(tb, "close", self.on_close, BG, MUTED, DANGER, "#ffffff",
                   size=30, tip="退出").pack(side="right", padx=(0, 8), pady=5)
        self._max_btn = IconButton(
            tb, "max", self._toggle_fullscreen, BG, MUTED, HOVER, FG,
            size=30, tip="全屏")
        self._max_btn.pack(side="right", padx=(0, 2), pady=5)
        IconButton(tb, "min", self._minimize, BG, MUTED, HOVER, FG,
                   size=30, tip="最小化").pack(side="right", padx=(0, 2), pady=5)

        status = tk.Frame(root, bg=BG, height=32)
        status.pack(side="bottom", fill="x")
        status.pack_propagate(False)
        self._status_dot = tk.Canvas(status, width=8, height=8, bg=BG,
                                     highlightthickness=0, bd=0)
        self._status_dot.pack(side="left", padx=(24, 8), pady=12)
        self._status_dot_id = self._status_dot.create_oval(
            1, 1, 7, 7, fill=self.T("BORDER"), outline="")
        tk.Label(status, textvariable=self.status_var, bg=BG, fg=MUTED,
                 anchor="w", font=self.F(8)).pack(side="left", pady=6)
        tk.Label(status, text="皮肤  →  流程  →  蓝图排版  →  导出",
                 bg=BG, fg=MUTED, anchor="e", font=self.F(8)).pack(
                     side="right", padx=24, pady=6)

        self.hub = tk.Canvas(root, bg=BG, highlightthickness=0, bd=0)
        self.hub.pack(fill="both", expand=True)
        self.hub.configure(takefocus=1)
        self._setup_dnd()

        self.flow_combo = ttk.Combobox(
            self.hub, textvariable=self.workflow_var, state="readonly",
            postcommand=self.refresh_workflow_list, font=self.F(10))
        self.flow_combo.bind("<<ComboboxSelected>>", self._on_flow_selected)
        self._flow_combo_tip = HoverTip(
            self, self.flow_combo,
            "流程：决定这次按什么顺序处理。下拉选择已有流程；它和蓝图分开保存。")

        self.refresh_workflow_list()
        self._update_source_label()
        self.hub.bind("<Configure>", self._on_hub_configure)
        self.root.bind("<Tab>", self._main_tab)
        self.root.bind("<Shift-Tab>", self._main_tab)
        self.root.bind("<Return>", self._main_activate)
        self.root.bind("<space>", self._main_activate)
        self.root.bind("<Control-o>", lambda e: self._main_shortcut(e, self.pick_source))
        self.root.bind("<Control-e>", lambda e: self._main_shortcut(e, self.open_flow_editor))
        self.root.bind("<F5>", lambda e: self._main_shortcut(e, self.run_selected_flow))
        self.root.bind("<Control-b>", lambda e: self._main_shortcut(e, self.open_blueprint_editor))
        self.root.bind("<Control-m>", lambda e: self._main_shortcut(e, self.open_asset_manager))
        self.root.bind("<Control-Shift-E>", lambda e: self._main_shortcut(e, self.open_export_package))
        self._intro_step = 0
        self.root.after(10, self._draw_hub)
        if HAS_DND:
            self.status_var.set(
                "就绪 · 可拖入皮肤 PNG / 流程包 / 更新包 · Tab 切换按钮，Enter 打开")

    def rebuild_ui(self):
        self.build_ui()

    def _on_hub_configure(self, _event=None):
        if self._layout_job is not None:
            try:
                self.root.after_cancel(self._layout_job)
            except Exception:
                pass
        self._layout_job = self.root.after(16, self._draw_hub)

    # ---------- 键盘可访问：主界面卡片 Tab 导航 ----------
    def _main_tab(self, event=None):
        if event is None:
            return "break"
        w = getattr(event, "widget", None)
        if isinstance(w, (tk.Entry, tk.Text, ttk.Combobox, tk.Listbox)):
            return None
        order = ["src", "pick", "edit", "run", "flow", "plus",
                 "tool_bp", "tool_am", "tool_export",
                 "tool_about", "tool_doc", "tool_set"]
        order = [n for n in order if n in getattr(self, "_hub_commands", {})]
        if not order:
            return "break"
        try:
            idx = order.index(getattr(self, "_kb_focus", None))
        except ValueError:
            idx = -1
        shift = bool(getattr(event, "state", 0) & 0x1)
        if getattr(event, "keysym", "") == "ISO_Left_Tab":
            shift = True
        step = -1 if shift else 1
        self._set_kb_focus(order[(idx + step) % len(order)])
        return "break"

    def _set_kb_focus(self, name):
        old = getattr(self, "_kb_focus", None)
        if old and old != name and old in getattr(self, "_hub_style", {}):
            self._hub_hover_to(old, False)
        self._kb_focus = name
        if name in getattr(self, "_hub_style", {}):
            self._hub_hover_to(name, True)
        label = HUB_LABELS.get(name, name)
        hint = "Enter 打开" if name in ("src", "pick", "edit", "run",
                                        "plus", "tool_bp", "tool_am",
                                        "tool_export", "tool_about",
                                        "tool_doc", "tool_set") else "Tab 切换，下拉框里用上下键选流程"
        self.toast(f"键盘焦点：{label} · {hint}")

    def _main_activate(self, event=None):
        if event is not None and isinstance(
                getattr(event, "widget", None),
                (tk.Entry, tk.Text, ttk.Combobox, tk.Listbox)):
            return None
        name = getattr(self, "_kb_focus", None)
        cmd = getattr(self, "_hub_commands", {}).get(name)
        if cmd is None:
            return None
        self._hub_press(name)
        self.root.after(120, lambda: self._hub_release(name))
        cmd()
        return "break"

    def _main_shortcut(self, event, command):
        if event is not None and isinstance(
                getattr(event, "widget", None),
                (tk.Entry, tk.Text, ttk.Combobox, tk.Listbox)):
            return None
        command()
        return "break"

    def _hub_tip_schedule(self, name, x_root, y_root):
        self._hub_tip_cancel_hide()
        text = HUB_TIPS.get(name)
        if not text:
            return
        def show():
            self._hub_tip_job = None
            if name not in self._hub_hovering:
                return
            if self._hub_tip is None:
                self._hub_tip = FloatingTip(self, self.hub)
            self._hub_tip.show(text, x_root, y_root)
        self._hub_tip_job = self.root.after(650, show)

    def _hub_tip_cancel_hide(self):
        job = getattr(self, "_hub_tip_job", None)
        if job is not None:
            try:
                self.root.after_cancel(job)
            except Exception:
                pass
            self._hub_tip_job = None
        if getattr(self, "_hub_tip", None) is not None:
            self._hub_tip.hide()

    # ---------- 主界面绘制 ----------
    def _intro_tick(self):
        self._intro_job = None
        step = getattr(self, "_intro_step", None)
        if step is None:
            return
        step += 1
        self._intro_step = None if step > 8 else step
        self._draw_hub()

    def _hub_card(self, name, x, y, w, h, r, normal, hover, press=None,
                  shadow=None, shadow_dy=3, shadow_blur=10, shadow_alpha=110,
                  outline_w=1.0, tags=()):
        """登记并绘制一张抗锯齿圆角卡片；name 同时作为可交互标签。"""
        fill, outline = normal
        photo, pad = aa_card_photo(w, h, r, fill, outline, outline_w=outline_w,
                                   shadow=shadow, shadow_dy=shadow_dy,
                                   shadow_blur=shadow_blur,
                                   shadow_alpha=shadow_alpha)
        self._hub_style[name] = {
            "w": w, "h": h, "r": r, "normal": (fill, outline),
            "hover": hover, "press": press or hover, "outline_w": outline_w,
            "shadow": shadow, "shadow_dy": shadow_dy,
            "shadow_blur": shadow_blur, "shadow_alpha": shadow_alpha,
            "text": [],
        }
        self._hub_photo[name] = photo
        self.hub.create_image(x - pad, y - pad, image=photo, anchor="nw",
                              tags=tuple(tags) + (name + "_bg", name))

    def _hub_photo_for(self, name, fill, outline):
        st = self._hub_style[name]
        photo, _ = aa_card_photo(st["w"], st["h"], st["r"], fill, outline,
                                 outline_w=st["outline_w"],
                                 shadow=st["shadow"], shadow_dy=st["shadow_dy"],
                                 shadow_blur=st["shadow_blur"],
                                 shadow_alpha=st["shadow_alpha"])
        self._hub_photo[name] = photo
        return photo

    def _hub_paint(self, name, fill, outline, hot=None):
        """把卡片切到指定颜色；hot 为 0..1 的悬停程度，用于文字颜色插值。"""
        c = self.hub
        try:
            c.itemconfigure(name + "_bg",
                            image=self._hub_photo_for(name, fill, outline))
        except Exception:
            pass
        st = getattr(self, "_hub_style", {}).get(name)
        if st is None or hot is None:
            return
        for item, nfg, hfg in st["text"]:
            try:
                c.itemconfigure(item, fill=IconButton._mix(nfg, hfg, hot))
            except Exception:
                pass

    def _hub_anim(self, name, hovered, step=0):
        """悬停/离开的颜色缓动（约 150ms，ease-out cubic）。"""
        st = getattr(self, "_hub_style", {}).get(name)
        if st is None:
            return
        try:
            if not self.hub.winfo_exists():
                return
        except Exception:
            return
        steps = 9
        if step == 0:
            cur = getattr(self, "_hub_cur", {}).get(name)
            if cur is None:
                cur = {"fill": st["normal"][0], "outline": st["normal"][1]}
            self._hub_from[name] = dict(cur)
        a = self._hub_from.get(name)
        if a is None:
            return
        target = st["hover"] if hovered else st["normal"]
        t = min(1.0, step / float(steps))
        e = 1 - (1 - t) ** 3
        fill = IconButton._mix(a["fill"], target[0], e)
        outline = IconButton._mix(a["outline"], target[1], e)
        self._hub_paint(name, fill, outline, e if hovered else 1.0 - e)
        if step < steps:
            self._hub_cur[name] = {"fill": fill, "outline": outline}
            self._hub_jobs[name] = self.root.after(
                16, lambda: self._hub_anim(name, hovered, step + 1))
        else:
            self._hub_cur[name] = {"fill": target[0], "outline": target[1]}

    def _hub_wire_glow(self, st, hovered):
        wire = st.get("wire")
        if not wire:
            return
        try:
            # Keep item geometry stable while the pointer is over a wire.
            # Changing line width here can make Canvas re-hit-test the pointer
            # and fire Enter/Leave in a loop, freezing the UI.
            self.hub.itemconfigure(
                wire, fill=st["wire_color"] if hovered else st["wire_dim"])
            self.hub.itemconfigure(
                st["wire_dots"],
                outline=st["wire_color"] if hovered else st["wire_dim"])
        except Exception:
            pass

    def _hub_hover_to(self, name, hovered):
        st = getattr(self, "_hub_style", {}).get(name)
        if st is None:
            return
        if hovered:
            if name in self._hub_hovering:
                return
            self._hub_hovering.add(name)
        else:
            if name not in self._hub_hovering:
                return
            self._hub_hovering.discard(name)
        if name in self._hub_pressed:
            return
        old = self._hub_jobs.get(name)
        if old is not None:
            try:
                self.root.after_cancel(old)
            except Exception:
                pass
        self._hub_anim(name, hovered, 0)
        self._hub_wire_glow(st, hovered)

    def _hub_press(self, name):
        st = getattr(self, "_hub_style", {}).get(name)
        if st is None:
            return
        self._hub_pressed.add(name)
        old = self._hub_jobs.get(name)
        if old is not None:
            try:
                self.root.after_cancel(old)
            except Exception:
                pass
        pf, po = st["press"]
        self._hub_paint(name, pf, po, 1.0)
        self._hub_cur[name] = {"fill": pf, "outline": po}

    def _hub_release(self, name):
        if name not in getattr(self, "_hub_pressed", set()):
            return
        self._hub_pressed.discard(name)
        if name not in getattr(self, "_hub_style", {}):
            return
        try:
            if not self.hub.winfo_exists():
                return
        except Exception:
            return
        self._hub_anim(name, name in self._hub_hovering, 0)

    def _hub_bind(self, name, command):
        c = self.hub
        self._hub_commands[name] = command

        def on_press(_e):
            self.hub.focus_set()
            self._kb_focus = name
            self._hub_press(name)
            self.root.after(140, lambda: self._hub_release(name))
            command()

        def on_enter(e):
            self._hub_hover_to(name, True)
            c.configure(cursor="hand2")
            self._hub_tip_schedule(name, e.x_root, e.y_root)

        def on_leave(_e):
            self._hub_hover_to(name, False)
            c.configure(cursor="arrow")
            self._hub_tip_cancel_hide()

        c.tag_bind(name, "<ButtonPress-1>", on_press)
        c.tag_bind(name, "<ButtonRelease-1>", lambda e: self._hub_release(name))
        c.tag_bind(name, "<Enter>", on_enter)
        c.tag_bind(name, "<Leave>", on_leave)

    def _hub_icon(self, c, kind, cx, cy, p, color, tags=()):
        """细线小图标（16px 网格，随 p 缩放）。"""
        w = max(1.0, 1.5 * p)
        if kind == "blueprint":
            c.create_rectangle(cx - 7 * p, cy - 7 * p, cx - 1.5 * p,
                               cy - 1.5 * p, outline=color, width=w, tags=tags)
            c.create_rectangle(cx + 1.5 * p, cy - 7 * p, cx + 7 * p,
                               cy - 1.5 * p, outline=color, width=w, tags=tags)
            c.create_rectangle(cx - 7 * p, cy + 1.5 * p, cx + 7 * p,
                               cy + 7 * p, outline=color, width=w, tags=tags)
        elif kind == "folder":
            pts = [cx - 7 * p, cy + 6 * p, cx - 7 * p, cy - 5 * p,
                   cx - 2.5 * p, cy - 5 * p, cx - 0.5 * p, cy - 2.5 * p,
                   cx + 7 * p, cy - 2.5 * p, cx + 7 * p, cy + 6 * p]
            c.create_polygon(pts, fill="", outline=color, width=w,
                             joinstyle="round", tags=tags)
        elif kind == "export":
            c.create_line(cx - 6 * p, cy + 0.5 * p, cx - 6 * p, cy + 6 * p,
                          cx + 6 * p, cy + 6 * p, cx + 6 * p, cy + 0.5 * p,
                          fill=color, width=w, joinstyle="round",
                          capstyle="round", tags=tags)
            c.create_line(cx, cy + 2.5 * p, cx, cy - 6 * p, fill=color,
                          width=w, capstyle="round", tags=tags)
            c.create_line(cx - 3.5 * p, cy - 2.5 * p, cx, cy - 6 * p,
                          cx + 3.5 * p, cy - 2.5 * p, fill=color, width=w,
                          capstyle="round", joinstyle="round", tags=tags)

    def _draw_hub(self, _event=None):
        self._layout_job = None
        c = self.hub
        try:
            if not c.winfo_exists():
                return
        except Exception:
            return
        W = c.winfo_width()
        H = c.winfo_height()
        if W < 200 or H < 160:
            return
        # 取消进行中的悬停动画，重置交互状态
        for job in list(getattr(self, "_hub_jobs", {}).values()):
            try:
                self.root.after_cancel(job)
            except Exception:
                pass
        self._hub_jobs = {}
        self._hub_cur = {}
        self._hub_from = {}
        self._hub_style = {}
        self._hub_photo = {}
        self._hub_pressed = set()
        self._hub_hovering = set()
        self._hub_tip_cancel_hide()
        c.delete("all")

        # 入场：内容整体从下方 10px 轻缓落位（只做一次）
        oy = 0
        step = getattr(self, "_intro_step", None)
        if step is not None:
            if self._fullscreen:
                self._intro_step = None
            else:
                t = min(1.0, step / 8.0)
                ease = 1 - (1 - t) ** 3
                oy = int(round((1 - ease) * 10))
                if step < 8:
                    self._intro_job = self.root.after(16, self._intro_tick)

        T = self.T
        M = IconButton._mix
        ACCENT = T("ACCENT")
        ACCENT_H = T("ACCENT_HOVER")
        ACCENT_FG = T("ACCENT_FG")
        CARD = T("CARD")
        BORDER = T("BORDER")
        FG = T("FG")
        MUTED = T("MUTED")
        HOVER = T("HOVER")
        BG = T("BG")
        BG2 = T("BG2")
        SHADOW = T("SHADOW")
        SRC_HOVER = M(CARD, HOVER, 0.55)
        SRC_EDGE = M(ACCENT, BORDER, 0.45)
        TOOL_HOVER = M(CARD, HOVER, 0.7)
        TOOL_EDGE = M(ACCENT, BORDER, 0.4)
        CARD_HOVER = M(CARD, HOVER, 0.5)
        RUN_PRESS = M(ACCENT_H, "#000000", 0.18)

        # ---- 顶部：三步引导（窗口标题栏已显示软件名，不在内容区重复大标题）----
        hx = 44
        c.create_line(hx, 27, hx, 51, fill=ACCENT, width=3, capstyle="round")
        tx = hx + 14
        flow_ok = bool(self.workflow_var.get())
        step_no = 0 if not self.source_path else (1 if not flow_ok else 2)
        steps = [("① 选皮肤", bool(self.source_path)),
                 ("② 选流程", flow_ok), ("③ 启动流程", False)]
        sx = tx
        for i, (label, done) in enumerate(steps):
            fill = ACCENT if i == step_no else (FG if done else MUTED)
            weight = "bold" if i == step_no else "normal"
            c.create_text(sx, 45, text=label, anchor="w", fill=fill,
                          font=self.F(9, weight))
            sx += self._measure(label, "f9") + 14
            if i < 2:
                c.create_text(sx, 45, text="→", anchor="w", fill=BORDER,
                              font=self.F(9))
                sx += 16
        c.create_text(tx, 68, text=APP_SUB, anchor="w", fill=MUTED,
                      font=self.F(8))

        # 右上：关于 / 教学文档 / 设置（静默文字，悬停浮出纸面）
        pills = [("tool_about", "关于", self.open_about),
                 ("tool_doc", "使用教程", self.open_tutorial),
                 ("tool_set", "设置", lambda: open_settings_window(self))]
        right = W - 44
        for name, label, command in reversed(pills):
            pw = self._measure(label, "f9") + 30
            x = right - pw
            y = 26
            self._hub_card(name, x, y, pw, 30, 15, (BG, BG), (CARD, BORDER))
            tid = c.create_text(x + pw / 2, y + 15, text=label, fill=MUTED,
                                font=self.F(9), tags=(name,))
            self._hub_style[name]["text"].append((tid, MUTED, FG))
            self._hub_bind(name, command)
            right = x - 2

        # 分隔线
        c.create_line(44, 90, W - 44, 90, fill=BORDER)

        # 内容布局：全屏时等比放大，避免中间一小块
        S = 1.0
        if self._fullscreen:
            S = max(1.0, min(1.8, (W - 120) / 744.0, (H - 160) / 250.0))
        p = S

        def FS(n, weight="normal"):
            return self.F(max(8, int(round(n * p))), weight)

        left_w = 336 * p
        flow_w = 336 * p
        gap = 72 * p
        content_w = left_w + gap + flow_w
        x0 = max(44, (W - content_w) / 2)
        left_x = x0
        flow_x = x0 + left_w + gap
        content_h = 232 * p
        top = max(96, 90 + (H - 90 - content_h) / 2) + oy

        src_y = top
        src_h = 104 * p
        edit_y = top + 116 * p
        run_y = top + 180 * p
        action_h = 52 * p
        flow_y = top + 58 * p
        flow_h = 122 * p
        tools_y = flow_y + flow_h + 12 * p
        tools_h = 40 * p

        # ---- 源文件 ----
        name, hint = self._source_texts()
        self._hub_card("src", left_x, src_y, left_w, src_h, 14 * p,
                       (CARD, BORDER), (SRC_HOVER, SRC_EDGE),
                       shadow=SHADOW, shadow_alpha=100)
        c.create_text(left_x + 20 * p, src_y + 25 * p, text="源文件",
                      anchor="w", fill=ACCENT, font=FS(9, "bold"),
                      tags=("src",))
        c.create_text(left_x + left_w - 20 * p, src_y + 25 * p,
                      text="主界面优先", anchor="e", fill=MUTED,
                      font=FS(8), tags=("src",))
        c.create_text(left_x + 20 * p, src_y + 53 * p, text=name, anchor="w",
                      fill=FG if self.source_path else MUTED,
                      font=FS(11, "bold"), tags=("src",))
        c.create_text(left_x + 20 * p, src_y + 76 * p, text=hint, anchor="w",
                      fill=MUTED, font=FS(8), tags=("src",))

        btn_w, btn_h = 64 * p, 30 * p
        bx = left_x + left_w - 20 * p - btn_w
        by = src_y + 49 * p
        self._hub_card("pick", bx, by, btn_w, btn_h, 15 * p,
                       (BG2, BORDER), (ACCENT, ACCENT),
                       press=(ACCENT_H, ACCENT_H))
        pid = c.create_text(bx + btn_w / 2, by + btn_h / 2,
                            text="更换…" if self.source_path else "选择…",
                            fill=ACCENT, font=FS(9), tags=("pick",))
        self._hub_style["pick"]["text"].append((pid, ACCENT, ACCENT_FG))
        self._hub_bind("pick", self.pick_source)
        self._hub_bind("src", self.pick_source)

        if self.source_path is not None:
            try:
                im = load_rgba(str(self.source_path))
                im.thumbnail((48, 48), Image.LANCZOS)
                ck = CHECKER_PRESETS.get(self.settings.get("theme", "light"),
                                         ("#EBE5D9", "#DFD8C9"))
                chk = make_checker(48, 48, ck[0], ck[1], cell=6)
                chk.paste(im, ((48 - im.width) // 2, (48 - im.height) // 2),
                          im)
                self._src_thumb = ImageTk.PhotoImage(chk)
                c.create_image(bx - 12 * p - 48 * p, src_y + 40 * p,
                               image=self._src_thumb, anchor="nw",
                               tags=("src",))
            except Exception:
                pass

        # ---- 编辑流程 ----
        self._hub_card("edit", left_x, edit_y, left_w, action_h, 12 * p,
                       (CARD, BORDER), (CARD_HOVER, SRC_EDGE),
                       shadow=SHADOW, shadow_alpha=90)
        ix, iy = left_x + 28 * p, edit_y + action_h / 2
        rr = 3.2 * p
        c.create_oval(ix - rr, iy - 6 * p - rr, ix + rr, iy - 6 * p + rr,
                      outline=ACCENT, width=1.6 * p, tags=("edit",))
        c.create_oval(ix + 8 * p - rr, iy + 6 * p - rr, ix + 8 * p + rr,
                      iy + 6 * p + rr, outline=ACCENT, width=1.6 * p,
                      tags=("edit",))
        c.create_line(ix, iy - 6 * p, ix, iy - 0.5 * p, ix + 8 * p,
                      iy + 0.5 * p, ix + 8 * p, iy + 6 * p, smooth=True,
                      width=1.6 * p, fill=ACCENT, tags=("edit",))
        c.create_text(left_x + 50 * p, edit_y + action_h / 2, text="编辑流程",
                      anchor="w", fill=FG, font=FS(10, "bold"),
                      tags=("edit",))
        c.create_text(left_x + left_w - 20 * p, edit_y + action_h / 2,
                      text="改节点和连线", anchor="e", fill=MUTED,
                      font=FS(8), tags=("edit",))
        self._hub_bind("edit", self.open_flow_editor)

        # ---- 启动流程（主按钮） ----
        self._hub_card("run", left_x, run_y, left_w, action_h, 12 * p,
                       (ACCENT, ACCENT), (ACCENT_H, ACCENT_H),
                       press=(RUN_PRESS, RUN_PRESS),
                       shadow=SHADOW, shadow_dy=4, shadow_alpha=125)
        px, py = left_x + 29 * p, run_y + action_h / 2
        s = 5.2 * p
        c.create_polygon(px - s * 0.7, py - s, px - s * 0.7, py + s,
                         px + s, py, fill=ACCENT_FG, outline=ACCENT_FG,
                         tags=("run",))
        c.create_text(left_x + 50 * p, run_y + action_h / 2, text="启动流程",
                      anchor="w", fill=ACCENT_FG, font=FS(10, "bold"),
                      tags=("run",))
        c.create_text(left_x + left_w - 20 * p, run_y + action_h / 2,
                      text="用当前源文件跑一遍", anchor="e",
                      fill=M(ACCENT_FG, ACCENT, 0.32), font=FS(8),
                      tags=("run",))
        self._hub_bind("run", self.run_selected_flow)

        # ---- 流程卡片 ----
        self._hub_card("flow", flow_x, flow_y, flow_w, flow_h, 14 * p,
                       (CARD, BORDER), (CARD, BORDER),
                       shadow=SHADOW, shadow_alpha=100)
        c.create_text(flow_x + 20 * p, flow_y + 25 * p, text="流程",
                      anchor="w", fill=ACCENT, font=FS(9, "bold"))
        builtin = is_builtin_flow(self.workflow_var.get())
        c.create_text(flow_x + flow_w - 20 * p, flow_y + 25 * p,
                      text="★ 自带流程" if builtin else "选择要跑哪条",
                      anchor="e", fill=ACCENT if builtin else MUTED,
                      font=FS(8, "bold" if builtin else "normal"))
        combo_y = flow_y + 42 * p
        combo_w = flow_w - 40 * p - 44 * p
        c.create_window(flow_x + 20 * p, combo_y, window=self.flow_combo,
                        anchor="nw", width=combo_w, height=32 * p)
        plus_x = flow_x + flow_w - 20 * p - 16 * p
        plus_y = combo_y + 16 * p
        self._hub_card("plus", plus_x - 16 * p, plus_y - 16 * p, 32 * p,
                       32 * p, 16 * p, (BG2, BORDER), (ACCENT, ACCENT),
                       press=(ACCENT_H, ACCENT_H))
        g = 5.5 * p
        l1 = c.create_line(plus_x - g, plus_y, plus_x + g, plus_y, fill=FG,
                           width=1.8 * p, capstyle="round", tags=("plus",))
        l2 = c.create_line(plus_x, plus_y - g, plus_x, plus_y + g, fill=FG,
                           width=1.8 * p, capstyle="round", tags=("plus",))
        self._hub_style["plus"]["text"].extend([(l1, FG, ACCENT_FG),
                                                (l2, FG, ACCENT_FG)])
        self._hub_bind("plus", self.new_workflow)
        c.create_text(flow_x + 20 * p, flow_y + 98 * p,
                      text=self._fit(self.flow_hint_var.get(),
                                     flow_w - 40 * p, "f8"),
                      anchor="w", fill=MUTED, font=FS(8))

        # ---- 工具行：蓝图编辑器 / 资源管理器 / 导出 ----
        gap2 = 8 * p
        bw = (flow_w - gap2 * 2) / 3
        tools = (("tool_bp", "蓝图编辑器", self.open_blueprint_editor,
                  "blueprint"),
                 ("tool_am", "资源管理器", self.open_asset_manager, "folder"),
                 ("tool_export", "导出", self.open_export_package, "export"))
        for i, (name, label, command, icon) in enumerate(tools):
            tbx = flow_x + i * (bw + gap2)
            self._hub_card(name, tbx, tools_y, bw, tools_h, 12 * p,
                           (CARD, BORDER), (TOOL_HOVER, TOOL_EDGE),
                           shadow=SHADOW, shadow_alpha=80)
            tw = self._measure(label, "f9") * p
            gx = tbx + (bw - (16 * p + 6 * p + tw)) / 2
            self._hub_icon(c, icon, gx + 8 * p, tools_y + tools_h / 2, p,
                           MUTED, tags=(name,))
            c.create_text(gx + 22 * p, tools_y + tools_h / 2, text=label,
                          anchor="w", fill=FG, font=FS(9), tags=(name,))
            self._hub_bind(name, command)

        # ---- 曲线：源文件 / 编辑 / 启动 → 流程 ----
        wires = (("src", left_x + left_w + 2 * p, src_y + 54 * p,
                  flow_y + 34 * p, T("PORT_IMG")),
                 ("edit", left_x + left_w + 2 * p, edit_y + action_h / 2,
                  flow_y + 62 * p, T("PORT_TXT")),
                 ("run", left_x + left_w + 2 * p, run_y + action_h / 2,
                  flow_y + 90 * p, T("OK")))
        for name, x1, y1, y2, color in wires:
            x2 = flow_x - 2 * p
            dim = M(color, BG, 0.45)
            wtag = "wire_" + name
            c.create_line(*curve_points(x1, y1, x2, y2), smooth=True,
                          width=1.6 * p, fill=dim, tags=(wtag,))
            rr = 3.2 * p
            c.create_oval(x1 - rr, y1 - rr, x1 + rr, y1 + rr, fill=BG,
                          outline=dim, width=1.6 * p, tags=(wtag + "_dot",))
            c.create_oval(x2 - rr, y2 - rr, x2 + rr, y2 + rr, fill=BG,
                          outline=dim, width=1.6 * p, tags=(wtag + "_dot",))
            st = self._hub_style.get(name)
            if st is not None:
                st["wire"] = wtag
                st["wire_dots"] = wtag + "_dot"
                st["wire_w"] = 1.6 * p
                st["wire_color"] = color
                st["wire_dim"] = dim
        if getattr(self, "_kb_focus", None) in self._hub_commands:
            self.root.after_idle(self._reapply_kb_focus)

    def _reapply_kb_focus(self):
        name = getattr(self, "_kb_focus", None)
        if name in getattr(self, "_hub_style", {}):
            self._hub_hover_to(name, True)

    def _source_texts(self):
        if self.source_path is None:
            return (self._fit("未选择皮肤", 220, "f11b"),
                    self._fit("选一个皮肤 PNG，或直接用流程里的源文件节点",
                              220, "f8"))
        return (self._fit(self.source_path.name, 176, "f11b"),
                self._fit("点击卡片或右侧按钮更换源文件", 176, "f8"))

    # ---------- 源文件 ----------
    def load_source_path(self, path, notify=True):
        """把一张本地图片设为源文件（用于文件选择和拖放共用）。"""
        try:
            load_rgba(path)
        except Exception as exc:
            messagebox.showerror("打不开", f"这个文件读不了：\n{exc}",
                                 parent=self.root)
            return False
        self.source_path = Path(path)
        self.settings["last_source"] = str(path)
        self._update_source_label()
        self._save_settings()
        self._draw_hub()
        if notify:
            self.toast(f"已导入源文件：{Path(path).name}")
        return True

    def pick_source(self):
        path = filedialog.askopenfilename(
            title="选择 Minecraft 皮肤",
            filetypes=[("PNG 图片", "*.png"), ("所有文件", "*.*")],
            parent=self.root)
        if not path:
            return
        return self.load_source_path(path)

    def _update_source_label(self):
        if self.source_path is None:
            self.source_var.set("未选择皮肤")
        else:
            self.source_var.set(self.source_path.name)

    # ---------- 流程列表 ----------
    def refresh_workflow_list(self):
        names = list_workflows()
        try:
            self.flow_combo["values"] = names
        except Exception:
            return
        current = self.workflow_var.get()
        if current not in names:
            preferred = self.settings.get("last_flow", "")
            if preferred in names:
                current = preferred
            else:
                current = names[0] if names else ""
            self.workflow_var.set(current)
        self._update_flow_hint()
        if hasattr(self, "hub") and self.hub.winfo_exists():
            self._draw_hub()

    def _update_flow_hint(self):
        name = self.workflow_var.get()
        if not name:
            self.flow_hint_var.set("还没有流程，点“编辑流程”新建")
            return
        wf = load_workflow(name)
        count = len(wf.nodes) if wf is not None else 0
        mark = "★ 自带流程 · " if is_builtin_flow(name) else ""
        self.flow_hint_var.set(f"{mark}{count} 个节点 · {name}.json")

    def _on_flow_selected(self, _event=None):
        self.settings["last_flow"] = self.workflow_var.get()
        self._save_settings()
        self._update_flow_hint()
        self._draw_hub()

    # ---------- 打开编辑器 ----------
    def open_flow_editor(self, focus_node=None, highlight_failed=False):
        name = self.workflow_var.get()
        if not name:
            self.new_workflow()
            return
        editor = FlowEditor(self, name, focus_node=focus_node,
                            highlight_failed=highlight_failed)
        self.wait_window(editor)
        self.refresh_workflow_list()
        self._update_flow_hint()
        self._draw_hub()

    def new_workflow(self):
        name = simpledialog.askstring("新建流程", "流程名称：", parent=self.root)
        if not name:
            return
        name = sanitize_name(name)
        if not name:
            return
        if (WORKFLOWS_DIR / f"{name}.json").exists():
            messagebox.showwarning("已存在", f"流程 {name} 已经存在。",
                                   parent=self.root)
            return
        bp_name = BP_REPO.ensure_default()
        wf = make_default_workflow(name, bp_name)
        try:
            save_workflow(wf)
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc), parent=self.root)
            return
        self.refresh_workflow_list()
        self.workflow_var.set(name)
        self.settings["last_flow"] = name
        self._save_settings()
        editor = FlowEditor(self, name)
        self.wait_window(editor)
        self.refresh_workflow_list()

    def _show_flow_start_error(self, title, message):
        class _DummyRunner:
            def __init__(self):
                self.ctx = {}
                self.progress = None
            def stop(self):
                pass
        runner = _DummyRunner()
        progress = ProgressWindow(self, runner, [],
                                  self.workflow_var.get() or "流程")
        runner.progress = progress
        progress.show_error(title, message)

    def run_selected_flow(self):
        if self._running:
            return
        name = self.workflow_var.get()
        if not name:
            self._show_flow_start_error(
                "还没有流程", "先点“编辑流程”新建一个。")
            return
        wf = load_workflow(name)
        if wf is None:
            self._show_flow_start_error("读取失败", f"打不开流程：{name}")
            return
        self._running = True
        runner = None
        ok = False
        try:
            runner = FlowRunner(self, wf, self.root,
                                main_source=self.source_path, status=self.toast)
            ok = runner.run()
        except Exception as exc:
            traceback.print_exc()
            if runner is not None:
                try:
                    runner._show_progress_error("执行失败", str(exc))
                except Exception:
                    traceback.print_exc()
        finally:
            self._running = False
        if ok:
            if runner.skipped_nodes:
                self.toast(f"完成（跳过 {runner.skipped_nodes} 个没连线的节点）")
            elif runner.exported:
                self.toast(f"完成：导出 {len(runner.exported)} 张")
            else:
                self.toast("完成：流程执行完了")
            if getattr(runner, "run_log", None):
                self.status_var.set("完成 · " + " | ".join(runner.run_log[-2:]))
        else:
            self.toast("流程已中止")
            fid = getattr(runner, "failed_node_id", None) if runner is not None else None
            if fid is not None:
                self.root.after(250, lambda: self.open_flow_editor(
                    focus_node=fid, highlight_failed=True))

    def open_about(self):
        T = self.T
        win = tk.Toplevel(self.root)
        win.title(f"关于 {APP_NAME}")
        win.configure(bg=T("BG"))
        center_window(win, 540, 480)
        win.transient(self.root)
        win.resizable(False, False)

        head = tk.Frame(win, bg=T("BG"))
        head.pack(fill="x", padx=30, pady=(26, 0))
        tk.Label(head, text=APP_NAME, bg=T("BG"), fg=T("FG"),
                 font=self.F(26, "bold")).pack(side="left")
        tk.Label(head, text=f"v{APP_VERSION}", bg=T("BG"), fg=T("MUTED"),
                 font=self.F(9)).pack(side="left", padx=(10, 0), pady=(10, 0))
        tk.Label(win, text="图纸工坊", bg=T("BG"), fg=T("ACCENT"),
                 font=self.F(11, "bold"), anchor="w").pack(
                     fill="x", padx=30, pady=(2, 0))
        tk.Label(win, text="Blueprint Layout & Usage Engine",
                 bg=T("BG"), fg=T("MUTED"), font=self.F(9),
                 anchor="w").pack(fill="x", padx=30)

        card = tk.Frame(win, bg=T("CARD"), highlightthickness=1,
                        highlightbackground=T("BORDER"))
        card.pack(fill="x", padx=30, pady=18)
        rows = [
            ("版本", APP_VERSION),
        ]
        for i, (key, value) in enumerate(rows):
            row = tk.Frame(card, bg=T("CARD"))
            top = 12 if i == 0 else 6
            bottom = 12 if i == len(rows) - 1 else 0
            row.pack(fill="x", padx=16, pady=(top, bottom))
            tk.Label(row, text=key, bg=T("CARD"), fg=T("MUTED"),
                     font=self.F(9), width=10, anchor="w").pack(side="left")
            tk.Label(row, text=value, bg=T("CARD"), fg=T("FG"),
                     font=self.F(9), anchor="w", justify="left",
                     wraplength=350).pack(side="left")

        tk.Label(win, text="免费使用。",
                 bg=T("BG"), fg=T("MUTED"), font=self.F(8)).pack()

        row = tk.Frame(win, bg=T("BG"))
        row.pack(side="bottom", fill="x", padx=30, pady=20)

        ttk.Button(row, text="关闭", command=win.destroy).pack(side="right")

    def open_tutorial(self):
        T = self.T
        win = tk.Toplevel(self.root)
        win.title(f"使用教程 — {APP_NAME} {APP_VERSION}")
        win.configure(bg=T("BG"))
        center_window(win, 940, 720)
        win.transient(self.root)

        head = tk.Frame(win, bg=T("BG"))
        head.pack(fill="x", padx=24, pady=(18, 8))
        tk.Label(head, text="使用教程", bg=T("BG"), fg=T("FG"),
                 font=self.F(18, "bold")).pack(side="left")
        tk.Label(head, text=f"{APP_NAME} {APP_VERSION}", bg=T("BG"),
                 fg=T("MUTED"), font=self.F(9)).pack(side="left",
                                                     padx=(10, 0))
        ttk.Button(head, text="关闭", command=win.destroy).pack(side="right")

        body = tk.Frame(win, bg=T("BG"))
        body.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        scroll = SlimScrollbar(body, command=lambda *a: None,
                               bg=T("BG"), thumb=T("BORDER"),
                               hover=T("ACCENT"))
        scroll.pack(side="right", fill="y")
        text = tk.Text(body, bg=T("CARD"), fg=T("FG"), relief="flat",
                       wrap="word", padx=26, pady=18, bd=0,
                       highlightthickness=1, highlightbackground=T("BORDER"),
                       font=self.F(10), yscrollcommand=scroll.set)
        text.pack(side="left", fill="both", expand=True)
        scroll.command = text.yview

        text.tag_configure("h1", font=self.F(17, "bold"),
                           foreground=T("ACCENT"), spacing1=18, spacing3=8)
        text.tag_configure("h2", font=self.F(12, "bold"),
                           foreground=T("FG"), spacing1=16, spacing3=4)
        text.tag_configure("body", font=self.F(10), spacing3=5,
                           lmargin1=4, lmargin2=4)
        text.tag_configure("bullet", font=self.F(10), spacing3=3,
                           lmargin1=18, lmargin2=32)
        text.tag_configure("mono", font=("Consolas", 9),
                           background=T("BG2"), lmargin1=18, lmargin2=18,
                           spacing1=4, spacing3=10)
        text.tag_configure("note", font=self.F(9), foreground=T("MUTED"),
                           spacing3=4, lmargin1=4, lmargin2=4)

        self._fill_tutorial(text)
        text.configure(state="disabled")
        text.see("1.0")

    def _fill_tutorial(self, text):
        def h1(s):
            text.insert("end", s + "\n", ("h1",))

        def h2(s):
            text.insert("end", s + "\n", ("h2",))

        def p(s):
            text.insert("end", s + "\n", ("body",))

        def b(s):
            text.insert("end", "- " + s + "\n", ("bullet",))

        def mono(s):
            text.insert("end", s.strip("\n") + "\n", ("mono",))

        def note(s):
            text.insert("end", s + "\n", ("note",))

        h1("先跑一遍")
        p("主界面点「源文件」右边的「选择…」，选一张皮肤 PNG。")
        p("流程下拉先选自带的两条之一：头套有白边无眨眼，或者头套有白边有眨眼。名字带「暂未完成」的先别用。")
        p("点「启动流程」。跑完在进度窗里点「打开文件夹」，默认输出在 程序目录/导出/。")
        note(f"BLUE {APP_VERSION} · 图纸工坊。图纸负责怎么拼，流程负责这次怎么处理。")

        h1("主界面")
        b("源文件：选皮肤 PNG。这里选过之后，流程里的「源文件」节点可以留空。")
        b("编辑流程：打开节点图。启动流程：按当前流程执行。")
        b("流程下拉右边的 +：新建流程。自带流程排前面，会标「内置流程」。")
        b("流程卡片下面是蓝图编辑器、资源管理器、导出。")
        b("右上角：关于 / 使用教程 / 设置。主题有深色、浅色、暖沙、森林、樱粉。")
        b("捆绑包 / 整合包的文件夹或 zip 可以拖进主窗口，先预览再确认导入。")
        b("皮肤图片也可以直接拖进主窗口设为源文件；更新 zip 拖进来会先确认，再替换程序并保留流程、蓝图和设置。")
        b("主界面按 Tab 依次选中按钮，Enter 打开；Ctrl+O 选源文件，Ctrl+E 流程编辑器，Ctrl+B 蓝图编辑器，Ctrl+M 资源管理器，F5 启动流程。")
        b("顶部三步：选皮肤 → 选流程 → 启动流程。当前该做哪一步会亮着。")

        h1("流程编辑器")
        p("只有从起点能连到的节点会执行。画布外没连上的节点不弹窗，不写文件，也不进进度。")
        h2("操作")
        b("中键拖动：平移画布；滚轮：缩放。")
        b("左键拖节点：移动；框选空白：多选。Ctrl+左键 加减选；Delete 删除所选。")
        b("右键空白：添加节点 / 自动对齐；右键节点：跳过、删除、编辑进度步骤。")
        b("Alt+左键点端口圆点：删除那条线。Ctrl+S：保存。")
        b("Ctrl+Z 撤销，Ctrl+Y 重做；R 自动对齐。悬停节点会显示该节点的术语提示。")
        b("顶部菜单：文件 / 编辑 / 视图 / 帮助。鼠标停在菜单名上展开，移开收起。")
        b("删除节点前会确认；误删可以用 Ctrl+Z 恢复。删除后相关连线也一起删掉。")
        h2("节点")
        mono("""源文件     读整张皮肤 PNG
暂停       停下来问文字；有图时导出到临时文件夹，改完再继续
蓝图       每个有效 Result 一个图片输出，另有一个图组输出
Make 合并  多个图像 / 图组合成一个组
Break 拆分 图组拆成多张图，输出口自动跟着上游
自动裁白   裁掉四边导出背景色；全背景 → delete_me 红 X
增加边缘   四周加导出背景色，可调厚度
自动装箱   把被背景色隔开的元素重新摆紧；不旋转、不合并多张
放大       整数倍放大像素
重命名     按模板改名；Text 只取本节点自己的输入
判断       按表达式走 if / else，只执行选中的分支
导出       按文件夹名和图片自己的名字写 PNG""")
        p("自动裁白 / 增加边缘 / 自动装箱用的是「设置 → 导出背景」里的颜色，不只是白色。自动装箱装不下或没变好时保持原图，不会硬挤。")
        p("普通节点勾「跳过」会原样传下去；Make / Break 是结构节点，跳过也仍会执行。")
        h2("进度圆点")
        b("节点右上角圆点：实心 = 进入进度窗，空心 = 不进入。左键切换，右键编辑标题 / 内容。")
        b("只有连在线上、实际执行、并且标记了的节点才显示。")
        h2("Make / Break")
        b("Make 设置输入数量（1~16），节点上会长出对应输入口；没接的输入跳过，不会自动拿源文件顶。")
        b("Break 的输出数自动算：蓝图看 Result 数，Make 看实际连上的输入数，单张图就是 1。最多 64 个输出。")
        b("典型用法：Make 合并 Result 后导出；或者蓝图图组接 Break，拆开后分别改名 / 放大 / 导出。")
        h2("判断")
        b("左边可以接图像（可选）和多个 Text，右边 if / else 两个输出。条件成立走 if。")
        b("蓝图、重命名、导出、判断右边有「Text 输入」，点「＋ 添加 Text」增加输入口，再给输入口改名。")
        b("例如 text1 改叫「人物」，条件里就写 {人物}。支持 = != < > <= >=、and / or / not 和括号。")
        mono("""{Text}=2
({Text}={"2"}) or ({Text}={"3"})
({Text}<{"6"}) and ({Text}>{"3"})""")
        b("字符串可以用英文或中文引号。条件出错会提示是表达式哪里有问题。")
        h2("导出")
        b("导出节点的字符输入是文件夹名。没接字符时是 导出/<皮肤名>/，接了 12 就是 导出/12/。")
        b("图片名默认用图自己的名字（蓝图 Result 的命名）。导出节点里的「命名模式」留空就行。")
        b("同名默认跳过，勾「同名覆盖」才会覆盖。")

        h1("蓝图编辑器")
        p("左边是节点区：输入（示例图）→ 画布 → Result；矩形节点也能连到画布。右边是输入与选区、画布与映射。")
        h2("输入与选区")
        b("示例图只用于设计时对照，运行时不参与。在图上拖动 = 新建选区；拖动已有选区 = 移动；拖右下角 = 改大小。")
        b("右侧属性默认只显示只读摘要，例如 名称、X、Y、W、H。点一下摘要才变成输入框；失焦、回车或 Esc 回到只读。画布的名称和尺寸同理。")
        b("没有选中时，不显示这些输入框。")
        b("鼠标停在输入图上：W 开关网格，F 放大。鼠标停在画布图上：F 放大画布预览。放大后再按 F 或 Esc 返回。")
        h2("画布与图层")
        b("选中画布后可以直接改尺寸；点「添加映射」把素材贴到画布，再拖位置或填 X / Y。")
        b("映射可以旋转 0° / 90° / 180° / 270°；90 和 270 时占位宽高互换。")
        b("图层列表每行都有带拖拽手柄、位置和该映射的缩略图。列表最上面 = 最上层。")
        b("拖动图层时会有跟随鼠标的浮动标签，松手前在目标位置显示蓝色细线；松手后才插入，不会拖动时一路乱换。")
        h2("矩形")
        b("右键空白可以添加矩形节点，一个节点可以装多个矩形，有名称、宽、高、颜色。")
        b("颜色模式可分别开关填充和边缘，边缘有厚度和单独的颜色。")
        b("蒙版模式会把矩形覆盖的区域从下层抠透明，不影响上面的图层，也不用边缘。")
        h2("Result 命名")
        b("一个 Result 接一个画布。有效 Result 数量决定流程里蓝图节点的图片输出数；另外永远有一个图组输出。")
        b("公用变量：{Skin}、{Time}、{Date}、{Text}。私有变量：{L}、{W}、{Canvas}、{Name}、{Result}、{Index}。")
        p("例如 {Skin}_{Result}_{L}x{W}，或 {Text}_{L}x{W}cm。")
        b("可以用 + - * / %、括号，以及 round、int、floor、ceil、abs、str、upper、lower、max、min。")
        b("导出文件夹名只能用公用变量；L / W 这类要等某个 Result 才算得出来。")
        b("Top 菜单：文件 / 蓝图 / 编辑 / 视图 / 帮助。帮助里的「使用教程」就是这里。")
        b("Ctrl+Z 撤销，Ctrl+Y 重做；R 自动对齐节点。选区和映射删除前会确认。")
        b("悬停输入、画布、Result、矩形节点会显示术语说明。")

        h1("进度窗和暂停")
        p("运行时右下角会出现一张置顶进度卡片。默认在屏幕右下角；只有真正拖动后才记住位置，右键可以「重置到右下角」。")
        b("顶部显示流程名、当前步骤、已完成步数和百分比。进度条是缓动的。")
        b("当前步骤有呼吸圆点。成功会变绿并停留约 3 秒；失败保留；停止显示灰色「已停止」。")
        b("内容放不下时滚轮滚动整个卡片。")
        b("失败时会高亮流程里的失败节点；进度窗左下角的「定位失败节点」可以直接跳回流程编辑器。")
        b("暂停的询问就在当前任务下面：有要填的输入框、文件夹路径和打开文件夹按钮、取消和确定 / 继续。不会再单独弹暂停窗口。")
        b("有图输入的暂停会把当前图写到 临时/暂停_流程名_节点号_时间/。改完 PNG 再继续，后面的节点用改过的图。临时文件不会自动删。")
        b("错误、缺少输入、导出完成后的「打开文件夹？」也都在进度窗里显示或询问。")
        b("暂停（询问模式）的「回答」接到哪个节点，那个节点的 {Text} 才是这次回答；没接就是空。")

        h1("导入导出包")
        p("主界面的「导出」可以把一条流程（捆绑包）或多条流程（整合包）连同它们用到的蓝图打成 zip 或文件夹。")
        p("发给别人后，把文件夹或 zip 拖进主窗口即可，先看到预览再确认导入。")
        mono("""I.txt 常见写法：
{name}=包名称
{intro}=包简介
{M}=K
{V}=3.2.0""")
        b("I.txt / i.txt 都认；intro 写成 intor 也兼容。M=K 是捆绑包，M=Z 是整合包。")
        b("介绍图支持 Intor.png、Intor1.png、Intor2.png……")

        h1("文件与设置")
        b("workflows/ 放流程 JSON；blueprints/ 放蓝图 JSON 和 *_ref.png 示例图。")
        b("导出/ 默认导出位置；临时/ 暂停改图；导出的包/ 打包结果。")
        b("备份至少留下 workflows/、blueprints/ 和 skin_head_settings.json。")
        b("设置里能改主题、导出背景、导出目录、导入的包目录、导出的包目录、软件更新仓库。")
        b("导出背景会联动自动裁白、自动装箱、增加边缘和导出；修改背景色的提示卡会列出这些节点。")
        b("资源管理器支持 Ctrl+F 搜索、按名称、修改时间、大小或类型排序；拉框选择在滚动后的长文件夹里也按可见位置计算。")
        b("在线更新从 GitHub Releases 读取；只替换程序文件，不动流程、蓝图、设置、导出和临时。")

        note("更完整的变量表、节点说明和常见问题见仓库里的 WIKI.md 和使用教程.md。")

    def open_blueprint_editor(self):
        editor = BlueprintEditor(self)
        self.wait_window(editor)
        self.toast("蓝图编辑器已关闭")

    def open_asset_manager(self):
        AssetManager(self)

    def open_export_package(self):
        ExportPackageDialog(self)

    def _setup_dnd(self):
        if not HAS_DND:
            return
        try:
            for w in (self.root, getattr(self, "hub", None)):
                if w is None:
                    continue
                w.drop_target_register(DND_FILES)
                w.dnd_bind("<<DropEnter>>", self._drop_enter)
                w.dnd_bind("<<DropLeave>>", self._drop_leave)
                w.dnd_bind("<<Drop>>", self._on_drop)
        except Exception:
            pass

    def _drop_enter(self, _event=None):
        if self._drop_hide_job is not None:
            try:
                self.root.after_cancel(self._drop_hide_job)
            except Exception:
                pass
            self._drop_hide_job = None
        self._show_drop_overlay()

    def _drop_leave(self, _event=None):
        if self._drop_hide_job is not None:
            try:
                self.root.after_cancel(self._drop_hide_job)
            except Exception:
                pass
        self._drop_hide_job = self.root.after(
            70, lambda: self._hide_drop_overlay(False))

    def _grab_root_image(self):
        try:
            self.root.update_idletasks()
            self.root.lift()
            self.root.update()
            shot = ImageGrab.grab(
                window=self.root.winfo_id()).convert("RGB")
            if shot.width > 100 and shot.height > 80:
                return shot
        except Exception:
            pass
        try:
            x = self.root.winfo_rootx()
            y = self.root.winfo_rooty()
            w = self.root.winfo_width()
            h = self.root.winfo_height()
            return ImageGrab.grab(
                bbox=(x, y, x + w, y + h)).convert("RGB")
        except Exception:
            return None

    def _make_drop_scene(self, orig, w, h):
        T = self.T
        accent = T("ACCENT")
        try:
            accent = IconButton._mix(accent, "#ffffff", 0.35)
        except Exception:
            pass
        if orig is None:
            base = Image.new("RGB", (w, h), (7, 11, 20))
        else:
            base = orig.resize((w, h), Image.LANCZOS)
        base = base.filter(ImageFilter.GaussianBlur(5.0))
        veil = Image.new("RGBA", (w, h), (4, 6, 12, 150))
        scene = Image.alpha_composite(base.convert("RGBA"), veil).convert("RGB")

        # 柔光
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        rx, ry = int(w * 0.18), int(h * 0.24)
        gd.ellipse((w / 2 - rx, h / 2 - ry, w / 2 + rx, h / 2 + ry),
                   fill=accent + "30")
        glow = glow.filter(ImageFilter.GaussianBlur(70))
        scene = Image.alpha_composite(scene.convert("RGBA"), glow).convert("RGB")

        d = ImageDraw.Draw(scene)
        cx, cy = w // 2, h // 2 - 18

        try:
            f_title = ImageFont.truetype(
                "C:/Windows/Fonts/msyhbd.ttc", 30)
            f_sub = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 16)
            f_hint = ImageFont.truetype(
                "C:/Windows/Fonts/msyhbd.ttc", 14)
        except Exception:
            f_title = f_sub = f_hint = ImageFont.load_default()
        # 不再画大加号：只留一条细线、主标题和一行说明，安静一点。
        d.line((cx - 24, cy - 46, cx + 24, cy - 46),
               fill=accent, width=3)
        d.text((cx + 1, cy + 1), "松开以导入",
               font=f_title, fill=(0, 0, 0), anchor="mm")
        d.text((cx, cy), "松开以导入",
               font=f_title, fill=(247, 249, 255), anchor="mm")
        d.text((cx, cy + 38), "皮肤 PNG  ·  流程包 / 蓝图包  ·  更新包",
               font=f_sub, fill=(190, 203, 222), anchor="mm")
        d.text((cx, cy + 68), "更新前会确认；流程、蓝图和设置都会保留",
               font=f_hint, fill=accent, anchor="mm")
        return scene

    def _show_drop_overlay(self):
        if not HAS_DND:
            return
        try:
            if self._drop_overlay is None or not self._drop_overlay.winfo_exists():
                ov = tk.Canvas(self.root, bg="#0b0d12",
                               highlightthickness=0, bd=0)
                ov.drop_target_register(DND_FILES)
                ov.dnd_bind("<<DropEnter>>", self._drop_enter)
                ov.dnd_bind("<<DropLeave>>", self._drop_leave)
                ov.dnd_bind("<<Drop>>", self._on_drop)
                self._drop_overlay = ov
                self._drop_frames = None
                self._drop_visible = False
                self._drop_index = 0

            if self._drop_frames is None:
                orig = self._grab_root_image()
                w = max(200, self.root.winfo_width())
                h = max(160, self.root.winfo_height())
                if orig is not None:
                    orig = orig.resize((w, h), Image.LANCZOS)
                scene = self._make_drop_scene(orig, w, h)
                base = orig if orig is not None else Image.new(
                    "RGB", (w, h), (7, 11, 20))
                self._drop_frames = [
                    Image.blend(base, scene, i / 8.0) for i in range(9)]
                self._drop_size = (w, h)

            if not self._drop_visible:
                self._drop_overlay.place(
                    relx=0, rely=0, relwidth=1, relheight=1)
                self._drop_overlay.tk.call(
                    "raise", self._drop_overlay._w)
                self._drop_visible = True
                self._drop_index = 0
            self._animate_drop(True)

        except Exception:
            pass

    def _animate_drop(self, forward):
        if not self._drop_frames:
            return
        if self._drop_job is not None:
            try:
                self.root.after_cancel(self._drop_job)
            except Exception:
                pass
            self._drop_job = None
        if forward:
            nxt = min(8, self._drop_index + 1)
        else:
            nxt = max(0, self._drop_index - 1)
        self._drop_index = nxt
        self._apply_drop_frame(nxt)
        if (forward and nxt < 8) or ((not forward) and nxt > 0):
            self._drop_job = self.root.after(
                18, lambda: self._animate_drop(forward))
        elif not forward:
            try:
                self._drop_overlay.place_forget()
            except Exception:
                pass
            self._drop_visible = False
            self._drop_job = None

    def _apply_drop_frame(self, idx):
        try:
            frame = self._drop_frames[idx]
            self._drop_photo = ImageTk.PhotoImage(frame)
            self._drop_overlay.delete("all")
            self._drop_overlay.create_image(
                0, 0, image=self._drop_photo, anchor="nw")
        except Exception:
            pass

    def _hide_drop_overlay(self, immediate=False):
        try:
            if self._drop_hide_job is not None:
                self.root.after_cancel(self._drop_hide_job)
                self._drop_hide_job = None
        except Exception:
            pass
        if immediate or not self._drop_visible or not self._drop_frames:
            try:
                if self._drop_overlay is not None:
                    self._drop_overlay.place_forget()
            except Exception:
                pass
            self._drop_visible = False
            return
        self._animate_drop(False)

    def _on_drop(self, event):
        try:
            paths = self.root.tk.splitlist(event.data)
        except Exception:
            paths = []
        if not paths:
            return
        self._hide_drop_overlay(True)
        ps = [Path(p) for p in paths]
        images = [p for p in ps if p.is_file()
                  and p.suffix.lower() in
                  {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}]
        updates = [p for p in ps if p.is_file()
                   and _looks_like_update_zip(p)]
        if updates:
            install_update_zip(self, str(updates[0]), parent=self.root)
            return
        if images:
            self.load_source_path(images[0])
            return
        self._import_package_path(str(ps[0]))

    def _import_package_path(self, path):
        try:
            info, tempdir = _parse_package(path)
        except Exception as exc:
            messagebox.showerror("无法识别这个包", str(exc), parent=self.root)
            return
        PackagePreview(self, info, tempdir, source=path)

    def on_close(self):
        self._save_settings()
        try:
            self.root.destroy()
        except Exception:
            pass



# ====================================================================
# 入口
# ====================================================================

def _enable_windows_dpi_awareness():
    """Use physical pixels on high-DPI Windows instead of bitmap blurring."""
    if not sys.platform.startswith("win"):
        return
    try:
        # PROCESS_SYSTEM_DPI_AWARE (1): Tk's window sizes stay in physical px.
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main():
    _enable_windows_dpi_awareness()
    if HAS_DND and TkinterDnD is not None:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    try:
        _icon = tk.PhotoImage(file=str(SCRIPT_DIR / "app_icon.png"))
        root.iconphoto(True, _icon)
        root._blue_icon = _icon
    except Exception:
        pass
    app = SkinHeadApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()















