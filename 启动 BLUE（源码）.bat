@echo off
chcp 65001 >nul
cd /d "%~dp0"

where pythonw >nul 2>nul
if errorlevel 1 (
    echo 没找到 Python。请先安装 Python 3.10+，安装时勾选 "Add python.exe to PATH"。
    pause
    exit /b 1
)

python -c "import PIL, tkinterdnd2" >nul 2>nul
if errorlevel 1 (
    echo 正在安装 Pillow / tkinterdnd2...
    python -m pip install pillow tkinterdnd2
    if errorlevel 1 (
        echo 依赖安装失败，请手动运行：python -m pip install pillow tkinterdnd2
        pause
        exit /b 1
    )
)

start "" pythonw skin_head_gui.py
