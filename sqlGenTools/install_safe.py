"""
Vanna SQL生成器编码安全安装脚本
专门解决Windows系统编码问题
"""
import os
import sys
import subprocess
import platform
import shutil
import locale
from pathlib import Path

def safe_print(text, encoding='utf-8'):
    """安全打印函数，处理编码问题"""
    try:
        print(text)
    except UnicodeEncodeError:
        # 移除emoji和特殊字符，使用ASCII安全版本
        safe_text = text.encode('ascii', 'ignore').decode('ascii')
        if not safe_text.strip():
            # 如果移除特殊字符后为空，使用简单的文本
            if "设置编码" in text:
                safe_text = "[INFO] Setting encoding environment..."
            elif "控制台代码页" in text:
                safe_text = "[INFO] Console code page set to UTF-8"
            elif "无法设置" in text:
                safe_text = "[WARNING] Cannot set console code page"
            else:
                safe_text = "[INFO] " + safe_text
        print(safe_text)

def set_encoding_environment():
    """设置编码环境变量"""
    safe_print("🔧 设置编码环境...")
    
    # 设置Python IO编码
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    
    # 设置语言环境
    if platform.system() == "Windows":
        try:
            # 尝试设置控制台代码页为UTF-8
            subprocess.run(['chcp', '65001'], shell=True, capture_output=True)
            safe_print("✅ 控制台代码页已设置为UTF-8")
        except:
            safe_print("⚠️ 无法设置控制台代码页")
    
    # 设置locale
    try:
        if platform.system() == "Windows":
            locale.setlocale(locale.LC_ALL, 'Chinese (Simplified)_China.utf8')
        else:
            locale.setlocale(locale.LC_ALL, 'zh_CN.UTF-8')
        safe_print("✅ 系统区域设置完成")
    except:
        safe_print("⚠️ 系统区域设置失败，使用默认设置")

def check_python_version():
    """检查Python版本"""
    safe_print("检查Python版本...")
    
    version = sys.version_info
    if version < (3, 8):
        safe_print(f"Python版本过低: {version.major}.{version.minor}")
        safe_print("请安装Python 3.8或更高版本")
        safe_print("下载地址: https://www.python.org/downloads/")
        return False
    
    safe_print(f"Python版本: {version.major}.{version.minor}.{version.micro}")
    return True

def safe_subprocess_run(cmd, **kwargs):
    """安全的subprocess运行，处理编码问题"""
    # 设置编码相关环境变量
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONLEGACYWINDOWSFSENCODING'] = '0'
    
    # Windows特殊处理
    if platform.system() == "Windows":
        kwargs.setdefault('encoding', 'utf-8')
        kwargs.setdefault('errors', 'ignore')
    
    kwargs['env'] = env
    return subprocess.run(cmd, **kwargs)

def install_pip_packages():
    """安装pip包 - 编码安全版本"""
    safe_print("安装依赖包...")
    
    # 升级pip
    try:
        result = safe_subprocess_run([
            sys.executable, "-m", "pip", "install", 
            "--upgrade", "pip", "--no-warn-script-location"
        ], check=True, capture_output=True, text=True)
        safe_print("pip已升级到最新版本")
    except subprocess.CalledProcessError as e:
        safe_print("pip升级失败，继续安装...")
        safe_print(f"错误详情: {e}")
    
    # 安装核心依赖 - 使用国内镜像避免网络问题
    core_packages = [
        "streamlit>=1.28.1",
        "fastapi>=0.115.0", 
        "uvicorn[standard]>=0.30.6",
        "pandas>=2.1.4",
        "sqlalchemy>=2.0.23",
        "python-dotenv>=1.0.0",
        "openpyxl>=3.1.2",
        "requests>=2.31.0"
    ]
    
    # 镜像源列表
    mirrors = [
        "https://pypi.tuna.tsinghua.edu.cn/simple/",
        "https://mirrors.aliyun.com/pypi/simple/",
        "https://pypi.douban.com/simple/",
        None  # 默认源
    ]
    
    safe_print("安装核心包...")
    failed_packages = []
    
    for package in core_packages:
        installed = False
        for mirror in mirrors:
            try:
                safe_print(f"  安装 {package}...")
                cmd = [sys.executable, "-m", "pip", "install", package, "--no-warn-script-location"]
                if mirror:
                    cmd.extend(["-i", mirror])
                
                result = safe_subprocess_run(cmd, check=True, capture_output=True, text=True)
                safe_print(f"  安装成功: {package}")
                installed = True
                break
            except subprocess.CalledProcessError as e:
                if mirror:
                    safe_print(f"  镜像源失败: {mirror}")
                continue
        
        if not installed:
            failed_packages.append(package)
            safe_print(f"  安装失败: {package}")
    
    # 安装AI相关包
    ai_packages = [
        "openai>=1.3.0",
        "anthropic>=0.3.11",
        "chromadb>=0.4.15"
    ]
    
    safe_print("安装AI相关包...")
    for package in ai_packages:
        installed = False
        for mirror in mirrors:
            try:
                safe_print(f"  安装 {package}...")
                cmd = [sys.executable, "-m", "pip", "install", package, "--no-warn-script-location"]
                if mirror:
                    cmd.extend(["-i", mirror])
                
                result = safe_subprocess_run(cmd, check=True, capture_output=True, text=True)
                safe_print(f"  安装成功: {package}")
                installed = True
                break
            except subprocess.CalledProcessError:
                if mirror:
                    safe_print(f"  镜像源失败: {mirror}")
                continue
        
        if not installed:
            safe_print(f"  安装失败: {package} (可选包)")
    
    # 尝试安装Vanna
    for mirror in mirrors:
        try:
            safe_print("  安装 vanna...")
            cmd = [sys.executable, "-m", "pip", "install", "vanna", "--no-warn-script-location"]
            if mirror:
                cmd.extend(["-i", mirror])
            
            result = safe_subprocess_run(cmd, check=True, capture_output=True, text=True)
            safe_print("Vanna安装成功")
            break
        except subprocess.CalledProcessError:
            if mirror:
                safe_print(f"  Vanna安装失败 - 镜像: {mirror}")
            continue
    else:
        safe_print("Vanna安装失败 (可选)")
    
    if failed_packages:
        safe_print(f"部分核心包安装失败: {', '.join(failed_packages)}")
        safe_print("这可能影响系统正常运行")
        return False
    
    safe_print("依赖包安装完成")
    return True

def setup_environment():
    """设置环境"""
    safe_print("设置运行环境...")
    
    # 创建必要目录
    directories = ["chroma_db", "logs", "data", "templates"]
    for dir_name in directories:
        try:
            Path(dir_name).mkdir(exist_ok=True)
            safe_print(f"创建目录: {dir_name}")
        except Exception as e:
            safe_print(f"创建目录失败 {dir_name}: {str(e)}")
    
    # 复制环境配置文件
    try:
        if os.path.exists("env_example.env") and not os.path.exists(".env"):
            shutil.copy("env_example.env", ".env")
            safe_print("环境配置文件已创建: .env")
        elif not os.path.exists(".env"):
            # 创建基本环境文件
            create_basic_env_file()
    except Exception as e:
        safe_print(f"环境配置文件处理失败: {str(e)}")
    
    # 设置示例数据库
    try:
        safe_print("创建示例数据库...")
        create_sample_database()
        safe_print("示例数据库创建完成")
    except Exception as e:
        safe_print(f"示例数据库创建失败: {str(e)}")
    
    return True

def create_basic_env_file():
    """创建基本环境文件"""
    env_content = """# Vanna SQL生成工具环境变量配置
# 请填入您的实际API密钥

# 大模型配置
MODEL_PROVIDER=deepseek
MODEL_NAME=deepseek-coder

# DeepSeek配置 (推荐)
DEEPSEEK_API_KEY=your_deepseek_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com

# OpenAI配置
OPENAI_API_KEY=your_openai_api_key_here

# 其他模型配置
CLAUDE_API_KEY=your_claude_api_key_here
QWEN_API_KEY=your_qwen_api_key_here
ZHIPU_API_KEY=your_zhipu_api_key_here
MOONSHOT_API_KEY=your_moonshot_api_key_here

# 向量数据库配置
VECTOR_DB_TYPE=chromadb
CHROMA_PERSIST_DIRECTORY=./chroma_db

# 数据库配置
DATABASE_URL=sqlite:///./vanna_sql.db
DATABASE_TYPE=sqlite

# API配置
API_HOST=0.0.0.0
API_PORT=8000
"""
    
    try:
        with open(".env", "w", encoding="utf-8") as f:
            f.write(env_content)
        safe_print("环境配置文件已创建: .env")
    except Exception as e:
        safe_print(f"环境文件创建失败: {str(e)}")

def create_sample_database():
    """创建示例数据库"""
    import sqlite3
    
    try:
        conn = sqlite3.connect("vanna_sql.db")
        cursor = conn.cursor()
        
        # 创建用户表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                age INTEGER,
                city VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 创建订单表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                product_name VARCHAR(100) NOT NULL,
                amount DECIMAL(10,2) NOT NULL,
                order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # 插入示例数据 - 使用英文避免编码问题
        users_data = [
            ("Zhang San", "zhangsan@example.com", 25, "Beijing"),
            ("Li Si", "lisi@example.com", 30, "Shanghai"),
            ("Wang Wu", "wangwu@example.com", 28, "Guangzhou")
        ]
        
        cursor.executemany(
            "INSERT OR IGNORE INTO users (name, email, age, city) VALUES (?, ?, ?, ?)",
            users_data
        )
        
        orders_data = [
            (1, "iPhone 15", 5999.00),
            (2, "MacBook Pro", 12999.00),
            (3, "AirPods Pro", 1999.00)
        ]
        
        cursor.executemany(
            "INSERT OR IGNORE INTO orders (user_id, product_name, amount) VALUES (?, ?, ?)",
            orders_data
        )
        
        conn.commit()
        conn.close()
        
    except Exception as e:
        safe_print(f"数据库创建失败: {str(e)}")
        raise

def create_launcher_scripts():
    """创建启动脚本"""
    safe_print("创建启动脚本...")
    
    # Windows批处理脚本 - 包含编码设置
    if platform.system() == "Windows":
        bat_content = """@echo off
chcp 65001 >nul 2>&1
set PYTHONIOENCODING=utf-8
set PYTHONLEGACYWINDOWSFSENCODING=0
echo Starting Vanna SQL Generator Web Interface...
python -m streamlit run integrated_web.py
pause
"""
        try:
            with open("start_web_safe.bat", "w", encoding="utf-8") as f:
                f.write(bat_content)
            safe_print("创建Windows安全启动脚本: start_web_safe.bat")
        except Exception as e:
            safe_print(f"Windows脚本创建失败: {str(e)}")
    
    # Unix shell脚本
    shell_content = """#!/bin/bash
export PYTHONIOENCODING=utf-8
echo "Starting Vanna SQL Generator Web Interface..."
python -m streamlit run integrated_web.py
"""
    try:
        with open("start_web_safe.sh", "w", encoding="utf-8") as f:
            f.write(shell_content)
        
        # 设置执行权限
        if platform.system() != "Windows":
            os.chmod("start_web_safe.sh", 0o755)
            safe_print("创建Unix安全启动脚本: start_web_safe.sh")
    except Exception as e:
        safe_print(f"Unix脚本创建失败: {str(e)}")

def test_installation():
    """测试安装"""
    safe_print("测试安装...")
    
    # 测试导入
    test_imports = [
        "streamlit",
        "fastapi", 
        "pandas",
        "sqlalchemy",
        "requests"
    ]
    
    failed_imports = []
    for package in test_imports:
        try:
            __import__(package)
            safe_print(f"{package}: 导入成功")
        except ImportError:
            failed_imports.append(package)
            safe_print(f"{package}: 导入失败")
    
    if failed_imports:
        safe_print(f"部分包导入失败: {', '.join(failed_imports)}")
        return False
    
    # 测试数据库
    if os.path.exists("vanna_sql.db"):
        try:
            import sqlite3
            conn = sqlite3.connect("vanna_sql.db")
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users")
            count = cursor.fetchone()[0]
            conn.close()
            safe_print(f"数据库测试成功: {count} 个用户")
        except Exception as e:
            safe_print(f"数据库测试失败: {str(e)}")
            return False
    
    safe_print("安装测试完成")
    return True

def main():
    """主安装函数"""
    # 首先设置编码环境
    set_encoding_environment()
    
    safe_print("Vanna SQL生成器编码安全安装程序")
    safe_print("=" * 50)
    safe_print(f"操作系统: {platform.system()} {platform.release()}")
    safe_print(f"Python路径: {sys.executable}")
    
    try:
        # 1. 检查Python版本
        if not check_python_version():
            sys.exit(1)
        
        # 2. 安装依赖包
        if not install_pip_packages():
            safe_print("依赖包安装失败")
            safe_print("尝试手动安装核心包:")
            safe_print("pip install streamlit fastapi pandas sqlalchemy python-dotenv")
            sys.exit(1)
        
        # 3. 设置环境
        if not setup_environment():
            safe_print("环境设置失败")
            sys.exit(1)
        
        # 4. 创建启动脚本
        create_launcher_scripts()
        
        # 5. 测试安装
        if not test_installation():
            safe_print("安装测试失败")
            sys.exit(1)
        
        safe_print("\n" + "=" * 50)
        safe_print("Vanna SQL生成器安装完成!")
        
        safe_print("\n使用说明:")
        safe_print("1. 编辑 .env 文件，配置您的AI模型API密钥")
        safe_print("2. 启动Web界面:")
        if platform.system() == "Windows":
            safe_print("   - 双击 start_web_safe.bat (推荐)")
            safe_print("   - 或运行: python -m streamlit run integrated_web.py")
        else:
            safe_print("   - 运行: ./start_web_safe.sh")
            safe_print("   - 或运行: python -m streamlit run integrated_web.py")
        
        safe_print("\n访问地址: http://localhost:8501")
        
        safe_print("\n提示:")
        safe_print("- 推荐使用DeepSeek模型 (性价比高)")
        safe_print("- 支持标准SQL、SparkSQL、Hive SQL")
        safe_print("- 如遇编码问题，使用安全启动脚本")
        
    except KeyboardInterrupt:
        safe_print("\n安装被用户中断")
    except Exception as e:
        safe_print(f"\n安装失败: {str(e)}")
        safe_print("\n如果遇到编码问题，请:")
        safe_print("1. 使用管理员权限运行命令提示符")
        safe_print("2. 执行: chcp 65001")
        safe_print("3. 重新运行安装脚本")
        sys.exit(1)

if __name__ == "__main__":
    main()

