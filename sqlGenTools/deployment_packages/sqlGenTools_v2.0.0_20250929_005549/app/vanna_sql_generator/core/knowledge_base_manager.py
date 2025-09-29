"""
二维知识库管理器
支持从Excel/CSV等格式同步数据到ChromaDB
"""
import pandas as pd
import json
import logging
from typing import List, Dict, Any, Optional, Union
from pathlib import Path
import sqlite3

# 尝试导入向量存储
try:
    from .vector_store import KnowledgeManager
except ImportError:
    # 如果相对导入失败，尝试直接导入
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from core.vector_store import KnowledgeManager

# 尝试导入配置
try:
    from ..config import config
except ImportError:
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config import config

logger = logging.getLogger(__name__)

class KnowledgeBaseManager:
    """二维知识库管理器"""
    
    def __init__(self, knowledge_manager: KnowledgeManager = None):
        try:
            self.knowledge_manager = knowledge_manager or KnowledgeManager()
        except Exception as e:
            logger.warning(f"知识管理器初始化失败: {str(e)}")
            self.knowledge_manager = None
        
        self.knowledge_db_path = "knowledge_base.db"
        self._init_knowledge_db()
    
    def _init_knowledge_db(self):
        """初始化知识库数据库"""
        try:
            conn = sqlite3.connect(self.knowledge_db_path)
            cursor = conn.cursor()
            
            # 创建知识库表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_base (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category VARCHAR(100) NOT NULL,
                    subcategory VARCHAR(100),
                    title VARCHAR(200) NOT NULL,
                    content TEXT NOT NULL,
                    sql_example TEXT,
                    metadata TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 创建索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_category 
                ON knowledge_base(category, subcategory)
            """)
            
            conn.commit()
            conn.close()
            logger.info("知识库数据库初始化完成")
            
        except Exception as e:
            logger.error(f"初始化知识库数据库失败: {str(e)}")
    
    def add_knowledge_item(self, 
                          category: str, 
                          subcategory: str, 
                          title: str, 
                          content: str, 
                          sql_example: str = None,
                          metadata: Dict[str, Any] = None) -> bool:
        """添加知识库条目"""
        try:
            conn = sqlite3.connect(self.knowledge_db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO knowledge_base 
                (category, subcategory, title, content, sql_example, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                category, 
                subcategory, 
                title, 
                content, 
                sql_example,
                json.dumps(metadata) if metadata else None
            ))
            
            conn.commit()
            conn.close()
            
            # 同步到向量数据库
            if self.knowledge_manager:
                self._sync_to_vector_db(category, subcategory, title, content, sql_example)
            
            logger.info(f"知识库条目添加成功: {title}")
            return True
            
        except Exception as e:
            logger.error(f"添加知识库条目失败: {str(e)}")
            return False
    
    def _sync_to_vector_db(self, category: str, subcategory: str, title: str, 
                          content: str, sql_example: str = None):
        """同步到向量数据库"""
        try:
            if not self.knowledge_manager:
                return
            
            # 构建文档内容
            doc_content = f"""
分类: {category}
子分类: {subcategory}
标题: {title}
内容: {content}
"""
            if sql_example:
                doc_content += f"\nSQL示例: {sql_example}"
            
            # 构建元数据
            metadata = {
                "type": "knowledge_item",
                "category": category,
                "subcategory": subcategory,
                "title": title,
                "sql_example": sql_example or ""
            }
            
            # 添加到向量数据库
            self.knowledge_manager.vector_store.add_documents(
                [doc_content.strip()], 
                [metadata]
            )
            
        except Exception as e:
            logger.error(f"同步到向量数据库失败: {str(e)}")
    
    def get_knowledge_stats(self) -> Dict[str, Any]:
        """获取知识库统计信息"""
        try:
            conn = sqlite3.connect(self.knowledge_db_path)
            cursor = conn.cursor()
            
            # 总记录数
            cursor.execute("SELECT COUNT(*) FROM knowledge_base")
            total_count = cursor.fetchone()[0]
            
            # 分类统计
            cursor.execute("""
                SELECT category, COUNT(*) as count
                FROM knowledge_base
                GROUP BY category
                ORDER BY count DESC
            """)
            category_stats = dict(cursor.fetchall())
            
            conn.close()
            
            result = {
                "total_count": total_count,
                "category_stats": category_stats
            }
            
            # 添加向量数据库统计
            if self.knowledge_manager:
                try:
                    vector_stats = self.knowledge_manager.get_knowledge_stats()
                    result["vector_db_stats"] = vector_stats
                except:
                    pass
            
            return result
            
        except Exception as e:
            logger.error(f"获取知识库统计失败: {str(e)}")
            return {"total_count": 0, "category_stats": {}}
    
    def search_knowledge(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """搜索知识库"""
        try:
            # 优先使用向量数据库搜索
            if self.knowledge_manager:
                vector_results = self.knowledge_manager.search_relevant_knowledge(query, limit)
                return vector_results
            
            # 否则使用SQL搜索
            conn = sqlite3.connect(self.knowledge_db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM knowledge_base 
                WHERE content LIKE ? OR title LIKE ? OR sql_example LIKE ?
                ORDER BY created_at DESC
                LIMIT ?
            """, (f"%{query}%", f"%{query}%", f"%{query}%", limit))
            
            rows = cursor.fetchall()
            conn.close()
            
            # 转换为字典列表
            columns = ["id", "category", "subcategory", "title", "content", "sql_example", "metadata", "created_at", "updated_at"]
            results = []
            for row in rows:
                item = dict(zip(columns, row))
                if item['metadata']:
                    try:
                        item['metadata'] = json.loads(item['metadata'])
                    except:
                        pass
                results.append(item)
            
            return results
            
        except Exception as e:
            logger.error(f"搜索知识库失败: {str(e)}")
            return []
    
    def add_feedback_sql(self, question: str, sql: str, feedback_type: str = "correct", 
                        quality_score: int = None, execution_result: str = None,
                        session_id: str = None) -> bool:
        """添加用户反馈的SQL到知识库"""
        try:
            # 计算质量分数
            if quality_score is None:
                quality_score = self._calculate_quality_score(question, sql)
            
            # 只有高质量的SQL才添加到知识库
            if quality_score >= 75 and feedback_type == "correct":
                metadata = {
                    "source": "user_feedback",
                    "feedback_type": feedback_type,
                    "quality_score": quality_score,
                    "execution_result": execution_result,
                    "session_id": session_id
                }
                
                success = self.add_knowledge_item(
                    category="用户反馈",
                    subcategory="验证过的SQL",
                    title=f"反馈SQL: {question[:50]}...",
                    content=question,
                    sql_example=sql,
                    metadata=metadata
                )
                
                if success:
                    logger.info(f"高质量反馈SQL已添加到知识库: {question[:30]}... (质量分数: {quality_score})")
                
                return success
            else:
                logger.debug(f"SQL质量分数不足或反馈类型非正确: {quality_score}, {feedback_type}")
                return False
                
        except Exception as e:
            logger.error(f"添加反馈SQL失败: {str(e)}")
            return False
    
    def _calculate_quality_score(self, question: str, sql: str) -> int:
        """计算SQL质量分数"""
        score = 50  # 基础分数
        
        try:
            sql_upper = sql.upper()
            question_lower = question.lower()
            
            # SQL复杂度评分 (+30分)
            if "SELECT" in sql_upper and "FROM" in sql_upper:
                score += 10
            if "WHERE" in sql_upper:
                score += 5
            if any(join in sql_upper for join in ["JOIN", "INNER JOIN", "LEFT JOIN"]):
                score += 10
            if any(agg in sql_upper for agg in ["GROUP BY", "COUNT", "SUM", "AVG"]):
                score += 8
            if "ORDER BY" in sql_upper:
                score += 3
            if "OVER" in sql_upper:
                score += 15
            
            # 语法完整性 (+10分)
            if sql.strip().endswith(';'):
                score += 5
            if not any(error in sql_upper for error in ["ERROR", "FAIL", "INVALID"]):
                score += 5
            
            # 问题与SQL一致性 (+10分)
            consistency_checks = [
                (any(word in question_lower for word in ["统计", "计算", "总数", "平均"]), 
                 any(agg in sql_upper for agg in ["COUNT", "SUM", "AVG", "GROUP BY"])),
                (any(word in question_lower for word in ["排序", "排名", "最大", "最小"]), 
                 any(order in sql_upper for order in ["ORDER BY", "RANK", "ROW_NUMBER"])),
                (any(word in question_lower for word in ["关联", "连接"]), 
                 "JOIN" in sql_upper),
            ]
            
            consistent_count = sum(1 for q_has, s_has in consistency_checks if q_has == s_has)
            if consistent_count >= len(consistency_checks) * 0.7:
                score += 10
            
            # 确保分数在0-100范围内
            score = max(0, min(100, score))
            
        except Exception as e:
            logger.debug(f"质量评分计算失败: {str(e)}")
            score = 50
        
        return score