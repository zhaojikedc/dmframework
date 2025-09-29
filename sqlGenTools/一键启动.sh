#!/bin/bash
export PYTHONIOENCODING=utf-8

echo "========================================"
echo "  SQL生成工具 - 一键启动"
echo "========================================"
echo

# 检查Python
if ! command -v python &> /dev/null; then
    echo "[错误] 未找到Python，请先安装Python 3.8+"
    exit 1
fi

# 首次安装依赖
if [ ! -f ".installed" ]; then
    echo "[信息] 首次启动，正在安装依赖..."
    python 增强便携安装器.py
    if [ $? -ne 0 ]; then
        echo "[错误] 依赖安装失败"
        exit 1
    fi
    echo "安装完成" > .installed
fi

# 启动应用
echo "[信息] 启动SQL生成工具..."
echo "[信息] Web界面: http://localhost:8501"
echo
python start.py vector
