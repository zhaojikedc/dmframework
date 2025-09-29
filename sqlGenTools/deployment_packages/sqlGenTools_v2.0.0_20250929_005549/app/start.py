"""
Vanna SQL生成工具统一启动脚本
"""
import os
import sys
import argparse
import logging
from pathlib import Path
import platform

# 设置编码环境（解决Windows GBK编码问题）
if platform.system() == "Windows":
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    os.environ['PYTHONLEGACYWINDOWSFSENCODING'] = '0'
    # 设置控制台代码页为UTF-8
    try:
        import subprocess
        subprocess.run(['chcp', '65001'], shell=True, capture_output=True, check=False)
    except:
        pass

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

# 配置日志 - 优化显示格式
logging.basicConfig(
    level=logging.INFO, 
    format='%(message)s',  # 简化格式，更友好
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# 定义友好的错误消息 (避免Unicode字符)
ERROR_MESSAGES = {
    'missing_deps': '[ERROR] 缺少必要的依赖包',
    'no_api_key': '[ERROR] 未配置AI模型API密钥',
    'db_init_failed': '[ERROR] 数据库初始化失败',
    'vector_init_failed': '[ERROR] 向量数据库初始化失败',
    'web_start_failed': '[ERROR] Web界面启动失败',
    'file_not_found': '[ERROR] 找不到必要的文件'
}

SOLUTIONS = {
    'install_deps': '[SOLUTION] 运行 python install_safe.py 安装依赖',
    'config_api': '[SOLUTION] 编辑 .env 文件，配置API密钥',
    'check_excel': '[SOLUTION] 确保Excel模板文件存在',
    'restart_clean': '[SOLUTION] 重新运行完整初始化流程',
    'check_port': '[SOLUTION] 检查8501端口是否被占用',
    'manual_install': '[SOLUTION] 手动运行 pip install -r requirements.txt'
}

def safe_console_print(text):
    """安全输出到控制台，避免Windows编码问题"""
    try:
        print(text)
    except UnicodeEncodeError:
        # 如果Unicode字符无法显示，使用ASCII替代
        safe_text = text.encode('ascii', 'replace').decode('ascii')
        print(safe_text)
    except Exception:
        # 最后的备用方案
        print("[MESSAGE] System message")

def print_error(error_type, details=None, solution_type=None):
    """打印友好的错误信息"""
    safe_console_print("\n" + "="*60)
    safe_console_print(ERROR_MESSAGES.get(error_type, f"[ERROR] 发生错误: {error_type}"))
    if details:
        safe_console_print(f"[DETAILS] 详细信息: {details}")
    if solution_type:
        safe_console_print(SOLUTIONS.get(solution_type, ""))
    safe_console_print("="*60 + "\n")

def print_success(message):
    """打印成功信息"""
    safe_console_print(f"\n[SUCCESS] {message}\n")

def print_info(message):
    """打印提示信息"""
    safe_console_print(f"[INFO] {message}")

def check_dependencies():
    """检查依赖包是否安装"""
    required_packages = [
        'vanna', 'chromadb', 'openai', 'fastapi', 
        'uvicorn', 'streamlit', 'sqlalchemy', 'pandas'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print_error('missing_deps', f"缺少: {', '.join(missing_packages)}", 'install_deps')
        return False
    
    return True

def check_config():
    """检查配置文件"""
    env_file = Path(".env")
    if not env_file.exists():
        print_error('file_not_found', "未找到 .env 配置文件", 'config_api')
        safe_console_print("[INFO] 请复制 env_example.env 为 .env 并配置相关参数")
        return False
    
    # 检查必要的环境变量
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        # 检查是否至少配置了一个AI模型的API密钥
        api_keys = [
            os.getenv("OPENAI_API_KEY"),
            os.getenv("DEEPSEEK_API_KEY"),
            os.getenv("CLAUDE_API_KEY"),
            os.getenv("QWEN_API_KEY"),
            os.getenv("ZHIPU_API_KEY"),
            os.getenv("MOONSHOT_API_KEY")
        ]
        if not any(api_keys):
            print_error('no_api_key', "未设置任何AI模型API密钥", 'config_api')
            safe_console_print("[INFO] 支持的模型: OpenAI, DeepSeek, Claude, 通义千问, 智谱AI, 月之暗面")
            return False
    except ImportError:
        logger.warning("python-dotenv未安装，无法验证环境变量")
    
    return True

def setup_database():
    """设置示例数据库"""
    logger.info("设置示例数据库...")
    try:
        from utils.database_setup import main as setup_main
        setup_main()
        return True
    except Exception as e:
        print_error('db_init_failed', str(e), 'check_excel')
        return False

def start_api():
    """启动API服务"""
    logger.info("启动API服务...")
    try:
        from api.main import start_server
        start_server()
    except Exception as e:
        print_error('web_start_failed', f"API服务: {str(e)}", 'check_port')

def start_web_ui():
    """启动Web界面"""
    logger.info("启动Web界面...")
    try:
        import subprocess
        subprocess.run([sys.executable, "-m", "streamlit", "run", "web/main.py"])
    except Exception as e:
        print_error('web_start_failed', f"Web界面: {str(e)}", 'check_port')

def start_standalone_web():
    """启动独立Web界面"""
    logger.info("启动独立Web界面...")
    try:
        import subprocess
        subprocess.run([sys.executable, "-m", "streamlit", "run", "web/standalone.py"])
    except Exception as e:
        print_error('web_start_failed', f"独立Web界面: {str(e)}", 'check_port')

def start_integrated_web():
    """启动集成Web界面"""
    logger.info("启动集成Web界面...")
    try:
        import subprocess
        subprocess.run([sys.executable, "-m", "streamlit", "run", "integrated_web.py"])
    except Exception as e:
        print_error('web_start_failed', f"集成Web界面: {str(e)}", 'check_port')

def start_enhanced_web():
    """启动增强版Web界面（集成Excel知识库）"""
    logger.info("启动增强版Web界面...")
    
    # 检查知识库是否已加载
    if not os.path.exists("knowledge_cache.json"):
        logger.info("首次启动，加载Excel知识库...")
        try:
            import subprocess
            result = subprocess.run([sys.executable, "load_excel_to_vector.py"], capture_output=True, text=True, encoding='utf-8', errors='replace')
            if result.returncode != 0:
                print_error('vector_init_failed', f"知识库加载: {result.stderr}", 'check_excel')
                return False
            logger.info("知识库加载完成")
        except Exception as e:
            print_error('vector_init_failed', f"加载知识库: {str(e)}", 'check_excel')
            return False
    
    try:
        import subprocess
        subprocess.run([sys.executable, "-m", "streamlit", "run", "enhanced_web.py"])
    except Exception as e:
        print_error('web_start_failed', f"增强版Web界面: {str(e)}", 'check_port')
        return False

def start_vector_web():
    """启动向量增强版Web界面（基于ChromaDB向量搜索）"""
    logger.info("启动向量增强版Web界面...")
    
    # 检查ChromaDB状态
    try:
        import chromadb
        client = chromadb.PersistentClient(path='./chroma_db')
        collections = client.list_collections()
        
        if not collections:
            logger.info("ChromaDB为空，正在运行向量化...")
            import subprocess
            result = subprocess.run([sys.executable, "simple_vectorize_safe.py"], 
                                  capture_output=True, text=True, encoding='utf-8', errors='replace')
            if result.returncode != 0:
                logger.error(f"向量化失败: {result.stderr}")
                return False
            print_success("向量化完成")
        else:
            print_success(f"ChromaDB状态正常，包含 {len(collections)} 个集合")
    
    except Exception as e:
        print_error('vector_init_failed', f"ChromaDB检查: {str(e)}", 'restart_clean')
        print_info("正在初始化向量数据库...")
        try:
            import subprocess
            result = subprocess.run([sys.executable, "simple_vectorize_safe.py"], 
                                  capture_output=True, text=True, encoding='utf-8', errors='replace')
            if result.returncode != 0:
                print_error('vector_init_failed', f"向量化: {result.stderr}", 'check_excel')
                return False
            print_success("向量化完成")
        except Exception as e2:
            print_error('vector_init_failed', f"向量化: {str(e2)}", 'restart_clean')
            return False
    
    try:
        import subprocess
        print_info("启动向量增强版Web界面 (final_enhanced_web.py)...")
        print_info("访问地址: http://localhost:8501")
        print_info("按 Ctrl+C 可以优雅停止服务")
        
        # 使用Popen而不是run，以便优雅处理KeyboardInterrupt
        process = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "final_enhanced_web.py", "--server.port", "8501"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        
        try:
            # 等待进程结束
            process.wait()
        except KeyboardInterrupt:
            safe_console_print("\n[INFO] 正在优雅停止服务...")
            process.terminate()
            try:
                process.wait(timeout=5)
                safe_console_print("[SUCCESS] 服务已正常停止")
            except subprocess.TimeoutExpired:
                safe_console_print("[WARNING] 强制终止服务")
                process.kill()
                process.wait()
                
    except Exception as e:
        print_error('web_start_failed', f"向量增强版Web界面: {str(e)}", 'check_port')
        return False

def start_dify_plugin():
    """启动Dify插件服务"""
    logger.info("启动Dify插件服务...")
    try:
        from plugins.dify_server import start_dify_server
        start_dify_server()
    except Exception as e:
        logger.error(f"启动Dify插件失败: {str(e)}")

def start_both():
    """同时启动API和Web界面"""
    import threading
    import time
    
    # 启动API服务
    api_thread = threading.Thread(target=start_api, daemon=True)
    api_thread.start()
    
    # 等待API服务启动
    time.sleep(3)
    
    # 启动Web界面
    start_web_ui()

def start_complete_initialization():
    """完整初始化和启动流程"""
    print("\n" + "="*80)
    print("🚀 sqlGenTool Vector Enhanced - 完整初始化和启动")
    print("="*80)
    print_info("开始完整初始化流程...")
    print_info("步骤: 安装依赖 -> 初始化数据库 -> 初始化向量库 -> 启动Web界面")
    print("="*80 + "\n")
    
    # 步骤 1: 安装依赖
    print_info("步骤 1/4: 检查和安装依赖包...")
    try:
        if not check_dependencies():
            print_info("正在安装缺失的依赖包...")
            import subprocess
            result = subprocess.run([sys.executable, "install_safe.py"], 
                                  capture_output=True, text=True, encoding='utf-8', errors='replace')
            if result.returncode != 0:
                print_error('missing_deps', f"安装器运行失败: {result.stderr}", 'manual_install')
                return False
            print_success("依赖包安装完成")
        else:
            print_success("依赖包检查通过")
    except Exception as e:
        print_error('missing_deps', f"自动安装失败: {str(e)}", 'manual_install')
        return False
    
    # 步骤 2: 初始化数据库
    print_info("步骤 2/4: 初始化关系数据库...")
    try:
        import subprocess
        result = subprocess.run([sys.executable, "init_database.py"], 
                              capture_output=True, text=True, encoding='utf-8', errors='replace')
        if result.returncode != 0:
            print_error('db_init_failed', f"数据库初始化: {result.stderr}", 'check_excel')
            return False
        else:
            print_success("数据库初始化完成")
    except Exception as e:
        print_error('db_init_failed', f"数据库初始化失败: {str(e)}", 'check_excel')
        return False
    
    # 步骤 3: 初始化向量库
    print_info("步骤 3/4: 初始化向量数据库...")
    try:
        import subprocess
        result = subprocess.run([sys.executable, "simple_vectorize_safe.py"], 
                              capture_output=True, text=True, encoding='utf-8', errors='replace')
        if result.returncode != 0:
            print_error('vector_init_failed', f"向量库初始化: {result.stderr}", 'check_excel')
            return False
        else:
            print_success("向量库初始化完成")
    except Exception as e:
        print_error('vector_init_failed', f"向量库初始化失败: {str(e)}", 'restart_clean')
        return False
    
    # 步骤 4: 启动Web界面
    print_info("步骤 4/4: 启动向量增强版Web界面...")
    print("\n" + "="*80)
    print_success("完整初始化流程完成!")
    safe_console_print("[INFO] 正在启动Web界面...")
    safe_console_print("[INFO] 访问地址: http://localhost:8501")
    safe_console_print("[INFO] 请稍候，正在加载向量数据库...")
    safe_console_print("="*80 + "\n")
    
    # 启动向量增强版Web界面
    start_vector_web()

def create_template():
    """创建知识库模板"""
    logger.info("创建知识库模板...")
    try:
        from utils.knowledge_template import create_knowledge_template
        create_knowledge_template()
        return True
    except Exception as e:
        logger.error(f"创建模板失败: {str(e)}")
        return False

def run_example():
    """运行示例"""
    logger.info("运行基础示例...")
    try:
        import subprocess
        result = subprocess.run([sys.executable, "simple_demo.py"], 
                              capture_output=False, text=True)
        return result.returncode == 0
    except Exception as e:
        logger.error(f"运行示例失败: {str(e)}")
        return False

def main():
    """主函数"""
    # 显示友好的欢迎信息
    if len(sys.argv) == 1:
        safe_console_print("\n" + "="*80)
        safe_console_print("sqlGenTool Vector Enhanced - 向量增强版SQL生成工具")
        safe_console_print("="*80)
        safe_console_print("支持的启动模式:")
        safe_console_print("  all        - 完整初始化和启动 (推荐)")
        safe_console_print("  vector     - 启动向量增强版Web界面")
        safe_console_print("  setup      - 初始化数据库")
        safe_console_print("  template   - 创建知识库模板")
        safe_console_print("\n快速开始: python start.py all")
        safe_console_print("="*80 + "\n")
        return
    
    parser = argparse.ArgumentParser(description="Vanna SQL生成工具启动脚本")
    parser.add_argument(
        "mode", 
        choices=["api", "web", "standalone", "integrated", "enhanced", "vector", "dify", "both", "setup", "template", "example", "all"],
        help="启动模式: api(API服务), web(Web界面), standalone(独立Web界面), integrated(集成Web界面), enhanced(增强版Web界面), vector(向量增强版Web界面), dify(Dify插件), both(API+Web), setup(设置数据库), template(创建模板), example(运行示例), all(完整安装和启动)"
    )
    parser.add_argument(
        "--skip-check", 
        action="store_true",
        help="跳过依赖和配置检查"
    )
    
    args = parser.parse_args()
    
    # 检查依赖和配置 (除了all模式，它会自动处理)
    if not args.skip_check and args.mode != "all":
        if not check_dependencies():
            safe_console_print("[ERROR] 依赖检查失败，请运行: python start.py all")
            sys.exit(1)
        
        if not check_config():
            safe_console_print("[ERROR] 配置检查失败，请检查.env文件")
            sys.exit(1)
    
    # 根据模式执行相应操作
    if args.mode == "setup":
        if setup_database():
            logger.info("数据库设置完成!")
        else:
            sys.exit(1)
    elif args.mode == "template":
        if create_template():
            logger.info("知识库模板创建完成!")
        else:
            sys.exit(1)
    elif args.mode == "example":
        if run_example():
            logger.info("示例运行完成!")
        else:
            sys.exit(1)
    elif args.mode == "api":
        start_api()
    elif args.mode == "web":
        start_web_ui()
    elif args.mode == "standalone":
        start_standalone_web()
    elif args.mode == "integrated":
        start_integrated_web()
    elif args.mode == "enhanced":
        start_enhanced_web()
    elif args.mode == "vector":
        start_vector_web()
    elif args.mode == "dify":
        start_dify_plugin()
    elif args.mode == "both":
        start_both()
    elif args.mode == "all":
        # 完整安装和启动流程
        logger.info("开始完整安装和启动流程...")
        
        # 1. 运行便携式安装器
        try:
            logger.info("正在运行便携式安装器...")
            import subprocess
            result = subprocess.run([sys.executable, "portable_installer.py"], 
                                  capture_output=True, text=True, encoding='utf-8', errors='replace')
            if result.returncode != 0:
                # 如果portable_installer.py不存在，尝试install_safe.py
                logger.info("尝试使用 install_safe.py...")
                result = subprocess.run([sys.executable, "install_safe.py"], 
                                      capture_output=True, text=True, encoding='utf-8', errors='replace')
                if result.returncode != 0:
                    logger.error(f"安装器运行失败: {result.stderr}")
                    logger.info("请手动运行安装器或检查依赖")
                else:
                    logger.info("依赖安装完成")
            else:
                logger.info("依赖安装完成")
        except Exception as e:
            logger.warning(f"自动安装失败: {str(e)}")
            logger.info("请手动安装依赖: pip install -r requirements.txt")
        
        # 2. 初始化数据库
        try:
            logger.info("正在初始化数据库...")
            import subprocess
            result = subprocess.run([sys.executable, "init_database.py"], 
                                  capture_output=True, text=True, encoding='utf-8', errors='replace')
            if result.returncode != 0:
                logger.warning(f"数据库初始化可能有问题: {result.stderr}")
            else:
                logger.info("数据库初始化完成")
        except Exception as e:
            logger.warning(f"数据库初始化失败: {str(e)}")
        
        # 3. 初始化向量库
        try:
            logger.info("正在初始化向量库...")
            import subprocess
            result = subprocess.run([sys.executable, "simple_vectorize_safe.py"], 
                                  capture_output=True, text=True, encoding='utf-8', errors='replace')
            if result.returncode != 0:
                logger.warning(f"向量库初始化可能有问题: {result.stderr}")
            else:
                logger.info("向量库初始化完成")
        except Exception as e:
            logger.warning(f"向量库初始化失败: {str(e)}")
        
        # 4. 检查配置文件
        env_file = Path(".env")
        if not env_file.exists():
            logger.warning("未找到 .env 文件，请编辑 .env 文件配置您的API密钥")
            logger.info("配置完成后，请重新运行: python start.py vector")
            return
        
        # 5. 启动向量增强版Web界面
        logger.info("启动向量增强版Web界面...")
        start_vector_web()

if __name__ == "__main__":
    main()