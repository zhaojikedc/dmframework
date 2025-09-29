"""
创建二维知识库Excel模板
"""
import pandas as pd
import os

def create_knowledge_template():
    """创建知识库Excel模板"""
    
    # 示例数据
    sample_data = [
        {
            "category": "基础查询",
            "subcategory": "SELECT查询",
            "title": "查询所有记录",
            "content": "使用SELECT * FROM table_name查询表中的所有记录",
            "sql_example": "SELECT * FROM users;",
            "metadata": '{"difficulty": "beginner", "tags": ["select", "basic"]}'
        },
        {
            "category": "基础查询",
            "subcategory": "SELECT查询",
            "title": "查询指定列",
            "content": "使用SELECT column1, column2 FROM table_name查询指定列",
            "sql_example": "SELECT name, email FROM users;",
            "metadata": '{"difficulty": "beginner", "tags": ["select", "columns"]}'
        },
        {
            "category": "条件查询",
            "subcategory": "WHERE子句",
            "title": "等值查询",
            "content": "使用WHERE column = value进行等值查询",
            "sql_example": "SELECT * FROM users WHERE age = 25;",
            "metadata": '{"difficulty": "beginner", "tags": ["where", "equals"]}'
        },
        {
            "category": "条件查询",
            "subcategory": "WHERE子句",
            "title": "范围查询",
            "content": "使用WHERE column BETWEEN value1 AND value2进行范围查询",
            "sql_example": "SELECT * FROM users WHERE age BETWEEN 20 AND 30;",
            "metadata": '{"difficulty": "beginner", "tags": ["where", "between"]}'
        },
        {
            "category": "聚合查询",
            "subcategory": "GROUP BY",
            "title": "分组统计",
            "content": "使用GROUP BY对数据进行分组统计",
            "sql_example": "SELECT city, COUNT(*) FROM users GROUP BY city;",
            "metadata": '{"difficulty": "intermediate", "tags": ["group by", "aggregation"]}'
        },
        {
            "category": "聚合查询",
            "subcategory": "HAVING子句",
            "title": "分组过滤",
            "content": "使用HAVING对分组结果进行过滤",
            "sql_example": "SELECT city, COUNT(*) FROM users GROUP BY city HAVING COUNT(*) > 5;",
            "metadata": '{"difficulty": "intermediate", "tags": ["having", "group by"]}'
        },
        {
            "category": "SparkSQL特性",
            "subcategory": "复杂数据类型",
            "title": "数组操作",
            "content": "SparkSQL支持数组类型，可以使用数组函数进行操作",
            "sql_example": "SELECT explode(tags) as tag FROM products WHERE size(tags) > 0;",
            "metadata": '{"difficulty": "advanced", "tags": ["spark", "array", "explode"]}'
        },
        {
            "category": "SparkSQL特性",
            "subcategory": "窗口函数",
            "title": "排名函数",
            "content": "使用ROW_NUMBER()、RANK()、DENSE_RANK()等窗口函数",
            "sql_example": "SELECT name, salary, ROW_NUMBER() OVER (ORDER BY salary DESC) as rank FROM employees;",
            "metadata": '{"difficulty": "advanced", "tags": ["spark", "window", "ranking"]}'
        },
        {
            "category": "Hive SQL特性",
            "subcategory": "分区表",
            "title": "分区查询",
            "content": "Hive支持分区表，可以按分区进行查询优化",
            "sql_example": "SELECT * FROM sales WHERE year=2023 AND month=12;",
            "metadata": '{"difficulty": "intermediate", "tags": ["hive", "partition"]}'
        },
        {
            "category": "Hive SQL特性",
            "subcategory": "LATERAL VIEW",
            "title": "LATERAL VIEW使用",
            "content": "使用LATERAL VIEW EXPLODE处理复杂数据类型",
            "sql_example": "SELECT name, tag FROM users LATERAL VIEW explode(tags) t AS tag;",
            "metadata": '{"difficulty": "advanced", "tags": ["hive", "lateral view", "explode"]}'
        }
    ]
    
    # 创建DataFrame
    df = pd.DataFrame(sample_data)
    
    # 保存为Excel文件
    output_file = "knowledge_base_template.xlsx"
    df.to_excel(output_file, index=False, sheet_name="知识库")
    
    print(f"✅ 知识库模板已创建: {output_file}")
    print("\n📋 模板包含以下列:")
    print("- category: 主分类")
    print("- subcategory: 子分类")
    print("- title: 标题")
    print("- content: 内容描述")
    print("- sql_example: SQL示例")
    print("- metadata: 元数据(JSON格式)")
    
    print("\n📝 使用说明:")
    print("1. 编辑Excel文件，添加您的知识库内容")
    print("2. 使用以下代码导入到系统:")
    print("   from knowledge_base_manager import KnowledgeBaseManager")
    print("   manager = KnowledgeBaseManager()")
    print("   manager.import_from_excel('knowledge_base_template.xlsx')")
    
    return output_file

if __name__ == "__main__":
    create_knowledge_template()
