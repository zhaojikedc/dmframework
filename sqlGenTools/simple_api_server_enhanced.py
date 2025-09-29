#!/usr/bin/env python3
"""
简化增强版API服务器
避免复杂依赖，直接使用核心功能
"""
import sys
import os
from pathlib import Path
import json
import logging
from typing import Dict, List, Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 导入向量增强客户端
try:
    from vector_enhanced_client import VectorEnhancedAIClient
    VECTOR_CLIENT_AVAILABLE = True
except ImportError:
    VECTOR_CLIENT_AVAILABLE = False

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建FastAPI应用
app = FastAPI(
    title="sqlGenTools Enhanced API",
    description="基于向量搜索的增强版SQL生成API",
    version="2.0.0"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局客户端实例
client = None

def get_client():
    """获取客户端实例"""
    global client
    if client is None and VECTOR_CLIENT_AVAILABLE:
        try:
            client = VectorEnhancedAIClient()
            logger.info("✅ VectorEnhancedAIClient 初始化成功")
        except Exception as e:
            logger.warning(f"⚠️ VectorEnhancedAIClient 初始化失败: {str(e)}")
            logger.info("💡 API服务仍可启动，但需要配置AI模型密钥才能生成SQL")
            client = None
    return client

def check_api_keys():
    """检查是否有可用的API密钥"""
    api_keys = {
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY"),
        "DEEPSEEK_API_KEY": os.getenv("DEEPSEEK_API_KEY"), 
        "CLAUDE_API_KEY": os.getenv("CLAUDE_API_KEY"),
        "QWEN_API_KEY": os.getenv("QWEN_API_KEY"),
        "ZHIPU_API_KEY": os.getenv("ZHIPU_API_KEY"),
        "MOONSHOT_API_KEY": os.getenv("MOONSHOT_API_KEY")
    }
    
    available_keys = {k: v for k, v in api_keys.items() if v and v != "your_api_key_here"}
    return available_keys

# Pydantic模型
class SQLRequest(BaseModel):
    question: str
    context: Optional[str] = None
    sql_dialect: Optional[str] = "hive"
    model_provider: Optional[str] = "deepseek"

class SQLResponse(BaseModel):
    success: bool
    question: str
    sql: Optional[str] = None
    original_sql: Optional[str] = None
    fixed_sql: Optional[str] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class BatchSQLRequest(BaseModel):
    questions: List[str]
    model_provider: Optional[str] = "deepseek"
    sql_dialect: Optional[str] = "hive"

class BatchSQLResponse(BaseModel):
    total_questions: int
    successful: int
    failed: int
    results: List[Dict[str, Any]]

class ValidationRequest(BaseModel):
    sql: str

class ValidationResponse(BaseModel):
    sql: str
    is_valid: bool
    validation_error: Optional[str] = None

class FeedbackRequest(BaseModel):
    question: str
    sql: str
    feedback_type: str = "correct"
    corrected_sql: Optional[str] = None
    execution_result: Optional[str] = None
    session_id: Optional[str] = None

# API路由
@app.on_event("startup")
async def startup_event():
    """启动事件"""
    logger.info("🚀 正在初始化增强版API服务器...")
    if VECTOR_CLIENT_AVAILABLE:
        get_client()
        logger.info("✅ 增强版API服务器初始化完成")
    else:
        logger.warning("⚠️  VectorEnhancedAIClient不可用，部分功能受限")

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "sqlGenTools Enhanced API",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health",
        "features": [
            "SQL生成", "批量处理", "语法验证", 
            "用户反馈", "模型切换", "向量搜索"
        ]
    }

@app.get("/health")
async def health_check():
    """健康检查"""
    try:
        client = get_client()
        available_keys = check_api_keys()
        status = "healthy" if client else "limited"
        
        return {
            "status": status,
            "service": "sqlGenTools Enhanced API",
            "version": "2.0.0",
            "vector_client_available": VECTOR_CLIENT_AVAILABLE,
            "client_initialized": client is not None,
            "available_providers": client.get_available_providers() if client else [],
            "api_keys_configured": len(available_keys) > 0,
            "configured_providers": list(available_keys.keys()),
            "message": "API服务正常运行" if available_keys else "API服务已启动，但需要配置AI模型密钥才能生成SQL"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "service": "sqlGenTools Enhanced API",
            "version": "2.0.0"
        }

@app.get("/api-status")
async def get_api_status():
    """获取API状态信息"""
    try:
        import psutil
        from datetime import datetime
        
        client = get_client()
        
        status = {
            "api_version": "2.0.0",
            "service_name": "sqlGenTools Enhanced API",
            "startup_time": datetime.now().isoformat(),
            "vector_client_status": {
                "available": VECTOR_CLIENT_AVAILABLE,
                "initialized": client is not None,
                "providers": client.get_available_providers() if client else []
            },
            "system_info": {
                "cpu_count": psutil.cpu_count(),
                "memory_total": psutil.virtual_memory().total,
                "memory_available": psutil.virtual_memory().available,
                "disk_usage": psutil.disk_usage('.').percent
            },
            "config": {
                "host": os.getenv("API_HOST", "0.0.0.0"),
                "port": int(os.getenv("API_PORT", "8000")),
                "debug": os.getenv("DEBUG", "False").lower() == "true"
            }
        }
        return status
        
    except ImportError:
        # 如果psutil不可用，返回基础信息
        client = get_client()
        return {
            "api_version": "2.0.0",
            "service_name": "sqlGenTools Enhanced API",
            "vector_client_status": {
                "available": VECTOR_CLIENT_AVAILABLE,
                "initialized": client is not None,
                "providers": client.get_available_providers() if client else []
            },
            "config": {
                "host": os.getenv("API_HOST", "0.0.0.0"),
                "port": int(os.getenv("API_PORT", "8000"))
            }
        }
    except Exception as e:
        logger.error(f"获取API状态失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate-sql", response_model=SQLResponse)
async def generate_sql(request: SQLRequest):
    """生成SQL查询"""
    try:
        # 检查API密钥配置
        available_keys = check_api_keys()
        if not available_keys:
            return SQLResponse(
                success=False,
                question=request.question,
                error="未配置AI模型API密钥。请在.env文件中配置至少一个AI模型的API密钥（OPENAI_API_KEY、DEEPSEEK_API_KEY等）"
            )
        
        client = get_client()
        if not client:
            return SQLResponse(
                success=False,
                question=request.question,
                error="向量增强客户端不可用，请检查环境配置"
            )
        
        result = client.generate_sql(
            question=request.question,
            provider=request.model_provider,
            sql_dialect=request.sql_dialect
        )
        
        if result.get("success"):
            return SQLResponse(
                success=True,
                question=request.question,
                sql=result.get("sql"),
                original_sql=result.get("original_sql"),
                fixed_sql=result.get("fixed_sql"),
                metadata={
                    "provider": request.model_provider,
                    "sql_dialect": request.sql_dialect,
                    "sql_fixes": result.get("sql_fixes", []),
                    "partition_optimization": result.get("partition_optimization", []),
                    "vector_context": result.get("vector_context", "")
                }
            )
        else:
            return SQLResponse(
                success=False,
                question=request.question,
                error=result.get("error", "未知错误")
            )
            
    except Exception as e:
        logger.error(f"生成SQL失败: {str(e)}")
        return SQLResponse(
            success=False,
            question=request.question,
            error=str(e)
        )

@app.post("/batch-generate-sql", response_model=BatchSQLResponse)
async def batch_generate_sql(request: BatchSQLRequest):
    """批量生成SQL查询"""
    try:
        client = get_client()
        if not client:
            raise HTTPException(status_code=503, detail="向量增强客户端不可用")
        
        results = []
        successful = 0
        failed = 0
        
        for question in request.questions:
            try:
                result = client.generate_sql(
                    question=question,
                    provider=request.model_provider,
                    sql_dialect=request.sql_dialect
                )
                
                if result.get("success"):
                    successful += 1
                    results.append({
                        "question": question,
                        "success": True,
                        "sql": result.get("sql"),
                        "metadata": {
                            "provider": request.model_provider,
                            "sql_fixes": result.get("sql_fixes", [])
                        }
                    })
                else:
                    failed += 1
                    results.append({
                        "question": question,
                        "success": False,
                        "error": result.get("error", "未知错误")
                    })
                    
            except Exception as e:
                failed += 1
                results.append({
                    "question": question,
                    "success": False,
                    "error": str(e)
                })
        
        return BatchSQLResponse(
            total_questions=len(request.questions),
            successful=successful,
            failed=failed,
            results=results
        )
        
    except Exception as e:
        logger.error(f"批量生成SQL失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/validate-sql", response_model=ValidationResponse)
async def validate_sql(request: ValidationRequest):
    """验证SQL语法"""
    try:
        # 简单的SQL语法验证
        sql = request.sql.strip()
        
        # 基础验证规则
        if not sql:
            return ValidationResponse(
                sql=sql,
                is_valid=False,
                validation_error="SQL语句不能为空"
            )
        
        # 检查SQL关键词
        sql_upper = sql.upper()
        valid_keywords = ["SELECT", "INSERT", "UPDATE", "DELETE", "CREATE", "DROP", "ALTER"]
        
        has_valid_keyword = any(keyword in sql_upper for keyword in valid_keywords)
        if not has_valid_keyword:
            return ValidationResponse(
                sql=sql,
                is_valid=False,
                validation_error="SQL语句必须包含有效的SQL关键词"
            )
        
        # 检查基本语法结构
        if sql_upper.startswith("SELECT") and "FROM" not in sql_upper:
            return ValidationResponse(
                sql=sql,
                is_valid=False,
                validation_error="SELECT语句缺少FROM子句"
            )
        
        return ValidationResponse(
            sql=sql,
            is_valid=True,
            validation_error=None
        )
        
    except Exception as e:
        logger.error(f"验证SQL失败: {str(e)}")
        return ValidationResponse(
            sql=request.sql,
            is_valid=False,
            validation_error=str(e)
        )

@app.get("/model-info")
async def get_model_info():
    """获取模型信息"""
    try:
        client = get_client()
        if not client:
            return {
                "error": "向量增强客户端不可用",
                "available_providers": [],
                "current_provider": None
            }
        
        return {
            "available_providers": client.get_available_providers(),
            "current_provider": "deepseek",  # 默认提供商
            "supported_dialects": ["standard", "spark", "hive"],
            "features": [
                "自然语言到SQL转换",
                "向量搜索增强",
                "SQL兼容性修复",
                "分区条件优化",
                "批量处理支持"
            ]
        }
    except Exception as e:
        logger.error(f"获取模型信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/available-models")
async def get_available_models():
    """获取所有可用模型"""
    try:
        client = get_client()
        if not client:
            return {
                "available_models": {},
                "error": "向量增强客户端不可用"
            }
        
        available_providers = client.get_available_providers()
        available_models = {}
        
        # 根据提供商返回可用模型
        model_mapping = {
            "openai": ["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"],
            "deepseek": ["deepseek-coder", "deepseek-chat"],
            "claude": ["claude-3-sonnet", "claude-3-opus"],
            "qwen": ["qwen-turbo", "qwen-plus", "qwen-max"],
            "zhipu": ["glm-4", "glm-3-turbo"],
            "moonshot": ["moonshot-v1-8k", "moonshot-v1-32k"]
        }
        
        for provider in available_providers:
            available_models[provider] = model_mapping.get(provider, [f"{provider}-default"])
        
        return {
            "available_models": available_models,
            "current_provider": "deepseek",
            "current_model": "deepseek-coder"
        }
        
    except Exception as e:
        logger.error(f"获取可用模型失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sql-dialects")
async def get_supported_dialects():
    """获取支持的SQL方言列表"""
    try:
        return {
            "supported_dialects": ["standard", "spark", "hive"],
            "current_dialect": "standard",
            "dialect_info": {
                "standard": "标准SQL (ANSI SQL)",
                "spark": "SparkSQL (Apache Spark)",
                "hive": "Hive SQL (Apache Hive)"
            }
        }
    except Exception as e:
        logger.error(f"获取SQL方言信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/switch-model")
async def switch_model(provider: str, model_name: str = None):
    """切换模型"""
    try:
        client = get_client()
        if not client:
            raise HTTPException(status_code=503, detail="向量增强客户端不可用")
        
        available_providers = client.get_available_providers()
        if provider not in available_providers:
            raise HTTPException(status_code=400, detail=f"模型提供商 {provider} 不可用")
        
        return {
            "message": f"已切换到模型: {provider}" + (f" - {model_name}" if model_name else ""),
            "current_provider": provider,
            "current_model": model_name or f"{provider}-default"
        }
        
    except Exception as e:
        logger.error(f"切换模型失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/set-sql-dialect")
async def set_sql_dialect(dialect: str):
    """设置SQL方言"""
    try:
        supported_dialects = ["standard", "spark", "hive"]
        if dialect not in supported_dialects:
            raise HTTPException(status_code=400, detail=f"不支持的SQL方言: {dialect}")
        
        return {
            "message": f"SQL方言已设置为: {dialect}",
            "current_dialect": dialect,
            "dialect_info": {
                "standard": "标准SQL (ANSI SQL)",
                "spark": "SparkSQL (Apache Spark)",
                "hive": "Hive SQL (Apache Hive)"
            }[dialect]
        }
        
    except Exception as e:
        logger.error(f"设置SQL方言失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/database-schema")
async def get_database_schema():
    """获取数据库模式"""
    try:
        client = get_client()
        if not client:
            return {"error": "向量增强客户端不可用"}
        
        schema = client.get_database_schema()
        return {
            "success": True,
            "schema": schema
        }
    except Exception as e:
        logger.error(f"获取数据库模式失败: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/add-user-feedback")
async def add_user_feedback(request: FeedbackRequest):
    """添加用户反馈"""
    try:
        from datetime import datetime
        # 简化的反馈记录
        feedback_log = {
            "timestamp": str(datetime.now()),
            "question": request.question,
            "sql": request.sql,
            "feedback_type": request.feedback_type,
            "corrected_sql": request.corrected_sql,
            "execution_result": request.execution_result,
            "session_id": request.session_id
        }
        
        # 记录到文件
        log_file = "feedback_log.txt"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(feedback_log, ensure_ascii=False) + "\n")
        
        return {
            "success": True,
            "message": "反馈已记录",
            "feedback_type": request.feedback_type
        }
        
    except Exception as e:
        logger.error(f"添加用户反馈失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/feedback-stats")
async def get_feedback_stats():
    """获取反馈统计信息"""
    try:
        log_file = "feedback_log.txt"
        if not os.path.exists(log_file):
            return {
                "total_feedback": 0,
                "feedback_types": {},
                "message": "暂无反馈记录"
            }
        
        feedback_count = 0
        feedback_types = {}
        
        with open(log_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        feedback = json.loads(line.strip())
                        feedback_count += 1
                        feedback_type = feedback.get("feedback_type", "unknown")
                        feedback_types[feedback_type] = feedback_types.get(feedback_type, 0) + 1
                    except:
                        continue
        
        return {
            "total_feedback": feedback_count,
            "feedback_types": feedback_types,
            "log_file": log_file
        }
        
    except Exception as e:
        logger.error(f"获取反馈统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/knowledge-stats")
async def get_knowledge_stats():
    """获取知识库统计信息"""
    try:
        client = get_client()
        if not client:
            return {
                "error": "向量增强客户端不可用",
                "collections": {},
                "total_documents": 0
            }
        
        # 获取ChromaDB集合信息
        stats = {
            "collections": {},
            "total_documents": 0,
            "vector_client_status": "available"
        }
        
        try:
            for name, collection in client.collections.items():
                try:
                    count = collection.count()
                    stats["collections"][name] = count
                    stats["total_documents"] += count
                except:
                    stats["collections"][name] = "无法访问"
        except:
            stats["collections"] = {"error": "无法访问ChromaDB"}
        
        return stats
        
    except Exception as e:
        logger.error(f"获取知识库统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

def main():
    """主函数"""
    print("🚀 启动sqlGenTools增强版API服务器...")
    print("📍 访问地址: http://localhost:8000")
    print("📖 API文档: http://localhost:8000/docs")
    print("🔍 健康检查: http://localhost:8000/health")
    print("=" * 60)
    
    # 获取配置
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    debug = os.getenv("DEBUG", "False").lower() == "true"
    
    # 启动服务
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info" if not debug else "debug",
        reload=debug
    )

if __name__ == "__main__":
    main()
