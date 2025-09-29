#!/usr/bin/env python3
"""
兼容性启动包装器
"""
import os
import sys

# 设置兼容性环境变量
os.environ['ANONYMIZED_TELEMETRY'] = 'false'
os.environ['CHROMA_TELEMETRY'] = 'false'
os.environ['PYTHONWARNINGS'] = 'ignore::DeprecationWarning'

print("🔧 已设置兼容性环境变量")

# 根据参数选择启动方式
if len(sys.argv) > 1:
    if sys.argv[1] == 'web':
        print("🌐 启动Web界面...")
        import subprocess
        subprocess.run([sys.executable, "-m", "streamlit", "run", "final_enhanced_web.py", "--server.port", "8501"])
    elif sys.argv[1] == 'api':
        print("📡 启动API服务...")
        import subprocess
        subprocess.run([sys.executable, "simple_api_server_enhanced.py"])
    elif sys.argv[1] == 'vectorize':
        print("📊 运行向量化...")
        import subprocess
        subprocess.run([sys.executable, "simple_vectorize_safe.py"])
    else:
        print("❌ 未知参数")
else:
    print("用法: python start_compatible.py [web|api|vectorize]")
