"""
Web界面启动器
"""
import subprocess
import sys
import os
from pathlib import Path

def start_web():
    """启动Web界面"""
    # 获取包目录
    package_dir = Path(__file__).parent
    
    # 优先使用包内的集成Web界面
    integrated_web = package_dir / "web" / "integrated.py"
    if integrated_web.exists():
        print(f"🚀 启动集成Web界面: {integrated_web}")
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(integrated_web)])
        return
    
    # 检查外部集成Web界面文件
    external_integrated = package_dir.parent / "integrated_web.py"
    external_simple = package_dir.parent / "simple_web.py"
    
    if external_integrated.exists():
        print(f"🚀 启动外部集成Web界面: {external_integrated}")
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(external_integrated)])
    elif external_simple.exists():
        print(f"🚀 启动简化Web界面: {external_simple}")
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(external_simple)])
    else:
        # 使用包内的原始Web界面
        web_file = package_dir / "web" / "main.py"
        if web_file.exists():
            print(f"🚀 启动包内Web界面: {web_file}")
            subprocess.run([sys.executable, "-m", "streamlit", "run", str(web_file)])
        else:
            print("❌ 未找到Web界面文件")
            sys.exit(1)

def main():
    """主函数"""
    start_web()

if __name__ == "__main__":
    main()
