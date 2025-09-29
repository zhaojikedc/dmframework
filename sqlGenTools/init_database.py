"""
数据库初始化脚本
根据Excel模板创建数据库表和样本数据
"""
import sqlite3
import pandas as pd
import os
from datetime import datetime, timedelta

def print_db_error(message, solution=None):
    """打印数据库错误信息"""
    try:
        print("\n" + "="*50)
        print(f"❌ {message}")
        if solution:
            print(f"💡 解决方案: {solution}")
        print("="*50 + "\n")
    except UnicodeEncodeError:
        print("\n" + "="*50)
        print(f"[ERROR] {message}")
        if solution:
            print(f"[SOLUTION] {solution}")
        print("="*50 + "\n")
    except Exception:
        print("[ERROR] Database operation failed")

def print_db_success(message):
    """打印数据库成功信息"""
    try:
        print(f"✅ {message}")
    except UnicodeEncodeError:
        print(f"[SUCCESS] {message}")
    except Exception:
        print("[SUCCESS] Database operation completed")

def print_db_info(message):
    """打印数据库提示信息"""
    try:
        print(f"ℹ️  {message}")
    except UnicodeEncodeError:
        print(f"[INFO] {message}")
    except Exception:
        print("[INFO] Database operation")

def create_database_from_excel():
    """从Excel模板创建数据库"""
    print_db_info("开始从Excel模板创建数据库...")
    
    # 检查Excel文件
    excel_files = {
        'knowledge_parts_template_v2.xlsx': '表基本信息',
        'field_info_template.xlsx': '字段信息'
    }
    
    missing_files = []
    for file, sheet in excel_files.items():
        if not os.path.exists(file):
            missing_files.append(file)
    
    if missing_files:
        print_db_error(
            f"缺少Excel模板文件: {', '.join(missing_files)}",
            "请确保当前目录下存在这些文件"
        )
        return False
    
    # 创建数据库连接
    conn = sqlite3.connect('test.db')
    cursor = conn.cursor()
    
    try:
        # 1. 读取表基本信息
        print_db_info("读取表基本信息...")
        df_tables = pd.read_excel('knowledge_parts_template_v2.xlsx', sheet_name='表基本信息')
        
        # 2. 读取字段信息
        print_db_info("读取字段信息...")
        df_fields = pd.read_excel('field_info_template.xlsx', sheet_name='字段信息')
        
        # 3. 为每个表创建表结构
        created_tables = []
        
        for _, table_row in df_tables.iterrows():
            table_name_full = str(table_row['table_name'])
            if pd.isna(table_name_full) or table_name_full == 'nan':
                continue
            
            # 去掉schema前缀 (如 dwd.table_name -> table_name)
            table_name = table_name_full.split('.')[-1] if '.' in table_name_full else table_name_full
            
            print_db_info(f"创建表: {table_name} (原名: {table_name_full})")
            
            # 获取该表的字段信息 (尝试完整表名和简化表名)
            table_fields = df_fields[df_fields['table_name'] == table_name_full]
            if len(table_fields) == 0:
                table_fields = df_fields[df_fields['table_name'] == table_name]
            
            if len(table_fields) == 0:
                print(f"⚠️  表 {table_name} 没有字段信息，跳过")
                continue
            
            # 删除现有表
            cursor.execute(f"DROP TABLE IF EXISTS {table_name}")
            
            # 构建CREATE TABLE语句
            create_sql = f"CREATE TABLE {table_name} (\n"
            field_definitions = []
            
            for _, field_row in table_fields.iterrows():
                field_name = str(field_row['field_name'])
                field_type = str(field_row.get('field_type', 'TEXT'))
                
                # 统一使用TEXT类型以避免类型问题
                field_definitions.append(f"    {field_name} TEXT")
            
            create_sql += ",\n".join(field_definitions)
            create_sql += "\n)"
            
            # 执行创建表
            cursor.execute(create_sql)
            
            # 插入样本数据
            insert_sample_data(cursor, table_name, table_fields)
            created_tables.append(table_name)
        
        conn.commit()
        print_db_success(f"成功创建 {len(created_tables)} 个表")
        
        # 显示创建的表
        for table in created_tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f"  - {table}: {count} 条记录")
        
        return True
        
    except Exception as e:
        print_db_error(
            f"数据库创建失败: {str(e)}",
            "检查Excel文件格式和数据内容是否正确"
        )
        conn.rollback()
        return False
    
    finally:
        conn.close()

def insert_sample_data(cursor, table_name, fields_df):
    """插入样本数据"""
    try:
        # 获取字段列表
        field_names = [str(row['field_name']) for _, row in fields_df.iterrows()]
        
        # 生成样本数据
        sample_data = generate_sample_data(table_name, field_names)
        
        if sample_data:
            # 构建INSERT语句
            placeholders = ', '.join(['?' for _ in field_names])
            insert_sql = f"INSERT INTO {table_name} ({', '.join(field_names)}) VALUES ({placeholders})"
            
            # 插入数据
            cursor.executemany(insert_sql, sample_data)
            print(f"  插入 {len(sample_data)} 条样本数据")
    
    except Exception as e:
        print(f"  [WARNING] 插入样本数据失败: {str(e)}")

def generate_sample_data(table_name, field_names):
    """生成样本数据"""
    samples = []
    
    # 根据表名生成不同的样本数据
    if 'emp' in table_name.lower() or '员工' in table_name:
        # 员工信息样本
        samples.append(generate_employee_sample(field_names))
    elif 'waybill' in table_name.lower() or '运单' in table_name:
        # 运单信息样本
        samples.extend(generate_waybill_samples(field_names))
    elif 'customer' in table_name.lower() or '客户' in table_name:
        # 客户信息样本
        samples.append(generate_customer_sample(field_names))
    elif 'city' in table_name.lower() or '城市' in table_name:
        # 城市信息样本
        samples.extend(generate_city_samples(field_names))
    else:
        # 通用样本
        samples.append(generate_generic_sample(field_names))
    
    return samples

def generate_employee_sample(field_names):
    """生成员工信息样本"""
    yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
    
    sample = []
    for field in field_names:
        field_lower = field.lower()
        if 'name' in field_lower or '姓名' in field_lower:
            sample.append('张三')
        elif 'code' in field_lower or '编号' in field_lower:
            sample.append('EMP001')
        elif 'phone' in field_lower or '电话' in field_lower:
            sample.append('13800138000')
        elif 'email' in field_lower:
            sample.append('zhangsan@company.com')
        elif 'dept' in field_lower or '部门' in field_lower:
            sample.append('技术部')
        elif 'position' in field_lower or '职位' in field_lower:
            sample.append('软件工程师')
        elif 'inc_day' in field_lower:
            sample.append(yesterday)
        elif 'gender' in field_lower or '性别' in field_lower:
            sample.append('男')
        else:
            sample.append(f'样本_{field}')
    
    return sample

def generate_waybill_samples(field_names):
    """生成运单信息样本"""
    yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
    
    samples = []
    for i in range(3):  # 生成3条运单样本
        sample = []
        for field in field_names:
            field_lower = field.lower()
            if 'waybill' in field_lower and ('no' in field_lower or 'id' in field_lower):
                sample.append(f'WB{20250900 + i}')
            elif 'consign' in field_lower and 'name' in field_lower:
                sample.append(f'寄件人{i+1}')
            elif 'receiver' in field_lower and 'name' in field_lower:
                sample.append(f'收件人{i+1}')
            elif 'inc_day' in field_lower:
                sample.append(yesterday)
            elif 'amount' in field_lower or 'freight' in field_lower:
                sample.append(str(100 + i * 10))
            else:
                sample.append(f'样本_{field}_{i+1}')
        samples.append(sample)
    
    return samples

def generate_customer_sample(field_names):
    """生成客户信息样本"""
    yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
    
    sample = []
    for field in field_names:
        field_lower = field.lower()
        if 'name' in field_lower or '姓名' in field_lower:
            sample.append('李四')
        elif 'code' in field_lower or '编号' in field_lower:
            sample.append('CUST001')
        elif 'phone' in field_lower or '电话' in field_lower:
            sample.append('13900139000')
        elif 'inc_day' in field_lower:
            sample.append(yesterday)
        else:
            sample.append(f'样本_{field}')
    
    return sample

def generate_city_samples(field_names):
    """生成城市信息样本"""
    yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
    
    cities = [
        ('北京', '110000', '北京市'),
        ('上海', '310000', '上海市'),
        ('广州', '440100', '广东省')
    ]
    
    samples = []
    for city_name, city_code, prov_name in cities:
        sample = []
        for field in field_names:
            field_lower = field.lower()
            if 'city_name' in field_lower or '城市名' in field_lower:
                sample.append(city_name)
            elif 'city_code' in field_lower or '城市编码' in field_lower:
                sample.append(city_code)
            elif 'prov_name' in field_lower or '省份' in field_lower:
                sample.append(prov_name)
            elif 'inc_day' in field_lower:
                sample.append(yesterday)
            else:
                sample.append(f'样本_{field}')
        samples.append(sample)
    
    return samples

def generate_generic_sample(field_names):
    """生成通用样本"""
    yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
    
    sample = []
    for field in field_names:
        field_lower = field.lower()
        if 'inc_day' in field_lower:
            sample.append(yesterday)
        elif 'inc_month' in field_lower:
            sample.append((datetime.now() - timedelta(days=30)).strftime('%Y%m'))
        else:
            sample.append(f'样本_{field}')
    
    return sample

def safe_print(text):
    """安全打印函数，处理编码问题"""
    try:
        print(text)
    except UnicodeEncodeError:
        # 移除emoji和特殊字符，使用ASCII安全版本
        safe_text = text.encode('ascii', 'ignore').decode('ascii')
        if not safe_text.strip():
            # 如果移除特殊字符后为空，使用简单的文本
            if "初始化" in text:
                safe_text = "[INFO] Database initialization"
            elif "完成" in text:
                safe_text = "[INFO] Completed successfully"
            elif "失败" in text:
                safe_text = "[ERROR] Failed"
            else:
                safe_text = "[INFO] " + safe_text
        print(safe_text)

def main():
    """主函数"""
    safe_print("🔧 Vanna SQL生成器 - 数据库初始化")
    safe_print("=" * 50)
    
    if create_database_from_excel():
        safe_print("\n✅ 数据库初始化完成!")
        safe_print("💡 现在可以正常使用Web界面查询数据了")
        safe_print("🌐 启动命令: python -m streamlit run final_enhanced_web.py")
    else:
        safe_print("\n❌ 数据库初始化失败!")
        safe_print("💡 请检查Excel模板文件是否存在")

if __name__ == "__main__":
    main()
