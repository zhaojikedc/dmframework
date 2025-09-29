@echo off
chcp 65001 >nul 2>&1
set PYTHONIOENCODING=utf-8
set PYTHONLEGACYWINDOWSFSENCODING=0

echo.
echo =====================================
echo  SQL生成工具 - 便携式启动
echo =====================================
echo.

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请先安装Python 3.8+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM 检查依赖
echo [信息] 检查依赖包...
python -c "import streamlit; import pandas; import sqlalchemy" >nul 2>&1
if errorlevel 1 (
    echo [信息] 自动安装依赖...
    python portable_installer.py
    if errorlevel 1 (
        echo [错误] 依赖安装失败
        pause
        exit /b 1
    )
)

REM 检查配置文件
if not exist ".env" (
    echo [信息] 创建配置文件...
    copy env_example.env .env >nul
    echo [重要] 请编辑 .env 文件配置API密钥
)

REM 启动应用
echo [信息] 启动SQL生成工具...
echo [信息] 访问地址: http://localhost:8501
echo [信息] 按 Ctrl+C 停止服务
echo.

python start.py vector
pause
