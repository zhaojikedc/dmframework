"""
Vanna SQL生成器核心模块
基于Vanna框架和向量数据库的SQL生成工具
"""
import os
import json
import logging
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.exc import SQLAlchemyError

try:
    import vanna
    from vanna.openai import OpenAI
    from vanna.chromadb import ChromaDB_VectorStore
    from vanna.remote import VannaDefault
    from vanna.base import VannaBase
    VANNA_AVAILABLE = True
except ImportError:
    VANNA_AVAILABLE = False
    # 创建一个空的基类作为占位符
    class VannaBase:
        pass

from ..config import config
from .vector_store import KnowledgeManager, VectorStoreFactory
from .nlp_enhancer import NLPEnhancer
from .model_manager import ModelManager, ModelProvider
from .knowledge_base_manager import KnowledgeBaseManager

logger = logging.getLogger(__name__)

class VannaDeepSeek(VannaBase):
    """Vanna DeepSeek适配器，让Vanna支持DeepSeek模型"""
    
    def __init__(self, model="deepseek-chat", api_key=None, base_url="https://api.deepseek.com"):
        try:
            import requests
            self.api_key = api_key or config.DEEPSEEK_API_KEY
            self.model = model
            self.base_url = base_url
            self.session = requests.Session()
            self.session.headers.update({
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            })
            logger.info(f"VannaDeepSeek初始化成功: {model}")
        except Exception as e:
            logger.error(f"VannaDeepSeek初始化失败: {str(e)}")
            raise
    
    def generate_sql(self, question: str, **kwargs) -> str:
        """使用DeepSeek生成SQL"""
        try:
            # 构建系统提示（文件化模板优先）
            try:
                import os
                template_path = os.getenv("PROMPT_SYSTEM_FILE", "prompts/system_prompt.txt")
                system_prompt = None
                if os.path.exists(template_path):
                    with open(template_path, 'r', encoding='utf-8') as tf:
                        text = tf.read()
                    variables = {
                        "SQL_DIALECT": "STANDARD",
                        "DATABASE_SCHEMA": "",
                        "VECTOR_CONTEXT": "",
                        "DYNAMIC_TABLES_SECTION": "",
                        "PROMPT_SYSTEM_EXTRA": os.getenv("PROMPT_SYSTEM_EXTRA", "")
                    }
                    for k, v in variables.items():
                        text = text.replace(f"${{{k}}}", v)
                    system_prompt = text
                if not system_prompt:
                    system_prompt = "请使用标准SQL生成正确且仅包含SQL的查询语句。"
            except Exception:
                system_prompt = "请使用标准SQL生成正确且仅包含SQL的查询语句。"

            # 准备请求数据
            data = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"请生成SQL查询: {question}"}
                ],
                "temperature": 0.1,
                "max_tokens": 1000
            }
            
            # 发送请求
            response = self.session.post(
                f"{self.base_url}/chat/completions",
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                sql = result["choices"][0]["message"]["content"].strip()
                
                # 提取SQL语句
                if "```sql" in sql:
                    sql = sql.split("```sql")[1].split("```")[0].strip()
                elif "```" in sql:
                    sql = sql.split("```")[1].strip()
                
                return sql
            else:
                raise Exception(f"DeepSeek API调用失败: {response.status_code}")
                
        except Exception as e:
            logger.error(f"VannaDeepSeek生成SQL失败: {str(e)}")
            return f"-- SQL生成失败: {str(e)}"
    
    def generate_questions(self, **kwargs) -> List[str]:
        """生成示例问题"""
        return [
            "显示所有用户信息",
            "查询最近7天的订单",
            "统计每个产品的销售数量",
            "查找销售额最高的用户"
        ]
    
    def connect_to_mysql(self, host, dbname, username, password, port=3306):
        """连接MySQL数据库"""
        pass
    
    def connect_to_postgres(self, host, dbname, username, password, port=5432):
        """连接PostgreSQL数据库"""
        pass

class VannaSQLGenerator:
    """Vanna SQL生成器主类"""
    
    def __init__(self, model_provider: str = None, model_name: str = None, vector_store_type: str = None, sql_dialect: str = "standard"):
        self.model_provider = model_provider or config.MODEL_PROVIDER
        self.model_name = model_name or config.MODEL_NAME
        self.vector_store_type = vector_store_type or config.VECTOR_DB_TYPE
        self.sql_dialect = sql_dialect  # standard, spark, hive
        
        # 初始化模型管理器
        self.model_manager = ModelManager()
        
        # 获取模型提供商枚举
        try:
            self.provider_enum = ModelProvider(self.model_provider)
        except ValueError:
            logger.warning(f"不支持的模型提供商: {self.model_provider}, 使用默认的OpenAI")
            self.provider_enum = ModelProvider.OPENAI
        
        # 初始化Vanna模型（如果可用）
        self.vanna_model = None
        if VANNA_AVAILABLE:
            try:
                if self.provider_enum == ModelProvider.OPENAI:
                    self.vanna_model = OpenAI(
                        model=self.model_name,
                        api_key=config.OPENAI_API_KEY
                    )
                elif self.provider_enum == ModelProvider.DEEPSEEK:
                    # 使用自定义的VannaDeepSeek适配器
                    self.vanna_model = VannaDeepSeek(
                        model=self.model_name,
                        api_key=config.DEEPSEEK_API_KEY
                    )
                logger.info(f"Vanna模型初始化成功: {self.provider_enum.value}")
            except Exception as e:
                logger.warning(f"Vanna模型初始化失败: {str(e)}")
        
        # 获取模型客户端
        self.model_client = self.model_manager.get_client(self.provider_enum)
        if not self.model_client:
            logger.warning(f"模型客户端 {self.model_provider} 不可用，尝试使用其他可用模型")
            available_providers = self.model_manager.get_available_providers()
            if available_providers:
                self.provider_enum = available_providers[0]
                self.model_client = self.model_manager.get_client(self.provider_enum)
                logger.info(f"使用模型: {self.provider_enum.value}")
            else:
                raise ValueError("没有可用的模型客户端")
        
        # 初始化向量存储
        try:
            if self.vector_store_type == "chromadb" and VANNA_AVAILABLE:
                self.vector_store = ChromaDB_VectorStore()
            else:
                # 使用自定义向量存储
                self.vector_store = VectorStoreFactory.create_vector_store(self.vector_store_type)
        except Exception as e:
            logger.warning(f"向量存储初始化失败: {str(e)}")
            # 使用默认的向量存储
            self.vector_store = VectorStoreFactory.create_vector_store("chromadb")
        
        # 设置Vanna的向量存储（如果Vanna模型可用）
        if self.vanna_model:
            self.vanna_model.set_vector_store(self.vector_store)
        
        # 初始化知识库管理器
        self.knowledge_manager = KnowledgeManager(self.vector_store)
        
        # 初始化混合反馈管理器
        self.feedback_manager = KnowledgeBaseManager(self.knowledge_manager)
        
        # 初始化NLP增强器
        self.nlp_enhancer = NLPEnhancer()
        
        # 数据库连接
        self.db_engine = None
        self._setup_database()
    
    def _setup_database(self):
        """设置数据库连接"""
        try:
            db_config = config.get_database_config()
            self.db_engine = create_engine(db_config["url"])
            logger.info(f"数据库连接成功: {db_config['type']}")
        except Exception as e:
            logger.error(f"数据库连接失败: {str(e)}")
            self.db_engine = None
    
    def add_training_data(self, training_data: List[Dict[str, str]]) -> bool:
        """添加训练数据到Vanna模型"""
        try:
            # 如果有Vanna模型，使用Vanna的训练方法
            if self.vanna_model:
                for data in training_data:
                    if "question" in data and "sql" in data:
                        self.vanna_model.add_question_sql(data["question"], data["sql"])
                    elif "ddl" in data:
                        self.vanna_model.add_ddl(data["ddl"])
                    elif "documentation" in data:
                        self.vanna_model.add_documentation(data["documentation"])
            
            # 同时添加到知识库管理器
            examples = []
            for data in training_data:
                if "question" in data and "sql" in data:
                    examples.append({
                        "category": "训练数据",
                        "subcategory": "问答对",
                        "title": data["question"][:50] + "...",
                        "content": data["question"],
                        "sql_example": data["sql"]
                    })
            
            if examples:
                for example in examples:
                    self.knowledge_manager.add_knowledge_item(**example)
            
            logger.info(f"成功添加 {len(training_data)} 条训练数据")
            return True
        except Exception as e:
            logger.error(f"添加训练数据失败: {str(e)}")
            return False
    
    def add_database_schema(self, schema_info: Dict[str, Any]) -> bool:
        """添加数据库模式信息"""
        try:
            # 添加DDL语句
            ddl_statements = []
            for table_name, table_info in schema_info.items():
                columns = table_info.get('columns', [])
                column_defs = []
                
                for col in columns:
                    col_def = f"{col['name']} {col['type']}"
                    if col.get('nullable', True) == False:
                        col_def += " NOT NULL"
                    if col.get('primary_key', False):
                        col_def += " PRIMARY KEY"
                    column_defs.append(col_def)
                
                ddl = f"CREATE TABLE {table_name} (\n  " + ",\n  ".join(column_defs) + "\n);"
                ddl_statements.append(ddl)
            
            # 添加到Vanna模型（如果可用）
            if self.vanna_model:
                for ddl in ddl_statements:
                    self.vanna_model.add_ddl(ddl)
            
            # 同时添加到知识库管理器
            self.knowledge_manager.add_schema_info(schema_info)
            
            logger.info(f"成功添加 {len(schema_info)} 个表的模式信息")
            return True
        except Exception as e:
            logger.error(f"添加数据库模式失败: {str(e)}")
            return False
    
    def generate_sql(self, question: str, context: str = None) -> Dict[str, Any]:
        """生成SQL查询"""
        try:
            # 使用NLP增强器分析查询
            query_intent = self.nlp_enhancer.analyze_query(question)
            
            # 获取数据库模式信息
            schema_info = self.get_database_schema() if self.db_engine else {}
            
            # 增强查询
            enhanced_question = self.nlp_enhancer.enhance_query(question, schema_info)
            
            # 搜索相关知识
            relevant_knowledge = self.knowledge_manager.search_relevant_knowledge(question, n_results=3)
            
            # 构建上下文
            context_parts = []
            if context:
                context_parts.append(f"用户上下文: {context}")
            
            # 添加SQL方言信息
            dialect_info = self._get_dialect_info()
            context_parts.append(f"SQL方言: {dialect_info}")
            
            # 添加查询意图信息
            context_parts.append(f"查询类型: {query_intent.query_type.value}")
            if query_intent.tables:
                context_parts.append(f"涉及表: {', '.join(query_intent.tables)}")
            if query_intent.columns:
                context_parts.append(f"涉及列: {', '.join(query_intent.columns)}")
            
            if relevant_knowledge:
                context_parts.append("相关知识:")
                for knowledge in relevant_knowledge:
                    context_parts.append(f"- {knowledge['document']}")
            
            full_context = "\n".join(context_parts) if context_parts else None
            
            # 生成SQL
            if self.vanna_model and self.provider_enum in [ModelProvider.OPENAI, ModelProvider.DEEPSEEK]:
                # 使用Vanna模型生成SQL（支持OpenAI和DeepSeek）
                enhanced_question_vanna = f"{enhanced_question}\n\n请使用{dialect_info}语法生成SQL查询。"
                sql = self.vanna_model.generate_sql(enhanced_question_vanna)
                logger.info(f"使用Vanna模型生成SQL: {self.provider_enum.value}")
            else:
                # 使用模型管理器生成SQL
                sql = self.model_manager.generate_sql(
                    provider=self.provider_enum,
                    question=question,
                    context=full_context,
                    sql_dialect=self.sql_dialect
                )
            
            # 验证SQL语法
            is_valid, validation_error = self._validate_sql(sql)
            
            # 获取查询建议
            suggestions = self.nlp_enhancer.get_query_suggestions(question, schema_info)
            
            result = {
                "question": question,
                "sql": sql,
                "context": full_context,
                "is_valid": is_valid,
                "validation_error": validation_error,
                "relevant_knowledge": relevant_knowledge,
                "query_intent": {
                    "type": query_intent.query_type.value,
                    "tables": query_intent.tables,
                    "columns": query_intent.columns,
                    "confidence": query_intent.confidence
                },
                "suggestions": suggestions
            }
            
            if is_valid and self.db_engine:
                # 执行SQL获取结果预览
                try:
                    preview_result = self._execute_sql_preview(sql)
                    result["preview_result"] = preview_result
                except Exception as e:
                    result["execution_error"] = str(e)
            
            return result
            
        except Exception as e:
            logger.error(f"生成SQL失败: {str(e)}")
            return {
                "question": question,
                "sql": "",
                "error": str(e),
                "is_valid": False
            }
    
    def _validate_sql(self, sql: str) -> Tuple[bool, str]:
        """验证SQL语法"""
        if not self.db_engine:
            return True, "无数据库连接，跳过验证"
        
        try:
            # 使用EXPLAIN验证SQL语法
            with self.db_engine.connect() as conn:
                if sql.strip().upper().startswith('SELECT'):
                    conn.execute(text(f"EXPLAIN {sql}"))
                else:
                    # 对于非SELECT语句，尝试解析
                    conn.execute(text(f"EXPLAIN {sql}"))
            return True, ""
        except SQLAlchemyError as e:
            return False, str(e)
        except Exception as e:
            return False, f"验证失败: {str(e)}"
    
    def _execute_sql_preview(self, sql: str, limit: int = 10) -> Dict[str, Any]:
        """执行SQL获取结果预览"""
        try:
            with self.db_engine.connect() as conn:
                result = conn.execute(text(sql))
                
                # 获取列名
                columns = list(result.keys())
                
                # 获取前几行数据
                rows = result.fetchmany(limit)
                data = [dict(zip(columns, row)) for row in rows]
                
                return {
                    "columns": columns,
                    "data": data,
                    "row_count": len(data),
                    "has_more": len(rows) == limit
                }
        except Exception as e:
            raise Exception(f"执行SQL失败: {str(e)}")
    
    def execute_sql(self, sql: str) -> Dict[str, Any]:
        """执行SQL查询"""
        if not self.db_engine:
            return {"error": "无数据库连接"}
        
        try:
            with self.db_engine.connect() as conn:
                result = conn.execute(text(sql))
                
                # 获取列名
                columns = list(result.keys())
                
                # 获取所有数据
                rows = result.fetchall()
                data = [dict(zip(columns, row)) for row in rows]
                
                return {
                    "columns": columns,
                    "data": data,
                    "row_count": len(data),
                    "success": True
                }
        except Exception as e:
            return {
                "error": str(e),
                "success": False
            }
    
    def get_database_schema(self) -> Dict[str, Any]:
        """获取数据库模式信息"""
        if not self.db_engine:
            return {"error": "无数据库连接"}
        
        try:
            inspector = inspect(self.db_engine)
            tables = inspector.get_table_names()
            
            schema_info = {}
            for table_name in tables:
                columns = inspector.get_columns(table_name)
                primary_keys = inspector.get_pk_constraint(table_name)['constrained_columns']
                foreign_keys = inspector.get_foreign_keys(table_name)
                
                schema_info[table_name] = {
                    "columns": [
                        {
                            "name": col["name"],
                            "type": str(col["type"]),
                            "nullable": col["nullable"],
                            "primary_key": col["name"] in primary_keys,
                            "default": col.get("default")
                        }
                        for col in columns
                    ],
                    "primary_keys": primary_keys,
                    "foreign_keys": [
                        {
                            "column": fk["constrained_columns"][0],
                            "referenced_table": fk["referred_table"],
                            "referenced_column": fk["referred_columns"][0]
                        }
                        for fk in foreign_keys
                    ]
                }
            
            return schema_info
        except Exception as e:
            return {"error": str(e)}
    
    def train_on_database(self) -> bool:
        """基于数据库模式进行训练"""
        try:
            schema_info = self.get_database_schema()
            if "error" in schema_info:
                logger.error(f"获取数据库模式失败: {schema_info['error']}")
                return False
            
            # 添加模式信息
            success = self.add_database_schema(schema_info)
            if not success:
                return False
            
            # 生成一些示例问题-SQL对
            examples = self._generate_training_examples(schema_info)
            if examples:
                self.add_training_data(examples)
            
            logger.info("数据库训练完成")
            return True
        except Exception as e:
            logger.error(f"数据库训练失败: {str(e)}")
            return False
    
    def _generate_training_examples(self, schema_info: Dict[str, Any]) -> List[Dict[str, str]]:
        """生成训练示例"""
        examples = []
        
        for table_name, table_info in schema_info.items():
            columns = [col["name"] for col in table_info["columns"]]
            
            # 基础查询示例
            examples.append({
                "question": f"查询{table_name}表的所有数据",
                "sql": f"SELECT * FROM {table_name};"
            })
            
            # 条件查询示例
            if len(columns) > 0:
                examples.append({
                    "question": f"查询{table_name}表的{columns[0]}字段",
                    "sql": f"SELECT {columns[0]} FROM {table_name};"
                })
            
            # 计数查询示例
            examples.append({
                "question": f"统计{table_name}表的记录数",
                "sql": f"SELECT COUNT(*) FROM {table_name};"
            })
        
        return examples
    
    def _get_dialect_info(self) -> str:
        """获取SQL方言信息"""
        dialect_info = {
            "standard": "标准SQL (ANSI SQL)",
            "spark": "SparkSQL (Apache Spark)",
            "hive": "Hive SQL (Apache Hive)"
        }
        return dialect_info.get(self.sql_dialect, "标准SQL")
    
    def _get_dialect_specific_rules(self) -> str:
        """获取SQL方言特定规则"""
        rules = {
            "standard": """
标准SQL规则:
- 使用标准SQL语法
- 支持ANSI SQL标准
- 兼容大多数关系数据库
""",
            "spark": """
SparkSQL规则:
- 使用SparkSQL语法
- 支持复杂数据类型 (ARRAY, MAP, STRUCT)
- 支持窗口函数
- 支持LATERAL VIEW
- 支持UDF和UDAF
- 表名可以使用数据库名.表名格式
- 支持CTE (WITH子句)
- 支持动态分区
""",
            "hive": """
Hive SQL规则:
- 使用Hive SQL语法
- 支持复杂数据类型 (ARRAY, MAP, STRUCT)
- 支持窗口函数
- 支持LATERAL VIEW
- 支持UDF和UDAF
- 表名使用数据库名.表名格式
- 支持分区表
- 支持桶表
- 支持动态分区
- 支持EXPLODE函数
"""
        }
        return rules.get(self.sql_dialect, rules["standard"])
    
    def set_sql_dialect(self, dialect: str):
        """设置SQL方言"""
        if dialect in ["standard", "spark", "hive"]:
            self.sql_dialect = dialect
            logger.info(f"SQL方言已设置为: {self._get_dialect_info()}")
        else:
            raise ValueError(f"不支持的SQL方言: {dialect}")
    
    def get_supported_dialects(self) -> List[str]:
        """获取支持的SQL方言列表"""
        return ["standard", "spark", "hive"]
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        model_manager_info = self.model_manager.get_model_info()
        
        return {
            "current_provider": self.provider_enum.value,
            "current_model": self.model_name,
            "vector_store_type": self.vector_store_type,
            "database_type": config.DATABASE_TYPE,
            "sql_dialect": self.sql_dialect,
            "dialect_info": self._get_dialect_info(),
            "vanna_available": self.vanna_model is not None,
            "available_providers": model_manager_info["available_providers"],
            "provider_details": model_manager_info["provider_details"],
            "knowledge_stats": self.knowledge_manager.get_knowledge_stats()
        }
    
    def switch_model(self, provider: str, model_name: str = None):
        """切换模型"""
        try:
            provider_enum = ModelProvider(provider)
            client = self.model_manager.get_client(provider_enum)
            
            if not client:
                raise ValueError(f"模型提供商 {provider} 不可用")
            
            self.provider_enum = provider_enum
            self.model_provider = provider
            self.model_client = client
            
            if model_name:
                self.model_name = model_name
                # 如果是OpenAI且有Vanna模型，重新初始化
                if provider_enum == ModelProvider.OPENAI and VANNA_AVAILABLE:
                    try:
                        self.vanna_model = OpenAI(
                            model=model_name,
                            api_key=config.OPENAI_API_KEY
                        )
                        if self.vector_store:
                            self.vanna_model.set_vector_store(self.vector_store)
                    except Exception as e:
                        logger.warning(f"重新初始化Vanna模型失败: {str(e)}")
            
            logger.info(f"已切换到模型: {provider} - {self.model_name}")
            
        except ValueError as e:
            logger.error(f"切换模型失败: {str(e)}")
            raise
    
    def get_available_models(self) -> Dict[str, List[str]]:
        """获取所有可用模型"""
        available_models = {}
        for provider in self.model_manager.get_available_providers():
            models = self.model_manager.get_available_models(provider)
            available_models[provider.value] = models
        return available_models
    
    def add_user_feedback(self, question: str, sql: str, feedback_type: str = "correct", 
                         corrected_sql: str = None, execution_result: str = None,
                         session_id: str = None) -> Dict[str, Any]:
        """添加用户反馈 - 混合使用Vanna原生反馈和自定义高级反馈"""
        try:
            result = {
                "vanna_added": False,
                "custom_added": False,
                "quality_score": 0,
                "message": ""
            }
            
            # 确定要处理的SQL
            final_sql = corrected_sql if corrected_sql else sql
            
            # 1. Vanna原生反馈机制
            if self.vanna_model and feedback_type == "correct":
                try:
                    self.vanna_model.add_question_sql(question, final_sql)
                    result["vanna_added"] = True
                    logger.info(f"✅ Vanna原生反馈添加成功: {question[:30]}...")
                except Exception as e:
                    logger.warning(f"Vanna原生反馈添加失败: {str(e)}")
            
            # 2. 自定义高级反馈机制
            if feedback_type in ["correct", "corrected"]:
                success = self.feedback_manager.add_feedback_sql(
                    question=question,
                    sql=final_sql,
                    feedback_type=feedback_type,
                    execution_result=execution_result,
                    session_id=session_id
                )
                result["custom_added"] = success
                
                if success:
                    # 获取质量分数
                    result["quality_score"] = self.feedback_manager._calculate_quality_score(question, final_sql)
                    logger.info(f"✅ 自定义反馈添加成功: {question[:30]}... (质量分数: {result['quality_score']})")
            
            # 3. 构建响应消息
            if result["vanna_added"] and result["custom_added"]:
                result["message"] = f"✅ 反馈已同时添加到Vanna和自定义知识库 (质量分数: {result['quality_score']})"
            elif result["vanna_added"]:
                result["message"] = "✅ 反馈已添加到Vanna知识库"
            elif result["custom_added"]:
                result["message"] = f"✅ 反馈已添加到自定义知识库 (质量分数: {result['quality_score']})"
            else:
                result["message"] = "❌ 反馈添加失败或质量分数不足"
            
            return result
            
        except Exception as e:
            logger.error(f"添加用户反馈失败: {str(e)}")
            return {
                "vanna_added": False,
                "custom_added": False,
                "quality_score": 0,
                "message": f"❌ 反馈添加失败: {str(e)}"
            }
    
    def get_feedback_stats(self) -> Dict[str, Any]:
        """获取反馈统计信息"""
        try:
            stats = self.feedback_manager.get_knowledge_stats()
            
            # 添加Vanna相关统计
            if self.vanna_model:
                try:
                    # 尝试获取Vanna的统计信息
                    vanna_stats = {
                        "vanna_model_available": True,
                        "vanna_provider": self.provider_enum.value
                    }
                    stats["vanna_stats"] = vanna_stats
                except Exception as e:
                    logger.debug(f"获取Vanna统计失败: {str(e)}")
            
            return stats
            
        except Exception as e:
            logger.error(f"获取反馈统计失败: {str(e)}")
            return {"error": str(e)}