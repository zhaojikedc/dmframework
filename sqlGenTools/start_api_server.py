#!/usr/bin/env python3
"""
API服务器启动脚本
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import uvicorn
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def start_api_server():
    """启动API服务器"""
    try:
        print("🚀 启动Vanna SQL生成器API服务器...")
        print("📍 访问地址: http://localhost:8000")
        print("📖 API文档: http://localhost:8000/docs")
        print("🔍 健康检查: http://localhost:8000/health")
        print("=" * 60)
        
        # 启动FastAPI应用
        uvicorn.run(
            "vanna_sql_generator.api.main:app",
            host="0.0.0.0",
            port=8000,
            reload=False,
            log_level="info"
        )
        
    except Exception as e:
        print(f"❌ 启动API服务器失败: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    start_api_server()

