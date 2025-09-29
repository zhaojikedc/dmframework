#!/usr/bin/env python3
"""
SQL生成工具便携式安装器
自动处理依赖安装和环境配置
"""
import os
import sys
import subprocess
import platform
from pathlib import Path

def safe_print(text):
    """安全打印函数，处理编码问题"""
    try:
        print(text)
    except UnicodeEncodeError:
        safe_text = text.encode('ascii', 'replace').decode('ascii')
        print(safe_text)

def set_encoding_environment():
    """设置编码环境变量"""
    safe_print("🔧 设置编码环境...")
    
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    
    if platform.system() == "Windows":
        try:
            subprocess.run(['chcp', '65001'], shell=True, capture_output=True)
        except:
            pass

def check_python_version():
    """检查Python版本"""
    version = sys.version_info
    if version < (3, 8):
        safe_print(f"Python版本过低: {version.major}.{version.minor}")
        safe_print("请安装Python 3.8或更高版本")
        return False
    
    safe_print(f"Python版本: {version.major}.{version.minor}.{version.micro}")
    return True

def install_dependencies():
    """安装依赖包"""
    safe_print("安装依赖包...")
    
    # 升级pip
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], 
                      check=True, capture_output=True)
    except:
        pass
    
    # 安装核心依赖
    core_packages = [
        "streamlit>=1.28.1",
        "fastapi>=0.115.0", 
        "uvicorn[standard]>=0.30.6",
        "pandas>=2.1.4",
        "sqlalchemy>=2.0.23",
        "python-dotenv>=1.0.0",
        "openpyxl>=3.1.2",
        "requests>=2.31.0",
        "openai>=1.3.0",
        "anthropic>=0.3.11",
        "chromadb>=0.4.15",
        "tiktoken>=0.5.1"
    ]
    
    # 尝试多个镜像源
    mirrors = [
        "https://pypi.tuna.tsinghua.edu.cn/simple/",
        "https://mirrors.aliyun.com/pypi/simple/",
        None
    ]
    
    failed_packages = []
    for package in core_packages:
        installed = False
        for mirror in mirrors:
            try:
                cmd = [sys.executable, "-m", "pip", "install", package]
                if mirror:
                    cmd.extend(["-i", mirror])
                
                subprocess.run(cmd, check=True, capture_output=True)
                installed = True
                break
            except:
                continue
        
        if not installed:
            failed_packages.append(package)
    
    if failed_packages:
        safe_print(f"部分包安装失败: {', '.join(failed_packages)}")
        return False
    
    return True

def setup_environment():
    """设置环境"""
    safe_print("设置运行环境...")
    
    # 创建必要目录
    dirs = ["chroma_db", "logs", "temp"]
    for dir_name in dirs:
        Path(dir_name).mkdir(exist_ok=True)
    
    # 创建.env文件（如果不存在）
    if not os.path.exists(".env"):
        env_content = """# SQL生成工具环境配置
MODEL_PROVIDER=deepseek
MODEL_NAME=deepseek-coder

# DeepSeek配置（推荐）
DEEPSEEK_API_KEY=your_deepseek_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com

# 其他配置
OPENAI_API_KEY=your_openai_api_key_here
CLAUDE_API_KEY=your_claude_api_key_here

# 数据库配置
DATABASE_URL=sqlite:///./vanna_sql.db
DATABASE_TYPE=sqlite

# Vector DB
VECTOR_DB_TYPE=chromadb
CHROMA_PERSIST_DIRECTORY=./chroma_db
"""
        with open(".env", "w", encoding="utf-8") as f:
            f.write(env_content)
        safe_print("已创建 .env 配置文件")
    
    return True

def main():
    """主安装流程"""
    safe_print("SQL生成工具便携安装器")
    safe_print("=" * 50)
    
    # 设置编码环境
    set_encoding_environment()
    
    # 检查Python版本
    if not check_python_version():
        sys.exit(1)
    
    # 安装依赖
    if not install_dependencies():
        safe_print("依赖安装失败，请手动运行:")
        safe_print("pip install -r requirements.txt")
        sys.exit(1)
    
    # 设置环境
    if not setup_environment():
        safe_print("环境设置失败")
        sys.exit(1)
    
    safe_print("\n安装完成！请编辑 .env 文件配置API密钥，然后运行启动脚本")

if __name__ == "__main__":
    main()
