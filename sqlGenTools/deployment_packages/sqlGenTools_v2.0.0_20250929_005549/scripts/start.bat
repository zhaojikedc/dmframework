@echo off
chcp 65001 >nul 2>&1
set PYTHONIOENCODING=utf-8
set PYTHONLEGACYWINDOWSFSENCODING=0

echo.
echo ==========================================
echo   sqlGenTools v2.0.0 - 生产环境启动
echo ==========================================
echo.

REM 切换到应用目录
cd /d "%~dp0app"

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
python -c "import streamlit; import fastapi; import chromadb" >nul 2>&1
if errorlevel 1 (
    echo [信息] 自动安装依赖...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [错误] 依赖安装失败
        pause
        exit /b 1
    )
)

REM 检查配置文件
if not exist ".env" (
    echo [信息] 创建配置文件...
    copy "..\config\env_example.env" ".env" >nul
    echo [重要] 请编辑 .env 文件配置API密钥
)

REM 启动选择
echo 请选择启动方式:
echo 1. Web界面 (推荐)
echo 2. API服务器
echo 3. 完整服务 (Web + API)
echo.
set /p choice="请输入选择 (1-3): "

if "%choice%"=="1" (
    echo [信息] 启动Web界面...
    echo [信息] 访问地址: http://localhost:8501
    python -m streamlit run final_enhanced_web.py --server.port 8501
) else if "%choice%"=="2" (
    echo [信息] 启动API服务器...
    echo [信息] 访问地址: http://localhost:8000
    echo [信息] API文档: http://localhost:8000/docs
    python simple_api_server_enhanced.py
) else if "%choice%"=="3" (
    echo [信息] 启动完整服务...
    echo [信息] Web界面: http://localhost:8501
    echo [信息] API服务: http://localhost:8000
    start /B python simple_api_server_enhanced.py
    timeout /t 3 >nul
    python -m streamlit run final_enhanced_web.py --server.port 8501
) else (
    echo [错误] 无效选择
    pause
    exit /b 1
)

pause
