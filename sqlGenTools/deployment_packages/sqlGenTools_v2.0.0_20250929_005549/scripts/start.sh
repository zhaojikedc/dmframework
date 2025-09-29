#!/bin/bash
# sqlGenTools v2.0.0 - 生产环境启动脚本

export PYTHONIOENCODING=utf-8

echo ""
echo "=========================================="
echo "  sqlGenTools v2.0.0 - 生产环境启动"
echo "=========================================="
echo ""

# 切换到应用目录
cd "$(dirname "$0")/../app"

# 检查Python
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未找到Python3，请先安装Python 3.8+"
    exit 1
fi

# 检查依赖
echo "[信息] 检查依赖包..."
python3 -c "import streamlit; import fastapi; import chromadb" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "[信息] 自动安装依赖..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "[错误] 依赖安装失败"
        exit 1
    fi
fi

# 检查配置文件
if [ ! -f ".env" ]; then
    echo "[信息] 创建配置文件..."
    cp "../config/env_example.env" ".env"
    echo "[重要] 请编辑 .env 文件配置API密钥"
fi

# 启动选择
echo "请选择启动方式:"
echo "1. Web界面 (推荐)"
echo "2. API服务器"
echo "3. 完整服务 (Web + API)"
echo ""
read -p "请输入选择 (1-3): " choice

case $choice in
    1)
        echo "[信息] 启动Web界面..."
        echo "[信息] 访问地址: http://localhost:8501"
        python3 -m streamlit run final_enhanced_web.py --server.port 8501
        ;;
    2)
        echo "[信息] 启动API服务器..."
        echo "[信息] 访问地址: http://localhost:8000"
        echo "[信息] API文档: http://localhost:8000/docs"
        python3 simple_api_server_enhanced.py
        ;;
    3)
        echo "[信息] 启动完整服务..."
        echo "[信息] Web界面: http://localhost:8501"
        echo "[信息] API服务: http://localhost:8000"
        python3 simple_api_server_enhanced.py &
        sleep 3
        python3 -m streamlit run final_enhanced_web.py --server.port 8501
        ;;
    *)
        echo "[错误] 无效选择"
        exit 1
        ;;
esac
