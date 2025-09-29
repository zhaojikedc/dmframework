"""
Dify插件接口
支持与Dify工作流集成
"""
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import requests
from dataclasses import dataclass, asdict

from ..core.vanna_sql_generator import VannaSQLGenerator
from ..core.knowledge_base_manager import KnowledgeBaseManager

logger = logging.getLogger(__name__)

@dataclass
class DifyRequest:
    """Dify请求数据结构"""
    user_id: str
    query: str
    context: Optional[Dict[str, Any]] = None
    sql_dialect: str = "standard"
    session_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class DifyResponse:
    """Dify响应数据结构"""
    success: bool
    sql: Optional[str] = None
    explanation: Optional[str] = None
    execution_result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    session_id: Optional[str] = None

class DifyPlugin:
    """Dify插件主类"""
    
    def __init__(self, 
                 vanna_generator: VannaSQLGenerator = None,
                 knowledge_manager: KnowledgeBaseManager = None,
                 dify_config: Dict[str, Any] = None):
        self.vanna_generator = vanna_generator or VannaSQLGenerator()
        self.knowledge_manager = knowledge_manager or KnowledgeBaseManager()
        self.dify_config = dify_config or {}
        self.session_cache = {}
    
    def process_request(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理Dify请求"""
        try:
            # 解析请求
            request = self._parse_request(request_data)
            
            # 验证请求
            if not self._validate_request(request):
                return self._create_error_response("Invalid request data")
            
            # 处理请求
            response = self._process_sql_generation(request)
            
            # 缓存会话信息
            if request.session_id:
                self._cache_session(request.session_id, request, response)
            
            return asdict(response)
            
        except Exception as e:
            logger.error(f"处理Dify请求失败: {str(e)}")
            return self._create_error_response(str(e))
    
    def _parse_request(self, request_data: Dict[str, Any]) -> DifyRequest:
        """解析Dify请求"""
        return DifyRequest(
            user_id=request_data.get("user_id", "anonymous"),
            query=request_data.get("query", ""),
            context=request_data.get("context"),
            sql_dialect=request_data.get("sql_dialect", "standard"),
            session_id=request_data.get("session_id"),
            metadata=request_data.get("metadata")
        )
    
    def _validate_request(self, request: DifyRequest) -> bool:
        """验证请求"""
        if not request.query or not request.query.strip():
            return False
        
        if request.sql_dialect not in ["standard", "spark", "hive"]:
            return False
        
        return True
    
    def _process_sql_generation(self, request: DifyRequest) -> DifyResponse:
        """处理SQL生成"""
        try:
            # 设置SQL方言
            self.vanna_generator.set_sql_dialect(request.sql_dialect)
            
            # 构建上下文
            context = self._build_context(request)
            
            # 生成SQL
            result = self.vanna_generator.generate_sql(request.query, context)
            
            if result.get("error"):
                return DifyResponse(
                    success=False,
                    error=result["error"],
                    session_id=request.session_id
                )
            
            # 生成解释
            explanation = self._generate_explanation(result, request)
            
            # 执行SQL（如果配置允许）
            execution_result = None
            if self.dify_config.get("auto_execute", False):
                execution_result = self._execute_sql_safely(result["sql"])
            
            # 构建元数据
            metadata = {
                "sql_dialect": request.sql_dialect,
                "is_valid": result.get("is_valid", False),
                "validation_error": result.get("validation_error"),
                "generation_time": datetime.now().isoformat(),
                "relevant_knowledge_count": len(result.get("relevant_knowledge", []))
            }
            
            return DifyResponse(
                success=True,
                sql=result["sql"],
                explanation=explanation,
                execution_result=execution_result,
                metadata=metadata,
                session_id=request.session_id
            )
            
        except Exception as e:
            logger.error(f"SQL生成失败: {str(e)}")
            return DifyResponse(
                success=False,
                error=f"SQL generation failed: {str(e)}",
                session_id=request.session_id
            )
    
    def _build_context(self, request: DifyRequest) -> str:
        """构建上下文信息"""
        context_parts = []
        
        # 添加用户上下文
        if request.context:
            context_parts.append(f"用户上下文: {json.dumps(request.context, ensure_ascii=False)}")
        
        # 添加会话历史
        if request.session_id and request.session_id in self.session_cache:
            session_history = self.session_cache[request.session_id]
            if session_history:
                context_parts.append("会话历史:")
                for hist in session_history[-3:]:  # 最近3条
                    context_parts.append(f"- {hist['query']} -> {hist['sql']}")
        
        # 添加相关知识
        relevant_knowledge = self.knowledge_manager.search_relevant_knowledge(
            request.query, n_results=3
        )
        if relevant_knowledge:
            context_parts.append("相关知识:")
            for knowledge in relevant_knowledge:
                context_parts.append(f"- {knowledge['document']}")
        
        return "\n".join(context_parts) if context_parts else None
    
    def _generate_explanation(self, result: Dict[str, Any], request: DifyRequest) -> str:
        """生成SQL解释"""
        explanations = []
        
        # 基础解释
        explanations.append(f"根据您的问题「{request.query}」，生成了以下SQL查询：")
        explanations.append(f"```sql\n{result['sql']}\n```")
        
        # 方言说明
        dialect_info = {
            "standard": "标准SQL语法",
            "spark": "SparkSQL语法，支持大数据处理",
            "hive": "Hive SQL语法，支持数据仓库查询"
        }
        explanations.append(f"使用{dialect_info.get(request.sql_dialect, '标准')}生成。")
        
        # 验证结果
        if result.get("is_valid"):
            explanations.append("✅ SQL语法验证通过")
        else:
            explanations.append(f"❌ SQL语法验证失败: {result.get('validation_error', '未知错误')}")
        
        # 相关知识
        if result.get("relevant_knowledge"):
            explanations.append("\n📚 参考了以下相关知识:")
            for knowledge in result["relevant_knowledge"][:2]:
                explanations.append(f"- {knowledge['document'][:100]}...")
        
        return "\n".join(explanations)
    
    def _execute_sql_safely(self, sql: str) -> Optional[Dict[str, Any]]:
        """安全执行SQL"""
        try:
            # 只执行SELECT语句
            if not sql.strip().upper().startswith('SELECT'):
                return {"error": "Only SELECT statements are allowed for auto-execution"}
            
            # 添加LIMIT限制
            if 'LIMIT' not in sql.upper():
                sql = f"{sql.rstrip(';')} LIMIT 10"
            
            result = self.vanna_generator.execute_sql(sql)
            return result
            
        except Exception as e:
            return {"error": f"Execution failed: {str(e)}"}
    
    def _cache_session(self, session_id: str, request: DifyRequest, response: DifyResponse):
        """缓存会话信息"""
        if session_id not in self.session_cache:
            self.session_cache[session_id] = []
        
        self.session_cache[session_id].append({
            "timestamp": datetime.now().isoformat(),
            "query": request.query,
            "sql": response.sql,
            "success": response.success
        })
        
        # 限制会话历史长度
        if len(self.session_cache[session_id]) > 10:
            self.session_cache[session_id] = self.session_cache[session_id][-10:]
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """创建错误响应"""
        return {
            "success": False,
            "error": error_message,
            "metadata": {
                "error_time": datetime.now().isoformat()
            }
        }
    
    def get_session_history(self, session_id: str) -> List[Dict[str, Any]]:
        """获取会话历史"""
        return self.session_cache.get(session_id, [])
    
    def clear_session(self, session_id: str) -> bool:
        """清除会话历史"""
        if session_id in self.session_cache:
            del self.session_cache[session_id]
            return True
        return False
    
    def get_plugin_info(self) -> Dict[str, Any]:
        """获取插件信息"""
        return {
            "name": "Vanna SQL Generator Plugin",
            "version": "1.0.0",
            "description": "基于Vanna的智能SQL生成插件",
            "supported_dialects": ["standard", "spark", "hive"],
            "features": [
                "自然语言转SQL",
                "多SQL方言支持",
                "智能上下文理解",
                "会话历史管理",
                "知识库集成"
            ],
            "config": self.dify_config
        }

class DifyWebhookHandler:
    """Dify Webhook处理器"""
    
    def __init__(self, plugin: DifyPlugin):
        self.plugin = plugin
    
    def handle_webhook(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理Dify Webhook请求"""
        try:
            # 验证请求签名（如果需要）
            if not self._verify_request(request_data):
                return {"error": "Invalid request signature"}
            
            # 处理请求
            response = self.plugin.process_request(request_data)
            
            # 记录日志
            logger.info(f"Dify webhook processed: {request_data.get('user_id', 'unknown')}")
            
            return response
            
        except Exception as e:
            logger.error(f"Dify webhook处理失败: {str(e)}")
            return {"error": "Internal server error"}
    
    def _verify_request(self, request_data: Dict[str, Any]) -> bool:
        """验证请求（可扩展签名验证）"""
        # 这里可以添加签名验证逻辑
        return True

# Dify工作流节点定义
DIFY_NODE_DEFINITION = {
    "name": "vanna_sql_generator",
    "display_name": "Vanna SQL生成器",
    "description": "将自然语言转换为SQL查询",
    "category": "AI工具",
    "inputs": [
        {
            "name": "query",
            "display_name": "自然语言查询",
            "type": "text",
            "required": True,
            "description": "用自然语言描述您想要的查询"
        },
        {
            "name": "sql_dialect",
            "display_name": "SQL方言",
            "type": "select",
            "options": [
                {"value": "standard", "label": "标准SQL"},
                {"value": "spark", "label": "SparkSQL"},
                {"value": "hive", "label": "Hive SQL"}
            ],
            "default": "standard",
            "description": "选择要生成的SQL方言"
        },
        {
            "name": "context",
            "display_name": "上下文信息",
            "type": "text",
            "required": False,
            "description": "提供额外的上下文信息"
        },
        {
            "name": "session_id",
            "display_name": "会话ID",
            "type": "text",
            "required": False,
            "description": "用于维护会话历史"
        }
    ],
    "outputs": [
        {
            "name": "sql",
            "display_name": "生成的SQL",
            "type": "text",
            "description": "根据自然语言生成的SQL查询"
        },
        {
            "name": "explanation",
            "display_name": "SQL解释",
            "type": "text",
            "description": "对生成SQL的详细解释"
        },
        {
            "name": "is_valid",
            "display_name": "SQL有效性",
            "type": "boolean",
            "description": "SQL语法是否有效"
        },
        {
            "name": "execution_result",
            "display_name": "执行结果",
            "type": "object",
            "description": "SQL执行结果（如果启用自动执行）"
        }
    ],
    "config": {
        "auto_execute": {
            "type": "boolean",
            "default": False,
            "description": "是否自动执行生成的SQL"
        },
        "max_results": {
            "type": "number",
            "default": 10,
            "description": "自动执行时的最大结果数"
        }
    }
}

def create_dify_plugin(config: Dict[str, Any] = None) -> DifyPlugin:
    """创建Dify插件实例"""
    return DifyPlugin(dify_config=config)

def create_webhook_handler(plugin: DifyPlugin = None) -> DifyWebhookHandler:
    """创建Webhook处理器"""
    if plugin is None:
        plugin = create_dify_plugin()
    return DifyWebhookHandler(plugin)
