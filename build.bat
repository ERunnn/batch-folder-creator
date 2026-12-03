@echo off
REM 一键打包为单文件 exe（需已安装 Python 3.12 与 pyinstaller）
REM 用法：双击本文件，或在该目录执行 build.bat
REM
REM 体积：带 UPX 约 5.0 MB；未找到 UPX 时自动降级为不压缩（约 6.3 MB）。
REM 想要极限体积：把 upx.exe 放到本目录的 tools\upx\ 下（该目录不入库）。

setlocal
where py >nul 2>nul
if %errorlevel%==0 (
    set PY=py -3.12
) else (
    set PY=python
)

set UPXARG=--noupx
if exist "tools\upx\upx.exe" (
    set UPXARG=--upx-dir "tools\upx"
    echo [UPX] 使用 tools\upx\upx.exe 压缩二进制
) else (
    echo [提示] 未找到 tools\upx\upx.exe，跳过 UPX；体积约 6.3 MB 而非 5.0 MB
)

%PY% -m PyInstaller %UPXARG% --clean --noconfirm "批量建文件夹.spec"

echo.
echo 打包完成，exe 位于 dist\批量建文件夹.exe
pause
endlocal
