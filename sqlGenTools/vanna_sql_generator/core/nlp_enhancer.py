"""
自然语言处理增强器
提升自然语言理解和SQL生成准确性
"""
import re
import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class QueryType(Enum):
    """查询类型枚举"""
    SELECT = "select"
    INSERT = "insert"
    UPDATE = "update"
    DELETE = "delete"
    AGGREGATE = "aggregate"
    JOIN = "join"
    WINDOW = "window"
    COMPLEX = "complex"

@dataclass
class QueryIntent:
    """查询意图"""
    query_type: QueryType
    tables: List[str]
    columns: List[str]
    conditions: List[Dict[str, Any]]
    aggregations: List[Dict[str, Any]]
    ordering: Optional[Dict[str, str]]
    grouping: List[str]
    limit: Optional[int]
    confidence: float

class NLPEnhancer:
    """自然语言处理增强器"""
    
    def __init__(self):
        self.query_patterns = self._load_query_patterns()
        self.table_aliases = self._load_table_aliases()
        self.column_aliases = self._load_column_aliases()
        self.condition_patterns = self._load_condition_patterns()
        self.aggregation_patterns = self._load_aggregation_patterns()
    
    def _load_query_patterns(self) -> Dict[str, List[str]]:
        """加载查询模式"""
        return {
            "select": [
                r"查询|显示|获取|找出|列出|展示",
                r"有哪些|有什么|包含什么",
                r"给我|帮我|需要"
            ],
            "count": [
                r"统计|计算|计数|数量|多少个|几.*个",
                r"总数|总计|合计"
            ],
            "sum": [
                r"求和|总计|总和|加总|累计",
                r"总.*金额|总.*数量|总.*价格"
            ],
            "avg": [
                r"平均|平均值|均值",
                r"平均.*金额|平均.*价格|平均.*数量"
            ],
            "max": [
                r"最大|最高|最多|最大值",
                r"最大.*金额|最高.*价格|最多.*数量"
            ],
            "min": [
                r"最小|最低|最少|最小值",
                r"最小.*金额|最低.*价格|最少.*数量"
            ],
            "group": [
                r"按.*分组|按.*统计|按.*计算",
                r"每个.*的|各组.*的|分类.*统计"
            ],
            "order": [
                r"按.*排序|按.*排列|降序|升序",
                r"从.*到.*|从.*开始|最.*的"
            ],
            "filter": [
                r"大于|小于|等于|不等于|包含|不包含",
                r"在.*之间|从.*到.*|超过|低于|至少|最多"
            ],
            "join": [
                r"关联|连接|联合|结合",
                r"和.*一起|与.*一起|包含.*信息"
            ]
        }
    
    def _load_table_aliases(self) -> Dict[str, str]:
        """加载表别名"""
        return {
            "用户": "users",
            "用户表": "users",
            "客户": "users",
            "客户表": "users",
            "订单": "orders",
            "订单表": "orders",
            "产品": "products",
            "产品表": "products",
            "商品": "products",
            "商品表": "products",
            "销售": "sales",
            "销售表": "sales",
            "交易": "transactions",
            "交易表": "transactions"
        }
    
    def _load_column_aliases(self) -> Dict[str, str]:
        """加载列别名"""
        return {
            "姓名": "name",
            "名字": "name",
            "用户名": "name",
            "邮箱": "email",
            "邮件": "email",
            "年龄": "age",
            "城市": "city",
            "地址": "address",
            "电话": "phone",
            "手机": "phone",
            "金额": "amount",
            "价格": "price",
            "费用": "amount",
            "数量": "quantity",
            "日期": "date",
            "时间": "created_at",
            "创建时间": "created_at",
            "更新时间": "updated_at"
        }
    
    def _load_condition_patterns(self) -> Dict[str, str]:
        """加载条件模式"""
        return {
            r"大于(\d+)": "> {value}",
            r"小于(\d+)": "< {value}",
            r"等于(\d+)": "= {value}",
            r"不等于(\d+)": "!= {value}",
            r"大于等于(\d+)": ">= {value}",
            r"小于等于(\d+)": "<= {value}",
            r"包含(.+)": "LIKE '%{value}%'",
            r"不包含(.+)": "NOT LIKE '%{value}%'",
            r"在(.+)和(.+)之间": "BETWEEN {value1} AND {value2}",
            r"从(.+)到(.+)": "BETWEEN {value1} AND {value2}",
            r"超过(\d+)": "> {value}",
            r"低于(\d+)": "< {value}",
            r"至少(\d+)": ">= {value}",
            r"最多(\d+)": "<= {value}"
        }
    
    def _load_aggregation_patterns(self) -> Dict[str, str]:
        """加载聚合模式"""
        return {
            "统计": "COUNT(*)",
            "计数": "COUNT(*)",
            "数量": "COUNT(*)",
            "求和": "SUM({column})",
            "总计": "SUM({column})",
            "总和": "SUM({column})",
            "平均": "AVG({column})",
            "平均值": "AVG({column})",
            "最大": "MAX({column})",
            "最大值": "MAX({column})",
            "最小": "MIN({column})",
            "最小值": "MIN({column})"
        }
    
    def analyze_query(self, query: str) -> QueryIntent:
        """分析查询意图"""
        try:
            # 预处理查询
            processed_query = self._preprocess_query(query)
            
            # 识别查询类型
            query_type = self._identify_query_type(processed_query)
            
            # 提取表名
            tables = self._extract_tables(processed_query)
            
            # 提取列名
            columns = self._extract_columns(processed_query)
            
            # 提取条件
            conditions = self._extract_conditions(processed_query)
            
            # 提取聚合
            aggregations = self._extract_aggregations(processed_query)
            
            # 提取排序
            ordering = self._extract_ordering(processed_query)
            
            # 提取分组
            grouping = self._extract_grouping(processed_query)
            
            # 提取限制
            limit = self._extract_limit(processed_query)
            
            # 计算置信度
            confidence = self._calculate_confidence(
                query_type, tables, columns, conditions, aggregations
            )
            
            return QueryIntent(
                query_type=query_type,
                tables=tables,
                columns=columns,
                conditions=conditions,
                aggregations=aggregations,
                ordering=ordering,
                grouping=grouping,
                limit=limit,
                confidence=confidence
            )
            
        except Exception as e:
            logger.error(f"分析查询失败: {str(e)}")
            return QueryIntent(
                query_type=QueryType.SELECT,
                tables=[],
                columns=[],
                conditions=[],
                aggregations=[],
                ordering=None,
                grouping=[],
                limit=None,
                confidence=0.0
            )
    
    def _preprocess_query(self, query: str) -> str:
        """预处理查询"""
        # 转换为小写
        query = query.lower()
        
        # 移除多余空格
        query = re.sub(r'\s+', ' ', query)
        
        # 标准化标点符号
        query = query.replace('，', ',').replace('。', '.').replace('？', '?')
        
        return query.strip()
    
    def _identify_query_type(self, query: str) -> QueryType:
        """识别查询类型"""
        # 检查聚合查询
        if any(re.search(pattern, query) for pattern in self.query_patterns["count"] + 
               self.query_patterns["sum"] + self.query_patterns["avg"] + 
               self.query_patterns["max"] + self.query_patterns["min"]):
            return QueryType.AGGREGATE
        
        # 检查分组查询
        if any(re.search(pattern, query) for pattern in self.query_patterns["group"]):
            return QueryType.AGGREGATE
        
        # 检查连接查询
        if any(re.search(pattern, query) for pattern in self.query_patterns["join"]):
            return QueryType.JOIN
        
        # 检查窗口函数
        if any(keyword in query for keyword in ["排名", "排序", "窗口", "row_number", "rank"]):
            return QueryType.WINDOW
        
        # 检查复杂查询
        if len(re.findall(r'\b(和|与|或者|或者|包含|不包含)\b', query)) > 1:
            return QueryType.COMPLEX
        
        # 默认为SELECT查询
        return QueryType.SELECT
    
    def _extract_tables(self, query: str) -> List[str]:
        """提取表名"""
        tables = []
        
        # 从别名中提取表名
        for alias, table_name in self.table_aliases.items():
            if alias in query:
                tables.append(table_name)
        
        # 从查询中直接提取表名
        table_patterns = [
            r'(\w+)\s*表',
            r'从\s*(\w+)',
            r'查询\s*(\w+)',
            r'显示\s*(\w+)'
        ]
        
        for pattern in table_patterns:
            matches = re.findall(pattern, query)
            tables.extend(matches)
        
        return list(set(tables))
    
    def _extract_columns(self, query: str) -> List[str]:
        """提取列名"""
        columns = []
        
        # 从别名中提取列名
        for alias, column_name in self.column_aliases.items():
            if alias in query:
                columns.append(column_name)
        
        # 从查询中直接提取列名
        column_patterns = [
            r'(\w+)\s*字段',
            r'(\w+)\s*列',
            r'(\w+)\s*信息'
        ]
        
        for pattern in column_patterns:
            matches = re.findall(pattern, query)
            columns.extend(matches)
        
        return list(set(columns))
    
    def _extract_conditions(self, query: str) -> List[Dict[str, Any]]:
        """提取条件"""
        conditions = []
        
        for pattern, sql_pattern in self.condition_patterns.items():
            matches = re.finditer(pattern, query)
            for match in matches:
                condition = {
                    "pattern": pattern,
                    "sql_pattern": sql_pattern,
                    "match": match.group(),
                    "groups": match.groups()
                }
                conditions.append(condition)
        
        return conditions
    
    def _extract_aggregations(self, query: str) -> List[Dict[str, Any]]:
        """提取聚合"""
        aggregations = []
        
        for pattern, sql_pattern in self.aggregation_patterns.items():
            if re.search(pattern, query):
                aggregation = {
                    "pattern": pattern,
                    "sql_pattern": sql_pattern,
                    "type": pattern
                }
                aggregations.append(aggregation)
        
        return aggregations
    
    def _extract_ordering(self, query: str) -> Optional[Dict[str, str]]:
        """提取排序"""
        if any(re.search(pattern, query) for pattern in self.query_patterns["order"]):
            # 检查降序
            if "降序" in query or "从大到小" in query or "最多" in query:
                return {"direction": "DESC"}
            # 检查升序
            elif "升序" in query or "从小到大" in query or "最少" in query:
                return {"direction": "ASC"}
            # 默认降序
            else:
                return {"direction": "DESC"}
        
        return None
    
    def _extract_grouping(self, query: str) -> List[str]:
        """提取分组"""
        grouping = []
        
        if any(re.search(pattern, query) for pattern in self.query_patterns["group"]):
            # 提取分组字段
            group_patterns = [
                r'按\s*(\w+)\s*分组',
                r'按\s*(\w+)\s*统计',
                r'每个\s*(\w+)',
                r'各组\s*(\w+)'
            ]
            
            for pattern in group_patterns:
                matches = re.findall(pattern, query)
                grouping.extend(matches)
        
        return list(set(grouping))
    
    def _extract_limit(self, query: str) -> Optional[int]:
        """提取限制"""
        limit_patterns = [
            r'前\s*(\d+)\s*个',
            r'前\s*(\d+)\s*条',
            r'最多\s*(\d+)\s*个',
            r'最多\s*(\d+)\s*条',
            r'限制\s*(\d+)\s*个',
            r'限制\s*(\d+)\s*条'
        ]
        
        for pattern in limit_patterns:
            match = re.search(pattern, query)
            if match:
                return int(match.group(1))
        
        return None
    
    def _calculate_confidence(self, query_type: QueryType, tables: List[str], 
                           columns: List[str], conditions: List[Dict[str, Any]], 
                           aggregations: List[Dict[str, Any]]) -> float:
        """计算置信度"""
        confidence = 0.0
        
        # 基础置信度
        confidence += 0.3
        
        # 表名识别
        if tables:
            confidence += 0.2
        
        # 列名识别
        if columns:
            confidence += 0.1
        
        # 条件识别
        if conditions:
            confidence += 0.2
        
        # 聚合识别
        if aggregations:
            confidence += 0.1
        
        # 查询类型识别
        if query_type != QueryType.SELECT:
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def enhance_query(self, query: str, schema_info: Dict[str, Any] = None) -> str:
        """增强查询"""
        try:
            # 分析查询意图
            intent = self.analyze_query(query)
            
            # 构建增强查询
            enhanced_parts = []
            
            # 添加查询类型信息
            enhanced_parts.append(f"查询类型: {intent.query_type.value}")
            
            # 添加表信息
            if intent.tables:
                enhanced_parts.append(f"涉及表: {', '.join(intent.tables)}")
            
            # 添加列信息
            if intent.columns:
                enhanced_parts.append(f"涉及列: {', '.join(intent.columns)}")
            
            # 添加条件信息
            if intent.conditions:
                enhanced_parts.append(f"查询条件: {len(intent.conditions)}个")
            
            # 添加聚合信息
            if intent.aggregations:
                enhanced_parts.append(f"聚合操作: {len(intent.aggregations)}个")
            
            # 添加排序信息
            if intent.ordering:
                enhanced_parts.append(f"排序: {intent.ordering['direction']}")
            
            # 添加分组信息
            if intent.grouping:
                enhanced_parts.append(f"分组: {', '.join(intent.grouping)}")
            
            # 添加限制信息
            if intent.limit:
                enhanced_parts.append(f"限制: {intent.limit}条")
            
            # 添加置信度
            enhanced_parts.append(f"置信度: {intent.confidence:.2f}")
            
            # 添加模式信息
            if schema_info:
                enhanced_parts.append(f"数据库模式: {len(schema_info)}个表")
            
            # 构建增强查询
            enhanced_query = f"{query}\n\n上下文信息:\n" + "\n".join(enhanced_parts)
            
            return enhanced_query
            
        except Exception as e:
            logger.error(f"增强查询失败: {str(e)}")
            return query
    
    def get_query_suggestions(self, query: str, schema_info: Dict[str, Any] = None) -> List[str]:
        """获取查询建议"""
        try:
            suggestions = []
            intent = self.analyze_query(query)
            
            # 基于查询类型提供建议
            if intent.query_type == QueryType.SELECT:
                if not intent.tables:
                    suggestions.append("请指定要查询的表名")
                if not intent.columns:
                    suggestions.append("请指定要查询的列名")
            
            elif intent.query_type == QueryType.AGGREGATE:
                if not intent.aggregations:
                    suggestions.append("请指定聚合操作（如统计、求和、平均等）")
                if not intent.grouping:
                    suggestions.append("请指定分组字段")
            
            elif intent.query_type == QueryType.JOIN:
                if len(intent.tables) < 2:
                    suggestions.append("连接查询需要至少两个表")
                suggestions.append("请指定连接条件")
            
            # 基于模式信息提供建议
            if schema_info:
                available_tables = list(schema_info.keys())
                if intent.tables:
                    for table in intent.tables:
                        if table not in available_tables:
                            suggestions.append(f"表 '{table}' 不存在，可用表: {', '.join(available_tables)}")
                
                # 提供列建议
                if intent.tables and intent.tables[0] in schema_info:
                    table_columns = [col["name"] for col in schema_info[intent.tables[0]]["columns"]]
                    if intent.columns:
                        for col in intent.columns:
                            if col not in table_columns:
                                suggestions.append(f"列 '{col}' 不存在，可用列: {', '.join(table_columns)}")
            
            return suggestions
            
        except Exception as e:
            logger.error(f"获取查询建议失败: {str(e)}")
            return []
