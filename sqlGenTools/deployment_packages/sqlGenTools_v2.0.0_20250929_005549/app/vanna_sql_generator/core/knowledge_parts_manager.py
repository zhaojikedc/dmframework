"""
三部分知识库管理器
支持表基本信息、表关系信息、问题与答案SQL三个独立的知识库部分
"""
import json
import logging
import sqlite3
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from enum import Enum

try:
    from .vector_store import VectorStoreFactory
except ImportError:
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from core.vector_store import VectorStoreFactory

logger = logging.getLogger(__name__)

class KnowledgeType(Enum):
    """知识库类型枚举"""
    TABLE_INFO = "table_info"          # 表基本信息
    TABLE_RELATION = "table_relation"  # 表关系信息
    QA_SQL = "qa_sql"                  # 问题与答案SQL

class KnowledgePartsManager:
    """三部分知识库管理器"""
    
    def __init__(self):
        self.knowledge_db_path = "knowledge_parts.db"
        self.vector_stores = {}
        
        # 为每个知识库部分创建独立的向量存储
        for knowledge_type in KnowledgeType:
            try:
                self.vector_stores[knowledge_type] = VectorStoreFactory.create_vector_store(
                    collection_name=f"vanna_{knowledge_type.value}"
                )
            except Exception as e:
                logger.warning(f"创建向量存储失败 {knowledge_type.value}: {str(e)}")
                self.vector_stores[knowledge_type] = None
        
        self._init_knowledge_db()
    
    def _init_knowledge_db(self):
        """初始化知识库数据库"""
        try:
            conn = sqlite3.connect(self.knowledge_db_path)
            cursor = conn.cursor()
            
            # 1. 表基本信息表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS table_basic_info (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    table_name VARCHAR(100) NOT NULL UNIQUE,
                    table_description TEXT,
                    business_purpose TEXT,
                    data_volume INTEGER DEFAULT 0,
                    update_frequency VARCHAR(50),
                    owner VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 2. 表关系信息表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS table_relations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_table VARCHAR(100) NOT NULL,
                    target_table VARCHAR(100) NOT NULL,
                    relation_type VARCHAR(50) NOT NULL,  -- foreign_key, reference, business_relation
                    source_column VARCHAR(100),
                    target_column VARCHAR(100),
                    relation_description TEXT,
                    cardinality VARCHAR(20),  -- one_to_one, one_to_many, many_to_many
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(source_table, target_table, source_column, target_column)
                )
            """)
            
            # 3. 问题与答案SQL表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS qa_sql_pairs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT NOT NULL,
                    sql_answer TEXT NOT NULL,
                    question_type VARCHAR(50),  -- basic, aggregate, join, complex
                    difficulty VARCHAR(20),     -- easy, medium, hard
                    tags TEXT,  -- JSON array of tags
                    related_tables TEXT,  -- JSON array of table names
                    sql_dialect VARCHAR(20) DEFAULT 'standard',  -- standard, spark, hive
                    verification_status VARCHAR(20) DEFAULT 'pending',  -- pending, verified, failed
                    usage_count INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 4. 知识库更新日志表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_update_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    knowledge_type VARCHAR(50) NOT NULL,
                    operation VARCHAR(20) NOT NULL,  -- insert, update, delete
                    table_name VARCHAR(100),
                    record_id INTEGER,
                    old_data TEXT,  -- JSON
                    new_data TEXT,  -- JSON
                    update_reason TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 创建索引
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_table_name ON table_basic_info(table_name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_relation_tables ON table_relations(source_table, target_table)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_question_type ON qa_sql_pairs(question_type, difficulty)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_update_log ON knowledge_update_log(knowledge_type, created_at)")
            
            conn.commit()
            conn.close()
            
            logger.info("三部分知识库数据库初始化完成")
            
        except Exception as e:
            logger.error(f"初始化知识库数据库失败: {str(e)}")
    
    # ==================== 表基本信息管理 ====================
    
    def add_table_info(self, table_name: str, table_description: str, 
                      business_purpose: str = None, data_volume: int = 0,
                      update_frequency: str = None, owner: str = None) -> bool:
        """添加表基本信息"""
        try:
            conn = sqlite3.connect(self.knowledge_db_path)
            cursor = conn.cursor()
            
            # 检查是否已存在
            cursor.execute("SELECT id FROM table_basic_info WHERE table_name = ?", (table_name,))
            existing = cursor.fetchone()
            
            if existing:
                # 更新现有记录
                cursor.execute("""
                    UPDATE table_basic_info 
                    SET table_description = ?, business_purpose = ?, data_volume = ?,
                        update_frequency = ?, owner = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE table_name = ?
                """, (table_description, business_purpose, data_volume, 
                     update_frequency, owner, table_name))
                operation = "update"
                record_id = existing[0]
            else:
                # 插入新记录
                cursor.execute("""
                    INSERT INTO table_basic_info 
                    (table_name, table_description, business_purpose, data_volume, update_frequency, owner)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (table_name, table_description, business_purpose, data_volume, 
                     update_frequency, owner))
                operation = "insert"
                record_id = cursor.lastrowid
            
            conn.commit()
            
            # 记录更新日志
            self._log_update(KnowledgeType.TABLE_INFO, operation, table_name, record_id, 
                           None, {"table_name": table_name, "description": table_description})
            
            # 同步到向量数据库
            self._sync_table_info_to_vector(table_name, table_description, business_purpose)
            
            conn.close()
            logger.info(f"表基本信息{operation}: {table_name}")
            return True
            
        except Exception as e:
            logger.error(f"添加表基本信息失败: {str(e)}")
            return False
    
    def _sync_table_info_to_vector(self, table_name: str, description: str, purpose: str = None):
        """同步表基本信息到向量数据库"""
        try:
            vector_store = self.vector_stores.get(KnowledgeType.TABLE_INFO)
            if not vector_store:
                return
            
            doc_content = f"""
表名: {table_name}
描述: {description}
业务用途: {purpose or '未指定'}
知识类型: 表基本信息
"""
            
            metadata = {
                "type": "table_info",
                "table_name": table_name,
                "description": description,
                "purpose": purpose or ""
            }
            
            vector_store.add_documents([doc_content.strip()], [metadata])
            
        except Exception as e:
            logger.error(f"同步表基本信息到向量数据库失败: {str(e)}")
    
    # ==================== 表关系信息管理 ====================
    
    def add_table_relation(self, source_table: str, target_table: str, 
                          relation_type: str, source_column: str = None,
                          target_column: str = None, relation_description: str = None,
                          cardinality: str = "one_to_many") -> bool:
        """添加表关系信息"""
        try:
            conn = sqlite3.connect(self.knowledge_db_path)
            cursor = conn.cursor()
            
            # 检查是否已存在
            cursor.execute("""
                SELECT id FROM table_relations 
                WHERE source_table = ? AND target_table = ? AND source_column = ? AND target_column = ?
            """, (source_table, target_table, source_column, target_column))
            existing = cursor.fetchone()
            
            if existing:
                # 更新现有记录
                cursor.execute("""
                    UPDATE table_relations 
                    SET relation_type = ?, relation_description = ?, cardinality = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (relation_type, relation_description, cardinality, existing[0]))
                operation = "update"
                record_id = existing[0]
            else:
                # 插入新记录
                cursor.execute("""
                    INSERT INTO table_relations 
                    (source_table, target_table, relation_type, source_column, target_column, 
                     relation_description, cardinality)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (source_table, target_table, relation_type, source_column, 
                     target_column, relation_description, cardinality))
                operation = "insert"
                record_id = cursor.lastrowid
            
            conn.commit()
            
            # 记录更新日志
            self._log_update(KnowledgeType.TABLE_RELATION, operation, source_table, record_id,
                           None, {"source_table": source_table, "target_table": target_table})
            
            # 同步到向量数据库
            self._sync_relation_to_vector(source_table, target_table, relation_type, 
                                        source_column, target_column, relation_description, cardinality)
            
            conn.close()
            logger.info(f"表关系信息{operation}: {source_table} -> {target_table}")
            return True
            
        except Exception as e:
            logger.error(f"添加表关系信息失败: {str(e)}")
            return False
    
    def _sync_relation_to_vector(self, source_table: str, target_table: str, 
                               relation_type: str, source_column: str = None,
                               target_column: str = None, description: str = None,
                               cardinality: str = "one_to_many"):
        """同步表关系信息到向量数据库"""
        try:
            vector_store = self.vector_stores.get(KnowledgeType.TABLE_RELATION)
            if not vector_store:
                return
            
            doc_content = f"""
关系类型: {relation_type}
源表: {source_table}
目标表: {target_table}
源列: {source_column or '未指定'}
目标列: {target_column or '未指定'}
关系描述: {description or '未指定'}
基数: {cardinality}
知识类型: 表关系信息
"""
            
            metadata = {
                "type": "table_relation",
                "source_table": source_table,
                "target_table": target_table,
                "relation_type": relation_type,
                "cardinality": cardinality
            }
            
            vector_store.add_documents([doc_content.strip()], [metadata])
            
        except Exception as e:
            logger.error(f"同步表关系信息到向量数据库失败: {str(e)}")
    
    # ==================== 问题与答案SQL管理 ====================
    
    def add_qa_sql_pair(self, question: str, sql_answer: str, 
                       question_type: str = "basic", difficulty: str = "easy",
                       tags: List[str] = None, related_tables: List[str] = None,
                       sql_dialect: str = "standard") -> bool:
        """添加问题与答案SQL对"""
        try:
            conn = sqlite3.connect(self.knowledge_db_path)
            cursor = conn.cursor()
            
            # 检查是否已存在相似问题
            cursor.execute("SELECT id FROM qa_sql_pairs WHERE question = ?", (question,))
            existing = cursor.fetchone()
            
            if existing:
                # 更新现有记录
                cursor.execute("""
                    UPDATE qa_sql_pairs 
                    SET sql_answer = ?, question_type = ?, difficulty = ?, tags = ?,
                        related_tables = ?, sql_dialect = ?, updated_at = CURRENT_TIMESTAMP,
                        usage_count = usage_count + 1
                    WHERE id = ?
                """, (sql_answer, question_type, difficulty, 
                     json.dumps(tags) if tags else None,
                     json.dumps(related_tables) if related_tables else None,
                     sql_dialect, existing[0]))
                operation = "update"
                record_id = existing[0]
            else:
                # 插入新记录
                cursor.execute("""
                    INSERT INTO qa_sql_pairs 
                    (question, sql_answer, question_type, difficulty, tags, related_tables, sql_dialect)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (question, sql_answer, question_type, difficulty,
                     json.dumps(tags) if tags else None,
                     json.dumps(related_tables) if related_tables else None,
                     sql_dialect))
                operation = "insert"
                record_id = cursor.lastrowid
            
            conn.commit()
            
            # 记录更新日志
            self._log_update(KnowledgeType.QA_SQL, operation, None, record_id,
                           None, {"question": question, "sql_answer": sql_answer})
            
            # 同步到向量数据库
            self._sync_qa_to_vector(question, sql_answer, question_type, difficulty, tags, related_tables, sql_dialect)
            
            conn.close()
            logger.info(f"QA SQL对{operation}: {question[:50]}...")
            return True
            
        except Exception as e:
            logger.error(f"添加QA SQL对失败: {str(e)}")
            return False
    
    def _sync_qa_to_vector(self, question: str, sql_answer: str, question_type: str,
                          difficulty: str, tags: List[str] = None, 
                          related_tables: List[str] = None, sql_dialect: str = "standard"):
        """同步QA SQL到向量数据库"""
        try:
            vector_store = self.vector_stores.get(KnowledgeType.QA_SQL)
            if not vector_store:
                return
            
            doc_content = f"""
问题: {question}
SQL答案: {sql_answer}
问题类型: {question_type}
难度: {difficulty}
相关表: {', '.join(related_tables) if related_tables else '未指定'}
标签: {', '.join(tags) if tags else '无'}
SQL方言: {sql_dialect}
知识类型: 问题与答案SQL
"""
            
            metadata = {
                "type": "qa_sql",
                "question": question,
                "sql_answer": sql_answer,
                "question_type": question_type,
                "difficulty": difficulty,
                "sql_dialect": sql_dialect,
                "related_tables": related_tables or []
            }
            
            vector_store.add_documents([doc_content.strip()], [metadata])
            
        except Exception as e:
            logger.error(f"同步QA SQL到向量数据库失败: {str(e)}")
    
    # ==================== 批量导入功能 ====================
    
    def batch_import_from_excel(self, file_path: str) -> Dict[str, int]:
        """从Excel文件批量导入三部分知识库数据"""
        try:
            import pandas as pd
            
            result = {"table_info": 0, "table_relations": 0, "qa_sql": 0, "errors": 0}
            
            # 读取Excel文件的所有工作表
            excel_file = pd.ExcelFile(file_path)
            
            # 导入表基本信息
            if "表基本信息" in excel_file.sheet_names:
                df_tables = pd.read_excel(file_path, sheet_name="表基本信息")
                for _, row in df_tables.iterrows():
                    try:
                        success = self.add_table_info(
                            table_name=str(row.get('table_name', '')),
                            table_description=str(row.get('table_description', '')),
                            business_purpose=str(row.get('business_purpose', '')),
                            data_volume=int(row.get('data_volume', 0)),
                            update_frequency=str(row.get('update_frequency', '')),
                            owner=str(row.get('owner', ''))
                        )
                        if success:
                            result["table_info"] += 1
                        else:
                            result["errors"] += 1
                    except Exception as e:
                        logger.error(f"导入表基本信息失败: {str(e)}")
                        result["errors"] += 1
            
            # 导入表关系信息
            if "表关系信息" in excel_file.sheet_names:
                df_relations = pd.read_excel(file_path, sheet_name="表关系信息")
                for _, row in df_relations.iterrows():
                    try:
                        success = self.add_table_relation(
                            source_table=str(row.get('source_table', '')),
                            target_table=str(row.get('target_table', '')),
                            relation_type=str(row.get('relation_type', '')),
                            source_column=str(row.get('source_column', '')),
                            target_column=str(row.get('target_column', '')),
                            relation_description=str(row.get('relation_description', '')),
                            cardinality=str(row.get('cardinality', 'one_to_many'))
                        )
                        if success:
                            result["table_relations"] += 1
                        else:
                            result["errors"] += 1
                    except Exception as e:
                        logger.error(f"导入表关系信息失败: {str(e)}")
                        result["errors"] += 1
            
            # 导入问题与答案SQL
            if "问题与答案SQL" in excel_file.sheet_names:
                df_qa = pd.read_excel(file_path, sheet_name="问题与答案SQL")
                for _, row in df_qa.iterrows():
                    try:
                        tags = []
                        related_tables = []
                        
                        if pd.notna(row.get('tags')):
                            tags = str(row['tags']).split(',')
                        
                        if pd.notna(row.get('related_tables')):
                            related_tables = str(row['related_tables']).split(',')
                        
                        success = self.add_qa_sql_pair(
                            question=str(row.get('question', '')),
                            sql_answer=str(row.get('sql_answer', '')),
                            question_type=str(row.get('question_type', 'basic')),
                            difficulty=str(row.get('difficulty', 'easy')),
                            tags=tags,
                            related_tables=related_tables,
                            sql_dialect=str(row.get('sql_dialect', 'standard'))
                        )
                        if success:
                            result["qa_sql"] += 1
                        else:
                            result["errors"] += 1
                    except Exception as e:
                        logger.error(f"导入QA SQL对失败: {str(e)}")
                        result["errors"] += 1
            
            logger.info(f"批量导入完成: {result}")
            return result
            
        except Exception as e:
            logger.error(f"批量导入失败: {str(e)}")
            return {"table_info": 0, "table_relations": 0, "qa_sql": 0, "errors": 1}
    
    # ==================== 智能检索功能 ====================
    
    def search_knowledge(self, query: str, knowledge_types: List[KnowledgeType] = None, 
                        n_results: int = 5) -> Dict[str, List[Dict[str, Any]]]:
        """智能检索知识库"""
        if knowledge_types is None:
            knowledge_types = list(KnowledgeType)
        
        results = {}
        
        for knowledge_type in knowledge_types:
            try:
                vector_store = self.vector_stores.get(knowledge_type)
                if vector_store:
                    search_results = vector_store.search(query, n_results)
                    results[knowledge_type.value] = search_results
                else:
                    results[knowledge_type.value] = []
            except Exception as e:
                logger.error(f"检索{knowledge_type.value}失败: {str(e)}")
                results[knowledge_type.value] = []
        
        return results
    
    def get_related_context(self, query: str) -> str:
        """获取查询相关的完整上下文"""
        try:
            # 搜索所有三个知识库
            search_results = self.search_knowledge(query, n_results=3)
            
            context_parts = []
            
            # 表基本信息上下文
            if search_results.get("table_info"):
                context_parts.append("相关表信息:")
                for result in search_results["table_info"]:
                    context_parts.append(f"- {result['document']}")
            
            # 表关系信息上下文
            if search_results.get("table_relation"):
                context_parts.append("相关表关系:")
                for result in search_results["table_relation"]:
                    context_parts.append(f"- {result['document']}")
            
            # 相似问题SQL上下文
            if search_results.get("qa_sql"):
                context_parts.append("相似问题SQL:")
                for result in search_results["qa_sql"]:
                    context_parts.append(f"- {result['document']}")
            
            return "\n".join(context_parts) if context_parts else ""
            
        except Exception as e:
            logger.error(f"获取相关上下文失败: {str(e)}")
            return ""
    
    # ==================== 数据更新管理 ====================
    
    def _log_update(self, knowledge_type: KnowledgeType, operation: str, 
                   table_name: str = None, record_id: int = None,
                   old_data: Dict = None, new_data: Dict = None, 
                   reason: str = None):
        """记录更新日志"""
        try:
            conn = sqlite3.connect(self.knowledge_db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO knowledge_update_log 
                (knowledge_type, operation, table_name, record_id, old_data, new_data, update_reason)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (knowledge_type.value, operation, table_name, record_id,
                 json.dumps(old_data) if old_data else None,
                 json.dumps(new_data) if new_data else None,
                 reason))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"记录更新日志失败: {str(e)}")
    
    def get_update_history(self, knowledge_type: KnowledgeType = None, 
                          limit: int = 50) -> List[Dict[str, Any]]:
        """获取更新历史"""
        try:
            conn = sqlite3.connect(self.knowledge_db_path)
            cursor = conn.cursor()
            
            if knowledge_type:
                cursor.execute("""
                    SELECT * FROM knowledge_update_log 
                    WHERE knowledge_type = ?
                    ORDER BY created_at DESC 
                    LIMIT ?
                """, (knowledge_type.value, limit))
            else:
                cursor.execute("""
                    SELECT * FROM knowledge_update_log 
                    ORDER BY created_at DESC 
                    LIMIT ?
                """, (limit,))
            
            rows = cursor.fetchall()
            conn.close()
            
            # 转换为字典列表
            columns = ["id", "knowledge_type", "operation", "table_name", "record_id", 
                      "old_data", "new_data", "update_reason", "created_at"]
            
            history = []
            for row in rows:
                item = dict(zip(columns, row))
                # 解析JSON数据
                if item['old_data']:
                    try:
                        item['old_data'] = json.loads(item['old_data'])
                    except:
                        pass
                if item['new_data']:
                    try:
                        item['new_data'] = json.loads(item['new_data'])
                    except:
                        pass
                history.append(item)
            
            return history
            
        except Exception as e:
            logger.error(f"获取更新历史失败: {str(e)}")
            return []
    
    # ==================== 统计信息 ====================
    
    def get_knowledge_stats(self) -> Dict[str, Any]:
        """获取知识库统计信息"""
        try:
            conn = sqlite3.connect(self.knowledge_db_path)
            cursor = conn.cursor()
            
            stats = {}
            
            # 表基本信息统计
            cursor.execute("SELECT COUNT(*) FROM table_basic_info")
            stats["table_info_count"] = cursor.fetchone()[0]
            
            # 表关系信息统计
            cursor.execute("SELECT COUNT(*) FROM table_relations")
            stats["table_relations_count"] = cursor.fetchone()[0]
            
            # QA SQL对统计
            cursor.execute("SELECT COUNT(*) FROM qa_sql_pairs")
            stats["qa_sql_count"] = cursor.fetchone()[0]
            
            # 按类型统计QA
            cursor.execute("""
                SELECT question_type, COUNT(*) as count 
                FROM qa_sql_pairs 
                GROUP BY question_type
            """)
            stats["qa_by_type"] = dict(cursor.fetchall())
            
            # 按难度统计QA
            cursor.execute("""
                SELECT difficulty, COUNT(*) as count 
                FROM qa_sql_pairs 
                GROUP BY difficulty
            """)
            stats["qa_by_difficulty"] = dict(cursor.fetchall())
            
            # 按方言统计QA
            cursor.execute("""
                SELECT sql_dialect, COUNT(*) as count 
                FROM qa_sql_pairs 
                GROUP BY sql_dialect
            """)
            stats["qa_by_dialect"] = dict(cursor.fetchall())
            
            # 更新日志统计
            cursor.execute("""
                SELECT knowledge_type, operation, COUNT(*) as count 
                FROM knowledge_update_log 
                GROUP BY knowledge_type, operation
            """)
            update_stats = {}
            for row in cursor.fetchall():
                if row[0] not in update_stats:
                    update_stats[row[0]] = {}
                update_stats[row[0]][row[1]] = row[2]
            stats["update_history"] = update_stats
            
            # 向量数据库统计
            vector_stats = {}
            for knowledge_type in KnowledgeType:
                vector_store = self.vector_stores.get(knowledge_type)
                if vector_store:
                    try:
                        info = vector_store.get_collection_info()
                        vector_stats[knowledge_type.value] = info
                    except:
                        vector_stats[knowledge_type.value] = {"error": "获取失败"}
                else:
                    vector_stats[knowledge_type.value] = {"error": "向量存储不可用"}
            
            stats["vector_stores"] = vector_stats
            
            conn.close()
            return stats
            
        except Exception as e:
            logger.error(f"获取知识库统计失败: {str(e)}")
            return {}
    
    # ==================== 数据导出功能 ====================
    
    def export_to_excel(self, file_path: str) -> bool:
        """导出三部分知识库到Excel文件"""
        try:
            import pandas as pd
            
            conn = sqlite3.connect(self.knowledge_db_path)
            
            # 导出表基本信息
            df_tables = pd.read_sql_query("SELECT * FROM table_basic_info", conn)
            
            # 导出表关系信息
            df_relations = pd.read_sql_query("SELECT * FROM table_relations", conn)
            
            # 导出QA SQL对
            df_qa = pd.read_sql_query("SELECT * FROM qa_sql_pairs", conn)
            
            conn.close()
            
            # 写入Excel文件
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                df_tables.to_excel(writer, sheet_name='表基本信息', index=False)
                df_relations.to_excel(writer, sheet_name='表关系信息', index=False)
                df_qa.to_excel(writer, sheet_name='问题与答案SQL', index=False)
            
            logger.info(f"知识库导出成功: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"导出知识库失败: {str(e)}")
            return False
