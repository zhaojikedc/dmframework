"""
测试运行器
"""
import os
import sqlite3
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

def test_database():
    """测试数据库连接"""
    print("💾 测试数据库连接...")
    
    try:
        db_files = ["test.db", "vanna_sql.db"]
        db_found = False
        
        for db_file in db_files:
            if os.path.exists(db_file):
                conn = sqlite3.connect(db_file)
                cursor = conn.cursor()
                
                # 检查表是否存在
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [row[0] for row in cursor.fetchall()]
                
                if tables:
                    print(f"✅ 数据库连接成功: {db_file}")
                    print(f"   发现表: {', '.join(tables)}")
                    db_found = True
                    
                    # 测试查询
                    for table in tables[:3]:  # 测试前3个表
                        try:
                            cursor.execute(f"SELECT COUNT(*) FROM {table}")
                            count = cursor.fetchone()[0]
                            print(f"   {table}: {count} 条记录")
                        except:
                            pass
                    
                    conn.close()
                    break
                
                conn.close()
        
        if not db_found:
            print("❌ 未找到可用的数据库")
            print("请运行: vanna-sql setup")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ 数据库测试失败: {str(e)}")
        return False

def test_environment():
    """测试环境配置"""
    print("⚙️ 测试环境配置...")
    
    try:
        # 检查环境文件
        env_file = Path(".env")
        if not env_file.exists():
            print("❌ 环境配置文件不存在")
            return False
        
        print("✅ 环境配置文件存在")
        
        # 检查API密钥
        from dotenv import load_dotenv
        load_dotenv()
        
        api_keys = {
            "OpenAI": os.getenv("OPENAI_API_KEY"),
            "DeepSeek": os.getenv("DEEPSEEK_API_KEY"),
            "Claude": os.getenv("CLAUDE_API_KEY"),
            "通义千问": os.getenv("QWEN_API_KEY"),
            "智谱AI": os.getenv("ZHIPU_API_KEY"),
            "月之暗面": os.getenv("MOONSHOT_API_KEY")
        }
        
        available_models = []
        for model_name, api_key in api_keys.items():
            if api_key and api_key != "your_api_key_here":
                available_models.append(model_name)
                print(f"✅ {model_name}: 已配置")
            else:
                print(f"⚪ {model_name}: 未配置")
        
        if available_models:
            print(f"✅ 检测到 {len(available_models)} 个可用模型")
            return True
        else:
            print("❌ 没有配置任何AI模型API密钥")
            return False
        
    except Exception as e:
        print(f"❌ 环境测试失败: {str(e)}")
        return False

def test_imports():
    """测试包导入"""
    print("📦 测试包导入...")
    
    required_packages = [
        ("streamlit", "Web界面"),
        ("fastapi", "API服务"),
        ("pandas", "数据处理"),
        ("sqlalchemy", "数据库连接"),
        ("chromadb", "向量数据库"),
        ("openai", "AI模型")
    ]
    
    import_success = True
    
    for package, description in required_packages:
        try:
            __import__(package)
            print(f"✅ {package}: 已安装 ({description})")
        except ImportError:
            print(f"❌ {package}: 未安装 ({description})")
            import_success = False
    
    return import_success

def test_core_functionality():
    """测试核心功能"""
    print("🔧 测试核心功能...")
    
    try:
        # 测试配置加载
        from ..config import config
        print("✅ 配置模块加载成功")
        
        # 测试向量存储
        from ..core.vector_store import VectorStoreFactory
        print("✅ 向量存储模块加载成功")
        
        # 测试模型管理器
        from ..core.model_manager import ModelManager
        manager = ModelManager()
        available_providers = manager.get_available_providers()
        print(f"✅ 模型管理器: {len(available_providers)} 个可用提供商")
        
        return True
        
    except Exception as e:
        print(f"❌ 核心功能测试失败: {str(e)}")
        return False

def run_all_tests():
    """运行所有测试"""
    print("🧪 运行Vanna SQL生成器完整测试")
    print("=" * 50)
    
    tests = [
        ("环境配置", test_environment),
        ("包导入", test_imports),
        ("数据库连接", test_database),
        ("核心功能", test_core_functionality)
    ]
    
    passed = 0
    for test_name, test_func in tests:
        print(f"\n{'='*10} {test_name} {'='*10}")
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} 测试通过")
            else:
                print(f"❌ {test_name} 测试失败")
        except Exception as e:
            print(f"❌ {test_name} 测试异常: {str(e)}")
    
    print(f"\n{'='*50}")
    print(f"📊 测试结果: {passed}/{len(tests)} 项通过")
    
    if passed == len(tests):
        print("🎉 所有测试通过！插件可以正常使用")
        return True
    else:
        print("⚠️ 部分测试失败，请检查配置")
        return False

if __name__ == "__main__":
    run_all_tests()

