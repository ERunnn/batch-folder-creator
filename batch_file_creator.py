#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
批量建文件夹工具 (Batch Folder Creator)
======================================
为「项目管理 / 搭项目骨架」而做：在指定文件夹中一键批量创建
带序号前缀的【空文件夹】。

界面流程：
  1) 选择目标文件夹（默认 exe 所在目录；不存在自动创建）
  2) 选择数量、起始序号
  3) 选择【序号格式】（样式预设，如 1_ / 01- / 一、 / 第1章 等）
  4) 下方逐行列出 01- / 02- / 03- … ，每行右侧由你填写对应的文件夹名
     （留空则该项仅用序号，如 01-）
  5) 参数可存为用户模板（存于 exe 旁边的 templates.json，便携），无内置预设

仅依赖 Python 标准库 (tkinter)，无需任何第三方包。
"""

import json
import os
import shutil
import sys
import time
import traceback
import tkinter as tk
from tkinter import filedialog, simpledialog, ttk

# 序号格式预设：下拉显示名 -> 模板串
#   {n}   阿拉伯数字（可带格式如 {n:02d} 补零）
#   {cn}  中文数字（一、二、三…）
FORMAT_PRESETS = [
    ("1_",   "{n}_"),
    ("1-",   "{n}-"),
    ("1.",   "{n}."),
    ("1、",  "{n}、"),
    ("01_",  "{n:02d}_"),
    ("01-",  "{n:02d}-"),
    ("001_", "{n:03d}_"),
    ("一、", "{cn}、"),
    ("第1章 ", "第{n}章 "),
    ("(1) ", "({n}) "),
]
FORMAT_MAP = {disp: tmpl for disp, tmpl in FORMAT_PRESETS}

# ---- 配色 / 字体（扁平浅色，单一强调色）----
BG      = "#EDF0F5"   # 窗口底
CARD    = "#FFFFFF"   # 卡片底
LINE    = "#DFE5EE"   # 分隔线 / 卡片描边
TEXT    = "#1F2A37"
MUTED   = "#78849A"
ACCENT  = "#2B6CF6"
ACCENT2 = "#1D57D6"
OK      = "#0E9F6E"

FONT   = ("Microsoft YaHei UI", 9)
FONT_B = ("Microsoft YaHei UI", 9, "bold")
FONT_S = ("Microsoft YaHei UI", 8)
MONO   = ("Consolas", 9)


def sanitize(text: str) -> str:
    """去掉 Windows 文件夹名非法字符。"""
    illegal = '"<>:/\\|?*'
    for ch in illegal:
        text = text.replace(ch, "")
    return text.strip()


_CN_DIGITS = "零一二三四五六七八九"


def cn_num(n: int) -> str:
    """把整数转成中文数字（支持 1-99，超出回退阿拉伯数字）。"""
    if n <= 0:
        return str(n)
    if n < 10:
        return _CN_DIGITS[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + _CN_DIGITS[n - 10]
    if n < 100:
        tens, ones = n // 10, n % 10
        s = _CN_DIGITS[tens] + "十"
        if ones:
            s += _CN_DIGITS[ones]
        return s
    return str(n)


def format_prefix(n: int, tmpl: str) -> str:
    """根据模板串生成序号前缀。模板中 {cn} 先替换为中文数字，再用 {n} 格式化。"""
    if not tmpl:
        tmpl = "{n}_"
    t = tmpl.replace("{cn}", cn_num(n))
    try:
        return t.format(n=n)
    except Exception:
        try:
            return t.format(n)
        except Exception:
            return t


def _asset_path(name: str):
    """返回随仓库分发的资源文件路径（收款码等）。
    打包后资源在 sys._MEIPASS；开发时在本脚本目录下的 assets/。"""
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    p = os.path.join(base, "assets", name)
    return p if os.path.exists(p) else None


class App(tk.Tk):
    def __init__(self, base_dir=None):
        super().__init__()
        self.withdraw()               # 先隐藏：构建并定位后再显示，避免左上角闪一下
        self.title("批量建文件夹工具")

        # 双击 exe 时 cwd 即 exe 所在目录；脚本模式下为启动目录
        self.target_dir = os.getcwd()

        # 模板存储路径：跟随 exe（便携）；开发模式下跟随脚本
        if base_dir:                  # 自检用：可把配置目录指到临时目录
            self.base_dir = base_dir
        elif getattr(sys, "frozen", False):
            self.base_dir = os.path.dirname(sys.executable)
        else:
            self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.templates_path = os.path.join(self.base_dir, "templates.json")
        # 撤回记录落盘：重启程序后「撤回上次」依然可用
        self.undo_path = os.path.join(self.base_dir, "undo.json")

        # 逐行名称输入框集合；_names 是名称的持久缓存，
        # 避免分步修改「数量」时中间态重建把已填内容丢掉
        self.name_entries = []
        self._names = []
        self._last_created = self._load_undo()   # 最近一次生成新建的绝对路径

        self._build_vars()
        self._build_ui()
        self._set_icon()
        # 有历史记录：先把按钮点亮，再重建列表（rebuild_rows 不会动按钮状态）
        self.undo_btn.configure(
            state="normal" if self._last_created else "disabled")
        self.rebuild_rows()
        self._refresh_template_list()
        self._update_preview()         # 首屏即显示示例（原来要改动参数才出现）
        self._log("就绪：填好名称后点「生成文件夹」，建错了点「撤回上次」。")
        if self._last_created:
            self._log("上次生成的 %d 个文件夹仍可「撤回上次」。"
                      % len(self._last_created))
        self._center_and_show()        # 定位到屏幕中央后再显示

    # ---------------- 居中 ----------------
    def _center_and_show(self):
        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        px = max((sw - w) // 2, 0)
        py = max((sh - h) // 3, 0)          # 略偏上，观感更稳
        self.minsize(440, max(h - 120, 470))
        self.resizable(True, True)          # 允许拉大窗口，名称列表会跟着长
        self.geometry(f"{w}x{h}+{px}+{py}")
        self.deiconify()

    # ---------------- 图标 ----------------
    def _set_icon(self):
        # 打包后用 exe 内嵌图标；开发时用旁边的 folder_plus.ico
        try:
            if getattr(sys, "frozen", False):
                self.iconbitmap(sys.executable)
            else:
                ico = os.path.join(self.base_dir, "folder_plus.ico")
                if os.path.exists(ico):
                    self.iconbitmap(ico)
        except Exception:
            pass

    # ---------------- 变量 ----------------
    def _build_vars(self):
        self.var_dir = tk.StringVar(value=self.target_dir)
        self.var_count = tk.StringVar(value="5")
        self.var_start = tk.StringVar(value="1")
        # 序号格式：下拉显示名
        self.var_format = tk.StringVar(value="1_")
        self.var_overwrite = tk.BooleanVar(value=False)
        self.var_template = tk.StringVar(value="— 选择模板 —")

        # 数量/起始/格式 变化时，重建逐行列表 + 预览
        for v in (self.var_count, self.var_start, self.var_format):
            v.trace_add("write", lambda *_: (self.rebuild_rows(),
                                             self._update_preview()))

    # ---------------- 界面 ----------------
    def _setup_style(self):
        """统一 ttk 外观：clam 主题 + 扁平卡片 + 单一强调色。"""
        st = ttk.Style(self)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        self.configure(bg=BG)
        st.configure(".", background=CARD, foreground=TEXT, font=FONT,
                     borderwidth=0, focuscolor=CARD)
        st.configure("Bg.TFrame", background=BG)
        st.configure("Card.TFrame", background=CARD)
        st.configure("TLabel", background=CARD, foreground=TEXT, font=FONT)
        st.configure("Muted.TLabel", background=CARD, foreground=MUTED, font=FONT_S)
        st.configure("Head.TLabel", background=CARD, foreground=TEXT, font=FONT_B)
        st.configure("Hint.TLabel", background=CARD, foreground=OK, font=FONT_S)
        st.configure("Prefix.TLabel", background=CARD, foreground=MUTED,
                     font=MONO, anchor="e")

        st.configure("TEntry", fieldbackground="#FFFFFF", foreground=TEXT,
                     bordercolor=LINE, lightcolor=LINE, darkcolor=LINE,
                     insertcolor=TEXT, padding=(6, 4), relief="flat")
        st.map("TEntry",
               bordercolor=[("focus", ACCENT)],
               lightcolor=[("focus", ACCENT)],
               darkcolor=[("focus", ACCENT)])

        st.configure("TCombobox", padding=(6, 3), fieldbackground="#FFFFFF",
                     background="#FFFFFF", foreground=TEXT, arrowcolor=MUTED,
                     bordercolor=LINE, lightcolor=LINE, darkcolor=LINE,
                     selectbackground="#FFFFFF", selectforeground=TEXT)
        st.map("TCombobox",
               bordercolor=[("focus", ACCENT)],
               fieldbackground=[("readonly", "#FFFFFF")],
               selectbackground=[("readonly", "#FFFFFF")],
               selectforeground=[("readonly", TEXT)])

        st.configure("TButton", padding=(11, 4), background="#F2F5F9",
                     foreground=TEXT, bordercolor=LINE, lightcolor="#F2F5F9",
                     darkcolor=LINE, font=FONT, relief="flat", focusthickness=0)
        st.map("TButton",
               background=[("pressed", "#E2E8F0"), ("active", "#E8EDF4")],
               lightcolor=[("pressed", "#E2E8F0"), ("active", "#E8EDF4")],
               bordercolor=[("active", "#C7D2E0")])

        st.configure("Accent.TButton", padding=(18, 5), background=ACCENT,
                     foreground="#FFFFFF", font=FONT_B, bordercolor=ACCENT,
                     lightcolor=ACCENT, darkcolor=ACCENT)
        st.map("Accent.TButton",
               background=[("pressed", "#1A46AC"), ("active", ACCENT2),
                           ("disabled", "#B7C6E4")],
               lightcolor=[("pressed", "#1A46AC"), ("active", ACCENT2),
                           ("disabled", "#B7C6E4")],
               foreground=[("disabled", "#F4F7FC")])

        st.configure("Ghost.TButton", padding=(8, 3), background=CARD,
                     foreground=MUTED, font=FONT_S, bordercolor=CARD,
                     lightcolor=CARD, darkcolor=CARD)
        st.map("Ghost.TButton",
               background=[("active", "#F1F5F9")],
               lightcolor=[("active", "#F1F5F9")],
               foreground=[("active", TEXT)])

        # 数量右侧的 − / + 小方按钮
        st.configure("Step.TButton", background="#F2F5F9", foreground=TEXT,
                     font=FONT_B, padding=(4, 2), relief="flat",
                     bordercolor="#E3E9F2", focuscolor=CARD)
        st.map("Step.TButton",
               background=[("active", "#E6EDF7"), ("pressed", "#DCE6F5")],
               foreground=[("active", ACCENT2)])

        st.configure("TCheckbutton", background=CARD, foreground=MUTED,
                     font=FONT_S, focuscolor=CARD, indicatorcolor="#FFFFFF")
        st.map("TCheckbutton",
               background=[("active", CARD)],
               indicatorcolor=[("selected", ACCENT), ("active", "#E8EEF7")],
               foreground=[("active", TEXT)])

        st.configure("Vertical.TScrollbar", background="#DCE3EC",
                     troughcolor="#F6F8FB", bordercolor="#F6F8FB",
                     arrowcolor=MUTED, relief="flat", arrowsize=11, width=9)
        st.map("Vertical.TScrollbar", background=[("active", "#C3CEDC")])

    def _card(self, parent, row, pady=(0, 8)):
        """1px 描边 + 内边距的白卡片，返回可放内容的 inner frame。"""
        wrap = tk.Frame(parent, bg=LINE, bd=0, highlightthickness=0)
        wrap.grid(row=row, column=0, sticky="nsew", pady=pady)
        inner = ttk.Frame(wrap, style="Card.TFrame", padding=(10, 8))
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        return inner

    def _build_ui(self):
        self._setup_style()

        root = ttk.Frame(self, style="Bg.TFrame", padding=(11, 9, 11, 9))
        root.pack(fill="both", expand=True)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)      # 名称列表吃掉多余高度

        # ---- 1) 目标文件夹 ----
        c1 = self._card(root, 0)
        c1.columnconfigure(1, weight=1)
        ttk.Label(c1, text="保存到", style="Muted.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(c1, textvariable=self.var_dir).grid(row=0, column=1, sticky="ew")
        ttk.Button(c1, text="浏览…", command=self._browse).grid(
            row=0, column=2, sticky="e", padx=(8, 0))

        # ---- 2) 命名规则 ----
        c2 = self._card(root, 1)
        ttk.Label(c2, text="数量", style="Muted.TLabel").grid(row=0, column=0, padx=(0, 6))
        # 数量：− [ 5 ] + ，不用再打字
        step = ttk.Frame(c2, style="Card.TFrame")
        step.grid(row=0, column=1, sticky="w")
        ttk.Button(step, text="−", width=2, style="Step.TButton",
                   command=lambda: self._bump_count(-1)).pack(side="left")
        self.count_entry = ttk.Entry(step, textvariable=self.var_count, width=3,
                                     justify="center")
        self.count_entry.pack(side="left", padx=2)
        ttk.Button(step, text="+", width=2, style="Step.TButton",
                   command=lambda: self._bump_count(1)).pack(side="left")

        ttk.Label(c2, text="起始", style="Muted.TLabel").grid(row=0, column=2, padx=(12, 6))
        self.start_entry = ttk.Entry(c2, textvariable=self.var_start, width=5,
                                     justify="center")
        self.start_entry.grid(row=0, column=3)
        ttk.Label(c2, text="格式", style="Muted.TLabel").grid(row=0, column=4, padx=(12, 6))
        ttk.Combobox(c2, textvariable=self.var_format,
                     values=[d for d, _ in FORMAT_PRESETS],
                     state="readonly", width=9).grid(row=0, column=5, sticky="w")

        # 输入数量 / 起始后按回车，直接跳到第一行名称，不用再摸鼠标
        for ent in (self.count_entry, self.start_entry):
            ent.bind("<Return>", self._focus_first_name)
            ent.bind("<KP_Enter>", self._focus_first_name)

        self.preview_var = tk.StringVar(value="")
        ttk.Label(c2, textvariable=self.preview_var, style="Hint.TLabel").grid(
            row=1, column=0, columnspan=7, sticky="w", pady=(5, 0))

        pad_t = {"pady": (7, 0)}
        ttk.Label(c2, text="模板", style="Muted.TLabel").grid(
            row=2, column=0, padx=(0, 6), sticky="w", **pad_t)
        self.template_cb = ttk.Combobox(c2, textvariable=self.var_template,
                                        state="readonly", width=15)
        self.template_cb.grid(row=2, column=1, columnspan=3, sticky="w", **pad_t)
        self.template_cb.bind("<<ComboboxSelected>>", self._on_template_selected)
        # 第 4 列做弹性留白，把「保存 / 删除」推到卡片右侧，
        # 右边缘和下面的输入框对齐（不再缩在中间留一截空档）
        c2.columnconfigure(4, weight=1)
        ttk.Button(c2, text="保存", width=5,
                   command=self._save_current_as_template).grid(
            row=2, column=5, sticky="e", padx=(0, 10), **pad_t)
        ttk.Button(c2, text="删除", width=5, command=self._delete_template).grid(
            row=2, column=6, sticky="e", **pad_t)

        # ---- 3) 文件夹名称（可滚动，吃掉剩余高度）----
        c3 = self._card(root, 2, pady=(0, 8))
        c3.columnconfigure(0, weight=1)
        c3.rowconfigure(1, weight=1)
        head = ttk.Frame(c3, style="Card.TFrame")
        head.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 5))
        ttk.Label(head, text="文件夹名称", style="Head.TLabel").pack(side="left")
        self.rows_info = tk.StringVar(value="")
        ttk.Label(head, textvariable=self.rows_info, style="Muted.TLabel").pack(
            side="left", padx=(8, 0))
        ttk.Checkbutton(head, text="覆盖同名文件夹",
                        variable=self.var_overwrite).pack(side="right")

        self.rows_canvas = tk.Canvas(c3, height=168, bg=CARD, bd=0,
                                     highlightthickness=0)
        self.rows_canvas.grid(row=1, column=0, sticky="nsew")
        self.rows_scroll = ttk.Scrollbar(c3, orient="vertical",
                                         command=self.rows_canvas.yview)
        self.rows_scroll.grid(row=1, column=1, sticky="ns", padx=(6, 0))
        self.rows_canvas.configure(yscrollcommand=self.rows_scroll.set)
        self.rows_frame = ttk.Frame(self.rows_canvas, style="Card.TFrame")
        self.rows_window = self.rows_canvas.create_window(
            (0, 0), window=self.rows_frame, anchor="nw")
        self.rows_canvas.bind("<Configure>", self._on_canvas_configure)
        self.rows_canvas.bind("<MouseWheel>", self._on_mousewheel)

        # ---- 4) 操作栏 ----
        bar = ttk.Frame(root, style="Bg.TFrame")
        bar.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        ttk.Button(bar, text="生成文件夹", style="Accent.TButton", width=10,
                   command=self._generate).pack(side="left")
        self.undo_btn = ttk.Button(bar, text="撤回上次", width=9,
                                   command=self._undo_generate, state="disabled")
        self.undo_btn.pack(side="left", padx=(8, 0))
        self.open_btn = ttk.Button(bar, text="打开目录", width=9,
                                   command=self._open_dir, state="disabled")
        self.open_btn.pack(side="left", padx=(6, 0))
        # 投喂作者入口（仿同作者其他项目的常驻按钮，README 不体现）
        ttk.Button(bar, text="投喂作者 (๑´ㅂ`๑)", style="Ghost.TButton",
                   command=self._open_feed_dialog).pack(side="right")

        # ---- 5) 日志 ----
        c4 = self._card(root, 4, pady=(0, 0))
        c4.columnconfigure(0, weight=1)
        ttk.Label(c4, text="运行日志", style="Muted.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 4))
        self.log = tk.Text(c4, height=4, width=1, state="disabled", bd=0,
                           bg="#F7F9FC", fg="#4A5567", font=FONT, padx=8, pady=6,
                           wrap="char", highlightthickness=0, insertwidth=0,
                           relief="flat", cursor="arrow")
        self.log.grid(row=1, column=0, sticky="ew")

    # ---------------- 逐行列表 ----------------
    def _on_canvas_configure(self, event):
        # 关键修复：同时把内部 Frame 的真实宽度钉到画布可视宽度，
        # 否则 Entry 的 fill=x 会把内容撑出卡片右边界。
        self.rows_canvas.itemconfig(self.rows_window, width=event.width)
        self.rows_frame.configure(width=event.width)
        self._sync_scrollbar(event.height)

    def _sync_scrollbar(self, height=None):
        """按内容高度决定滚动条显隐。

        高度不能用 rows_frame.winfo_reqheight()：画布刚被 resize 时该值会短暂变回 1，
        会导致「刚显示出来的滚动条立刻被收回」的抖动（10 行时表现为根本没有滑条）。
        改成逐行累加各自的请求高度，值是稳定的。
        """
        h = self.rows_canvas.winfo_height() if height is None else height
        content = sum(r.winfo_reqheight() + 4
                      for r in self.rows_frame.winfo_children())
        need = content > h
        shown = bool(self.rows_scroll.grid_info())
        if need and not shown:
            self.rows_scroll.grid()
        elif not need and shown:
            self.rows_scroll.grid_remove()

    def _on_mousewheel(self, event):
        # 只在指针位于名称列表内时滚动，避免劫持日志区 / 其它控件的滚轮
        w = None
        try:
            w = event.widget
        except Exception:
            w = None
        while w is not None:
            if w is self.rows_canvas or w is self.rows_frame:
                self.rows_canvas.yview_scroll(int(-event.delta / 120), "units")
                return
            w = getattr(w, "master", None)

    def rebuild_rows(self):
        # 先把当前控件的值同步回持久缓存（按索引覆盖、只增不减）。
        # 关键：分步修改「数量」（清空→逐字符输入）会触发多次重建，
        # 中间态 count=0/1 时控件已被销毁，若只从当前控件取旧值就会永久丢失。
        for i, e in enumerate(self.name_entries):
            name = e.get()
            if i < len(self._names):
                self._names[i] = name
            else:
                self._names.append(name)
        for child in self.rows_frame.winfo_children():
            child.destroy()
        self.name_entries = []

        try:
            count = int(self.var_count.get() or "0")
            start = int(self.var_start.get() or "1")
        except ValueError:
            count, start = 0, 1
        if count < 0:
            count = 0
        tmpl = self._get_template()

        # 先把这一批的编号算出来：标签宽度按最长那个编号走，编号短时输入框整体左移
        prefixes = [format_prefix(start + i, tmpl) for i in range(count)]
        self._prefix_width = max((len(p) for p in prefixes), default=1)

        for i, prefix in enumerate(prefixes):
            row = ttk.Frame(self.rows_frame, style="Card.TFrame")
            row.grid(row=i, column=0, sticky="ew", pady=2)
            row.columnconfigure(1, weight=1)
            # 序号前缀右对齐，宽度跟着当前最长编号走（"1_" 占 2 格、"第10章 " 占 6 格），
            # 这样编号和输入框之间不会因为固定留白显得隔得很远
            ttk.Label(row, text=prefix, style="Prefix.TLabel",
                      width=self._prefix_width).grid(
                row=0, column=0, sticky="e", padx=(0, 6))
            ent = ttk.Entry(row)
            if i < len(self._names):
                ent.insert(0, self._names[i])
            ent.grid(row=0, column=1, sticky="ew")
            self.name_entries.append(ent)

        self.rows_frame.columnconfigure(0, weight=1)
        self.rows_info.set(f"共 {count} 项 · 留空则只用序号")
        self.rows_canvas.configure(scrollregion=self.rows_canvas.bbox("all"))
        # 行数少时画布跟着变矮：3 行就只占 3 行的高度，不留大片空白；
        # 行数多时才出现滚动条（不需要滚动时把滚动条藏掉，输入框更宽）
        vis = max(3, min(count, 8))
        self.rows_canvas.configure(height=vis * 33 + 4)
        # 滚动条按「实际有没有溢出」决定显隐（窗口被固定得比内容矮时也要能滚）
        self.update_idletasks()
        self._sync_scrollbar()
        # 行数变了就把窗口高度跟着调整，否则「改了数量却看不出反应」
        if count != getattr(self, "_fitted_count", None):
            self._fitted_count = count
            self._fit_window()

    # ---------------- 模板存取（仅用户自建） ----------------
    def _load_templates(self) -> dict:
        try:
            if os.path.exists(self.templates_path):
                with open(self.templates_path, "r", encoding="utf-8") as f:
                    return json.load(f) or {}
        except Exception:
            pass
        return {}

    def _save_templates(self, data: dict) -> bool:
        try:
            with open(self.templates_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            self._error("保存失败", f"无法写入模板文件：\n{e}")
            return False

    def _refresh_template_list(self):
        names = list(self._load_templates().keys())
        self.template_cb["values"] = ["— 选择模板 —"] + names
        self.var_template.set("— 选择模板 —")

    def _collect_config(self) -> dict:
        return {
            "dir": self.var_dir.get(),
            "count": int(self.var_count.get() or 0),
            "start": int(self.var_start.get() or 1),
            "format": self.var_format.get(),
            "overwrite": self.var_overwrite.get(),
            "names": [e.get() for e in self.name_entries],
        }

    def _apply_config(self, tpl: dict):
        self.var_dir.set(tpl.get("dir", ""))
        self.var_count.set(str(tpl.get("count", 5)))
        self.var_start.set(str(tpl.get("start", 1)))
        self.var_overwrite.set(bool(tpl.get("overwrite", False)))
        self.var_format.set(tpl.get("format", "1_")
                            if tpl.get("format") in FORMAT_MAP else "1_")

        self.rebuild_rows()
        names = tpl.get("names") or []
        for i, ent in enumerate(self.name_entries):
            if i < len(names):
                ent.delete(0, "end")
                ent.insert(0, names[i])
        # 载入模板是「整体替换」：缓存同步并裁剪到当前行数，
        # 否则之后再改数量会串回上一份配置里的旧名称
        self._names = [e.get() for e in self.name_entries]

        self._update_preview()

    def _on_template_selected(self, *_):
        name = self.var_template.get()
        if not name or name == "— 选择模板 —":
            return
        tpl = self._load_templates().get(name)
        if tpl:
            self._apply_config(tpl)

    def _save_current_as_template(self):
        name = simpledialog.askstring("保存模板", "请输入模板名称：", parent=self)
        if not name or not name.strip():
            return
        name = name.strip()
        data = self._load_templates()
        data[name] = self._collect_config()
        if self._save_templates(data):
            self._refresh_template_list()
            self.var_template.set(name)
            self._info("已保存", f"模板「{name}」已保存。")

    def _delete_template(self):
        name = self.var_template.get()
        if not name or name == "— 选择模板 —":
            self._warn("提示", "请先在下拉框选择一个要删除的模板。")
            return
        if not self._confirm("确认", f"确定删除模板「{name}」？"):
            return
        data = self._load_templates()
        data.pop(name, None)
        if self._save_templates(data):
            self._refresh_template_list()
            # 删掉模板后，把该模板填进逐行名称的内容一并清掉（缓存同步清空），
            # 否则下拉框已回到「— 选择模板 —」，名字却还留在界面上
            self._names = [""] * len(self.name_entries)
            for ent in self.name_entries:
                ent.delete(0, "end")
            self._update_preview()
            self._info("已删除", f"模板「{name}」已删除，已填写的名称已清空。")

    # ---------------- 对话框（自绘，相对主窗口居中；Tk 的 messagebox 只会屏幕居中） ----------------
    def _dialog(self, title, message, kind="info", ask=False):
        dlg = tk.Toplevel(self)
        dlg.withdraw()
        dlg.title(title)
        dlg.transient(self)
        dlg.resizable(False, False)
        try:
            if getattr(sys, "frozen", False):
                dlg.iconbitmap(sys.executable)
            else:
                ico = os.path.join(self.base_dir, "folder_plus.ico")
                if os.path.exists(ico):
                    dlg.iconbitmap(ico)
        except Exception:
            pass

        colors = {"info": "#0a66c2", "warn": "#b26a00", "error": "#c62828", "ask": "#0a66c2"}
        syms = {"info": "i", "warn": "!", "error": "×", "ask": "?"}
        color = colors.get(kind, "#0a66c2")
        sym = syms.get(kind, "i")

        try:
            bg = self.cget("background") or "#f3f3f3"
        except Exception:
            bg = "#f3f3f3"

        outer = tk.Frame(dlg, bg=bg, padx=18, pady=14)
        outer.pack(fill="both", expand=True)

        row = tk.Frame(outer, bg=bg)
        row.pack(fill="x")

        c = tk.Canvas(row, width=38, height=38, bg=bg, highlightthickness=0)
        c.pack(side="left", padx=(0, 12))
        c.create_oval(2, 2, 36, 36, fill=color, outline=color)
        c.create_text(19, 19, text=sym, fill="white",
                      font=("Segoe UI", 14, "bold"))

        tk.Label(row, text=message, bg=bg, justify="left", wraplength=340,
                 font=("Microsoft YaHei UI", 9)).pack(side="left", anchor="w")

        btns = tk.Frame(outer, bg=bg)
        btns.pack(fill="x", pady=(14, 0))
        res = {"ok": False}

        def _ok(_evt=None):
            res["ok"] = True
            dlg.destroy()

        if ask:
            # Windows 中文习惯：是 在左、否 在右（pack right 时先放的靠最右）
            ttk.Button(btns, text="否", width=8, command=dlg.destroy).pack(
                side="right", padx=(8, 0))
            ttk.Button(btns, text="是", width=8, style="Accent.TButton",
                       command=_ok).pack(side="right")
        else:
            ttk.Button(btns, text="确定", width=8, style="Accent.TButton",
                       command=dlg.destroy).pack(side="right")

        dlg.bind("<Escape>", lambda e: dlg.destroy())
        dlg.bind("<Return>", lambda e: _ok() if ask else dlg.destroy())

        # 相对主窗口居中，并保证不越出屏幕
        dlg.update_idletasks()
        w, h = dlg.winfo_reqwidth(), dlg.winfo_reqheight()
        px = self.winfo_rootx() + (self.winfo_width() - w) // 2
        py = self.winfo_rooty() + (self.winfo_height() - h) // 2
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        px = max(0, min(px, sw - w))
        py = max(0, min(py, sh - h))
        dlg.geometry(f"+{px}+{py}")
        dlg.deiconify()
        dlg.grab_set()
        dlg.focus_set()
        dlg.wait_window()
        return res["ok"]

    def _info(self, title, msg):
        self._dialog(title, msg, "info")

    def _error(self, title, msg):
        self._dialog(title, msg, "error")

    def _warn(self, title, msg):
        self._dialog(title, msg, "warn")

    def _confirm(self, title, msg):
        return self._dialog(title, msg, "ask", ask=True)

    # ---------------- 撤回记录（落盘，重启后仍可撤回） ----------------
    def _load_undo(self) -> list:
        try:
            with open(self.undo_path, "r", encoding="utf-8") as f:
                data = json.load(f) or {}
        except Exception:
            return []
        paths = [p for p in (data.get("created") or [])
                 if isinstance(p, str) and os.path.isdir(p)]
        if not paths:
            try:
                os.remove(self.undo_path)   # 目录都被删掉了，记录没意义
            except Exception:
                pass
        return paths

    def _save_undo(self, paths):
        try:
            with open(self.undo_path, "w", encoding="utf-8") as f:
                json.dump({"created": paths, "ts": time.time()},
                          f, ensure_ascii=False, indent=2)
        except Exception:
            pass                        # 记录失败不影响生成

    def _clear_undo(self):
        self._last_created = []
        try:
            if os.path.exists(self.undo_path):
                os.remove(self.undo_path)
        except Exception:
            pass
        self.undo_btn.configure(state="disabled")

    # ---------------- 交互 ----------------
    def _browse(self):
        d = filedialog.askdirectory(initialdir=self.var_dir.get() or os.getcwd())
        if d:
            self.var_dir.set(d)

    def _get_template(self) -> str:
        return FORMAT_MAP.get(self.var_format.get(), "{n}_")

    def _update_preview(self):
        tmpl = self._get_template()
        try:
            start = int(self.var_start.get() or "1")
        except ValueError:
            start = 1
        sample = format_prefix(start, tmpl) + "项目名"
        # 提示：模板里没有序号占位符时，序号不会变化
        # 用前缀判断：{n:02d} 这类带格式说明的同样是有效占位符
        if "{n" not in tmpl and "{cn" not in tmpl:
            self.preview_var.set(f"{sample}  ⚠ 格式里没有 {{n}}，序号不会变化")
        else:
            self.preview_var.set(sample)

    # ---------------- 数量 / 起始的快捷操作 ----------------
    def _bump_count(self, delta: int):
        """− / + 按钮：按当前数量加减，越界就夹住。"""
        try:
            n = int(self.var_count.get() or "0")
        except ValueError:
            n = 0
        n = max(0, min(999, n + delta))
        self.var_count.set(str(n))
        self.count_entry.focus_set()

    def _focus_first_name(self, event=None):
        """在数量 / 起始里按回车，焦点直接落到第一行名称。"""
        if self.name_entries:
            self.name_entries[0].focus_set()
        return "break"

    def _fit_window(self):
        """行数变了以后，把窗口高度调到刚好放下列表（不超过屏幕可用高度）。"""
        self.update_idletasks()
        w = max(self.winfo_width(), self.winfo_reqwidth())
        h = self.winfo_reqheight()
        h = min(h, self.winfo_screenheight() - 90)
        self.geometry(f"{w}x{h}")

    def _get_name_list(self) -> list:
        return [sanitize(e.get()) for e in self.name_entries]

    def _build_targets(self):
        """返回 [base, ...]；参数非法返回 None；无项目返回 []。"""
        tmpl = self._get_template()
        try:
            start = int(self.var_start.get() or "1")
        except ValueError:
            return None
        names = self._get_name_list()
        if not names:
            return []
        return [(format_prefix(start + i, tmpl) + nm if nm
                 else format_prefix(start + i, tmpl))
                for i, nm in enumerate(names)]

    def _log(self, msg: str):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.configure(state="disabled")
        self.log.see("end")

    def _generate(self):
        folder = self.var_dir.get().strip() or os.getcwd()
        try:
            os.makedirs(folder, exist_ok=True)
        except Exception as e:
            self._error("文件夹错误", f"无法创建/访问目标文件夹：\n{e}")
            return

        targets = self._build_targets()
        if targets is None:
            self._error("参数错误", "起始序号必须为整数。")
            return
        if not targets:
            self._warn(
                "参数错误",
                "没有可生成的项目：请先设置“文件夹数量”，并在下方逐行填写名称"
                "（或留空仅用序号）。")
            return

        overwrite = self.var_overwrite.get()
        created = skipped = 0
        made = []                       # 本次真正新建的目录（撤回只针对这些）
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

        for base in targets:
            path = os.path.join(folder, base)
            if os.path.exists(path):
                if overwrite:
                    try:
                        os.makedirs(path, exist_ok=True)
                        self._log(f"已覆盖：{base}/")
                        created += 1
                    except Exception as e:
                        self._log(f"覆盖失败：{base}/ ({e})")
                else:
                    self._log(f"已跳过（已存在）：{base}/")
                    skipped += 1
                continue
            try:
                os.makedirs(path, exist_ok=True)
                self._log(f"已创建文件夹：{base}/")
                created += 1
                made.append(path)
            except Exception as e:
                self._log(f"创建失败：{base}/ ({e})")

        summary = f"\n完成：新建 {created} 个，跳过 {skipped} 个。"
        self._log(summary)
        self.open_btn.configure(state="normal")
        # 只有本次确实新建了才更新撤回记录；全部跳过时保留上一次可撤回的目录，
        # 否则重复生成会把按钮熄灭，用户会以为「撤回没反应」
        if made:
            self._last_created = made
            self._save_undo(made)
        self.undo_btn.configure(state="normal" if self._last_created else "disabled")
        if not made:
            summary += "\n（本次没有新建文件夹，撤回仍指向更早的那一批）"
        self._info("完成", summary)

    def _open_dir(self):
        folder = self.var_dir.get().strip() or os.getcwd()
        if os.path.isdir(folder):
            os.startfile(folder)

    def _undo_generate(self):
        """撤回上次生成：删除上次由本工具新建的文件夹（默认只删空的）。"""
        paths = [p for p in getattr(self, "_last_created", []) if os.path.isdir(p)]
        if not paths:
            self._clear_undo()
            self._warn("撤回", "没有可撤回的文件夹。\n"
                        "（上次生成的目录可能已经被手动删除或移走了）")
            return

        shown = "\n".join("  • " + os.path.basename(p) for p in paths[:10])
        more = f"\n  … 等共 {len(paths)} 个" if len(paths) > 10 else ""
        if not self._confirm(
                "确认撤回",
                f"删除上次新建的 {len(paths)} 个文件夹？\n"
                "默认只删空文件夹，里面已有文件的会先跳过。\n\n"
                f"{shown}{more}"):
            return

        removed = 0
        blocked = []
        for p in paths:
            try:
                os.rmdir(p)              # 仅空目录可删；非空抛 OSError，保护用户数据
                removed += 1
                self._log(f"已撤回：{os.path.basename(p)}/")
            except FileNotFoundError:
                self._log(f"已不存在：{os.path.basename(p)}/")
            except OSError:
                blocked.append(p)
                self._log(f"保留（非空）：{os.path.basename(p)}/")

        if blocked:
            names = "\n".join("  • " + os.path.basename(p) for p in blocked[:10])
            more2 = f"\n  … 等共 {len(blocked)} 个" if len(blocked) > 10 else ""
            if self._confirm(
                    "文件夹不是空的",
                    f"有 {len(blocked)} 个文件夹里已经有文件：\n\n{names}{more2}\n\n"
                    "要连里面的内容一起删掉吗？\n（会真的删除文件，无法恢复）"):
                for p in blocked:
                    try:
                        shutil.rmtree(p)
                        removed += 1
                        self._log(f"已连同内容删除：{os.path.basename(p)}/")
                    except Exception as e:
                        self._log(f"删除失败：{os.path.basename(p)}/ ({e})")

        self._clear_undo()
        summary = f"撤回完成：共删除 {removed} 个文件夹。"
        self._log(summary)
        self._info("撤回完成", summary)

    def _open_feed_dialog(self):
        """投喂 Token：微信 / 支付宝收款码（仿 V2Live 的可爱向弹窗）。"""
        dlg = tk.Toplevel(self)
        dlg.withdraw()                # 先隐藏，定位后再显示，避免闪一下
        dlg.title("投喂 Token")
        dlg.transient(self)
        # 用软件 logo 替换 Tk 默认的羽毛图标
        try:
            if getattr(sys, "frozen", False):
                dlg.iconbitmap(sys.executable)
            else:
                ico = os.path.join(self.base_dir, "folder_plus.ico")
                if os.path.exists(ico):
                    dlg.iconbitmap(ico)
        except Exception:
            pass
        self._feed_photos = []  # 保持 PhotoImage 引用，避免被 GC 后图片消失

        body = ttk.Frame(dlg, padding=14)
        body.pack(fill="both", expand=True)

        msg = ttk.Label(
            body,
            text="如果这个小工具帮到了你，\n欢迎投喂作者一个 Token 续续命 (๑•̀ㅂ•́)و✧",
            justify="center")
        msg.pack(pady=(0, 12))

        rowd = ttk.Frame(body)
        rowd.pack()
        for img, name, kao in (("qr_wechat.png", "微信", "(๑´ㅂ`๑)"),
                               ("qr_alipay.png", "支付宝", "(≧▽≦)")):
            col = ttk.Frame(rowd)
            col.pack(side="left", padx=12)
            path = _asset_path(img)
            if path:
                # 两张码在 assets/ 内均为 604×604 高清版（RGB，未做调色板量化），
                # 不要再压成 200×200，会糊掉码中间的头像
                photo = tk.PhotoImage(file=path)
                # 屏幕放不下并排两张原图时，按整数倍缩小「显示」（源文件不变）
                if (self.winfo_screenwidth() < photo.width() * 2 + 200
                        or self.winfo_screenheight() < photo.height() + 240):
                    photo = photo.subsample(2, 2)
                self._feed_photos.append(photo)
                pic = ttk.Label(col, image=photo)
            else:
                pic = ttk.Label(col, text="（收款码未随仓库分发）")
            pic.pack()
            ttk.Label(col, text=f"{name} {kao}", justify="center").pack(pady=(8, 0))

        ok = ttk.Button(body, text="谢谢老板 (*^▽^*)", command=dlg.destroy)
        ok.pack(pady=(12, 0))

        # 居中：优先相对父窗口；若超出屏幕则相对屏幕居中；定位后再显示
        dlg.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        dw, dh = dlg.winfo_reqwidth(), dlg.winfo_reqheight()
        px = self.winfo_rootx() + (self.winfo_width() - dw) // 2
        py = self.winfo_rooty() + (self.winfo_height() - dh) // 2
        if px < 0 or px + dw > sw:
            px = max((sw - dw) // 2, 0)
        if py < 0 or py + dh > sh:
            py = max((sh - dh) // 2, 0)
        dlg.geometry(f"{dw}x{dh}+{px}+{py}")
        dlg.deiconify()
        dlg.grab_set()


def _selftest(out_path):
    """无交互自检：打包成 exe 后用它验证「生成 / 撤回 / 记录落盘」全链路。

    用法：批量建文件夹.exe --selftest 结果.txt
    """
    import tempfile
    lines = []
    state = {"ok": True}

    def step(name, cond, extra=""):
        good = bool(cond)
        state["ok"] = state["ok"] and good
        lines.append(("OK   " if good else "FAIL ") + name +
                     (f"   [{extra}]" if extra != "" else ""))

    def quiet(app):
        app._info = lambda *a, **k: None
        app._warn = lambda *a, **k: None
        app._error = lambda *a, **k: None
        app._confirm = lambda *a, **k: True

    try:
        root = tempfile.mkdtemp(prefix="bcf_selftest_")
        work = os.path.join(root, "work")
        os.makedirs(work, exist_ok=True)

        def new_app():
            app = App(base_dir=root)
            app.withdraw()
            app.var_dir.set(work)
            quiet(app)
            return app

        app = new_app()
        app.var_count.set("3")
        app.update_idletasks()
        for i, ent in enumerate(app.name_entries):
            ent.insert(0, "测试%d" % (i + 1))
        app._generate()
        made = [os.path.join(work, "1_测试1"),
                os.path.join(work, "2_测试2"),
                os.path.join(work, "3_测试3")]
        step("生成 3 个文件夹", all(os.path.isdir(p) for p in made))
        step("撤回按钮已点亮", str(app.undo_btn.cget("state")) == "normal")
        step("撤回记录已落盘", os.path.isfile(app.undo_path))
        app.destroy()

        # 模拟重启：新实例应能载入上一轮的撤回记录
        app = new_app()
        step("重启后载入撤回记录",
             len(app._last_created) == 3, len(app._last_created))
        app._undo_generate()
        step("重启后撤回成功", all(not os.path.isdir(p) for p in made))
        step("撤回记录已清除", not os.path.exists(app.undo_path))

        # 非空文件夹：默认只删空的，二次确认拒绝后再检查目录还在
        app.var_count.set("1")
        app.update_idletasks()
        app.name_entries[0].insert(0, "有货")
        app._generate()
        keep = os.path.join(work, "1_有货")
        with open(os.path.join(keep, "a.txt"), "w", encoding="utf-8") as f:
            f.write("x")
        answers = [True, False]          # 撤回=同意；「连内容一起删」=拒绝
        app._confirm = lambda *a, **k: answers.pop(0) if answers else False
        app._undo_generate()
        step("非空文件夹被保护", os.path.isdir(keep))
        app.destroy()

        # 模板与格式
        step("序号格式 01_ 正确", format_prefix(3, FORMAT_MAP["01_"]) == "03_")
        step("序号格式 第1章 正确",
             format_prefix(2, FORMAT_MAP["第1章 "]) == "第2章 ")
        app = new_app()
        cfg = {"count": 2, "start": 5, "format": "一、", "names": ["a", "b"],
               "overwrite": True, "dir": work}
        step("模板可保存", app._save_templates({"t": cfg}))
        step("模板可读取", app._load_templates().get("t", {}).get("count") == 2)
        app._apply_config(cfg)
        step("模板可套用",
             [e.get() for e in app.name_entries] == ["a", "b"])
        app.destroy()

        shutil.rmtree(root, ignore_errors=True)
    except Exception:
        state["ok"] = False
        lines.append("FAIL 自检抛异常：\n" + traceback.format_exc())

    lines.append("RESULT: " + ("PASS" if state["ok"] else "FAIL"))
    try:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except Exception:
        pass
    return 0 if state["ok"] else 1


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--selftest":
        sys.exit(_selftest(sys.argv[2]))
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
