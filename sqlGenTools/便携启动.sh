#!/bin/bash
export PYTHONIOENCODING=utf-8

echo "====================================="
echo " SQL生成工具 - 便携式启动"
echo "====================================="
echo

# 检查Python
if ! command -v python &> /dev/null; then
    echo "[错误] 未找到Python，请先安装Python 3.8+"
    exit 1
fi

# 检查依赖
echo "[信息] 检查依赖包..."
python -c "import streamlit; import pandas; import sqlalchemy" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "[信息] 自动安装依赖..."
    python portable_installer.py
    if [ $? -ne 0 ]; then
        echo "[错误] 依赖安装失败"
        exit 1
    fi
fi

# 检查配置文件
if [ ! -f ".env" ]; then
    echo "[信息] 创建配置文件..."
    cp env_example.env .env 2>/dev/null
    echo "[重要] 请编辑 .env 文件配置API密钥"
fi

# 启动应用
echo "[信息] 启动SQL生成工具..."
echo "[信息] 访问地址: http://localhost:8501"
echo "[信息] 按 Ctrl+C 停止服务"
echo

python start.py vector
