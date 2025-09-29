"""
创建三部分知识库Excel模板
包含表基本信息、表关系信息、问题与答案SQL三个工作表
"""
import pandas as pd
import os

def create_knowledge_parts_template():
    """创建三部分知识库Excel模板"""
    
    # 1. 表基本信息示例数据
    table_info_data = [
        {
            "table_name": "users",
            "table_description": "用户表，存储用户基本信息和账户数据",
            "business_purpose": "用户管理，维护用户账户信息，支持用户认证和个人资料管理",
            "data_volume": 10000,
            "update_frequency": "实时更新",
            "owner": "用户管理团队"
        },
        {
            "table_name": "orders",
            "table_description": "订单表，存储订单信息和交易记录",
            "business_purpose": "订单管理，记录用户购买行为，支持订单跟踪和财务结算",
            "data_volume": 50000,
            "update_frequency": "实时更新",
            "owner": "订单管理团队"
        },
        {
            "table_name": "products",
            "table_description": "产品表，存储商品信息和规格数据",
            "business_purpose": "商品管理，维护产品目录，支持库存管理和价格策略",
            "data_volume": 5000,
            "update_frequency": "每日更新",
            "owner": "产品管理团队"
        },
        {
            "table_name": "categories",
            "table_description": "产品分类表，定义商品分类层次结构",
            "business_purpose": "分类管理，组织商品层次结构，支持分类浏览和搜索",
            "data_volume": 100,
            "update_frequency": "按需更新",
            "owner": "产品管理团队"
        }
    ]
    
    # 2. 表关系信息示例数据
    table_relations_data = [
        {
            "source_table": "orders",
            "target_table": "users",
            "relation_type": "foreign_key",
            "source_column": "user_id",
            "target_column": "id",
            "relation_description": "订单关联到用户，每个订单属于一个用户",
            "cardinality": "many_to_one"
        },
        {
            "source_table": "products",
            "target_table": "categories",
            "relation_type": "foreign_key",
            "source_column": "category_id",
            "target_column": "id",
            "relation_description": "产品关联到分类，每个产品属于一个分类",
            "cardinality": "many_to_one"
        },
        {
            "source_table": "orders",
            "target_table": "products",
            "relation_type": "business_relation",
            "source_column": "product_name",
            "target_column": "name",
            "relation_description": "订单中的产品名称关联到产品表",
            "cardinality": "many_to_one"
        },
        {
            "source_table": "users",
            "target_table": "orders",
            "relation_type": "business_relation",
            "source_column": "id",
            "target_column": "user_id",
            "relation_description": "用户可以有多个订单",
            "cardinality": "one_to_many"
        }
    ]
    
    # 3. 问题与答案SQL示例数据
    qa_sql_data = [
        {
            "question": "查询所有用户信息",
            "sql_answer": "SELECT * FROM users;",
            "question_type": "basic",
            "difficulty": "easy",
            "tags": "select,users,basic",
            "related_tables": "users",
            "sql_dialect": "standard"
        },
        {
            "question": "统计每个城市的用户数量",
            "sql_answer": "SELECT city, COUNT(*) as user_count FROM users GROUP BY city ORDER BY user_count DESC;",
            "question_type": "aggregate",
            "difficulty": "medium",
            "tags": "group by,count,aggregate",
            "related_tables": "users",
            "sql_dialect": "standard"
        },
        {
            "question": "查询用户的订单历史",
            "sql_answer": "SELECT u.name, u.email, o.product_name, o.amount, o.order_date FROM users u JOIN orders o ON u.id = o.user_id ORDER BY o.order_date DESC;",
            "question_type": "join",
            "difficulty": "medium",
            "tags": "join,users,orders",
            "related_tables": "users,orders",
            "sql_dialect": "standard"
        },
        {
            "question": "找出购买金额最高的用户",
            "sql_answer": "SELECT u.name, u.email, SUM(o.amount) as total_amount FROM users u JOIN orders o ON u.id = o.user_id GROUP BY u.id, u.name, u.email ORDER BY total_amount DESC LIMIT 1;",
            "question_type": "complex",
            "difficulty": "hard",
            "tags": "join,group by,sum,order by,limit",
            "related_tables": "users,orders",
            "sql_dialect": "standard"
        },
        {
            "question": "使用窗口函数计算用户订单排名",
            "sql_answer": "SELECT id, user_id, product_name, amount, order_date, RANK() OVER (PARTITION BY user_id ORDER BY order_date DESC) as order_rank FROM orders;",
            "question_type": "window",
            "difficulty": "hard",
            "tags": "window function,rank,partition,order_date",
            "related_tables": "orders",
            "sql_dialect": "spark"
        },
        {
            "question": "计算用户订单金额排名",
            "sql_answer": "SELECT u.name, o.amount, ROW_NUMBER() OVER (PARTITION BY u.id ORDER BY o.amount DESC) as amount_rank FROM users u JOIN orders o ON u.id = o.user_id;",
            "question_type": "window",
            "difficulty": "hard",
            "tags": "window function,row_number,partition,amount",
            "related_tables": "users,orders",
            "sql_dialect": "spark"
        },
        {
            "question": "使用DENSE_RANK计算订单排名",
            "sql_answer": "SELECT user_id, amount, order_date, DENSE_RANK() OVER (PARTITION BY user_id ORDER BY amount DESC) as dense_rank FROM orders;",
            "question_type": "window",
            "difficulty": "hard",
            "tags": "window function,dense_rank,partition",
            "related_tables": "orders",
            "sql_dialect": "spark"
        },
        {
            "question": "查询分区表中的销售数据",
            "sql_answer": "SELECT * FROM sales WHERE year=2023 AND month=12 AND region='north';",
            "question_type": "partition",
            "difficulty": "medium",
            "tags": "partition,hive,filter",
            "related_tables": "sales",
            "sql_dialect": "hive"
        },
        {
            "question": "展开用户标签数组",
            "sql_answer": "SELECT name, explode(tags) as tag FROM users WHERE size(tags) > 0;",
            "question_type": "array",
            "difficulty": "hard",
            "tags": "explode,array,spark",
            "related_tables": "users",
            "sql_dialect": "spark"
        },
        {
            "question": "使用LATERAL VIEW处理复杂数据",
            "sql_answer": "SELECT name, tag FROM users LATERAL VIEW explode(tags) t AS tag WHERE tag IS NOT NULL;",
            "question_type": "lateral_view",
            "difficulty": "hard",
            "tags": "lateral view,explode,hive",
            "related_tables": "users",
            "sql_dialect": "hive"
        }
    ]
    
    # 创建DataFrame
    df_table_info = pd.DataFrame(table_info_data)
    df_relations = pd.DataFrame(table_relations_data)
    df_qa_sql = pd.DataFrame(qa_sql_data)
    
    # 保存为Excel文件
    output_file = f"knowledge_parts_template_v2.xlsx"
    
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        df_table_info.to_excel(writer, sheet_name='表基本信息', index=False)
        df_relations.to_excel(writer, sheet_name='表关系信息', index=False)
        df_qa_sql.to_excel(writer, sheet_name='问题与答案SQL', index=False)
    
    print(f"✅ 三部分知识库模板已创建: {output_file}")
    
    print("\n📋 模板包含三个工作表:")
    print("\n1. 【表基本信息】工作表:")
    print("   - table_name: 表名")
    print("   - table_description: 表描述")
    print("   - business_purpose: 业务用途")
    print("   - data_volume: 数据量")
    print("   - update_frequency: 更新频率")
    print("   - owner: 负责人")
    
    print("\n2. 【表关系信息】工作表:")
    print("   - source_table: 源表")
    print("   - target_table: 目标表")
    print("   - relation_type: 关系类型 (foreign_key/business_relation)")
    print("   - source_column: 源列")
    print("   - target_column: 目标列")
    print("   - relation_description: 关系描述")
    print("   - cardinality: 基数 (one_to_one/one_to_many/many_to_many)")
    
    print("\n3. 【问题与答案SQL】工作表:")
    print("   - question: 自然语言问题")
    print("   - sql_answer: 对应的SQL答案")
    print("   - question_type: 问题类型 (basic/aggregate/join/complex)")
    print("   - difficulty: 难度 (easy/medium/hard)")
    print("   - tags: 标签 (逗号分隔)")
    print("   - related_tables: 相关表 (逗号分隔)")
    print("   - sql_dialect: SQL方言 (standard/spark/hive)")
    
    print("\n📝 使用说明:")
    print("1. 编辑Excel文件，添加您的知识库内容")
    print("2. 使用以下代码导入到系统:")
    print("   from core.knowledge_parts_manager import KnowledgePartsManager")
    print("   manager = KnowledgePartsManager()")
    print("   result = manager.batch_import_from_excel('knowledge_parts_template.xlsx')")
    print("   print(f'导入结果: {result}')")
    
    print(f"\n📊 模板数据统计:")
    print(f"   - 表基本信息: {len(table_info_data)} 条")
    print(f"   - 表关系信息: {len(table_relations_data)} 条")
    print(f"   - 问题与答案SQL: {len(qa_sql_data)} 条")
    
    return output_file

if __name__ == "__main__":
    create_knowledge_parts_template()
