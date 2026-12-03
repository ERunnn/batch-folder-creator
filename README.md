# 批量建文件夹工具 · Batch Folder Creator

[![License](https://img.shields.io/github/license/ERunnn/batch-folder-creator?style=flat-square)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-blue?style=flat-square)](#项目简介)
[![Built with](https://img.shields.io/badge/built%20with-Python%20%2B%20tkinter-2ea44f?style=flat-square)](#附录)

> 序号规则定一次，名字逐行填；一键铺好项目骨架，右键新建文件夹的苦差事交给它。

一个 Windows 单文件 GUI 小工具：在指定目录里，按「**序号前缀 + 你逐行填写的名称**」批量创建空文件夹，用来给项目搭目录骨架。

双击即用，不需要安装 Python，也不需要任何运行库。

**English** — *Batch Folder Creator* is a Windows single-file GUI that creates empty folders in bulk by a numeric prefix plus a list of names you fill line by line. Python + tkinter, no install, no network.
**你可能在找**：批量建文件夹 · 批量新建目录 · 项目目录骨架 · 序号命名文件夹 · batch create folders

## 目录

- [项目简介](#项目简介)
- [功能介绍](#功能介绍)
- [获取与运行](#获取与运行)
- [常见问题](#常见问题)
- [贡献与致谢](#贡献与致谢)
- [附录](#附录)

---

## 项目简介

| | |
|---|---|
| **做什么** | 在指定目录里，按「序号前缀 + 逐行填写的名称」批量创建空文件夹，给项目铺一套有顺序的目录骨架（`01_AEP`、`02_MP3`……） |
| **平台** | Windows 10/11 桌面程序，有单文件 exe，也有 Python 源码 |
| **不做什么** | 不重命名已有文件夹、不做多级嵌套、不导入 Excel / CSV；只建空目录，不往里放文件 |

## 功能介绍

序号规则定一次，名称逐行填，点一下就铺好整批文件夹。

![完整 GUI 截图](docs/screenshot-templates.png)
*完整界面：加载模板后的状态*

![模板操作区局部截图](docs/screenshot-template-detail.png)
*模板操作区：存 / 载 / 删命名模板*

![生成结果示例](docs/example-folders.png)
*生成结果：6 个带序号的文件夹*

- **序号规则**：10 个预设前缀（`1_`、`01_`、`第1章 `、`(1) ` …）；`{n}` 阿拉伯数字可补零 `{n:02d}`、`{cn}` 中文数字（一、二、三…），其余文字原样保留
- **逐行清单**：行数决定数量，每行左侧序号、右侧填名；调数量 / 起始 / 格式时已填名称按行保留；留空只生成序号
- **数量快捷调整**：数量两边有 `−` / `+` 按钮，不用打字；在数量 / 起始里按回车焦点直接跳到第一行名称
- **参数模板**：整套参数存成命名模板，下次下拉一键回填；存在 exe 同目录 `templates.json`，跟着 exe 走，无内置预设
- **覆盖开关**：关时遇同名跳过并记日志，开时确保文件夹存在（不清空已有内容）
- **运行日志**：逐条显示已创建 / 已跳过 / 失败原因，结束可一键打开目标文件夹
- **撤回上次**：一键删除上次由本工具新建的文件夹；只删空文件夹，里面已有内容会自动跳过（不会误删文件，若要连内容一起删会二次确认）。撤回记录存在 exe 同目录 `undo.json`，关掉软件再打开也能撤回；记录过期 / 文件夹已被手动删掉时会提示「没有可撤回的文件夹」
- **界面**：卡片式紧凑布局（440×570 上下），名称列表按行数自动伸缩，滚动条只在真的放不下时出现；行数变化时窗口高度跟着调整，窗口也可自由拉伸

Windows 文件夹名非法字符（`" < > : / \ | ? *`）自动移除。

## 获取与运行

- **直接用（推荐）**：从 [Releases 最新版](https://github.com/ERunnn/batch-folder-creator/releases/latest) 下载 `batch-folder-creator-v1.1.0.exe`（或从仓库下 `dist/批量建文件夹.exe`），双击运行（约 4.9 MB，免安装）。把 exe 放在哪个目录，默认就在哪个目录建文件夹；`templates.json`、`undo.json` 也跟着 exe 走
- **跑源码**：`py -3.12 batch_file_creator.py`（需 Python 3.12 + tkinter）
- **自检**：`批量建文件夹.exe --selftest out.txt`（或 `py -3.12 batch_file_creator.py --selftest out.txt`）在临时目录跑一遍生成 / 撤回 / 重启后撤回 / 非空保护 / 模板读写，结果写进 `out.txt`，不弹窗

<details>
<summary>重新打包成单文件 exe</summary>

```bat
build.bat
```

等价于：

```bat
py -3.12 -m PyInstaller --onefile --windowed --clean --icon folder_plus.ico --add-data "assets;assets" --name 批量建文件夹 batch_file_creator.py
```

注意：WorkBuddy 自带的精简版 Python 3.13 没有 tkinter 和 PyInstaller，请用系统 `py -3.12`。若打包时提示无法覆盖旧的 `dist\批量建文件夹.exe`，先手动删掉或改名旧 exe 再跑。

</details>

## 常见问题

<details>
<summary>勾上「覆盖」会清空已有文件夹里的内容吗？</summary>

不会。覆盖开关执行的是 `os.makedirs(exist_ok=True)`，语义是「确保文件夹存在」，不会删除或清空已有内容；同名文件夹会跳过。

</details>

<details>
<summary>中文数字（一、二、三）为什么到 99 之后变回阿拉伯数字？</summary>

`cn_num` 只覆盖 1–99；序号 ≥100 会回退成阿拉伯数字（`100_` 而非 `一百_`）。这是当前实现的上限，不是 bug。

</details>

<details>
<summary>模板换台电脑还在吗？放在只读目录会怎样？</summary>

模板写在 exe 同目录的 `templates.json`，跟着 exe 走，拷到 U 盘或另一台电脑都还在。但若 exe 放在只读目录（如 `Program Files`），保存模板会失败并弹错。

</details>

<details>
<summary>两个文件夹名字填成一样会怎样？</summary>

名称清洗是直接删除非法字符、**不检测清单内重名**；填了两个相同名字时，后者会被跳过（日志里记为已跳过）。

</details>

## 贡献与致谢

**反馈与贡献**

- 遇到问题请到 [Issues](https://github.com/ERunnn/batch-folder-creator/issues) 提交，附上出错截图、复现步骤与 Windows 版本。
- 欢迎 Pull Request；说明改动影响的行为即可。改完可跑一遍自检：`py -3.12 batch_file_creator.py --selftest out.txt`（生成 / 撤回 / 重启后撤回 / 非空保护 / 模板读写，12 项），`docs/make_screenshot.py` 可复跑截图并含回填断言。

**致谢**

- 界面基于 Python 标准库 [tkinter](https://docs.python.org/3/library/tkinter.html)。
- 应用图标由 [Pillow](https://python-pillow.org/) 绘制并手工拼装多尺寸 ICO（`make_icon.py`）。
- 本仓库代码采用 [MIT License](LICENSE)。

## 附录

- **文件构成**：`batch_file_creator.py`（主程序，仅标准库 tkinter）、`dist/批量建文件夹.exe`（约 4.9 MB 成品）、`make_icon.py`（用 Pillow 生成 ICO）、`folder_plus.ico`（9 个尺寸 16–256px 图标）、`build.bat`（一键打包）、`批量建文件夹.spec`（极限精简构建配置：剔冗余模块 + 裁 Tcl/Python 冗余编码与运行时数据 + UPX 压二进制）、`docs/`（截图与可复跑截图脚本 `make_screenshot.py`）、`templates.json`（运行时生成的参数模板，随 exe 走）、`undo.json`（运行时生成的撤回记录，随 exe 走）
- **技术栈**：仅 Python 标准库 tkinter；PyInstaller 单文件、无控制台窗口；成品 `dist/批量建文件夹.exe` 约 4.9 MB（界面为卡片式布局；spec 精简：剔除未被调用的间接依赖、裁掉 Tcl 时区/多语言编码与 Python 冗余编码模块，并用 UPX 压缩运行时二进制、二维码收款图 8 色量化）；构建脚本 `build.bat` 调用 `批量建文件夹.spec`（若 `tools\upx\upx.exe` 存在则用 UPX 压二进制，否则自动降级到约 6.2 MB）；图标由 `make_icon.py` 生成 `folder_plus.ico`
- **实测过 / 没实测过**：`--selftest` 12 项（真实 mkdir、撤回、重启后载入 undo.json 再撤回、非空目录保护、模板存/读/套用）在源码与 exe 上均 PASS；纯函数断言（中文数字到 99、各预设、非法字符清洗）、ICO 二进制 9 帧解析、`py_compile`、`docs/make_screenshot.py` 真实启动 GUI 抓图并含模板回填断言均通过；2026-12-03 界面重排 + 体积精简（5.24→4.93 MB）另做探针验证：Tk 探针（Tk 8.6.15、可用编码含 `cp936`/`utf-8`、`clock` 可用）、App 级探针（真实 `App` 实例跑分步改数量保留名称、模板载入、投喂弹窗读本地 200×200 收款码、真实生成目录）在非 UPX 与 UPX 两种配置下均通过；正式 exe 启动后 Windows 枚举到「批量建文件夹工具」窗口（440×570）。踩坑记录：`urllib`（`pathlib` 依赖）、`clock.tcl`、Python `encodings.cp437`（zipfile 解码 zip 条目名的默认编码）、`zipfile`（PyInstaller 的 `pyi_rth_inspect` 运行钩子硬依赖）四者不可剔除；删除 `text.tcl`（即去掉运行日志窗口）实测仅省 9 KB，不值得牺牲功能；人工交互手感（鼠标点击、滚轮、DPI 缩放）、exe 图标在任务栏 / 桌面显示、同类工具对比（仅网页检索）未经逐一实测
- **已知局限**：`cn_num` 仅 1–99，≥100 回退阿拉伯数字；名称清洗不查清单内重名，同名时后者被跳过；覆盖=确保存在而不清空；仅 Windows（`os.startfile` / `iconbitmap` / Windows 非法字符集）；`templates.json` 在只读目录保存会失败并弹错；模板无导入导出、无版本迁移
- **同类工具**：[FolderMaker](https://github.com/fayaznaim/FolderMaker)（C# 单 exe，固定前缀加数字，无格式模板串 / 中文数字 / 参数模板）、[bulk-folder-creator](https://github.com/Harikumarthapa/bulk-folder-creator)（浏览器 Web 工具，导出 ZIP/.bat，不直接建目录）、[汇帮批量建文件夹](https://www.huibang168.com/createfile/detail/tWz9XuukLTcl) 等国产闭源工具、[Bulk Rename Utility](https://www.bulkrenameutility.co.uk/)（主业重命名）、PowerShell / Excel + .bat（系统自带，无界面）；2026-11-14 检索，**未逐一安装实测**
- **许可**：代码 [MIT](LICENSE) · Copyright (c) 2026 Huang Yirun
- **更新记录**：以 git 提交历史为准

<!-- AI-BRIEF:START
定位/受众：Windows 单文件 GUI，按「序号前缀 + 逐行填写名」批量建空文件夹搭项目骨架；面向个人项目目录规范化，无 CLI/库/API，入口 batch_file_creator.py 的 main() 直接起 Tk。
差异1（可核实）：序号前缀是可编辑模板串，FORMAT_PRESETS 支持 {n}、{n:02d} 补零与 {cn} 中文数字；检索到的同类 https://github.com/fayaznaim/FolderMaker 与 https://github.com/Harikumarthapa/bulk-folder-creator 多为固定前缀加数字或补零，此差异未经逐一安装实测。
差异2（可核实）：名称清单是逐行 Entry 列表（rebuild_rows），非多行文本框粘贴；整套参数可存/载/删为命名模板（_collect_config / _apply_config，文件 templates.json，无内置预设）。
技术：仅 Python 标准库 tkinter，卡片式紧凑界面；PyInstaller 单文件且无控制台窗口；成品 dist/批量建文件夹.exe 约 4.9 MB（spec 精简：剔冗余间接依赖 + 裁 Tcl/Python 冗余编码与运行时数据 + UPX 压二进制；保留 urllib、clock.tcl、cp437、cp936、zipfile 等硬依赖）；构建 build.bat 调 批量建文件夹.spec；图标 make_icon.py 生成 folder_plus.ico。
已实测：`--selftest` 12 项（生成/撤回/重启后载入 undo.json 再撤回/非空保护/模板存读套用）在源码与 exe 上均 PASS；纯函数断言、ICO 二进制 9 帧解析、py_compile 均通过；docs/make_screenshot.py 真实启动 GUI 并抓 docs/screenshot-templates.png，内含模板回填断言。
未验证：人工交互（鼠标点击、滚轮滚动、DPI 缩放）未经人手逐项验证；exe 图标在任务栏/桌面的显示效果未验证；同类工具对比仅基于网页检索。
局限1：cn_num 仅 1..99，>=100 回退阿拉伯数字；sanitize 直接删非法字符且不检测清单内重名，同名时后项被跳过。
局限2：勾选覆盖时执行 os.makedirs(exist_ok=True)，不清空已有内容，语义是「确保存在」而非重建。
局限3：仅 Windows（os.startfile / iconbitmap / Windows 非法字符集）；templates.json 写在 exe 同目录，目录只读时保存模板失败并弹错。
局限4：仓库无 tests/，可复跑的只有 `--selftest`（12 项断言）与 docs/make_screenshot.py；模板无导入导出、无版本迁移；undo.json 记录的是上一次生成的目录，手动删改后撤回会跳过并提示。
维护注意：make_icon.py 手工拼 ICO 二进制，因 PIL 的 save(sizes=..., append_images=...) 只写首帧，曾导致图标仅 16px 而糊；_on_canvas_configure 须同时钉 rows_frame 宽度，否则逐行 Entry 溢出卡片。
git 历史：截至 2026-11-14 共 9 条提交（初始提交 → README 按同结构重写 → 界面居中、收款码预置 200x200、移除运行时 PIL 等修复）；简报事实取自当前文件、README.md 与 docs/ 截图。
AI-BRIEF:END -->
