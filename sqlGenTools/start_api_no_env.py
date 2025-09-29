#!/usr/bin/env python3
"""
API服务器启动脚本 - 无需.env文件
允许在没有预配置AI模型密钥的情况下启动API服务
客户端可以通过环境变量或直接配置提供API密钥
"""
import os
import sys
import uvicorn
from pathlib import Path

def setup_minimal_env():
    """设置最小环境配置"""
    # 设置基本环境变量，避免启动失败
    env_defaults = {
        "MODEL_PROVIDER": "deepseek",
        "MODEL_NAME": "deepseek-coder",
        "API_HOST": "0.0.0.0",
        "API_PORT": "8000",
        "DEBUG": "False",
        "VECTOR_DB_TYPE": "chromadb",
        "CHROMA_PERSIST_DIRECTORY": "./chroma_db",
        "DATABASE_URL": "sqlite:///./test.db",
        "DATABASE_TYPE": "sqlite",
        # 设置空的API密钥（服务端会检查并提示）
        "OPENAI_API_KEY": "",
        "DEEPSEEK_API_KEY": "",
        "CLAUDE_API_KEY": "",
        "QWEN_API_KEY": "",
        "ZHIPU_API_KEY": "",
        "MOONSHOT_API_KEY": "",
        # 兼容性设置
        "ANONYMIZED_TELEMETRY": "false",
        "CHROMA_TELEMETRY": "false"
    }
    
    for key, value in env_defaults.items():
        if not os.getenv(key):
            os.environ[key] = value

def check_dependencies():
    """检查必要依赖"""
    required_modules = [
        "fastapi",
        "uvicorn", 
        "chromadb",
        "requests",
        "pandas"
    ]
    
    missing = []
    for module in required_modules:
        try:
            __import__(module)
        except ImportError:
            missing.append(module)
    
    if missing:
        print(f"❌ 缺少必要依赖: {', '.join(missing)}")
        print("💡 请运行: pip install -r requirements.txt")
        return False
    
    return True

def print_startup_info():
    """打印启动信息"""
    print("🚀 sqlGenTools API服务器 - 免配置启动")
    print("=" * 50)
    print("💡 特性:")
    print("   ✅ 无需预配置.env文件")
    print("   ✅ 支持客户端独立配置API密钥")
    print("   ✅ 向量搜索和SQL修复功能")
    print("   ✅ 完整的REST API接口")
    print()
    print("📍 服务地址:")
    print(f"   API文档: http://localhost:8000/docs")
    print(f"   健康检查: http://localhost:8000/health")
    print(f"   Swagger UI: http://localhost:8000/redoc")
    print()
    print("🔧 客户端使用:")
    print("   python enhanced_api_client_with_key.py --demo")
    print("   python enhanced_api_client_with_key.py --api-key sk-xxx --question '查询用户'")
    print()
    print("⚠️ 注意:")
    print("   服务器可以无密钥启动，但客户端需要提供API密钥才能生成SQL")
    print("=" * 50)

def main():
    """主函数"""
    print_startup_info()
    
    # 检查依赖
    if not check_dependencies():
        return 1
    
    # 设置最小环境
    setup_minimal_env()
    
    # 检查API服务器文件
    api_server_file = "simple_api_server_enhanced.py"
    if not Path(api_server_file).exists():
        print(f"❌ 未找到API服务器文件: {api_server_file}")
        return 1
    
    try:
        # 启动API服务器
        print("🚀 正在启动API服务器...")
        
        # 动态导入API服务器模块
        sys.path.insert(0, '.')
        import simple_api_server_enhanced
        
        # 启动uvicorn服务器
        uvicorn.run(
            simple_api_server_enhanced.app,
            host=os.getenv("API_HOST", "0.0.0.0"),
            port=int(os.getenv("API_PORT", "8000")),
            log_level="info"
        )
        
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
        return 0
    except Exception as e:
        print(f"❌ 启动失败: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
