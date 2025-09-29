"""
创建表字段信息Excel模板
确保SQL生成时字段匹配准确
"""
import pandas as pd
import sqlite3
import json
import os

def create_field_info_template():
    """创建字段信息Excel模板"""
    
    # 从实际数据库提取字段信息
    if os.path.exists("test.db"):
        conn = sqlite3.connect("test.db")
        cursor = conn.cursor()
        
        # 获取所有表
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")
        tables = [row[0] for row in cursor.fetchall()]
        
        field_info_data = []
        field_relations_data = []
        
        for table_name in tables:
            # 获取表结构
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns_info = cursor.fetchall()
            
            for col in columns_info:
                field_name = col[1]
                data_type = col[2]
                is_nullable = not bool(col[3])
                default_value = col[4]
                is_primary_key = bool(col[5])
                
                # 获取示例值
                try:
                    cursor.execute(f"SELECT DISTINCT {field_name} FROM {table_name} WHERE {field_name} IS NOT NULL LIMIT 3")
                    sample_values = [str(row[0]) for row in cursor.fetchall()]
                except:
                    sample_values = []
                
                # 推断业务含义
                business_meaning = infer_field_meaning(field_name, data_type)
                
                # 生成使用模式
                usage_patterns = generate_field_usage_patterns(field_name, data_type, is_primary_key)
                
                # 生成验证规则
                validation_rules = generate_field_validation_rules(field_name, data_type)
                
                field_info_data.append({
                    "table_name": table_name,
                    "field_name": field_name,
                    "data_type": data_type,
                    "field_type": "primary_key" if is_primary_key else "regular",
                    "is_nullable": is_nullable,
                    "default_value": default_value or "",
                    "business_meaning": business_meaning,
                    "field_description": f"{table_name}表的{field_name}字段，{business_meaning}",
                    "sample_values": ",".join(sample_values),
                    "usage_patterns": ";".join(usage_patterns),
                    "validation_rules": ";".join(validation_rules),
                    "common_queries": generate_common_queries(table_name, field_name, data_type)
                })
            
            # 获取外键关系
            cursor.execute(f"PRAGMA foreign_key_list({table_name})")
            foreign_keys = cursor.fetchall()
            
            for fk in foreign_keys:
                field_relations_data.append({
                    "source_table": table_name,
                    "source_field": fk[3],
                    "target_table": fk[2],
                    "target_field": fk[4],
                    "relation_type": "foreign_key",
                    "relation_description": f"{table_name}.{fk[3]} 引用 {fk[2]}.{fk[4]}",
                    "join_pattern": f"JOIN {fk[2]} ON {table_name}.{fk[3]} = {fk[2]}.{fk[4]}"
                })
        
        conn.close()
    else:
        # 如果没有数据库，使用示例数据
        field_info_data = create_sample_field_data()
        field_relations_data = create_sample_relation_data()
    
    # 创建DataFrame
    df_fields = pd.DataFrame(field_info_data)
    df_relations = pd.DataFrame(field_relations_data)
    
    # 保存为Excel文件
    output_file = "field_info_template.xlsx"
    
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        df_fields.to_excel(writer, sheet_name='字段信息', index=False)
        df_relations.to_excel(writer, sheet_name='字段关系', index=False)
    
    print(f"✅ 字段信息模板已创建: {output_file}")
    
    print("\n📋 模板包含两个工作表:")
    print("\n1. 【字段信息】工作表:")
    print("   - table_name: 表名")
    print("   - field_name: 字段名")
    print("   - data_type: 数据类型")
    print("   - field_type: 字段类型 (primary_key/foreign_key/regular)")
    print("   - is_nullable: 是否可空")
    print("   - default_value: 默认值")
    print("   - business_meaning: 业务含义")
    print("   - field_description: 字段描述")
    print("   - sample_values: 示例值 (逗号分隔)")
    print("   - usage_patterns: 使用模式 (分号分隔)")
    print("   - validation_rules: 验证规则 (分号分隔)")
    print("   - common_queries: 常用查询模式")
    
    print("\n2. 【字段关系】工作表:")
    print("   - source_table: 源表")
    print("   - source_field: 源字段")
    print("   - target_table: 目标表")
    print("   - target_field: 目标字段")
    print("   - relation_type: 关系类型")
    print("   - relation_description: 关系描述")
    print("   - join_pattern: JOIN模式")
    
    print(f"\n📊 模板数据统计:")
    print(f"   - 字段信息: {len(field_info_data)} 条")
    print(f"   - 字段关系: {len(field_relations_data)} 条")
    
    return output_file

def infer_field_meaning(field_name: str, data_type: str) -> str:
    """推断字段业务含义"""
    name_lower = field_name.lower()
    
    meanings = {
        "id": "主键标识符，唯一标识记录",
        "user_id": "用户标识符，关联用户信息",
        "name": "名称字段，用于显示和搜索",
        "email": "邮箱地址，用于联系和登录",
        "age": "年龄信息，数值范围0-150",
        "city": "城市信息，地理位置标识",
        "product_name": "产品名称，商品标识",
        "amount": "金额字段，货币数值",
        "price": "价格字段，商品价格",
        "quantity": "数量字段，库存或购买数量",
        "order_date": "订单日期，记录下单时间",
        "created_at": "创建时间，记录数据创建时间",
        "category": "分类字段，用于分组和筛选",
        "stock_quantity": "库存数量，商品库存"
    }
    
    return meanings.get(name_lower, f"业务字段: {field_name}")

def generate_field_usage_patterns(field_name: str, data_type: str, is_primary_key: bool) -> list:
    """生成字段使用模式"""
    patterns = []
    name_lower = field_name.lower()
    
    if is_primary_key:
        patterns.extend([
            f"WHERE {field_name} = ?",
            f"ORDER BY {field_name}",
            f"GROUP BY {field_name}"
        ])
    elif "id" in name_lower:
        patterns.extend([
            f"WHERE {field_name} = ?",
            f"WHERE {field_name} IN (?)",
            f"ORDER BY {field_name}"
        ])
    elif "name" in name_lower:
        patterns.extend([
            f"WHERE {field_name} LIKE '%?%'",
            f"WHERE {field_name} = ?",
            f"ORDER BY {field_name}"
        ])
    elif "date" in name_lower or "time" in name_lower:
        patterns.extend([
            f"WHERE {field_name} >= ? AND {field_name} <= ?",
            f"ORDER BY {field_name} DESC",
            f"PARTITION BY user_id ORDER BY {field_name}"
        ])
    elif "amount" in name_lower or "price" in name_lower:
        patterns.extend([
            f"SUM({field_name})",
            f"AVG({field_name})",
            f"WHERE {field_name} > ?",
            f"ORDER BY {field_name} DESC"
        ])
    
    return patterns

def generate_field_validation_rules(field_name: str, data_type: str) -> list:
    """生成字段验证规则"""
    rules = []
    name_lower = field_name.lower()
    
    if "email" in name_lower:
        rules.extend(["必须包含@符号", "符合邮箱格式"])
    elif "id" in name_lower:
        rules.extend(["必须是正整数", "不能为空"])
    elif "age" in name_lower:
        rules.extend(["必须是正整数", "范围0-150"])
    elif "amount" in name_lower or "price" in name_lower:
        rules.extend(["必须是正数", "最多2位小数"])
    
    return rules

def generate_common_queries(table_name: str, field_name: str, data_type: str) -> str:
    """生成常用查询示例"""
    name_lower = field_name.lower()
    
    if "id" in name_lower and name_lower == "id":
        return f"SELECT * FROM {table_name} WHERE {field_name} = 1"
    elif "name" in name_lower:
        return f"SELECT * FROM {table_name} WHERE {field_name} LIKE '%张%'"
    elif "date" in name_lower or "time" in name_lower:
        return f"SELECT * FROM {table_name} WHERE {field_name} >= '2023-01-01'"
    elif "amount" in name_lower or "price" in name_lower:
        return f"SELECT SUM({field_name}) FROM {table_name}"
    else:
        return f"SELECT {field_name} FROM {table_name}"

def create_sample_field_data():
    """创建示例字段数据"""
    return [
        {
            "table_name": "users",
            "field_name": "id",
            "data_type": "INTEGER",
            "field_type": "primary_key",
            "is_nullable": False,
            "default_value": "",
            "business_meaning": "主键标识符，唯一标识用户",
            "field_description": "用户表的主键字段",
            "sample_values": "1,2,3",
            "usage_patterns": "WHERE id = ?;ORDER BY id;GROUP BY id",
            "validation_rules": "必须是正整数;不能为空",
            "common_queries": "SELECT * FROM users WHERE id = 1"
        }
    ]

def create_sample_relation_data():
    """创建示例关系数据"""
    return [
        {
            "source_table": "orders",
            "source_field": "user_id",
            "target_table": "users",
            "target_field": "id",
            "relation_type": "foreign_key",
            "relation_description": "订单关联到用户",
            "join_pattern": "JOIN users ON orders.user_id = users.id"
        }
    ]

def main():
    """主函数"""
    print("🎯 创建字段信息模板")
    print("=" * 50)
    
    template_file = create_field_info_template()
    
    print("\n📝 使用说明:")
    print("1. 编辑Excel文件，完善字段信息")
    print("2. 添加更详细的业务含义和使用模式")
    print("3. 在SQL生成时使用字段信息进行验证")
    print("4. 持续优化字段使用模式")
    
    print("\n💡 优化建议:")
    print("- 为每个字段添加准确的业务含义")
    print("- 提供真实的示例值")
    print("- 定义清晰的使用模式")
    print("- 建立完整的字段关系")

if __name__ == "__main__":
    main()
