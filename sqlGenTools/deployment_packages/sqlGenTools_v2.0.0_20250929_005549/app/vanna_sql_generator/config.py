"""
Vanna SQL生成工具配置文件
"""
import os
from typing import Dict, Any
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    """配置类"""
    
    # 大模型配置
    MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "deepseek")  # openai, deepseek, claude, qwen, zhipu, moonshot
    MODEL_NAME = os.getenv("MODEL_NAME", "gpt-3.5-turbo")
    
    # OpenAI配置
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "")
    
    # DeepSeek配置
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    
    # Claude配置
    CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY", "")
    
    # 通义千问配置
    QWEN_API_KEY = os.getenv("QWEN_API_KEY", "")
    QWEN_BASE_URL = os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    
    # 智谱AI配置
    ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
    ZHIPU_BASE_URL = os.getenv("ZHIPU_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
    
    # 月之暗面配置
    MOONSHOT_API_KEY = os.getenv("MOONSHOT_API_KEY", "")
    MOONSHOT_BASE_URL = os.getenv("MOONSHOT_BASE_URL", "https://api.moonshot.cn/v1")
    
    # 向量数据库配置
    VECTOR_DB_TYPE = os.getenv("VECTOR_DB_TYPE", "chromadb")  # chromadb, pinecone, weaviate
    CHROMA_PERSIST_DIRECTORY = os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_db")
    
    # 数据库连接配置
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./test.db")
    DATABASE_TYPE = os.getenv("DATABASE_TYPE", "sqlite")  # sqlite, postgresql, mysql
    
    # 应用配置
    APP_NAME = "Vanna SQL Generator"
    APP_VERSION = "1.0.0"
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    
    # API配置
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", "8000"))
    
    # 向量化配置
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-ada-002")
    
    # 网络请求配置
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "120"))  # 请求超时时间（秒）
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))  # 最大重试次数
    RETRY_DELAY = int(os.getenv("RETRY_DELAY", "2"))  # 重试间隔（秒）
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))
    
    # 日志配置
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = os.getenv("LOG_FILE", "vanna_sql_generator.log")
    
    @classmethod
    def get_database_config(cls) -> Dict[str, Any]:
        """获取数据库配置"""
        config = {
            "url": cls.DATABASE_URL,
            "type": cls.DATABASE_TYPE
        }
        
        if cls.DATABASE_TYPE == "postgresql":
            config.update({
                "host": os.getenv("POSTGRES_HOST", "localhost"),
                "port": int(os.getenv("POSTGRES_PORT", "5432")),
                "database": os.getenv("POSTGRES_DB", "test"),
                "username": os.getenv("POSTGRES_USER", "postgres"),
                "password": os.getenv("POSTGRES_PASSWORD", "")
            })
        elif cls.DATABASE_TYPE == "mysql":
            config.update({
                "host": os.getenv("MYSQL_HOST", "localhost"),
                "port": int(os.getenv("MYSQL_PORT", "3306")),
                "database": os.getenv("MYSQL_DB", "test"),
                "username": os.getenv("MYSQL_USER", "root"),
                "password": os.getenv("MYSQL_PASSWORD", "")
            })
        
        return config
    
    @classmethod
    def validate_config(cls) -> bool:
        """验证配置是否完整"""
        # 检查是否至少有一个模型API Key
        api_keys = {
            "openai": cls.OPENAI_API_KEY,
            "deepseek": cls.DEEPSEEK_API_KEY,
            "claude": cls.CLAUDE_API_KEY,
            "qwen": cls.QWEN_API_KEY,
            "zhipu": cls.ZHIPU_API_KEY,
            "moonshot": cls.MOONSHOT_API_KEY
        }
        
        available_models = [provider for provider, key in api_keys.items() if key]
        
        if not available_models:
            print("错误: 未设置任何大模型API密钥")
            print("请至少设置以下环境变量之一:")
            print("- OPENAI_API_KEY (OpenAI)")
            print("- DEEPSEEK_API_KEY (DeepSeek)")
            print("- CLAUDE_API_KEY (Claude)")
            print("- QWEN_API_KEY (通义千问)")
            print("- ZHIPU_API_KEY (智谱AI)")
            print("- MOONSHOT_API_KEY (月之暗面)")
            return False
        
        print(f"✅ 检测到可用模型: {', '.join(available_models)}")
        
        # 检查当前配置的模型提供商是否可用
        if cls.MODEL_PROVIDER not in available_models:
            print(f"警告: 配置的模型提供商 {cls.MODEL_PROVIDER} 没有对应的API密钥")
            print(f"将使用第一个可用的模型: {available_models[0]}")
        
        if cls.VECTOR_DB_TYPE not in ["chromadb", "pinecone", "weaviate"]:
            print(f"错误: 不支持的向量数据库类型: {cls.VECTOR_DB_TYPE}")
            return False
        
        return True

# 创建配置实例
config = Config()
