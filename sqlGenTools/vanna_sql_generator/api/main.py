"""
FastAPI主应用
提供RESTful API服务
"""
import logging
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from vanna_sql_generator.core.vanna_sql_generator import VannaSQLGenerator
from vanna_sql_generator.config import config

# 配置日志
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL))
logger = logging.getLogger(__name__)

# 创建FastAPI应用
app = FastAPI(
    title=config.APP_NAME,
    version=config.APP_VERSION,
    description="基于Vanna和向量数据库的SQL生成工具"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局SQL生成器实例
sql_generator = None

def get_sql_generator() -> VannaSQLGenerator:
    """获取SQL生成器实例"""
    global sql_generator
    if sql_generator is None:
        try:
            sql_generator = VannaSQLGenerator()
        except Exception as e:
            logger.error(f"初始化SQL生成器失败: {str(e)}")
            raise HTTPException(status_code=500, detail=f"初始化失败: {str(e)}")
    return sql_generator

# Pydantic模型
class SQLRequest(BaseModel):
    question: str
    context: Optional[str] = None
    sql_dialect: Optional[str] = "standard"
    model_provider: Optional[str] = None
    model_name: Optional[str] = None

class SQLResponse(BaseModel):
    question: str
    sql: str
    context: Optional[str] = None
    is_valid: bool
    validation_error: Optional[str] = None
    preview_result: Optional[Dict[str, Any]] = None
    execution_error: Optional[str] = None
    relevant_knowledge: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None

class TrainingDataRequest(BaseModel):
    training_data: List[Dict[str, str]]

class SchemaInfoRequest(BaseModel):
    schema_info: Dict[str, Any]

class ExecuteSQLRequest(BaseModel):
    sql: str

class ExecuteSQLResponse(BaseModel):
    columns: Optional[List[str]] = None
    data: Optional[List[Dict[str, Any]]] = None
    row_count: Optional[int] = None
    success: bool
    error: Optional[str] = None

# API路由
@app.get("/")
async def root():
    """根路径"""
    return {
        "message": f"欢迎使用{config.APP_NAME}",
        "version": config.APP_VERSION,
        "status": "running"
    }

@app.get("/health")
async def health_check():
    """健康检查"""
    try:
        generator = get_sql_generator()
        model_info = generator.get_model_info()
        return {
            "status": "healthy",
            "model_info": model_info
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }

@app.post("/generate-sql", response_model=SQLResponse)
async def generate_sql(request: SQLRequest, generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """生成SQL查询"""
    try:
        # 切换模型（如果指定）
        if request.model_provider:
            generator.switch_model(request.model_provider, request.model_name)
        
        # 设置SQL方言
        if request.sql_dialect:
            generator.set_sql_dialect(request.sql_dialect)
        
        result = generator.generate_sql(request.question, request.context)
        return SQLResponse(**result)
    except Exception as e:
        logger.error(f"生成SQL失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/execute-sql", response_model=ExecuteSQLResponse)
async def execute_sql(request: ExecuteSQLRequest, generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """执行SQL查询"""
    try:
        result = generator.execute_sql(request.sql)
        return ExecuteSQLResponse(**result)
    except Exception as e:
        logger.error(f"执行SQL失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/add-training-data")
async def add_training_data(request: TrainingDataRequest, generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """添加训练数据"""
    try:
        success = generator.add_training_data(request.training_data)
        if success:
            return {"message": "训练数据添加成功", "count": len(request.training_data)}
        else:
            raise HTTPException(status_code=500, detail="添加训练数据失败")
    except Exception as e:
        logger.error(f"添加训练数据失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/add-schema")
async def add_schema(request: SchemaInfoRequest, generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """添加数据库模式信息"""
    try:
        success = generator.add_database_schema(request.schema_info)
        if success:
            return {"message": "数据库模式添加成功"}
        else:
            raise HTTPException(status_code=500, detail="添加数据库模式失败")
    except Exception as e:
        logger.error(f"添加数据库模式失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/train-on-database")
async def train_on_database(generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """基于数据库进行训练"""
    try:
        success = generator.train_on_database()
        if success:
            return {"message": "数据库训练完成"}
        else:
            raise HTTPException(status_code=500, detail="数据库训练失败")
    except Exception as e:
        logger.error(f"数据库训练失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/database-schema")
async def get_database_schema(generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """获取数据库模式信息"""
    try:
        schema = generator.get_database_schema()
        return schema
    except Exception as e:
        logger.error(f"获取数据库模式失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/model-info")
async def get_model_info(generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """获取模型信息"""
    try:
        info = generator.get_model_info()
        return info
    except Exception as e:
        logger.error(f"获取模型信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/knowledge-stats")
async def get_knowledge_stats(generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """获取知识库统计信息"""
    try:
        stats = generator.knowledge_manager.get_knowledge_stats()
        return stats
    except Exception as e:
        logger.error(f"获取知识库统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sql-dialects")
async def get_supported_dialects(generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """获取支持的SQL方言列表"""
    try:
        dialects = generator.get_supported_dialects()
        return {
            "supported_dialects": dialects,
            "current_dialect": generator.sql_dialect,
            "dialect_info": generator._get_dialect_info()
        }
    except Exception as e:
        logger.error(f"获取SQL方言信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/set-sql-dialect")
async def set_sql_dialect(dialect: str, generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """设置SQL方言"""
    try:
        generator.set_sql_dialect(dialect)
        return {
            "message": f"SQL方言已设置为: {dialect}",
            "current_dialect": generator.sql_dialect,
            "dialect_info": generator._get_dialect_info()
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"设置SQL方言失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/available-models")
async def get_available_models(generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """获取所有可用模型"""
    try:
        models = generator.get_available_models()
        return {
            "available_models": models,
            "current_provider": generator.provider_enum.value,
            "current_model": generator.model_name
        }
    except Exception as e:
        logger.error(f"获取可用模型失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/switch-model")
async def switch_model(provider: str, model_name: str = None, generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """切换模型"""
    try:
        generator.switch_model(provider, model_name)
        return {
            "message": f"已切换到模型: {provider}" + (f" - {model_name}" if model_name else ""),
            "current_provider": generator.provider_enum.value,
            "current_model": generator.model_name
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"切换模型失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/batch-generate-sql")
async def batch_generate_sql(questions: List[str], generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """批量生成SQL查询"""
    try:
        results = []
        for question in questions:
            try:
                result = generator.generate_sql(question)
                results.append({
                    "question": question,
                    "success": True,
                    "result": result
                })
            except Exception as e:
                results.append({
                    "question": question,
                    "success": False,
                    "error": str(e)
                })
        
        return {
            "total_questions": len(questions),
            "successful": len([r for r in results if r["success"]]),
            "failed": len([r for r in results if not r["success"]]),
            "results": results
        }
    except Exception as e:
        logger.error(f"批量生成SQL失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/add-user-feedback")
async def add_user_feedback(
    question: str, 
    sql: str, 
    feedback_type: str = "correct",
    corrected_sql: str = None,
    execution_result: str = None,
    session_id: str = None,
    generator: VannaSQLGenerator = Depends(get_sql_generator)
):
    """添加用户反馈"""
    try:
        result = generator.add_user_feedback(
            question=question,
            sql=sql,
            feedback_type=feedback_type,
            corrected_sql=corrected_sql,
            execution_result=execution_result,
            session_id=session_id
        )
        return result
    except Exception as e:
        logger.error(f"添加用户反馈失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/feedback-stats")
async def get_feedback_stats(generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """获取反馈统计信息"""
    try:
        stats = generator.get_feedback_stats()
        return stats
    except Exception as e:
        logger.error(f"获取反馈统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/validate-sql")
async def validate_sql(sql: str, generator: VannaSQLGenerator = Depends(get_sql_generator)):
    """验证SQL语法"""
    try:
        is_valid, validation_error = generator._validate_sql(sql)
        return {
            "sql": sql,
            "is_valid": is_valid,
            "validation_error": validation_error
        }
    except Exception as e:
        logger.error(f"验证SQL失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api-status")
async def get_api_status():
    """获取API状态信息"""
    try:
        import psutil
        import time
        from datetime import datetime
        
        status = {
            "api_version": config.APP_VERSION,
            "service_name": config.APP_NAME,
            "startup_time": datetime.now().isoformat(),
            "system_info": {
                "cpu_count": psutil.cpu_count(),
                "memory_total": psutil.virtual_memory().total,
                "memory_available": psutil.virtual_memory().available,
                "disk_usage": psutil.disk_usage('.').percent
            },
            "config": {
                "model_provider": config.MODEL_PROVIDER,
                "vector_db_type": config.VECTOR_DB_TYPE,
                "database_type": config.DATABASE_TYPE,
                "api_host": config.API_HOST,
                "api_port": config.API_PORT
            }
        }
        return status
    except ImportError:
        # 如果psutil不可用，返回基础信息
        return {
            "api_version": config.APP_VERSION,
            "service_name": config.APP_NAME,
            "startup_time": datetime.now().isoformat(),
            "config": {
                "model_provider": config.MODEL_PROVIDER,
                "vector_db_type": config.VECTOR_DB_TYPE,
                "database_type": config.DATABASE_TYPE,
                "api_host": config.API_HOST,
                "api_port": config.API_PORT
            }
        }
    except Exception as e:
        logger.error(f"获取API状态失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# 启动函数
def start_server():
    """启动API服务器"""
    if not config.validate_config():
        logger.error("配置验证失败，请检查环境变量")
        return
    
    logger.info(f"启动{config.APP_NAME} API服务器...")
    uvicorn.run(
        "api.main:app",
        host=config.API_HOST,
        port=config.API_PORT,
        reload=config.DEBUG,
        log_level=config.LOG_LEVEL.lower()
    )

if __name__ == "__main__":
    start_server()
