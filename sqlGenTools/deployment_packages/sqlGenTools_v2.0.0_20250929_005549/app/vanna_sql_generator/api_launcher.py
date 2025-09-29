"""
API服务启动器
"""
import uvicorn
import sys
from pathlib import Path

def start_api():
    """启动API服务"""
    try:
        # 获取包目录
        package_dir = Path(__file__).parent
        
        # 导入API应用
        from .api.main import app, config
        
        print(f"🚀 启动Vanna SQL生成器API服务...")
        print(f"📍 访问地址: http://{config.API_HOST}:{config.API_PORT}")
        print(f"📖 API文档: http://{config.API_HOST}:{config.API_PORT}/docs")
        
        # 启动服务
        uvicorn.run(
            app,
            host=config.API_HOST,
            port=config.API_PORT,
            log_level=config.LOG_LEVEL.lower()
        )
        
    except Exception as e:
        print(f"❌ 启动API服务失败: {str(e)}")
        sys.exit(1)

def main():
    """主函数"""
    start_api()

if __name__ == "__main__":
    main()

