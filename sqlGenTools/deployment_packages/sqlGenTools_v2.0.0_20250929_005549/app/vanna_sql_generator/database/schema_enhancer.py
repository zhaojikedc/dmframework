"""
数据库模式增强器
为SQL生成提供更丰富的元数据信息
"""
import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

class SchemaEnhancer:
    """数据库模式增强器"""
    
    def __init__(self, engine):
        self.engine = engine
        self.inspector = inspect(engine)
    
    def get_enhanced_schema(self) -> Dict[str, Any]:
        """获取增强的数据库模式信息"""
        try:
            tables = self.inspector.get_table_names()
            enhanced_schema = {}
            
            for table_name in tables:
                table_info = self._enhance_table_info(table_name)
                enhanced_schema[table_name] = table_info
            
            return enhanced_schema
        except Exception as e:
            logger.error(f"获取增强模式失败: {str(e)}")
            return {}
    
    def _enhance_table_info(self, table_name: str) -> Dict[str, Any]:
        """增强单个表的信息"""
        try:
            # 基础列信息
            columns = self.inspector.get_columns(table_name)
            enhanced_columns = []
            
            for col in columns:
                enhanced_col = self._enhance_column_info(table_name, col)
                enhanced_columns.append(enhanced_col)
            
            # 获取约束信息
            constraints = self._get_table_constraints(table_name)
            
            # 获取索引信息
            indexes = self._get_table_indexes(table_name)
            
            # 获取表统计信息
            stats = self._get_table_statistics(table_name)
            
            # 获取表关系信息
            relationships = self._get_table_relationships(table_name)
            
            return {
                "table_name": table_name,
                "description": self._generate_table_description(table_name, enhanced_columns),
                "columns": enhanced_columns,
                "constraints": constraints,
                "indexes": indexes,
                "statistics": stats,
                "relationships": relationships,
                "business_context": self._generate_business_context(table_name, enhanced_columns)
            }
            
        except Exception as e:
            logger.error(f"增强表信息失败 {table_name}: {str(e)}")
            return {"table_name": table_name, "error": str(e)}
    
    def _enhance_column_info(self, table_name: str, column: Dict[str, Any]) -> Dict[str, Any]:
        """增强列信息"""
        enhanced = column.copy()
        
        # 添加数据类型描述
        enhanced["type_description"] = self._get_type_description(column["type"])
        
        # 添加业务含义推断
        enhanced["business_meaning"] = self._infer_business_meaning(column["name"], column["type"])
        
        # 添加示例值
        enhanced["sample_values"] = self._get_sample_values(table_name, column["name"])
        
        # 添加数据质量信息
        enhanced["data_quality"] = self._analyze_data_quality(table_name, column["name"])
        
        # 添加查询建议
        enhanced["query_suggestions"] = self._generate_query_suggestions(column)
        
        return enhanced
    
    def _get_type_description(self, column_type) -> str:
        """获取数据类型描述"""
        type_descriptions = {
            "INTEGER": "整数类型，用于存储整数值",
            "VARCHAR": "可变长度字符串，用于存储文本",
            "TEXT": "长文本类型，用于存储大量文本",
            "DECIMAL": "精确数值类型，用于存储货币等精确数值",
            "FLOAT": "浮点数类型，用于存储小数",
            "BOOLEAN": "布尔类型，用于存储真/假值",
            "DATE": "日期类型，用于存储日期",
            "TIMESTAMP": "时间戳类型，用于存储日期和时间",
            "JSON": "JSON类型，用于存储结构化数据"
        }
        
        type_str = str(column_type).upper()
        for key, desc in type_descriptions.items():
            if key in type_str:
                return desc
        
        return f"数据类型: {type_str}"
    
    def _infer_business_meaning(self, column_name: str, column_type) -> str:
        """推断列的业务含义"""
        name_lower = column_name.lower()
        
        # 基于列名推断业务含义
        if "id" in name_lower and "user" in name_lower:
            return "用户唯一标识符"
        elif "name" in name_lower:
            return "名称字段，通常用于显示"
        elif "email" in name_lower:
            return "邮箱地址，用于用户联系"
        elif "phone" in name_lower:
            return "电话号码，用于用户联系"
        elif "age" in name_lower:
            return "年龄信息"
        elif "created" in name_lower or "create_time" in name_lower:
            return "创建时间，记录数据创建时间"
        elif "updated" in name_lower or "update_time" in name_lower:
            return "更新时间，记录数据最后修改时间"
        elif "status" in name_lower:
            return "状态字段，表示记录的状态"
        elif "amount" in name_lower or "price" in name_lower:
            return "金额字段，表示价格或金额"
        elif "count" in name_lower or "num" in name_lower:
            return "数量字段，表示计数或数量"
        else:
            return f"业务字段: {column_name}"
    
    def _get_sample_values(self, table_name: str, column_name: str, limit: int = 5) -> List[str]:
        """获取列示例值"""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(f"SELECT DISTINCT {column_name} FROM {table_name} LIMIT {limit}"))
                values = [str(row[0]) for row in result.fetchall()]
                return values
        except Exception as e:
            logger.debug(f"获取示例值失败 {table_name}.{column_name}: {str(e)}")
            return []
    
    def _analyze_data_quality(self, table_name: str, column_name: str) -> Dict[str, Any]:
        """分析数据质量"""
        try:
            with self.engine.connect() as conn:
                # 总行数
                total_result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                total_count = total_result.fetchone()[0]
                
                # 非空值数量
                non_null_result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name} WHERE {column_name} IS NOT NULL"))
                non_null_count = non_null_result.fetchone()[0]
                
                # 唯一值数量
                unique_result = conn.execute(text(f"SELECT COUNT(DISTINCT {column_name}) FROM {table_name}"))
                unique_count = unique_result.fetchone()[0]
                
                return {
                    "total_rows": total_count,
                    "non_null_count": non_null_count,
                    "null_count": total_count - non_null_count,
                    "unique_count": unique_count,
                    "completeness": (non_null_count / total_count) * 100 if total_count > 0 else 0,
                    "uniqueness": (unique_count / non_null_count) * 100 if non_null_count > 0 else 0
                }
        except Exception as e:
            logger.debug(f"分析数据质量失败 {table_name}.{column_name}: {str(e)}")
            return {}
    
    def _generate_query_suggestions(self, column: Dict[str, Any]) -> List[str]:
        """生成查询建议"""
        suggestions = []
        column_name = column["name"]
        column_type = str(column["type"]).upper()
        
        # 基于列名和类型生成查询建议
        if "id" in column_name.lower():
            suggestions.append(f"WHERE {column_name} = ?")
            suggestions.append(f"ORDER BY {column_name}")
        elif "name" in column_name.lower():
            suggestions.append(f"WHERE {column_name} LIKE '%?%'")
            suggestions.append(f"ORDER BY {column_name}")
        elif "date" in column_name.lower() or "time" in column_name.lower():
            suggestions.append(f"WHERE {column_name} >= ? AND {column_name} <= ?")
            suggestions.append(f"ORDER BY {column_name} DESC")
        elif "amount" in column_name.lower() or "price" in column_name.lower():
            suggestions.append(f"WHERE {column_name} > ?")
            suggestions.append(f"ORDER BY {column_name} DESC")
        elif "INTEGER" in column_type or "DECIMAL" in column_type:
            suggestions.append(f"WHERE {column_name} = ?")
            suggestions.append(f"WHERE {column_name} BETWEEN ? AND ?")
        elif "VARCHAR" in column_type or "TEXT" in column_type:
            suggestions.append(f"WHERE {column_name} LIKE '%?%'")
            suggestions.append(f"WHERE {column_name} = ?")
        
        return suggestions
    
    def _get_table_constraints(self, table_name: str) -> Dict[str, Any]:
        """获取表约束信息"""
        try:
            constraints = {}
            
            # 主键约束
            pk_constraint = self.inspector.get_pk_constraint(table_name)
            if pk_constraint and pk_constraint.get('constrained_columns'):
                constraints["primary_key"] = {
                    "columns": pk_constraint['constrained_columns'],
                    "description": "主键约束，唯一标识记录"
                }
            
            # 外键约束
            fk_constraints = self.inspector.get_foreign_keys(table_name)
            if fk_constraints:
                constraints["foreign_keys"] = []
                for fk in fk_constraints:
                    constraints["foreign_keys"].append({
                        "columns": fk['constrained_columns'],
                        "referenced_table": fk['referred_table'],
                        "referenced_columns": fk['referred_columns'],
                        "description": f"外键约束，关联到 {fk['referred_table']} 表"
                    })
            
            # 唯一约束
            unique_constraints = self.inspector.get_unique_constraints(table_name)
            if unique_constraints:
                constraints["unique_constraints"] = []
                for uc in unique_constraints:
                    constraints["unique_constraints"].append({
                        "columns": uc['column_names'],
                        "description": "唯一约束，确保列值唯一"
                    })
            
            return constraints
        except Exception as e:
            logger.debug(f"获取约束信息失败 {table_name}: {str(e)}")
            return {}
    
    def _get_table_indexes(self, table_name: str) -> List[Dict[str, Any]]:
        """获取表索引信息"""
        try:
            indexes = self.inspector.get_indexes(table_name)
            enhanced_indexes = []
            
            for idx in indexes:
                enhanced_indexes.append({
                    "name": idx['name'],
                    "columns": idx['column_names'],
                    "unique": idx.get('unique', False),
                    "description": f"{'唯一' if idx.get('unique') else '普通'}索引，提升查询性能"
                })
            
            return enhanced_indexes
        except Exception as e:
            logger.debug(f"获取索引信息失败 {table_name}: {str(e)}")
            return []
    
    def _get_table_statistics(self, table_name: str) -> Dict[str, Any]:
        """获取表统计信息"""
        try:
            with self.engine.connect() as conn:
                # 行数
                count_result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                row_count = count_result.fetchone()[0]
                
                # 表大小（如果支持）
                size_info = {}
                try:
                    size_result = conn.execute(text(f"SELECT pg_size_pretty(pg_total_relation_size('{table_name}'))"))
                    size_info["estimated_size"] = size_result.fetchone()[0]
                except:
                    pass
                
                return {
                    "row_count": row_count,
                    "description": f"表包含 {row_count} 行数据",
                    **size_info
                }
        except Exception as e:
            logger.debug(f"获取统计信息失败 {table_name}: {str(e)}")
            return {}
    
    def _get_table_relationships(self, table_name: str) -> Dict[str, List[str]]:
        """获取表关系信息"""
        try:
            relationships = {
                "referenced_by": [],  # 被哪些表引用
                "references": []      # 引用哪些表
            }
            
            # 获取所有表
            all_tables = self.inspector.get_table_names()
            
            for other_table in all_tables:
                if other_table == table_name:
                    continue
                
                # 检查其他表是否引用当前表
                fks = self.inspector.get_foreign_keys(other_table)
                for fk in fks:
                    if fk['referred_table'] == table_name:
                        relationships["referenced_by"].append({
                            "table": other_table,
                            "column": fk['constrained_columns'][0],
                            "description": f"{other_table} 表通过 {fk['constrained_columns'][0]} 字段引用此表"
                        })
                
                # 检查当前表是否引用其他表
                fks = self.inspector.get_foreign_keys(table_name)
                for fk in fks:
                    if fk['referred_table'] == other_table:
                        relationships["references"].append({
                            "table": fk['referred_table'],
                            "column": fk['constrained_columns'][0],
                            "description": f"此表通过 {fk['constrained_columns'][0]} 字段引用 {fk['referred_table']} 表"
                        })
            
            return relationships
        except Exception as e:
            logger.debug(f"获取关系信息失败 {table_name}: {str(e)}")
            return {"referenced_by": [], "references": []}
    
    def _generate_table_description(self, table_name: str, columns: List[Dict[str, Any]]) -> str:
        """生成表描述"""
        # 基于表名和列信息生成描述
        name_lower = table_name.lower()
        
        if "user" in name_lower:
            return "用户表，存储用户基本信息和账户数据"
        elif "order" in name_lower:
            return "订单表，存储订单信息和交易记录"
        elif "product" in name_lower:
            return "产品表，存储商品信息和规格数据"
        elif "log" in name_lower:
            return "日志表，记录系统操作和事件日志"
        else:
            # 基于列信息推断
            column_names = [col["name"].lower() for col in columns]
            if "email" in column_names and "name" in column_names:
                return "用户相关表，包含用户基本信息和联系方式"
            elif "amount" in column_names and "date" in column_names:
                return "交易相关表，包含金额和时间信息"
            else:
                return f"业务表 {table_name}，包含 {len(columns)} 个字段"
    
    def _generate_business_context(self, table_name: str, columns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成业务上下文信息"""
        context = {
            "table_purpose": self._infer_table_purpose(table_name, columns),
            "common_queries": self._generate_common_queries(table_name, columns),
            "data_relationships": self._infer_data_relationships(table_name, columns),
            "business_rules": self._infer_business_rules(table_name, columns)
        }
        return context
    
    def _infer_table_purpose(self, table_name: str, columns: List[Dict[str, Any]]) -> str:
        """推断表用途"""
        name_lower = table_name.lower()
        column_names = [col["name"].lower() for col in columns]
        
        if "user" in name_lower or "customer" in name_lower:
            return "用户管理，存储用户账户和基本信息"
        elif "order" in name_lower or "transaction" in name_lower:
            return "订单管理，处理交易和订单流程"
        elif "product" in name_lower or "item" in name_lower:
            return "商品管理，维护产品目录和库存"
        elif "log" in name_lower or "audit" in name_lower:
            return "日志记录，追踪系统操作和变更"
        else:
            return "业务数据存储，支持核心业务流程"
    
    def _generate_common_queries(self, table_name: str, columns: List[Dict[str, Any]]) -> List[str]:
        """生成常见查询模式"""
        queries = []
        
        # 基础查询
        queries.append(f"SELECT * FROM {table_name} LIMIT 10")
        
        # 基于列类型生成查询
        for col in columns:
            col_name = col["name"]
            col_type = str(col["type"]).upper()
            
            if "id" in col_name.lower():
                queries.append(f"SELECT * FROM {table_name} WHERE {col_name} = ?")
            elif "name" in col_name.lower():
                queries.append(f"SELECT * FROM {table_name} WHERE {col_name} LIKE '%?%'")
            elif "date" in col_name.lower() or "time" in col_name.lower():
                queries.append(f"SELECT * FROM {table_name} WHERE {col_name} >= ? AND {col_name} <= ?")
        
        # 聚合查询
        queries.append(f"SELECT COUNT(*) FROM {table_name}")
        
        return queries
    
    def _infer_data_relationships(self, table_name: str, columns: List[Dict[str, Any]]) -> List[str]:
        """推断数据关系"""
        relationships = []
        
        for col in columns:
            col_name = col["name"].lower()
            if "id" in col_name and "user" in col_name:
                relationships.append(f"{col_name} 字段关联用户信息")
            elif "id" in col_name and "order" in col_name:
                relationships.append(f"{col_name} 字段关联订单信息")
            elif "id" in col_name and "product" in col_name:
                relationships.append(f"{col_name} 字段关联产品信息")
        
        return relationships
    
    def _infer_business_rules(self, table_name: str, columns: List[Dict[str, Any]]) -> List[str]:
        """推断业务规则"""
        rules = []
        
        for col in columns:
            col_name = col["name"]
            col_type = str(col["type"]).upper()
            
            if not col.get("nullable", True):
                rules.append(f"{col_name} 字段不能为空")
            
            if "email" in col_name.lower():
                rules.append(f"{col_name} 字段应包含有效的邮箱格式")
            elif "phone" in col_name.lower():
                rules.append(f"{col_name} 字段应包含有效的电话号码格式")
            elif "amount" in col_name.lower() or "price" in col_name.lower():
                rules.append(f"{col_name} 字段应为正数")
        
        return rules
