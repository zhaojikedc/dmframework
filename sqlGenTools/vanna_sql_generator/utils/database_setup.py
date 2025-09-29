"""
数据库设置工具
创建示例数据库和表结构
"""
import sqlite3
import os
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

def setup_sample_database(db_path: str = "test.db") -> bool:
    """创建示例数据库"""
    try:
        # 删除已存在的数据库
        if os.path.exists(db_path):
            os.remove(db_path)
        
        # 创建新数据库
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 创建用户表
        cursor.execute("""
            CREATE TABLE users (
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
            CREATE TABLE orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                product_name VARCHAR(100) NOT NULL,
                amount DECIMAL(10,2) NOT NULL,
                order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # 创建产品表
        cursor.execute("""
            CREATE TABLE products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(100) NOT NULL,
                category VARCHAR(50),
                price DECIMAL(10,2) NOT NULL,
                stock_quantity INTEGER DEFAULT 0
            )
        """)
        
        # 插入示例数据
        # 用户数据
        users_data = [
            ("张三", "zhangsan@example.com", 25, "北京"),
            ("李四", "lisi@example.com", 30, "上海"),
            ("王五", "wangwu@example.com", 28, "广州"),
            ("赵六", "zhaoliu@example.com", 35, "深圳"),
            ("钱七", "qianqi@example.com", 22, "杭州"),
            ("孙八", "sunba@example.com", 27, "成都"),
            ("周九", "zhoujiu@example.com", 32, "武汉"),
            ("吴十", "wushi@example.com", 29, "西安")
        ]
        
        cursor.executemany(
            "INSERT INTO users (name, email, age, city) VALUES (?, ?, ?, ?)",
            users_data
        )
        
        # 产品数据
        products_data = [
            ("iPhone 15", "手机", 5999.00, 100),
            ("MacBook Pro", "电脑", 12999.00, 50),
            ("AirPods Pro", "耳机", 1999.00, 200),
            ("iPad Air", "平板", 4399.00, 80),
            ("Apple Watch", "手表", 2999.00, 150),
            ("Magic Mouse", "鼠标", 699.00, 300),
            ("Magic Keyboard", "键盘", 1099.00, 250),
            ("Studio Display", "显示器", 11499.00, 30)
        ]
        
        cursor.executemany(
            "INSERT INTO products (name, category, price, stock_quantity) VALUES (?, ?, ?, ?)",
            products_data
        )
        
        # 订单数据
        orders_data = [
            (1, "iPhone 15", 5999.00),
            (2, "MacBook Pro", 12999.00),
            (3, "AirPods Pro", 1999.00),
            (1, "iPad Air", 4399.00),
            (4, "Apple Watch", 2999.00),
            (5, "Magic Mouse", 699.00),
            (2, "Studio Display", 11499.00),
            (6, "Magic Keyboard", 1099.00),
            (7, "iPhone 15", 5999.00),
            (8, "AirPods Pro", 1999.00)
        ]
        
        cursor.executemany(
            "INSERT INTO orders (user_id, product_name, amount) VALUES (?, ?, ?)",
            orders_data
        )
        
        # 提交事务
        conn.commit()
        conn.close()
        
        logger.info(f"示例数据库创建成功: {db_path}")
        return True
        
    except Exception as e:
        logger.error(f"创建示例数据库失败: {str(e)}")
        return False

def get_database_schema(db_path: str = "test.db") -> Dict[str, Any]:
    """获取数据库模式信息"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 获取所有表名
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        schema_info = {}
        
        for table_name in tables:
            # 获取列信息
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns_info = cursor.fetchall()
            
            columns = []
            for col in columns_info:
                columns.append({
                    "name": col[1],
                    "type": col[2],
                    "nullable": not col[3],
                    "primary_key": bool(col[5]),
                    "default": col[4]
                })
            
            # 获取外键信息
            cursor.execute(f"PRAGMA foreign_key_list({table_name})")
            foreign_keys_info = cursor.fetchall()
            
            foreign_keys = []
            for fk in foreign_keys_info:
                foreign_keys.append({
                    "column": fk[3],
                    "referenced_table": fk[2],
                    "referenced_column": fk[4]
                })
            
            schema_info[table_name] = {
                "columns": columns,
                "foreign_keys": foreign_keys
            }
        
        conn.close()
        return schema_info
        
    except Exception as e:
        logger.error(f"获取数据库模式失败: {str(e)}")
        return {}

def main():
    """主函数"""
    print("🚀 开始设置示例数据库...")
    
    # 创建示例数据库
    if setup_sample_database():
        print("✅ 示例数据库创建成功!")
        
        # 显示数据库模式
        schema = get_database_schema()
        if schema:
            print("\n📊 数据库模式信息:")
            for table_name, table_info in schema.items():
                print(f"\n表: {table_name}")
                print("列信息:")
                for col in table_info["columns"]:
                    print(f"  - {col['name']}: {col['type']} {'(主键)' if col['primary_key'] else ''}")
                
                if table_info["foreign_keys"]:
                    print("外键:")
                    for fk in table_info["foreign_keys"]:
                        print(f"  - {fk['column']} -> {fk['referenced_table']}.{fk['referenced_column']}")
        
        print("\n🎉 数据库设置完成!")
        print("现在可以启动SQL生成器了:")
        print("  python -m api.main  # 启动API服务")
        print("  streamlit run web/main.py  # 启动Web界面")
    else:
        print("❌ 数据库设置失败!")

if __name__ == "__main__":
    main()
