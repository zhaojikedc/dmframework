"""
Dify插件服务器
提供HTTP接口供Dify调用
"""
import json
import logging
from typing import Dict, Any
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from dify_plugin import DifyPlugin, DifyWebhookHandler, DIFY_NODE_DEFINITION

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建FastAPI应用
app = FastAPI(
    title="Vanna SQL Generator Dify Plugin",
    version="1.0.0",
    description="Dify工作流集成插件"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 创建插件实例
plugin = DifyPlugin()
webhook_handler = DifyWebhookHandler(plugin)

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "Vanna SQL Generator Dify Plugin",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/plugin-info")
async def get_plugin_info():
    """获取插件信息"""
    return plugin.get_plugin_info()

@app.get("/node-definition")
async def get_node_definition():
    """获取Dify节点定义"""
    return DIFY_NODE_DEFINITION

@app.post("/process")
async def process_request(request: Request):
    """处理Dify请求"""
    try:
        request_data = await request.json()
        response = plugin.process_request(request_data)
        return response
    except Exception as e:
        logger.error(f"处理请求失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/webhook")
async def webhook(request: Request):
    """Dify Webhook接口"""
    try:
        request_data = await request.json()
        response = webhook_handler.handle_webhook(request_data)
        return response
    except Exception as e:
        logger.error(f"Webhook处理失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/session/{session_id}")
async def get_session_history(session_id: str):
    """获取会话历史"""
    try:
        history = plugin.get_session_history(session_id)
        return {"session_id": session_id, "history": history}
    except Exception as e:
        logger.error(f"获取会话历史失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/session/{session_id}")
async def clear_session(session_id: str):
    """清除会话历史"""
    try:
        success = plugin.clear_session(session_id)
        return {"success": success, "session_id": session_id}
    except Exception as e:
        logger.error(f"清除会话失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """健康检查"""
    try:
        plugin_info = plugin.get_plugin_info()
        return {
            "status": "healthy",
            "plugin_info": plugin_info
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }

def start_dify_server(host: str = "0.0.0.0", port: int = 8001):
    """启动Dify插件服务器"""
    logger.info(f"启动Dify插件服务器: {host}:{port}")
    uvicorn.run(
        "dify_server:app",
        host=host,
        port=port,
        reload=False,
        log_level="info"
    )

if __name__ == "__main__":
    start_dify_server()
