"""
基于ChromaDB向量搜索的增强AI客户端
"""
import os
import json
import requests
import sqlite3
import re
import chromadb
import time
from datetime import datetime, timedelta
from dotenv import load_dotenv
from typing import Dict, List, Tuple, Optional

# 加载环境变量
load_dotenv()

class VectorEnhancedAIClient:
    """基于向量搜索的增强AI客户端"""
    
    def __init__(self):
        self.providers = {
            "openai": {
                "api_key": os.getenv("OPENAI_API_KEY"),
                "base_url": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
                "model": "gpt-3.5-turbo"
            },
            "deepseek": {
                "api_key": os.getenv("DEEPSEEK_API_KEY"),
                "base_url": os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
                "model": "deepseek-coder"
            },
            "moonshot": {
                "api_key": os.getenv("MOONSHOT_API_KEY"),
                "base_url": os.getenv("MOONSHOT_BASE_URL", "https://api.moonshot.cn/v1"),
                "model": "moonshot-v1-8k"
            }
        }
        
        # 初始化ChromaDB
        self.chroma_client = None
        self.collections = {}
        self._init_chromadb()
        
        # 初始化分区优化器
        self.partition_info = self._analyze_partition_fields()
        
        # 初始化SQL修复器
        self.sql_fixer = self._init_sql_fixer()
    
    def _load_system_prompt_template(self, sql_dialect="HIVE", database_schema="", vector_context=""):
        """加载系统提示词模板"""
        try:
            # 读取提示词模板文件
            template_path = os.getenv("PROMPT_SYSTEM_FILE", "prompts/system_prompt.txt")
            if os.path.exists(template_path):
                with open(template_path, 'r', encoding='utf-8') as f:
                    template_content = f.read()
            else:
                # 如果文件不存在，使用默认模板
                template_content = """你是一个专业的SQL查询生成专家。请根据用户的自然语言描述生成相应的SQL查询语句。

要求:
1. 使用${SQL_DIALECT}语法
2. 生成的SQL必须语法正确
3. 只返回SQL语句，不要包含其他解释
4. 针对以下数据库结构:
${DATABASE_SCHEMA}

Excel知识库信息 (基于向量搜索):
${VECTOR_CONTEXT}"""
            
            # 替换模板变量
            system_prompt = template_content.replace('${SQL_DIALECT}', sql_dialect.upper())
            system_prompt = system_prompt.replace('${DATABASE_SCHEMA}', database_schema)
            system_prompt = system_prompt.replace('${VECTOR_CONTEXT}', vector_context)
            
            # 获取动态表列表
            dynamic_tables = self._get_dynamic_tables_section()
            system_prompt = system_prompt.replace('${DYNAMIC_TABLES_SECTION}', dynamic_tables)
            
            # 替换额外的系统提示
            system_prompt = system_prompt.replace('${PROMPT_SYSTEM_EXTRA}', os.getenv('PROMPT_SYSTEM_EXTRA', ''))
            
            return system_prompt
            
        except Exception as e:
            print(f"[WARNING] 加载提示词模板失败: {e}，使用默认模板")
            # 返回简化的默认模板
            return f"""你是一个专业的SQL查询生成专家。请根据用户的自然语言描述生成相应的SQL查询语句。

要求:
1. 使用{sql_dialect.upper()}语法
2. 生成的SQL必须语法正确
3. 只返回SQL语句，不要包含其他解释
4. 针对以下数据库结构:
{database_schema}

Excel知识库信息 (基于向量搜索):
{vector_context}"""
    
    def _get_dynamic_tables_section(self):
        """获取动态表列表部分"""
        return """- dwd.dwd_waybill_info_dtl_di (运单宽表)
- dwd.dwd_waybill_consign_category_info_di (运单托寄物分类明细表)
- dwd.dwd_emp_info_dtl_df (员工信息表)
- dim.dim_aoi_info_df (AOI信息维表)
- dim.dim_city_info_df (城市信息维表)
- dim.dim_prod_info_df (产品信息维表)
- dim.dim_customer_info (客户信息维表)"""
    
    def _init_chromadb(self):
        """初始化ChromaDB客户端"""
        try:
            # 尝试初始化ChromaDB客户端
            self.chroma_client = chromadb.PersistentClient(path='./chroma_db')
            
            # 获取现有集合
            collection_names = ['vanna_table_info', 'vanna_field_info']
            for name in collection_names:
                try:
                    self.collections[name] = self.chroma_client.get_collection(name)
                except Exception as e:
                    print(f"[WARNING] 集合 {name} 不存在或损坏: {str(e)}")
                    # 如果是HNSW错误，尝试重新创建集合
                    if "hnsw" in str(e).lower() or "segment reader" in str(e).lower():
                        print(f"[INFO] 尝试修复集合 {name}...")
                        try:
                            # 删除损坏的集合
                            try:
                                self.chroma_client.delete_collection(name)
                            except:
                                pass
                            
                            # 重新创建集合
                            self.collections[name] = self.chroma_client.create_collection(name)
                            print(f"[INFO] 集合 {name} 已重新创建")
                        except Exception as e2:
                            print(f"[ERROR] 无法修复集合 {name}: {str(e2)}")
            
            print(f"[SUCCESS] ChromaDB初始化完成，集合数: {len(self.collections)}")
            
        except Exception as e:
            print(f"[ERROR] ChromaDB初始化失败: {str(e)}")
            # 如果ChromaDB完全损坏，尝试重建整个数据库
            if "hnsw" in str(e).lower() or "segment reader" in str(e).lower():
                print(f"[INFO] 检测到向量数据库损坏，尝试重建...")
                self._rebuild_chromadb()
    
    def _rebuild_chromadb(self):
        """重建ChromaDB数据库"""
        try:
            import shutil
            import os
            
            # 备份旧数据库
            if os.path.exists('./chroma_db'):
                backup_path = f'./chroma_db_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}'
                shutil.move('./chroma_db', backup_path)
                print(f"[INFO] 已备份损坏的数据库到: {backup_path}")
            
            # 重新初始化ChromaDB
            self.chroma_client = chromadb.PersistentClient(path='./chroma_db')
            
            # 创建空集合
            collection_names = ['vanna_table_info', 'vanna_field_info']
            for name in collection_names:
                try:
                    self.collections[name] = self.chroma_client.create_collection(name)
                    print(f"[INFO] 已重新创建集合: {name}")
                except Exception as e:
                    print(f"[ERROR] 创建集合 {name} 失败: {str(e)}")
            
            print(f"[SUCCESS] ChromaDB重建完成")
            print(f"[INFO] 请运行 'python simple_vectorize_safe.py' 重新加载向量数据")
            
        except Exception as e:
            print(f"[ERROR] ChromaDB重建失败: {str(e)}")
            self.chroma_client = None
            self.collections = {}
    
    def _init_sql_fixer(self):
        """初始化SQL修复器"""
        try:
            # 加载表名映射
            import pandas as pd
            import sqlite3
            import os
            
            df = pd.read_excel('knowledge_parts_template_v2.xlsx')
            
            # 检查实际数据库中的表名
            db_files = ["test.db", "vanna_sql.db", "vanna.db"]
            actual_tables = set()
            
            for db_file in db_files:
                if os.path.exists(db_file):
                    try:
                        conn = sqlite3.connect(db_file)
                        cursor = conn.cursor()
                        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                        tables = cursor.fetchall()
                        actual_tables.update([t[0] for t in tables])
                        conn.close()
                        break
                    except:
                        continue
            
            # 构建表名映射（避免添加不存在的库名前缀）
            table_mappings = {}
            for _, row in df.iterrows():
                table_name_full = row['table_name']
                if '.' in table_name_full:
                    schema, table = table_name_full.split('.', 1)
                    # 如果数据库中存在简化表名，则不添加前缀
                    if table in actual_tables:
                        # 不进行表名转换，保持原样
                        pass  
                    else:
                        # 如果简化名不存在，可能需要完整名
                        table_mappings[table] = table_name_full
            
            print(f"[INFO] SQL修复器初始化完成，实际表: {len(actual_tables)}个")
            
            return {
                'table_mappings': table_mappings,
                'function_mappings': {
                    "DATE_FORMAT": {
                        "pattern": r"DATE_FORMAT\(([^,]+),\s*'([^']+)'\)",
                        "replacement": lambda m: f"strftime('{m.group(2)}', {m.group(1).strip()})"
                    },
                    "CONCAT": {
                        "pattern": r"CONCAT\(([^)]+)\)",
                        "replacement": lambda m: f"({m.group(1).replace(',', ' ||')})"
                    }
                }
            }
        except Exception as e:
            print(f"[WARNING] 初始化SQL修复器失败: {e}")
            return {'table_mappings': {}, 'function_mappings': {}}
    
    def _fix_sql_compatibility(self, sql_text):
        """修复SQL兼容性问题"""
        try:
            fixed_sql = sql_text
            fixes_applied = []
            
            # 1. 修复函数兼容性
            for func_name, mapping in self.sql_fixer['function_mappings'].items():
                pattern = mapping["pattern"]
                if re.search(pattern, fixed_sql):
                    if callable(mapping["replacement"]):
                        fixed_sql = re.sub(pattern, mapping["replacement"], fixed_sql)
                    else:
                        fixed_sql = re.sub(pattern, mapping["replacement"], fixed_sql)
                    fixes_applied.append(f"修复{func_name}函数")
            
            # 2. 修复表名（强制添加库名前缀）
            for short_name, full_name in self.sql_fixer['table_mappings'].items():
                # 使用更精确的正则表达式，匹配FROM、JOIN等关键字后的表名
                patterns = [
                    r'\bFROM\s+' + re.escape(short_name) + r'\b',
                    r'\bJOIN\s+' + re.escape(short_name) + r'\b',
                    r'\bINTO\s+' + re.escape(short_name) + r'\b',
                    r'\bUPDATE\s+' + re.escape(short_name) + r'\b'
                ]
                
                for pattern in patterns:
                    if re.search(pattern, fixed_sql, re.IGNORECASE):
                        # 替换时保持关键字
                        def replace_with_schema(match):
                            keyword = match.group().split()[0]  # FROM, JOIN等
                            return f"{keyword} {full_name}"
                        
                        fixed_sql = re.sub(pattern, replace_with_schema, fixed_sql, flags=re.IGNORECASE)
                        fixes_applied.append(f"添加库名: {short_name} → {full_name}")
                        break  # 避免重复替换
                
                # 备用：简单的全词匹配（如果上面的模式没有匹配到）
                simple_pattern = r'\b' + re.escape(short_name) + r'\b'
                if re.search(simple_pattern, fixed_sql) and short_name != full_name:
                    # 检查是否已经是完整格式
                    if not re.search(r'\b' + re.escape(full_name) + r'\b', fixed_sql):
                        fixed_sql = re.sub(simple_pattern, full_name, fixed_sql)
                        fixes_applied.append(f"添加库名: {short_name} → {full_name}")
            
            return {
                "fixed_sql": fixed_sql,
                "fixes_applied": fixes_applied,
                "has_fixes": len(fixes_applied) > 0
            }
            
        except Exception as e:
            print(f"[WARNING] SQL修复失败: {e}")
            return {
                "fixed_sql": sql_text,
                "fixes_applied": [],
                "has_fixes": False
            }

    def _analyze_partition_fields(self) -> Dict[str, Dict]:
        """分析所有表的分区字段"""
        db_files = ["test.db", "vanna_sql.db", "vanna.db"]
        db_path = None
        
        for db_file in db_files:
            if os.path.exists(db_file):
                db_path = db_file
                break
        
        if not db_path:
            return {}
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")
            tables = [row[0] for row in cursor.fetchall()]
            
            partition_info = {}
            
            for table in tables:
                cursor.execute(f"PRAGMA table_info({table})")
                columns = [col[1] for col in cursor.fetchall()]
                
                # 查找分区字段
                inc_fields = [col for col in columns if col.lower().startswith('inc_')]
                has_inc_day = any(f.lower() == 'inc_day' for f in inc_fields)
                has_inc_month = any(f.lower() == 'inc_month' for f in inc_fields)
                
                partition_info[table] = {
                    'inc_fields': inc_fields,
                    'has_inc_day': has_inc_day,
                    'has_inc_month': has_inc_month,
                    'primary_partition': 'inc_day' if has_inc_day else ('inc_month' if has_inc_month else None)
                }
            
            conn.close()
            return partition_info
            
        except Exception as e:
            print(f"[ERROR] 分析分区字段失败: {str(e)}")
            return {}
    
    def get_available_providers(self):
        """获取可用的模型提供商"""
        available = []
        for provider, config in self.providers.items():
            if config["api_key"] and config["api_key"] != "your_api_key_here":
                available.append(provider)
        return available
    
    def search_vector_knowledge(self, question: str) -> str:
        """使用ChromaDB向量搜索获取相关知识"""
        context_parts = []
        
        # 如果ChromaDB没有初始化成功，返回空结果
        if not self.chroma_client or not self.collections:
            print(f"[WARNING] ChromaDB未初始化，跳过向量搜索")
            return ""
        
        try:
            # 1. 搜索相关表信息
            if 'vanna_table_info' in self.collections:
                try:
                    table_results = self.collections['vanna_table_info'].query(
                        query_texts=[question],
                        n_results=3
                    )
                    
                    if table_results['documents'] and table_results['documents'][0]:
                        for i, doc in enumerate(table_results['documents'][0]):
                            metadata = table_results['metadatas'][0][i] if table_results['metadatas'] and table_results['metadatas'][0] else {}
                            table_name = metadata.get('table_name', '未知表')
                            description = metadata.get('description', '')
                            purpose = metadata.get('business_purpose', '')
                            context_parts.append(f"表 {table_name}: {description} - {purpose}")
                
                except Exception as e:
                    print(f"[WARNING] 表信息搜索失败: {str(e)}")
                    # 如果是HNSW错误，尝试重新初始化
                    if "hnsw" in str(e).lower() or "segment reader" in str(e).lower():
                        print(f"[INFO] 检测到向量数据库损坏，尝试修复...")
                        self._rebuild_chromadb()
            
            # 2. 搜索相关字段信息
            if 'vanna_field_info' in self.collections:
                try:
                    field_results = self.collections['vanna_field_info'].query(
                        query_texts=[question],
                        n_results=5
                    )
                    
                    if field_results['documents'] and field_results['documents'][0]:
                        for i, doc in enumerate(field_results['documents'][0]):
                            metadata = field_results['metadatas'][0][i] if field_results['metadatas'] and field_results['metadatas'][0] else {}
                            field_name = metadata.get('field_name', '未知字段')
                            meaning = metadata.get('business_meaning', '')
                            if meaning:
                                context_parts.append(f"字段 {field_name}: {meaning}")
                
                except Exception as e:
                    print(f"[WARNING] 字段信息搜索失败: {str(e)}")
                    # 如果是HNSW错误，尝试重新初始化
                    if "hnsw" in str(e).lower() or "segment reader" in str(e).lower():
                        print(f"[INFO] 检测到向量数据库损坏，尝试修复...")
                        self._rebuild_chromadb()
            
        except Exception as e:
            print(f"[ERROR] 向量搜索失败: {str(e)}")
            # 如果是严重的向量搜索错误，返回基础上下文
            context_parts.append("无法获取向量搜索结果，使用基础数据库结构信息")
        
        return "\n".join(context_parts) if context_parts else ""
    
    def get_database_schema(self):
        """动态获取数据库表结构"""
        # 查找数据库文件
        db_files = ["test.db", "vanna_sql.db", "vanna.db"]
        db_path = None
        
        for db_file in db_files:
            if os.path.exists(db_file):
                db_path = db_file
                break
        
        if not db_path:
            return "数据库文件不存在"
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 获取所有表名
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")
            tables = [row[0] for row in cursor.fetchall()]
            
            schema_info = []
            
            for table in tables:
                # 获取表结构
                cursor.execute(f"PRAGMA table_info({table})")
                columns_info = cursor.fetchall()
                
                if columns_info:
                    columns = []
                    for col_info in columns_info:
                        col_name = col_info[1]
                        col_type = col_info[2]
                        is_pk = col_info[5] == 1
                        not_null = col_info[3] == 1
                        
                        col_desc = f"{col_name} {col_type}"
                        if is_pk:
                            col_desc += " (主键)"
                        if not_null and not is_pk:
                            col_desc += " (非空)"
                        
                        columns.append(col_desc)
                    
                    # 获取表的记录数
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    
                    schema_info.append(f"   - {table}表: {', '.join(columns)} (共{count}条记录)")
            
            conn.close()
            
            return "\n".join(schema_info) if schema_info else "数据库中没有表"
            
        except Exception as e:
            return f"获取数据库结构失败: {str(e)}"
    
    def add_partition_conditions(self, sql: str) -> Tuple[str, List[str]]:
        """为SQL添加分区条件"""
        # 检查是否已包含分区条件
        sql_upper = sql.upper()
        where_patterns = [
            r'WHERE\s+.*\bINC_DAY\s*[=<>]',
            r'WHERE\s+.*\bINC_MONTH\s*[=<>]',
            r'AND\s+.*\bINC_DAY\s*[=<>]',
            r'AND\s+.*\bINC_MONTH\s*[=<>]'
        ]
        
        for pattern in where_patterns:
            if re.search(pattern, sql_upper):
                return sql, ["SQL已包含分区条件，无需添加"]
        
        # 提取表名
        from_pattern = r'FROM\s+([a-zA-Z_][a-zA-Z0-9_]*)'
        join_pattern = r'JOIN\s+([a-zA-Z_][a-zA-Z0-9_]*)'
        
        from_matches = re.findall(from_pattern, sql_upper, re.IGNORECASE)
        join_matches = re.findall(join_pattern, sql_upper, re.IGNORECASE)
        
        all_tables = from_matches + join_matches
        
        # 转换回原始大小写
        result_tables = []
        for table in all_tables:
            for real_table in self.partition_info.keys():
                if table.upper() == real_table.upper():
                    result_tables.append(real_table)
                    break
        
        tables = list(set(result_tables))
        
        if not tables:
            return sql, ["未检测到表名，无法添加分区条件"]
        
        # 检查哪些表需要添加分区条件
        partition_conditions = []
        added_info = []
        
        for table in tables:
            if table not in self.partition_info:
                continue
            
            info = self.partition_info[table]
            primary_partition = info['primary_partition']
            
            if primary_partition == 'inc_day':
                yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
                condition = f"{table}.inc_day = '{yesterday}'"
                partition_conditions.append(condition)
                added_info.append(f"为表 {table} 添加 inc_day 条件: {yesterday}")
            
            elif primary_partition == 'inc_month':
                now = datetime.now()
                if now.month == 1:
                    last_month = now.replace(year=now.year-1, month=12)
                else:
                    last_month = now.replace(month=now.month-1)
                last_month_str = last_month.strftime('%Y%m')
                condition = f"{table}.inc_month = '{last_month_str}'"
                partition_conditions.append(condition)
                added_info.append(f"为表 {table} 添加 inc_month 条件: {last_month_str}")
        
        if not partition_conditions:
            return sql, ["表中无分区字段，无需添加条件"]
        
        # 将分区条件添加到SQL中
        sql = sql.strip()
        if sql.endswith(';'):
            sql = sql[:-1]
        
        if 'WHERE' in sql_upper:
            condition_str = ' AND ' + ' AND '.join(partition_conditions)
            sql += condition_str
        else:
            condition_str = ' WHERE ' + ' AND '.join(partition_conditions)
            
            # 找到合适的位置插入WHERE条件
            keywords = ['GROUP BY', 'HAVING', 'ORDER BY', 'LIMIT']
            insert_pos = len(sql)
            
            for keyword in keywords:
                pos = sql_upper.find(keyword)
                if pos != -1 and pos < insert_pos:
                    insert_pos = pos
            
            sql = sql[:insert_pos] + condition_str + ' ' + sql[insert_pos:]
        
        return sql + ';', added_info
    
    def generate_sql(self, question: str, provider: str = "deepseek", sql_dialect: str = "standard"):
        """生成SQL（基于ChromaDB向量搜索）"""
        if provider not in self.providers:
            return {"error": f"不支持的模型提供商: {provider}"}
        
        config = self.providers[provider]
        if not config["api_key"] or config["api_key"] == "your_api_key_here":
            return {"error": f"{provider} API密钥未配置"}
        
        try:
            # 1. 获取数据库结构
            database_schema = self.get_database_schema()
            
            # 2. 使用ChromaDB向量搜索获取相关知识
            vector_context = self.search_vector_knowledge(question)
            
            # 3. 构建增强的系统提示 - 从文件读取
            system_prompt = self._load_system_prompt_template(sql_dialect, database_schema, vector_context)
            
            # 4. 构建用户提示
            user_prompt = f"请根据以下描述生成SQL查询: {question}"
            
            # 5. 调用AI API
            headers = {
                "Authorization": f"Bearer {config['api_key']}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": config["model"],
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": 0.1,
                "max_tokens": 1000
            }
            
            # 从环境变量获取超时配置
            max_retries = int(os.getenv("MAX_RETRIES", "3"))
            timeout_duration = int(os.getenv("REQUEST_TIMEOUT", "120"))
            retry_delay = int(os.getenv("RETRY_DELAY", "2"))
            
            for attempt in range(max_retries):
                try:
                    response = requests.post(
                        f"{config['base_url']}/chat/completions",
                        headers=headers,
                        json=data,
                        timeout=timeout_duration
                    )
                    break  # 成功则跳出重试循环
                except requests.exceptions.Timeout:
                    if attempt < max_retries - 1:
                        print(f"[WARNING] 请求超时，正在重试 ({attempt + 1}/{max_retries})...")
                        time.sleep(retry_delay)  # 等待后重试
                        continue
                    else:
                        return {"error": f"网络请求超时: 已重试{max_retries}次，每次等待{timeout_duration}秒", "success": False}
                except requests.exceptions.ConnectionError:
                    if attempt < max_retries - 1:
                        print(f"[WARNING] 连接错误，正在重试 ({attempt + 1}/{max_retries})...")
                        time.sleep(retry_delay)  # 等待后重试
                        continue
                    else:
                        return {"error": f"网络连接失败: 已重试{max_retries}次", "success": False}
                except Exception as e:
                    return {"error": f"网络请求失败: {str(e)}", "success": False}
            
            if response.status_code == 200:
                result = response.json()
                sql = result["choices"][0]["message"]["content"].strip()
                
                # 清理SQL（移除代码块标记）
                if "```sql" in sql:
                    sql = sql.split("```sql")[1].split("```")[0].strip()
                elif "```" in sql:
                    sql = sql.split("```")[1].split("```")[0].strip()
                
                # 6. 修复SQL兼容性问题
                sql_fix_result = self._fix_sql_compatibility(sql)
                fixed_sql = sql_fix_result["fixed_sql"]
                
                # 7. 自动添加分区条件优化
                optimized_sql, partition_info = self.add_partition_conditions(fixed_sql)
                
                return {
                    "success": True,
                    "sql": optimized_sql,
                    "original_sql": sql,
                    "fixed_sql": fixed_sql,
                    "sql_fixes": sql_fix_result["fixes_applied"],
                    "partition_optimization": partition_info,
                    "vector_context": vector_context,
                    "provider": provider,
                    "model": config["model"]
                }
            else:
                error_msg = f"API调用失败: HTTP {response.status_code}"
                try:
                    error_detail = response.json()
                    if "error" in error_detail:
                        error_msg += f" - {error_detail['error'].get('message', '未知错误')}"
                except:
                    error_msg += f" - {response.text[:200]}"
                return {"error": error_msg, "success": False}
                
        except requests.exceptions.Timeout:
            return {"error": "网络请求超时: 请检查网络连接或稍后重试", "success": False}
        except requests.exceptions.ConnectionError:
            return {"error": "网络连接失败: 请检查网络连接和API地址", "success": False}
        except requests.exceptions.RequestException as e:
            return {"error": f"网络请求失败: {str(e)}", "success": False}
        except Exception as e:
            return {"error": f"生成SQL失败: {str(e)}", "success": False}

def test_vector_client():
    """测试向量增强客户端"""
    print("🧪 测试基于ChromaDB的向量增强AI客户端")
    print("=" * 60)
    
    client = VectorEnhancedAIClient()
    
    print("📊 ChromaDB状态:")
    for name, collection in client.collections.items():
        try:
            count = collection.count()
            print(f"  {name}: {count} 条记录")
        except:
            print(f"  {name}: 无法访问")
    
    print("\n🤖 可用模型:")
    providers = client.get_available_providers()
    print(f"  {providers}")
    
    # 测试向量搜索
    test_question = "查询托寄物信息表，查询语句中要体现每个字段，不要用*代替"
    vector_context = client.search_vector_knowledge(test_question)
    
    print(f"\n🎯 测试问题: {test_question}")
    print(f"向量搜索结果:")
    print(vector_context if vector_context else "未找到相关向量知识")

if __name__ == "__main__":
    test_vector_client()
