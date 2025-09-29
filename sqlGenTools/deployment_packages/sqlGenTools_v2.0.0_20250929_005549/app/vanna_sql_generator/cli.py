"""
Vanna SQL生成器命令行接口
"""
import argparse
import sys
import os
import logging
from pathlib import Path

def setup_logging(level="INFO"):
    """设置日志"""
    logging.basicConfig(
        level=getattr(logging, level),
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

def cmd_setup():
    """设置环境和数据库"""
    print("🚀 设置Vanna SQL生成器环境...")
    
    try:
        from .utils.installer import setup_environment
        from .utils.database_setup import setup_sample_database
        
        # 设置环境
        print("📝 设置环境配置...")
        setup_environment()
        
        # 设置数据库
        print("💾 设置示例数据库...")
        setup_sample_database()
        
        print("✅ 环境设置完成!")
        print("\n📖 下一步:")
        print("1. 编辑 .env 文件，配置您的AI模型API密钥")
        print("2. 运行: vanna-web 启动Web界面")
        print("3. 或运行: vanna-api 启动API服务")
        
    except Exception as e:
        print(f"❌ 环境设置失败: {str(e)}")
        sys.exit(1)

def cmd_web():
    """启动Web界面"""
    print("🖥️ 启动Vanna SQL生成器Web界面...")
    
    try:
        from .web_launcher import start_web
        start_web()
    except Exception as e:
        print(f"❌ 启动Web界面失败: {str(e)}")
        sys.exit(1)

def cmd_api():
    """启动API服务"""
    print("🔌 启动Vanna SQL生成器API服务...")
    
    try:
        from .api_launcher import start_api
        start_api()
    except Exception as e:
        print(f"❌ 启动API服务失败: {str(e)}")
        sys.exit(1)

def cmd_test():
    """运行测试"""
    print("🧪 运行Vanna SQL生成器测试...")
    
    try:
        from .utils.tester import run_all_tests
        success = run_all_tests()
        if success:
            print("✅ 所有测试通过!")
        else:
            print("❌ 部分测试失败")
            sys.exit(1)
    except Exception as e:
        print(f"❌ 测试运行失败: {str(e)}")
        sys.exit(1)

def cmd_demo():
    """运行演示"""
    print("🎯 运行Vanna SQL生成器演示...")
    
    try:
        from .utils.demo_runner import run_demo
        run_demo()
    except Exception as e:
        print(f"❌ 演示运行失败: {str(e)}")
        sys.exit(1)

def cmd_version():
    """显示版本信息"""
    from . import get_version, get_info
    
    info = get_info()
    print(f"📦 {info['name']} v{info['version']}")
    print(f"📝 {info['description']}")
    print(f"👤 作者: {info['author']}")

def main():
    """主命令行接口"""
    parser = argparse.ArgumentParser(
        description="Vanna SQL生成器 - 智能SQL生成工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  vanna-sql setup     # 初始化环境和数据库
  vanna-sql web       # 启动Web界面
  vanna-sql api       # 启动API服务
  vanna-sql test      # 运行测试
  vanna-sql demo      # 运行演示
  vanna-sql version   # 显示版本信息

更多信息请访问: https://github.com/your-repo/vanna-sql-generator
        """
    )
    
    parser.add_argument(
        "command",
        choices=["setup", "web", "api", "test", "demo", "version"],
        help="要执行的命令"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="日志级别"
    )
    
    parser.add_argument(
        "--config",
        help="配置文件路径"
    )
    
    args = parser.parse_args()
    
    # 设置日志
    setup_logging(args.log_level)
    
    # 执行命令
    commands = {
        "setup": cmd_setup,
        "web": cmd_web,
        "api": cmd_api,
        "test": cmd_test,
        "demo": cmd_demo,
        "version": cmd_version
    }
    
    try:
        commands[args.command]()
    except KeyboardInterrupt:
        print("\n👋 操作被用户中断")
    except Exception as e:
        print(f"❌ 命令执行失败: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()

