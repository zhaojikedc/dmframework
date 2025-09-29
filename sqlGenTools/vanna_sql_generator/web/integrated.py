"""
集成Web界面
直接集成AI模型调用，完全独立运行
"""
import streamlit as st
import pandas as pd
import sqlite3
import os
import json
import requests
import os
try:
    import chromadb  # 用于读取向量库表关系
except Exception:
    chromadb = None
import re
from datetime import datetime, timedelta
from dotenv import load_dotenv
from typing import Dict, List, Tuple, Optional

# 加载环境变量
load_dotenv()

# 配置页面
st.set_page_config(
    page_title="Vanna SQL生成器 - 集成版",
    page_icon="🔍",
    layout="wide"
)

class PartitionOptimizer:
    """分区条件优化器"""
    
    def __init__(self, db_path: str = "test.db"):
        self.db_path = db_path
        self.partition_info = self._analyze_partition_fields()
    
    def _analyze_partition_fields(self) -> Dict[str, Dict]:
        """分析所有表的分区字段"""
        if not os.path.exists(self.db_path):
            return {}
        
        conn = sqlite3.connect(self.db_path)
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
    
    def get_yesterday_inc_day(self) -> str:
        """获取昨天的inc_day格式日期"""
        yesterday = datetime.now() - timedelta(days=1)
        return yesterday.strftime('%Y%m%d')
    
    def get_last_month_inc_month(self) -> str:
        """获取上月的inc_month格式日期"""
        now = datetime.now()
        if now.month == 1:
            last_month = now.replace(year=now.year-1, month=12)
        else:
            last_month = now.replace(month=now.month-1)
        return last_month.strftime('%Y%m')
    
    def extract_tables_from_sql(self, sql: str) -> List[str]:
        """从SQL语句中提取表名"""
        sql_upper = sql.upper()
        
        # 提取FROM子句中的表名
        from_pattern = r'FROM\s+([a-zA-Z_][a-zA-Z0-9_]*)'
        from_matches = re.findall(from_pattern, sql_upper, re.IGNORECASE)
        
        # 提取JOIN子句中的表名
        join_pattern = r'JOIN\s+([a-zA-Z_][a-zA-Z0-9_]*)'
        join_matches = re.findall(join_pattern, sql_upper, re.IGNORECASE)
        
        all_tables = from_matches + join_matches
        
        # 转换回原始大小写
        result_tables = []
        for table in all_tables:
            for real_table in self.partition_info.keys():
                if table.upper() == real_table.upper():
                    result_tables.append(real_table)
                    break
        
        return list(set(result_tables))
    
    def has_partition_condition(self, sql: str) -> bool:
        """检查SQL是否已包含分区条件"""
        sql_upper = sql.upper()
        
        # 检查WHERE子句中是否包含分区条件
        # 使用正则表达式匹配 WHERE ... inc_day = 或 WHERE ... inc_month = 的模式
        where_patterns = [
            r'WHERE\s+.*\bINC_DAY\s*[=<>]',
            r'WHERE\s+.*\bINC_MONTH\s*[=<>]',
            r'AND\s+.*\bINC_DAY\s*[=<>]',
            r'AND\s+.*\bINC_MONTH\s*[=<>]'
        ]
        
        for pattern in where_patterns:
            if re.search(pattern, sql_upper):
                return True
        
        return False
    
    def add_partition_conditions(self, sql: str) -> Tuple[str, List[str]]:
        """为SQL添加分区条件"""
        if self.has_partition_condition(sql):
            return sql, ["SQL已包含分区条件，无需添加"]
        
        tables = self.extract_tables_from_sql(sql)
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
                yesterday = self.get_yesterday_inc_day()
                condition = f"{table}.inc_day = '{yesterday}'"
                partition_conditions.append(condition)
                added_info.append(f"为表 {table} 添加 inc_day 条件: {yesterday}")
            
            elif primary_partition == 'inc_month':
                last_month = self.get_last_month_inc_month()
                condition = f"{table}.inc_month = '{last_month}'"
                partition_conditions.append(condition)
                added_info.append(f"为表 {table} 添加 inc_month 条件: {last_month}")
        
        if not partition_conditions:
            return sql, ["表中无分区字段，无需添加条件"]
        
        # 将分区条件添加到SQL中
        optimized_sql = self._inject_partition_conditions(sql, partition_conditions)
        
        return optimized_sql, added_info
    
    def _inject_partition_conditions(self, sql: str, conditions: List[str]) -> str:
        """将分区条件注入到SQL中"""
        if not conditions:
            return sql
        
        sql = sql.strip()
        if sql.endswith(';'):
            sql = sql[:-1]
        
        # 检查是否已有WHERE子句
        sql_upper = sql.upper()
        
        if 'WHERE' in sql_upper:
            # 已有WHERE子句，添加AND条件
            condition_str = ' AND ' + ' AND '.join(conditions)
            sql += condition_str
        else:
            # 没有WHERE子句，添加WHERE条件
            condition_str = ' WHERE ' + ' AND '.join(conditions)
            
            # 找到合适的位置插入WHERE条件
            keywords = ['GROUP BY', 'HAVING', 'ORDER BY', 'LIMIT']
            insert_pos = len(sql)
            
            for keyword in keywords:
                pos = sql_upper.find(keyword)
                if pos != -1 and pos < insert_pos:
                    insert_pos = pos
            
            sql = sql[:insert_pos] + condition_str + ' ' + sql[insert_pos:]
        
        return sql + ';'

class SimpleAIClient:
    """简化的AI客户端"""
    
    def __init__(self):
        self.partition_optimizer = PartitionOptimizer()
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
    
    def get_available_providers(self):
        """获取可用的模型提供商"""
        available = []
        for provider, config in self.providers.items():
            if config["api_key"] and config["api_key"] != "your_api_key_here":
                available.append(provider)
        return available
    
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

    def generate_sql(self, question: str, provider: str = "deepseek", sql_dialect: str = "standard"):
        """生成SQL"""
        if provider not in self.providers:
            return {"error": f"不支持的模型提供商: {provider}"}
        
        config = self.providers[provider]
        if not config["api_key"] or config["api_key"] == "your_api_key_here":
            return {"error": f"{provider} API密钥未配置"}
        
        try:
            # 动态获取数据库结构
            database_schema = self.get_database_schema()
            
            # 关系上下文（来自向量DB，可选）
            vector_context = ""
            try:
                if chromadb is not None:
                    client = chromadb.PersistentClient(path='./chroma_db')
                    if any(col.name == 'vanna_table_relations' for col in client.list_collections()):
                        rel_col = client.get_collection('vanna_table_relations')
                        rel_results = rel_col.query(query_texts=[question], n_results=5)
                        parts = []
                        if rel_results.get('documents') and rel_results['documents'][0]:
                            for i, doc in enumerate(rel_results['documents'][0]):
                                meta = rel_results['metadatas'][0][i] if rel_results.get('metadatas') and rel_results['metadatas'][0] else {}
                                lt = meta.get('left_table', '')
                                rt = meta.get('right_table', '')
                                rel = meta.get('relation', '')
                                keys = meta.get('join_keys', '')
                                parts.append(f"关系 {lt} ⇄ {rt} ({rel}) 键: {keys}")
                        vector_context = "\n".join(parts)
            except Exception:
                vector_context = ""
            
            # 构建系统提示：优先从外部模板读取
            system_prompt = None
            try:
                template_path = os.getenv("PROMPT_SYSTEM_FILE", "prompts/system_prompt.txt")
                if os.path.exists(template_path):
                    with open(template_path, 'r', encoding='utf-8') as tf:
                        template_text = tf.read()
                    # 简单占位符替换
                    variables = {
                        "SQL_DIALECT": sql_dialect.upper(),
                        "DATABASE_SCHEMA": database_schema,
                        "VECTOR_CONTEXT": vector_context,
                        "DYNAMIC_TABLES_SECTION": "",
                        "PROMPT_SYSTEM_EXTRA": os.getenv("PROMPT_SYSTEM_EXTRA", "")
                    }
                    for k, v in variables.items():
                        template_text = template_text.replace(f"${{{k}}}", v)
                    system_prompt = template_text
            except Exception:
                system_prompt = None

            if not system_prompt:
                system_prompt = f"""你是一个专业的SQL查询生成专家。请根据用户的自然语言描述生成相应的SQL查询语句。

要求:
1. 使用{sql_dialect.upper()}语法
2. 生成的SQL必须语法正确
3. 只返回SQL语句，不要包含其他解释
4. 针对以下数据库结构:
{database_schema}

重要说明:
- inc_day字段是日期分区字段，格式为yyyymmdd的8位字符串
- inc_month字段是月分区字段，格式为yyyymm的6位字符串
- 查询分区字段时必须使用具体的日期值，不要使用变量或占位符
- 系统会自动添加合适的分区条件（昨天的日期或上月的月份）

请严格按照要求生成SQL查询语句。"""
            
            # 构建用户提示
            user_prompt = f"请根据以下描述生成SQL查询: {question}"
            
            # 调用API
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
            
            response = requests.post(
                f"{config['base_url']}/chat/completions",
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                sql = result["choices"][0]["message"]["content"].strip()
                
                # 清理SQL（移除代码块标记）
                if "```sql" in sql:
                    sql = sql.split("```sql")[1].split("```")[0].strip()
                elif "```" in sql:
                    sql = sql.split("```")[1].split("```")[0].strip()
                
                # 自动添加分区条件优化
                optimized_sql, partition_info = self.partition_optimizer.add_partition_conditions(sql)
                
                return {
                    "success": True,
                    "sql": optimized_sql,
                    "original_sql": sql,
                    "partition_optimization": partition_info,
                    "provider": provider,
                    "model": config["model"]
                }
            else:
                return {"error": f"API调用失败: {response.status_code} - {response.text}"}
                
        except requests.exceptions.RequestException as e:
            return {"error": f"网络请求失败: {str(e)}"}
        except Exception as e:
            return {"error": f"生成SQL失败: {str(e)}"}

@st.cache_resource
def get_ai_client():
    """获取AI客户端"""
    return SimpleAIClient()

def execute_sql(sql: str):
    """执行SQL查询"""
    try:
        # 查找数据库文件
        db_files = ["test.db", "vanna_sql.db", "vanna.db"]
        db_path = None
        
        for db_file in db_files:
            if os.path.exists(db_file):
                db_path = db_file
                break
        
        if not db_path:
            return {"success": False, "error": "数据库文件不存在"}
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(sql)
        
        # 获取列名
        columns = [description[0] for description in cursor.description] if cursor.description else []
        
        # 获取数据
        rows = cursor.fetchall()
        conn.close()
        
        return {
            "success": True,
            "columns": columns,
            "data": [dict(zip(columns, row)) for row in rows],
            "row_count": len(rows)
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

def validate_sql(sql: str):
    """验证SQL语法"""
    try:
        # 查找数据库文件
        db_files = ["test.db", "vanna_sql.db", "vanna.db"]
        db_path = None
        
        for db_file in db_files:
            if os.path.exists(db_file):
                db_path = db_file
                break
        
        if not db_path:
            return False, "数据库文件不存在"
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 使用EXPLAIN验证SQL
        if sql.strip().upper().startswith('SELECT'):
            cursor.execute(f"EXPLAIN QUERY PLAN {sql}")
            conn.close()
            return True, "SQL语法正确"
        else:
            conn.close()
            return True, "非SELECT语句，跳过验证"
            
    except Exception as e:
        return False, str(e)

def main():
    """主函数"""
    st.title("🔍 Vanna SQL生成器 - 集成版")
    st.markdown("**完全独立运行，直接调用AI模型，无需API服务**")
    
    # 获取AI客户端
    ai_client = get_ai_client()
    
    # 侧边栏
    with st.sidebar:
        st.header("📊 系统状态")
        
        # 检查数据库
        db_files = ["test.db", "vanna_sql.db", "vanna.db"]
        db_found = False
        
        for db_file in db_files:
            if os.path.exists(db_file):
                db_found = True
                st.success(f"✅ 数据库连接正常: {db_file}")
                try:
                    conn = sqlite3.connect(db_file)
                    cursor = conn.cursor()
                    
                    # 获取所有表
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")
                    tables = [row[0] for row in cursor.fetchall()]
                    
                    if tables:
                        for table in tables:
                            cursor.execute(f"SELECT COUNT(*) FROM {table}")
                            count = cursor.fetchone()[0]
                            st.info(f"{table}: {count} 条")
                    
                    conn.close()
                    
                except Exception as e:
                    st.error(f"数据库查询失败: {str(e)}")
                break
        
        if not db_found:
            st.error("❌ 数据库文件不存在")
            st.info("请运行: vanna-sql setup")
        
        st.divider()
        
        # 显示可用模型
        st.header("🤖 可用模型")
        available_providers = ai_client.get_available_providers()
        if available_providers:
            for provider in available_providers:
                st.success(f"✅ {provider.upper()}")
        else:
            st.error("❌ 没有可用的模型")
            st.info("请在 .env 文件中配置API密钥")
    
    # 主界面
    tab1, tab2, tab3 = st.tabs(["🔍 智能SQL生成", "📊 直接查询", "🗄️ 数据库结构"])
    
    with tab1:
        st.header("智能SQL生成")
        
        # 检查是否有可用模型
        available_providers = ai_client.get_available_providers()
        
        if not available_providers:
            st.error("❌ 没有可用的AI模型")
            st.info("请在 .env 文件中配置至少一个模型的API密钥:")
            st.code("""
# 在 .env 文件中添加以下配置之一:
OPENAI_API_KEY=your_openai_api_key_here
DEEPSEEK_API_KEY=your_deepseek_api_key_here
MOONSHOT_API_KEY=your_moonshot_api_key_here
            """)
            st.stop()
        
        # 输入区域
        question = st.text_area(
            "请输入您的自然语言问题:",
            placeholder="例如: 查询所有用户的姓名和邮箱",
            height=120,
            key="sql_question"
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            # 模型选择
            selected_provider = st.selectbox(
                "选择AI模型:",
                options=available_providers,
                format_func=lambda x: x.upper(),
                help="选择要使用的AI模型"
            )
        
        with col2:
            # SQL方言选择
            sql_dialect = st.selectbox(
                "SQL方言:",
                options=["standard", "spark", "hive"],
                format_func=lambda x: {
                    "standard": "标准SQL (ANSI SQL)",
                    "spark": "SparkSQL (Apache Spark)",
                    "hive": "Hive SQL (Apache Hive)"
                }[x],
                index=0
            )
        
        # 生成SQL按钮
        if st.button("🚀 生成SQL", type="primary", use_container_width=True):
            if question:
                with st.spinner(f"正在使用 {selected_provider.upper()} 模型生成SQL..."):
                    # 直接调用AI模型
                    result = ai_client.generate_sql(question, selected_provider, sql_dialect)
                    
                    if result.get("success"):
                        sql = result["sql"]
                        original_sql = result.get("original_sql", sql)
                        partition_info = result.get("partition_optimization", [])
                        
                        # 显示生成的SQL
                        st.subheader("🎯 生成的SQL:")
                        st.code(sql, language="sql")
                        
                        # 显示分区优化信息
                        if partition_info and sql != original_sql:
                            st.success("🚀 分区优化已应用:")
                            for info in partition_info:
                                st.write(f"  • {info}")
                            
                            with st.expander("📝 查看原始SQL"):
                                st.code(original_sql, language="sql")
                        elif partition_info:
                            st.info("ℹ️ 分区信息: " + "; ".join(partition_info))
                        
                        # 显示模型信息
                        st.info(f"使用模型: {result['provider'].upper()} - {result['model']}")
                        
                        # 验证SQL
                        is_valid, validation_msg = validate_sql(sql)
                        if is_valid:
                            st.success(f"✅ SQL语法验证: {validation_msg}")
                        else:
                            st.error(f"❌ SQL语法错误: {validation_msg}")
                        
                        # 执行SQL按钮
                        if st.button("▶️ 执行此SQL", key="execute_generated"):
                            exec_result = execute_sql(sql)
                            
                            if exec_result["success"]:
                                st.success("✅ SQL执行成功!")
                                if exec_result["data"]:
                                    df = pd.DataFrame(exec_result["data"])
                                    st.dataframe(df, use_container_width=True)
                                    st.info(f"共 {exec_result['row_count']} 条记录")
                                    
                                    # 提供下载选项
                                    csv = df.to_csv(index=False)
                                    st.download_button(
                                        label="📥 下载结果 (CSV)",
                                        data=csv,
                                        file_name=f"query_result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                                        mime="text/csv"
                                    )
                                else:
                                    st.info("查询无结果")
                            else:
                                st.error(f"❌ SQL执行失败: {exec_result['error']}")
                    else:
                        st.error(f"❌ SQL生成失败: {result.get('error', '未知错误')}")
                        
                        # 提供故障排除建议
                        st.info("💡 故障排除建议:")
                        st.write("1. 检查网络连接")
                        st.write("2. 验证API密钥是否正确")
                        st.write("3. 确认API服务可用")
                        st.write("4. 尝试使用其他模型提供商")
            else:
                st.warning("请输入问题")
    
    with tab2:
        st.header("直接SQL查询")
        
        # 预设查询
        st.subheader("📋 快速查询")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if st.button("👥 所有用户", use_container_width=True):
                st.session_state.direct_sql = "SELECT * FROM users;"
        
        with col2:
            if st.button("📦 所有订单", use_container_width=True):
                st.session_state.direct_sql = "SELECT * FROM orders;"
        
        with col3:
            if st.button("🛍️ 所有产品", use_container_width=True):
                st.session_state.direct_sql = "SELECT * FROM products;"
        
        with col4:
            if st.button("📊 用户统计", use_container_width=True):
                st.session_state.direct_sql = "SELECT city, COUNT(*) as count FROM users GROUP BY city;"
        
        # SQL输入
        sql_input = st.text_area(
            "输入SQL查询:",
            height=120,
            placeholder="SELECT * FROM users LIMIT 10;",
            key="direct_sql"
        )
        
        # 执行查询
        if st.button("🔍 执行查询", type="primary", use_container_width=True):
            if sql_input:
                with st.spinner("正在执行查询..."):
                    result = execute_sql(sql_input)
                    
                    if result["success"]:
                        st.success("✅ 查询执行成功!")
                        if result["data"]:
                            df = pd.DataFrame(result["data"])
                            st.dataframe(df, use_container_width=True)
                            st.info(f"共 {result['row_count']} 条记录")
                            
                            # 提供下载选项
                            csv = df.to_csv(index=False)
                            st.download_button(
                                label="📥 下载结果 (CSV)",
                                data=csv,
                                file_name=f"direct_query_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                                mime="text/csv"
                            )
                        else:
                            st.info("查询无结果")
                    else:
                        st.error(f"❌ 查询执行失败: {result['error']}")
            else:
                st.warning("请输入SQL查询")
    
    with tab3:
        st.header("数据库结构")
        
        if st.button("🔄 刷新结构信息"):
            st.rerun()
        
        try:
            # 查找数据库文件
            db_files = ["test.db", "vanna_sql.db", "vanna.db"]
            db_path = None
            
            for db_file in db_files:
                if os.path.exists(db_file):
                    db_path = db_file
                    break
            
            if not db_path:
                st.error("数据库文件不存在")
                st.info("请运行: vanna-sql setup")
                st.stop()
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 获取所有表
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")
            tables = [row[0] for row in cursor.fetchall()]
            
            for table_name in tables:
                with st.expander(f"📋 表: {table_name}", expanded=True):
                    # 获取表结构
                    cursor.execute(f"PRAGMA table_info({table_name})")
                    columns_info = cursor.fetchall()
                    
                    if columns_info:
                        # 显示列信息
                        st.subheader("列信息:")
                        columns_df = pd.DataFrame(columns_info, columns=[
                            "序号", "列名", "类型", "非空", "默认值", "主键"
                        ])
                        st.dataframe(columns_df[["列名", "类型", "非空", "主键"]], use_container_width=True)
                        
                        # 显示示例数据
                        st.subheader("示例数据:")
                        cursor.execute(f"SELECT * FROM {table_name} LIMIT 5")
                        sample_data = cursor.fetchall()
                        
                        if sample_data:
                            columns = [desc[0] for desc in cursor.description]
                            sample_df = pd.DataFrame(sample_data, columns=columns)
                            st.dataframe(sample_df, use_container_width=True)
                        else:
                            st.info("表中无数据")
                        
                        # 显示统计信息
                        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                        row_count = cursor.fetchone()[0]
                        st.metric("总记录数", row_count)
            
            conn.close()
            
        except Exception as e:
            st.error(f"获取数据库结构失败: {str(e)}")

# 页面底部信息
st.divider()
st.markdown("### 📖 使用说明")
col1, col2, col3 = st.columns(3)

with col1:
    st.info("""
    **智能SQL生成**
    1. 输入自然语言问题
    2. 选择AI模型
    3. 选择SQL方言
    4. 生成并执行SQL
    """)

with col2:
    st.info("""
    **直接查询**
    1. 使用快速查询按钮
    2. 或输入自定义SQL
    3. 立即执行查看结果
    4. 下载查询结果
    """)

with col3:
    st.info("""
    **数据库结构**
    1. 查看所有表结构
    2. 查看列信息和类型
    3. 预览示例数据
    4. 了解数据统计
    """)

if __name__ == "__main__":
    main()
