"""
演示运行器
"""
import os
import sqlite3
from pathlib import Path

def run_demo():
    """运行演示"""
    print("🎯 Vanna SQL生成器功能演示")
    print("=" * 50)
    
    # 检查数据库
    if not check_database():
        print("❌ 数据库检查失败，无法运行演示")
        return
    
    # 运行基础演示
    demo_basic_queries()
    
    # 运行字段验证演示
    demo_field_validation()
    
    # 运行知识库演示
    demo_knowledge_base()
    
    print("\n🎉 演示完成!")
    print("\n📖 下一步:")
    print("1. 配置 .env 文件中的API密钥")
    print("2. 运行: vanna-web 启动Web界面")
    print("3. 或运行: vanna-api 启动API服务")

def check_database():
    """检查数据库"""
    db_files = ["test.db", "vanna_sql.db"]
    
    for db_file in db_files:
        if os.path.exists(db_file):
            try:
                conn = sqlite3.connect(db_file)
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [row[0] for row in cursor.fetchall()]
                conn.close()
                
                if tables:
                    print(f"✅ 找到数据库: {db_file} (包含 {len(tables)} 个表)")
                    return True
            except:
                continue
    
    print("❌ 未找到可用的数据库")
    print("请运行: vanna-sql setup")
    return False

def demo_basic_queries():
    """演示基础查询"""
    print("\n🔍 基础查询演示")
    print("-" * 30)
    
    try:
        # 查找可用的数据库
        db_file = None
        for db in ["test.db", "vanna_sql.db"]:
            if os.path.exists(db):
                db_file = db
                break
        
        if not db_file:
            print("❌ 未找到数据库文件")
            return
        
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        
        # 获取表信息
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")
        tables = [row[0] for row in cursor.fetchall()]
        
        print(f"📊 数据库包含 {len(tables)} 个表: {', '.join(tables)}")
        
        # 演示查询
        for table in tables[:3]:
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                print(f"  {table}: {count} 条记录")
                
                # 显示示例数据
                cursor.execute(f"SELECT * FROM {table} LIMIT 2")
                rows = cursor.fetchall()
                if rows:
                    columns = [desc[0] for desc in cursor.description]
                    print(f"    字段: {', '.join(columns)}")
                    for i, row in enumerate(rows, 1):
                        print(f"    示例{i}: {dict(zip(columns, row))}")
            except Exception as e:
                print(f"  {table}: 查询失败 - {str(e)}")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ 基础查询演示失败: {str(e)}")

def demo_field_validation():
    """演示字段验证"""
    print("\n✅ 字段验证演示")
    print("-" * 30)
    
    # 模拟SQL验证
    test_sqls = [
        {
            "name": "正确的SQL",
            "sql": "SELECT id, name, email FROM users WHERE age > 25;",
            "expected": True
        },
        {
            "name": "错误的字段",
            "sql": "SELECT customer_id, full_name FROM users;",
            "expected": False
        }
    ]
    
    for test in test_sqls:
        print(f"\n🔍 测试: {test['name']}")
        print(f"SQL: {test['sql']}")
        
        # 简单的字段验证逻辑
        if "customer_id" in test['sql'] or "full_name" in test['sql']:
            print("❌ 检测到无效字段")
            print("💡 建议: 使用 id, name 替代 customer_id, full_name")
        else:
            print("✅ 字段验证通过")

def demo_knowledge_base():
    """演示知识库功能"""
    print("\n📚 知识库功能演示")
    print("-" * 30)
    
    # 模拟知识库查询
    knowledge_examples = [
        {
            "question": "查询用户信息",
            "knowledge_type": "表基本信息",
            "result": "users表: 存储用户基本信息，包含id, name, email, age, city字段"
        },
        {
            "question": "用户订单关系",
            "knowledge_type": "表关系信息", 
            "result": "orders.user_id -> users.id (外键关系，多对一)"
        },
        {
            "question": "统计用户数量",
            "knowledge_type": "问题与答案SQL",
            "result": "SELECT COUNT(*) FROM users;"
        }
    ]
    
    for example in knowledge_examples:
        print(f"\n🔍 查询: {example['question']}")
        print(f"知识类型: {example['knowledge_type']}")
        print(f"检索结果: {example['result']}")

if __name__ == "__main__":
    run_demo()

