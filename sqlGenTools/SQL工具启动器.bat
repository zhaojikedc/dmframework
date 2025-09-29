@echo off
chcp 65001 >nul 2>&1
set PYTHONIOENCODING=utf-8
set PYTHONLEGACYWINDOWSFSENCODING=0

echo.
echo ==========================================
echo   SQL生成工具 - Windows 一键启动
echo ==========================================
echo.

REM 调用Python启动器（跨平台）
python PySQL启动器.py

if errorlevel 1 (
    echo.
    echo [提示] 如果遇到python命令未找到的问题:
    echo 1. 检查系统PATH中是否有python
    echo 2. 尝试用 python3 替代 python
    echo 3. 手动安装Python 3.8+: https://www.python.org/downloads/
    echo 4. 重新安装时勾选 "Add Python to PATH"
    echo.
    pause
)
