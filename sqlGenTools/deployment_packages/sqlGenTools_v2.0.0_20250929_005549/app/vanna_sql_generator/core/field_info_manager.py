"""
表字段信息管理器
确保查询字段与实际数据库结构匹配
"""
import sqlite3
import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)

class FieldType(Enum):
    """字段类型枚举"""
    PRIMARY_KEY = "primary_key"
    FOREIGN_KEY = "foreign_key"
    REGULAR = "regular"
    INDEX = "index"
    UNIQUE = "unique"

class FieldInfoManager:
    """表字段信息管理器"""
    
    def __init__(self):
        self.field_db_path = "field_info.db"
        self._init_field_db()
    
    def _init_field_db(self):
        """初始化字段信息数据库"""
        try:
            conn = sqlite3.connect(self.field_db_path)
            cursor = conn.cursor()
            
            # 创建字段信息表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS field_info (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    table_name VARCHAR(100) NOT NULL,
                    field_name VARCHAR(100) NOT NULL,
                    field_type VARCHAR(50) NOT NULL,
                    data_type VARCHAR(50) NOT NULL,
                    max_length INTEGER,
                    is_nullable BOOLEAN DEFAULT TRUE,
                    default_value TEXT,
                    field_description TEXT,
                    business_meaning TEXT,
                    sample_values TEXT,  -- JSON array
                    value_range TEXT,    -- JSON object with min/max
                    validation_rules TEXT,  -- JSON array
                    usage_patterns TEXT,    -- JSON array of common usage patterns
                    related_fields TEXT,    -- JSON array of related fields
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(table_name, field_name)
                )
            """)
            
            # 创建字段关系表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS field_relations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_table VARCHAR(100) NOT NULL,
                    source_field VARCHAR(100) NOT NULL,
                    target_table VARCHAR(100) NOT NULL,
                    target_field VARCHAR(100) NOT NULL,
                    relation_type VARCHAR(50) NOT NULL,  -- foreign_key, reference, lookup
                    relation_description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(source_table, source_field, target_table, target_field)
                )
            """)
            
            # 创建字段使用统计表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS field_usage_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    table_name VARCHAR(100) NOT NULL,
                    field_name VARCHAR(100) NOT NULL,
                    query_pattern VARCHAR(200),  -- 查询模式
                    usage_count INTEGER DEFAULT 1,
                    last_used TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(table_name, field_name, query_pattern)
                )
            """)
            
            # 创建索引
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_field_table ON field_info(table_name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_field_name ON field_info(field_name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_field_type ON field_info(field_type)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_field_relations ON field_relations(source_table, source_field)")
            
            conn.commit()
            conn.close()
            
            logger.info("字段信息数据库初始化完成")
            
        except Exception as e:
            logger.error(f"初始化字段信息数据库失败: {str(e)}")
    
    def add_field_info(self, table_name: str, field_name: str, field_type: str,
                      data_type: str, max_length: int = None, is_nullable: bool = True,
                      default_value: str = None, field_description: str = None,
                      business_meaning: str = None, sample_values: List[str] = None,
                      value_range: Dict[str, Any] = None, validation_rules: List[str] = None,
                      usage_patterns: List[str] = None, related_fields: List[str] = None) -> bool:
        """添加字段信息"""
        try:
            conn = sqlite3.connect(self.field_db_path)
            cursor = conn.cursor()
            
            # 检查是否已存在
            cursor.execute("""
                SELECT id FROM field_info WHERE table_name = ? AND field_name = ?
            """, (table_name, field_name))
            existing = cursor.fetchone()
            
            if existing:
                # 更新现有记录
                cursor.execute("""
                    UPDATE field_info 
                    SET field_type = ?, data_type = ?, max_length = ?, is_nullable = ?,
                        default_value = ?, field_description = ?, business_meaning = ?,
                        sample_values = ?, value_range = ?, validation_rules = ?,
                        usage_patterns = ?, related_fields = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE table_name = ? AND field_name = ?
                """, (field_type, data_type, max_length, is_nullable, default_value,
                     field_description, business_meaning,
                     json.dumps(sample_values) if sample_values else None,
                     json.dumps(value_range) if value_range else None,
                     json.dumps(validation_rules) if validation_rules else None,
                     json.dumps(usage_patterns) if usage_patterns else None,
                     json.dumps(related_fields) if related_fields else None,
                     table_name, field_name))
            else:
                # 插入新记录
                cursor.execute("""
                    INSERT INTO field_info 
                    (table_name, field_name, field_type, data_type, max_length, is_nullable,
                     default_value, field_description, business_meaning, sample_values,
                     value_range, validation_rules, usage_patterns, related_fields)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (table_name, field_name, field_type, data_type, max_length, is_nullable,
                     default_value, field_description, business_meaning,
                     json.dumps(sample_values) if sample_values else None,
                     json.dumps(value_range) if value_range else None,
                     json.dumps(validation_rules) if validation_rules else None,
                     json.dumps(usage_patterns) if usage_patterns else None,
                     json.dumps(related_fields) if related_fields else None))
            
            conn.commit()
            conn.close()
            
            logger.info(f"字段信息添加成功: {table_name}.{field_name}")
            return True
            
        except Exception as e:
            logger.error(f"添加字段信息失败: {str(e)}")
            return False
    
    def auto_extract_field_info_from_db(self, db_path: str = "test.db") -> bool:
        """从数据库自动提取字段信息"""
        try:
            if not os.path.exists(db_path):
                logger.error(f"数据库文件不存在: {db_path}")
                return False
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 获取所有表名
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")
            tables = [row[0] for row in cursor.fetchall()]
            
            extracted_count = 0
            
            for table_name in tables:
                print(f"📋 提取表字段信息: {table_name}")
                
                # 获取表结构信息
                cursor.execute(f"PRAGMA table_info({table_name})")
                columns_info = cursor.fetchall()
                
                for col_info in columns_info:
                    field_name = col_info[1]
                    data_type = col_info[2]
                    is_nullable = not bool(col_info[3])
                    default_value = col_info[4]
                    is_primary_key = bool(col_info[5])
                    
                    # 确定字段类型
                    if is_primary_key:
                        field_type = FieldType.PRIMARY_KEY.value
                    else:
                        field_type = FieldType.REGULAR.value
                    
                    # 推断业务含义
                    business_meaning = self._infer_business_meaning(field_name, data_type)
                    
                    # 获取示例值
                    sample_values = self._get_sample_values(cursor, table_name, field_name)
                    
                    # 生成使用模式
                    usage_patterns = self._generate_usage_patterns(field_name, data_type, is_primary_key)
                    
                    # 生成验证规则
                    validation_rules = self._generate_validation_rules(field_name, data_type)
                    
                    # 添加字段信息
                    success = self.add_field_info(
                        table_name=table_name,
                        field_name=field_name,
                        field_type=field_type,
                        data_type=data_type,
                        is_nullable=is_nullable,
                        default_value=default_value,
                        business_meaning=business_meaning,
                        sample_values=sample_values,
                        usage_patterns=usage_patterns,
                        validation_rules=validation_rules
                    )
                    
                    if success:
                        extracted_count += 1
                        print(f"  ✅ {field_name}: {data_type} ({business_meaning})")
                
                # 获取外键信息
                cursor.execute(f"PRAGMA foreign_key_list({table_name})")
                foreign_keys = cursor.fetchall()
                
                for fk in foreign_keys:
                    source_field = fk[3]
                    target_table = fk[2]
                    target_field = fk[4]
                    
                    # 添加外键关系
                    self.add_field_relation(
                        source_table=table_name,
                        source_field=source_field,
                        target_table=target_table,
                        target_field=target_field,
                        relation_type="foreign_key",
                        relation_description=f"{table_name}.{source_field} 引用 {target_table}.{target_field}"
                    )
                    
                    # 更新字段类型为外键
                    self._update_field_type(table_name, source_field, FieldType.FOREIGN_KEY.value)
            
            conn.close()
            logger.info(f"自动提取字段信息完成: {extracted_count} 个字段")
            return True
            
        except Exception as e:
            logger.error(f"自动提取字段信息失败: {str(e)}")
            return False
    
    def _infer_business_meaning(self, field_name: str, data_type: str) -> str:
        """推断字段业务含义"""
        name_lower = field_name.lower()
        
        # 基于字段名推断
        if name_lower == "id":
            return "主键标识符，唯一标识记录"
        elif "id" in name_lower and "user" in name_lower:
            return "用户标识符，关联用户信息"
        elif "id" in name_lower and "order" in name_lower:
            return "订单标识符，关联订单信息"
        elif "id" in name_lower and "product" in name_lower:
            return "产品标识符，关联产品信息"
        elif "name" in name_lower:
            return "名称字段，用于显示和搜索"
        elif "email" in name_lower:
            return "邮箱地址，用于联系和登录"
        elif "phone" in name_lower:
            return "电话号码，用于联系"
        elif "age" in name_lower:
            return "年龄信息，数值类型"
        elif "city" in name_lower:
            return "城市信息，地理位置"
        elif "address" in name_lower:
            return "地址信息，详细位置"
        elif "amount" in name_lower or "price" in name_lower:
            return "金额字段，货币数值"
        elif "quantity" in name_lower or "count" in name_lower:
            return "数量字段，计数数值"
        elif "date" in name_lower or "time" in name_lower:
            return "时间字段，记录时间信息"
        elif "status" in name_lower:
            return "状态字段，记录当前状态"
        elif "category" in name_lower or "type" in name_lower:
            return "分类字段，用于分组和筛选"
        else:
            return f"业务字段：{field_name}"
    
    def _get_sample_values(self, cursor, table_name: str, field_name: str, limit: int = 5) -> List[str]:
        """获取字段示例值"""
        try:
            cursor.execute(f"SELECT DISTINCT {field_name} FROM {table_name} WHERE {field_name} IS NOT NULL LIMIT {limit}")
            values = [str(row[0]) for row in cursor.fetchall()]
            return values
        except Exception as e:
            logger.debug(f"获取示例值失败 {table_name}.{field_name}: {str(e)}")
            return []
    
    def _generate_usage_patterns(self, field_name: str, data_type: str, is_primary_key: bool) -> List[str]:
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
                f"JOIN ON table1.{field_name} = table2.id"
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
                f"WHERE {field_name} > ?",
                f"ORDER BY {field_name} DESC"
            ])
        elif "amount" in name_lower or "price" in name_lower:
            patterns.extend([
                f"WHERE {field_name} > ?",
                f"WHERE {field_name} BETWEEN ? AND ?",
                f"SUM({field_name})",
                f"AVG({field_name})",
                f"ORDER BY {field_name} DESC"
            ])
        elif "INTEGER" in data_type.upper() or "DECIMAL" in data_type.upper():
            patterns.extend([
                f"WHERE {field_name} = ?",
                f"WHERE {field_name} > ?",
                f"ORDER BY {field_name}"
            ])
        elif "VARCHAR" in data_type.upper() or "TEXT" in data_type.upper():
            patterns.extend([
                f"WHERE {field_name} LIKE '%?%'",
                f"WHERE {field_name} = ?",
                f"GROUP BY {field_name}"
            ])
        
        return patterns
    
    def _generate_validation_rules(self, field_name: str, data_type: str) -> List[str]:
        """生成字段验证规则"""
        rules = []
        name_lower = field_name.lower()
        
        if "email" in name_lower:
            rules.append("必须包含@符号")
            rules.append("符合邮箱格式规范")
        elif "phone" in name_lower:
            rules.append("必须是数字格式")
            rules.append("长度在10-15位之间")
        elif "age" in name_lower:
            rules.append("必须是正整数")
            rules.append("范围在0-150之间")
        elif "amount" in name_lower or "price" in name_lower:
            rules.append("必须是正数")
            rules.append("精度不超过2位小数")
        elif "id" in name_lower:
            rules.append("必须是正整数")
            rules.append("不能为空")
        
        return rules
    
    def add_field_relation(self, source_table: str, source_field: str,
                          target_table: str, target_field: str,
                          relation_type: str, relation_description: str = None) -> bool:
        """添加字段关系"""
        try:
            conn = sqlite3.connect(self.field_db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO field_relations 
                (source_table, source_field, target_table, target_field, relation_type, relation_description)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (source_table, source_field, target_table, target_field, relation_type, relation_description))
            
            conn.commit()
            conn.close()
            
            logger.info(f"字段关系添加成功: {source_table}.{source_field} -> {target_table}.{target_field}")
            return True
            
        except Exception as e:
            logger.error(f"添加字段关系失败: {str(e)}")
            return False
    
    def _update_field_type(self, table_name: str, field_name: str, field_type: str):
        """更新字段类型"""
        try:
            conn = sqlite3.connect(self.field_db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE field_info 
                SET field_type = ?, updated_at = CURRENT_TIMESTAMP
                WHERE table_name = ? AND field_name = ?
            """, (field_type, table_name, field_name))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"更新字段类型失败: {str(e)}")
    
    def get_table_fields(self, table_name: str) -> List[Dict[str, Any]]:
        """获取表的所有字段信息"""
        try:
            conn = sqlite3.connect(self.field_db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM field_info WHERE table_name = ? ORDER BY field_name
            """, (table_name,))
            
            rows = cursor.fetchall()
            conn.close()
            
            # 转换为字典列表
            columns = [
                "id", "table_name", "field_name", "field_type", "data_type", "max_length",
                "is_nullable", "default_value", "field_description", "business_meaning",
                "sample_values", "value_range", "validation_rules", "usage_patterns",
                "related_fields", "created_at", "updated_at"
            ]
            
            fields = []
            for row in rows:
                field_info = dict(zip(columns, row))
                
                # 解析JSON字段
                for json_field in ["sample_values", "value_range", "validation_rules", "usage_patterns", "related_fields"]:
                    if field_info[json_field]:
                        try:
                            field_info[json_field] = json.loads(field_info[json_field])
                        except:
                            field_info[json_field] = []
                
                fields.append(field_info)
            
            return fields
            
        except Exception as e:
            logger.error(f"获取表字段信息失败: {str(e)}")
            return []
    
    def validate_sql_fields(self, sql: str, available_tables: List[str] = None) -> Dict[str, Any]:
        """验证SQL中的字段是否存在"""
        try:
            # 简单的字段提取（可以进一步优化）
            import re
            
            # 提取SELECT子句中的字段
            select_pattern = r'SELECT\s+(.*?)\s+FROM'
            select_match = re.search(select_pattern, sql.upper(), re.DOTALL)
            
            if not select_match:
                return {"valid": False, "error": "无法解析SELECT子句"}
            
            select_clause = select_match.group(1)
            
            # 解析字段（简化版本）
            if "*" in select_clause:
                return {"valid": True, "note": "使用*通配符，需要检查表结构"}
            
            # 提取具体字段名
            fields = []
            for field in select_clause.split(','):
                field = field.strip()
                # 移除别名
                if ' as ' in field.lower():
                    field = field.split(' as ')[0].strip()
                if ' AS ' in field:
                    field = field.split(' AS ')[0].strip()
                
                # 移除表前缀
                if '.' in field:
                    field = field.split('.')[-1]
                
                # 移除函数包装
                field = re.sub(r'[A-Z_]+\(([^)]+)\)', r'\1', field)
                field = field.strip()
                
                if field and not field.startswith('('):
                    fields.append(field)
            
            # 验证字段存在性
            validation_results = []
            for field in fields:
                if available_tables:
                    field_exists = False
                    for table in available_tables:
                        table_fields = self.get_table_fields(table)
                        if any(f['field_name'].lower() == field.lower() for f in table_fields):
                            field_exists = True
                            break
                    
                    validation_results.append({
                        "field": field,
                        "exists": field_exists
                    })
            
            # 统计验证结果
            total_fields = len(validation_results)
            valid_fields = sum(1 for r in validation_results if r["exists"])
            
            return {
                "valid": valid_fields == total_fields,
                "total_fields": total_fields,
                "valid_fields": valid_fields,
                "validation_results": validation_results
            }
            
        except Exception as e:
            logger.error(f"验证SQL字段失败: {str(e)}")
            return {"valid": False, "error": str(e)}
    
    def get_field_suggestions(self, table_name: str, query_intent: str) -> List[Dict[str, Any]]:
        """根据查询意图获取字段建议"""
        try:
            fields = self.get_table_fields(table_name)
            suggestions = []
            
            query_lower = query_intent.lower()
            
            for field in fields:
                field_name = field['field_name']
                business_meaning = field['business_meaning']
                usage_patterns = field.get('usage_patterns', [])
                
                # 计算相关性得分
                relevance_score = 0
                
                # 基于字段名匹配
                if any(keyword in field_name.lower() for keyword in query_lower.split()):
                    relevance_score += 3
                
                # 基于业务含义匹配
                if any(keyword in business_meaning.lower() for keyword in query_lower.split()):
                    relevance_score += 2
                
                # 基于查询类型匹配
                if "统计" in query_lower or "计算" in query_lower:
                    if field['data_type'].upper() in ['INTEGER', 'DECIMAL', 'FLOAT']:
                        relevance_score += 2
                
                if "排序" in query_lower or "排名" in query_lower:
                    if "date" in field_name.lower() or "amount" in field_name.lower():
                        relevance_score += 2
                
                if "分组" in query_lower:
                    if field['data_type'].upper() in ['VARCHAR', 'TEXT']:
                        relevance_score += 2
                
                if relevance_score > 0:
                    suggestions.append({
                        "field_name": field_name,
                        "data_type": field['data_type'],
                        "business_meaning": business_meaning,
                        "relevance_score": relevance_score,
                        "usage_patterns": usage_patterns,
                        "sample_values": field.get('sample_values', [])
                    })
            
            # 按相关性排序
            suggestions.sort(key=lambda x: x['relevance_score'], reverse=True)
            
            return suggestions
            
        except Exception as e:
            logger.error(f"获取字段建议失败: {str(e)}")
            return []
    
    def generate_field_context(self, table_names: List[str]) -> str:
        """为指定表生成字段上下文信息"""
        try:
            context_parts = []
            
            for table_name in table_names:
                fields = self.get_table_fields(table_name)
                
                if fields:
                    context_parts.append(f"\n表 {table_name} 的字段信息:")
                    
                    for field in fields:
                        field_desc = f"- {field['field_name']}: {field['data_type']}"
                        
                        if field['field_type'] == 'primary_key':
                            field_desc += " (主键)"
                        elif field['field_type'] == 'foreign_key':
                            field_desc += " (外键)"
                        
                        if not field['is_nullable']:
                            field_desc += " (非空)"
                        
                        if field['business_meaning']:
                            field_desc += f" - {field['business_meaning']}"
                        
                        if field.get('sample_values'):
                            sample_str = ', '.join(str(v) for v in field['sample_values'][:3])
                            field_desc += f" [示例: {sample_str}]"
                        
                        context_parts.append(field_desc)
            
            return '\n'.join(context_parts)
            
        except Exception as e:
            logger.error(f"生成字段上下文失败: {str(e)}")
            return ""
    
    def get_field_stats(self) -> Dict[str, Any]:
        """获取字段信息统计"""
        try:
            conn = sqlite3.connect(self.field_db_path)
            cursor = conn.cursor()
            
            # 总字段数
            cursor.execute("SELECT COUNT(*) FROM field_info")
            total_fields = cursor.fetchone()[0]
            
            # 按表统计
            cursor.execute("""
                SELECT table_name, COUNT(*) as field_count 
                FROM field_info 
                GROUP BY table_name 
                ORDER BY field_count DESC
            """)
            table_stats = dict(cursor.fetchall())
            
            # 按字段类型统计
            cursor.execute("""
                SELECT field_type, COUNT(*) as count 
                FROM field_info 
                GROUP BY field_type
            """)
            type_stats = dict(cursor.fetchall())
            
            # 按数据类型统计
            cursor.execute("""
                SELECT data_type, COUNT(*) as count 
                FROM field_info 
                GROUP BY data_type
            """)
            data_type_stats = dict(cursor.fetchall())
            
            conn.close()
            
            return {
                "total_fields": total_fields,
                "table_stats": table_stats,
                "field_type_stats": type_stats,
                "data_type_stats": data_type_stats
            }
            
        except Exception as e:
            logger.error(f"获取字段统计失败: {str(e)}")
            return {}
    
    def export_field_info_to_excel(self, file_path: str) -> bool:
        """导出字段信息到Excel"""
        try:
            import pandas as pd
            
            conn = sqlite3.connect(self.field_db_path)
            
            # 导出字段信息
            df_fields = pd.read_sql_query("SELECT * FROM field_info", conn)
            
            # 导出字段关系
            df_relations = pd.read_sql_query("SELECT * FROM field_relations", conn)
            
            conn.close()
            
            # 写入Excel文件
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                df_fields.to_excel(writer, sheet_name='字段信息', index=False)
                df_relations.to_excel(writer, sheet_name='字段关系', index=False)
            
            logger.info(f"字段信息导出成功: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"导出字段信息失败: {str(e)}")
            return False
