@echo off
chcp 65001 >nul 2>&1
set PYTHONIOENCODING=utf-8

echo.
echo ========================================
echo   SQL生成工具 - 一键启动
echo ========================================
echo.

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请先安装Python 3.8+
    echo 下载: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM 首次安装依赖
if not exist ".installed" (
    echo [信息] 首次启动，正在安装依赖...
    python 增强便携安装器.py
    if errorlevel 1 (
        echo [错误] 依赖安装失败
        pause
        exit /b 1
    )
    echo 安装完成 > .installed
)

REM 启动应用
echo [信息] 启动SQL生成工具...
echo [信息] Web界面: http://localhost:8501
echo [信息] 按 Ctrl+C 停止服务
echo.
python start.py vector
