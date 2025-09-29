"""
向量数据库存储模块
支持多种向量数据库后端
"""
import os
import json
from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod
import logging

# Python 3.8兼容性修复
os.environ['ANONYMIZED_TELEMETRY'] = 'false'
os.environ['CHROMA_TELEMETRY'] = 'false'

try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False

# 尝试导入配置
try:
    from ..config import config
except ImportError:
    # 如果相对导入失败，尝试直接导入
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config import config

logger = logging.getLogger(__name__)

class VectorStore(ABC):
    """向量存储抽象基类"""
    
    @abstractmethod
    def add_documents(self, documents: List[str], metadatas: List[Dict[str, Any]] = None) -> bool:
        """添加文档到向量数据库"""
        pass
    
    @abstractmethod
    def search(self, query: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """搜索相似文档"""
        pass
    
    @abstractmethod
    def delete_collection(self, collection_name: str) -> bool:
        """删除集合"""
        pass
    
    @abstractmethod
    def get_collection_info(self) -> Dict[str, Any]:
        """获取集合信息"""
        pass

class ChromaVectorStore(VectorStore):
    """ChromaDB向量存储实现"""
    
    def __init__(self, collection_name: str = "vanna_sql_knowledge"):
        if not CHROMADB_AVAILABLE:
            raise ImportError("ChromaDB未安装，请运行: pip install chromadb")
        
        self.collection_name = collection_name
        self.persist_directory = config.CHROMA_PERSIST_DIRECTORY
        
        # 确保目录存在
        os.makedirs(self.persist_directory, exist_ok=True)
        
        # 初始化ChromaDB客户端
        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # 获取或创建集合
        try:
            self.collection = self.client.get_collection(name=collection_name)
            logger.info(f"连接到现有集合: {collection_name}")
        except ValueError:
            self.collection = self.client.create_collection(
                name=collection_name,
                metadata={"description": "Vanna SQL生成知识库"}
            )
            logger.info(f"创建新集合: {collection_name}")
    
    def add_documents(self, documents: List[str], metadatas: List[Dict[str, Any]] = None) -> bool:
        """添加文档到ChromaDB"""
        try:
            if metadatas is None:
                metadatas = [{"type": "sql_knowledge"} for _ in documents]
            
            # 生成文档ID
            doc_ids = [f"doc_{i}_{hash(doc) % 10000}" for i, doc in enumerate(documents)]
            
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=doc_ids
            )
            
            logger.info(f"成功添加 {len(documents)} 个文档到向量数据库")
            return True
            
        except Exception as e:
            logger.error(f"添加文档失败: {str(e)}")
            return False
    
    def search(self, query: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """在ChromaDB中搜索相似文档"""
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results
            )
            
            # 格式化结果
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    formatted_results.append({
                        'document': doc,
                        'metadata': results['metadatas'][0][i] if results['metadatas'] and results['metadatas'][0] else {},
                        'distance': results['distances'][0][i] if results['distances'] and results['distances'][0] else 0.0
                    })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"搜索失败: {str(e)}")
            return []
    
    def delete_collection(self, collection_name: str) -> bool:
        """删除ChromaDB集合"""
        try:
            self.client.delete_collection(name=collection_name)
            logger.info(f"成功删除集合: {collection_name}")
            return True
        except Exception as e:
            logger.error(f"删除集合失败: {str(e)}")
            return False
    
    def get_collection_info(self) -> Dict[str, Any]:
        """获取ChromaDB集合信息"""
        try:
            count = self.collection.count()
            return {
                "collection_name": self.collection_name,
                "document_count": count,
                "type": "chromadb"
            }
        except Exception as e:
            logger.error(f"获取集合信息失败: {str(e)}")
            return {"error": str(e)}

class VectorStoreFactory:
    """向量存储工厂类"""
    
    @staticmethod
    def create_vector_store(store_type: str = None, collection_name: str = "vanna_sql_knowledge") -> VectorStore:
        """创建向量存储实例"""
        if store_type is None:
            store_type = config.VECTOR_DB_TYPE
        
        if store_type == "chromadb":
            return ChromaVectorStore(collection_name)
        else:
            raise ValueError(f"不支持的向量数据库类型: {store_type}")

class KnowledgeManager:
    """知识库管理器"""
    
    def __init__(self, vector_store: VectorStore = None):
        self.vector_store = vector_store or VectorStoreFactory.create_vector_store()
    
    def add_sql_examples(self, examples: List[Dict[str, str]]) -> bool:
        """添加SQL示例到知识库"""
        documents = []
        metadatas = []
        
        for example in examples:
            # 构建文档内容
            doc_content = f"""
SQL查询: {example.get('sql', '')}
自然语言描述: {example.get('description', '')}
表结构: {example.get('schema', '')}
"""
            documents.append(doc_content.strip())
            metadatas.append({
                "type": "sql_example",
                "sql": example.get('sql', ''),
                "description": example.get('description', ''),
                "schema": example.get('schema', '')
            })
        
        return self.vector_store.add_documents(documents, metadatas)
    
    def add_schema_info(self, schema_info: Dict[str, Any]) -> bool:
        """添加数据库模式信息到知识库"""
        documents = []
        metadatas = []
        
        for table_name, table_info in schema_info.items():
            # 构建表结构文档
            columns = table_info.get('columns', [])
            column_info = []
            for col in columns:
                column_info.append(f"- {col.get('name', '')}: {col.get('type', '')} ({col.get('description', '')})")
            
            doc_content = f"""
表名: {table_name}
描述: {table_info.get('description', '')}
列信息:
{chr(10).join(column_info)}
"""
            documents.append(doc_content.strip())
            metadatas.append({
                "type": "schema_info",
                "table_name": table_name,
                "description": table_info.get('description', '')
            })
        
        return self.vector_store.add_documents(documents, metadatas)
    
    def search_relevant_knowledge(self, query: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """搜索相关知识"""
        return self.vector_store.search(query, n_results)
    
    def get_knowledge_stats(self) -> Dict[str, Any]:
        """获取知识库统计信息"""
        return self.vector_store.get_collection_info()
    
    def add_knowledge_item(self, category: str, subcategory: str, title: str, 
                          content: str, sql_example: str = None) -> bool:
        """添加知识库条目"""
        try:
            doc_content = f"""
分类: {category}
子分类: {subcategory}
标题: {title}
内容: {content}
"""
            if sql_example:
                doc_content += f"\nSQL示例: {sql_example}"
            
            metadata = {
                "type": "knowledge_item",
                "category": category,
                "subcategory": subcategory,
                "title": title,
                "sql_example": sql_example or ""
            }
            
            return self.vector_store.add_documents([doc_content.strip()], [metadata])
        except Exception as e:
            logger.error(f"添加知识库条目失败: {str(e)}")
            return False