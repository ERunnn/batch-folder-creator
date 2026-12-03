# -*- mode: python ; coding: utf-8 -*-
# 批量建文件夹 —— 极限精简构建配置（v2：UPX 压二进制 + encodings 白名单 + Tcl 数据精修）
# 用法：py -3.12 -m PyInstaller --upx-dir <UPX目录> --clean --noconfirm "批量建文件夹.spec"
#
# 精简依据（2026-12-03 实测，均有验证记录）：
#   1) excludes 剔除纯间接依赖：ssl/hashlib/email/http/ctypes/lzma/bz2/decimal 等
#      （其中 libcrypto-3.dll 单项 5.1MB，程序不联网不加密，纯属被条件导入拖入）。
#   2) 硬约束：urllib 不能剔 —— Python 3.12 的 pathlib -> urllib.parse 是
#      PyInstaller 启动 hook 的硬依赖，剔了 exe 直接 ModuleNotFoundError。
#   3) 硬约束：clock.tcl 不能剔 —— Tcl 的 clock 命令依赖它。
#   4) encodings 白名单：Python 自带 122 个编码模块（557KB），只保留中文/UTF/控制台
#      实际需要的；未列出的自动排除（扫描解释器 encodings 目录生成，不写死名单）。
#   5) Tcl 数据：剔时区 tzdata(~1MB)、tcltest/http 包、日韩繁编码、非中英文消息目录、
#      内置 logo/safe 解释器等；中文编码保留 cp936。
#   6) UPX 压二进制：python312.dll 6.62->1.73MB、tcl86t 1.76->0.65、tk86t 1.52->0.62。
#      注意：必须用 upx=True 压二进制，而不是对最终 exe 再 UPX（后者仅省 2.3%）。
#
# 实测：9.96 MB -> 5.0 MB 量级；Tk 探针 + App 全链路探针 + 真机窗口枚举均通过。

import os
import sys

try:
    D = SPECPATH
except NameError:
    D = os.path.dirname(os.path.abspath(SPEC))

# ---- Python encodings 白名单（未列出的自动排除）----
_KEEP_ENC = {
    "__init__", "aliases", "ascii", "base64_codec", "charmap", "hex_codec",
    # cp437：zipfile 解码 zip 条目名的默认编码（ZIP 规范），硬依赖，不能剔
    "cp437",
    "cp936", "cp1252", "cp65001", "gb2312", "gb18030", "gbk",
    "idna", "latin_1", "mbcs", "oem",
    "raw_unicode_escape", "unicode_escape", "undefined",
    "utf_16", "utf_16_be", "utf_16_le",
    "utf_32", "utf_32_be", "utf_32_le",
    "utf_8", "utf_8_sig",
}
_drop_enc = []
try:
    _enc_dir = os.path.join(sys.base_prefix, "Lib", "encodings")
    for _f in sorted(os.listdir(_enc_dir)):
        if _f.endswith(".py"):
            _n = _f[:-3]
            if _n not in _KEEP_ENC:
                _drop_enc.append("encodings." + _n)
except Exception:
    _drop_enc = []   # 扫描失败则跳过此优化，保证构建可继续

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
    ] + _drop_enc,
    noarchive=False,
    optimize=2,
)
pyz = PYZ(a.pure)

# ---- Tcl/Tk 运行时数据裁剪 ----
_DROP_PREFIX = (
    "_tcl_data\\tzdata\\",       # 时区数据 ~1MB，工具不处理日期/时区
    "tcl8\\8.5\\tcltest",        # Tcl 测试框架
    "tcl8\\8.6\\http",           # Tcl HTTP 客户端包
    "tcl8\\8.5\\msgcat",         # 8.5 版消息目录（8.6 自带）
)
# 日 / 韩 / 繁体 / 冗余简体编码；只保留 cp936（已覆盖中文）
_DROP_ENC_TCL = {
    "big5.enc", "cns11643.enc", "cp949.enc", "cp950.enc",
    "euc-jp.enc", "euc-kr.enc", "gb12345.enc",
    "jis0208.enc", "jis0212.enc", "cp932.enc",
    "macJapan.enc", "shiftjis.enc", "ksc5601.enc",
    "gb2312.enc", "gb2312-raw.enc", "euc-cn.enc",
}
# 非中英文消息目录（Tcl/Tk 对话框本地化，缺了自动回落英文）
_DROP_MSG_LANG = {
    "af.msg", "bg.msg", "ca.msg", "cs.msg", "da.msg", "de.msg", "el.msg",
    "en_gb.msg", "eo.msg", "es.msg", "et.msg", "eu.msg", "fi.msg", "fr.msg",
    "ga.msg", "gl.msg", "gv.msg", "hi.msg", "hr.msg", "hu.msg", "id.msg",
    "is.msg", "it.msg", "ja.msg", "ko.msg", "lt.msg", "lv.msg", "mk.msg",
    "mr.msg", "ms.msg", "nb.msg", "nl.msg", "nn.msg", "pl.msg", "pt.msg",
    "pt_br.msg", "ro.msg", "ru.msg", "sk.msg", "sl.msg", "sr.msg", "sv.msg",
    "ta.msg", "te.msg", "th.msg", "tr.msg", "uk.msg", "vi.msg", "zh_tw.msg",
}
_DROP_EXACT = {
    "_tk_data\\images\\logo.eps",   # Tk 内置 logo，未被使用
    "_tcl_data\\safe.tcl",          # 仅 safe interp 用，未被使用
}


def _keep(dest):
    n = str(dest).replace("/", "\\")
    if n in _DROP_EXACT:
        return False
    for p in _DROP_PREFIX:
        if n.startswith(p):
            return False
    base = os.path.basename(n)
    if n.startswith("_tcl_data\\encoding\\") and base in _DROP_ENC_TCL:
        return False
    if ("\\msgs\\" in n or "\\msg\\" in n) and base in _DROP_MSG_LANG:
        return False
    return True


_before = len(a.datas)
a.datas = [x for x in a.datas if _keep(x[0])]
print("[slim] datas %d -> %d (剔除 %d 项)" % (_before, len(a.datas), _before - len(a.datas)))
print("[slim] encodings 剔除 %d 项" % len(_drop_enc))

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
    upx=True,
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
