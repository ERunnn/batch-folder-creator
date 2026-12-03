# -*- mode: python ; coding: utf-8 -*-
# 批量建文件夹 —— 极限精简构建配置
# 用法：py -3.12 -m PyInstaller --clean --noconfirm "批量建文件夹.spec"
#
# 精简依据（2026-12-03 实测，均有验证记录）：
#   1) 剔除纯间接依赖：ssl/hashlib/email/http/ctypes/lzma/bz2/decimal 等，
#      程序不使用，均被标准库条件导入拖入（含 libcrypto-3.dll 5.1MB）。
#   2) 必须保留 urllib：Python 3.12 的 pathlib -> urllib.parse 是 PyInstaller
#      启动 hook 的硬依赖，剔除会导致 exe 直接 ModuleNotFoundError。
#   3) 必须保留 clock.tcl：Tcl 的 clock 命令依赖它，删除后 clock 调用报错。
#   4) 剔除 Tcl 时区数据 tzdata（~1MB）、tcltest/http 测试网络包、日韩繁编码，
#      保留 cp936 与 gb 系列简体编码。
#
# 实测：9.96 MB -> 6.7 MB 量级；App 级探针（真实 App 实例跑全链路）全部通过。

import os

try:
    D = SPECPATH
except NameError:
    D = os.path.dirname(os.path.abspath(SPEC))

a = Analysis(
    [os.path.join(D, "batch_file_creator.py")],
    pathex=[D],
    binaries=[],
    datas=[(os.path.join(D, "assets"), "assets")],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # 网络 / 加密 / 压缩 / 测试 / 交互式调试模块：程序完全不使用
        "ssl", "hashlib", "_hashlib",
        "lzma", "_lzma", "bz2", "_bz2",
        "email", "http",
        "decimal", "_decimal", "ctypes",
        "unittest", "doctest", "pydoc",
        "turtle", "curses", "asyncio",
        "multiprocessing", "xml",
        "unicodedata",
        # 注意：不要在此加入 urllib / encodings.idna
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

# ---- Tcl 数据裁剪（只动运行时数据，不改任何 Python 行为）----
_DROP_PREFIX = (
    "_tcl_data\\tzdata\\",      # 时区数据 ~1MB，工具不处理日期/时区
    "tcl8\\8.5\\tcltest",       # Tcl 测试框架
    "tcl8\\8.6\\http",          # Tcl HTTP 客户端包
)
_DROP_ENC = {
    # 日 / 韩 / 繁体编码；简体（cp936、gb2312、gb2312-raw、euc-cn）全部保留
    "big5.enc", "cns11643.enc", "cp949.enc", "cp950.enc",
    "euc-jp.enc", "euc-kr.enc", "gb12345.enc",
    "jis0208.enc", "jis0212.enc", "cp932.enc",
    "macJapan.enc", "shiftjis.enc", "ksc5601.enc",
}


def _keep(dest):
    n = str(dest).replace("/", "\\")
    for p in _DROP_PREFIX:
        if n.startswith(p):
            return False
    if n.startswith("_tcl_data\\encoding\\") and os.path.basename(n) in _DROP_ENC:
        return False
    return True


_before = len(a.datas)
a.datas = [x for x in a.datas if _keep(x[0])]
print("[slim] datas %d -> %d (剔除 %d 项)" % (_before, len(a.datas), _before - len(a.datas)))

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="批量建文件夹",
    debug=False,
    bootloader_ignore_signals=False,
    strip=True,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[os.path.join(D, "folder_plus.ico")],
)
