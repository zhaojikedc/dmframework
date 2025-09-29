"""
安装和环境设置工具
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

def install_dependencies():
    """安装依赖包"""
    print("📦 安装依赖包...")
    
    dependencies = [
        "vanna>=0.0.50",
        "chromadb>=0.4.15", 
        "openai>=1.3.0",
        "fastapi>=0.115.0",
        "uvicorn[standard]>=0.30.6",
        "streamlit>=1.28.1",
        "pandas>=2.1.4",
        "sqlalchemy>=2.0.23",
        "python-dotenv>=1.0.0",
        "openpyxl>=3.1.2",
        "anthropic>=0.3.11"
    ]
    
    for dep in dependencies:
        try:
            print(f"  安装 {dep}...")
            subprocess.run([sys.executable, "-m", "pip", "install", dep], 
                         check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            print(f"  ❌ 安装失败: {dep}")
            return False
    
    print("✅ 所有依赖包安装完成")
    return True

def setup_environment():
    """设置环境"""
    print("⚙️ 设置环境配置...")
    
    # 获取包目录
    package_dir = Path(__file__).parent.parent
    
    # 复制环境变量模板
    env_example = package_dir.parent / "env_example.env"
    env_file = Path.cwd() / ".env"
    
    if env_example.exists() and not env_file.exists():
        shutil.copy(env_example, env_file)
        print(f"✅ 环境配置文件已创建: {env_file}")
        print("📝 请编辑 .env 文件，配置您的AI模型API密钥")
    elif env_file.exists():
        print(f"✅ 环境配置文件已存在: {env_file}")
    else:
        # 创建基本的环境文件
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
        
        with open(env_file, "w", encoding="utf-8") as f:
            f.write(env_content)
        
        print(f"✅ 环境配置文件已创建: {env_file}")
    
    # 创建必要的目录
    directories = ["chroma_db", "logs", "data"]
    for dir_name in directories:
        dir_path = Path.cwd() / dir_name
        dir_path.mkdir(exist_ok=True)
        print(f"✅ 目录已创建: {dir_path}")
    
    return True

def check_environment():
    """检查环境配置"""
    print("🔍 检查环境配置...")
    
    # 检查Python版本
    python_version = sys.version_info
    if python_version < (3, 8):
        print(f"❌ Python版本过低: {python_version.major}.{python_version.minor}")
        print("请使用Python 3.8或更高版本")
        return False
    
    print(f"✅ Python版本: {python_version.major}.{python_version.minor}.{python_version.micro}")
    
    # 检查必要的包
    required_packages = ["streamlit", "fastapi", "pandas", "sqlalchemy"]
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package}: 已安装")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package}: 未安装")
    
    if missing_packages:
        print(f"⚠️ 缺少依赖包: {', '.join(missing_packages)}")
        print("请运行: pip install vanna-sql-generator[full]")
        return False
    
    # 检查环境变量文件
    env_file = Path.cwd() / ".env"
    if env_file.exists():
        print(f"✅ 环境配置文件: {env_file}")
    else:
        print(f"⚠️ 环境配置文件不存在: {env_file}")
        print("请运行: vanna-sql setup")
    
    return True

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Vanna SQL生成器安装工具")
    parser.add_argument(
        "action",
        choices=["install", "setup", "check"],
        help="执行的操作"
    )
    
    args = parser.parse_args()
    
    if args.action == "install":
        success = install_dependencies()
        if success:
            setup_environment()
    elif args.action == "setup":
        setup_environment()
    elif args.action == "check":
        check_environment()

if __name__ == "__main__":
    main()

