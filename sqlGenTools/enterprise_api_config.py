#!/usr/bin/env python3
"""
企业API配置管理
"""
import os
from typing import Dict, Any
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class EnterpriseAPIConfig:
    """企业API配置类"""
    
    # 企业API网关配置
    ENTERPRISE_BASE_URL = os.getenv(
        "ENTERPRISE_API_URL", 
        "http://ai-gateway.sit.sf-express.com/openapi/modelserving/api/modelservice-5490/v1"
    )
    
    # API认证令牌
    ENTERPRISE_API_TOKEN = os.getenv(
        "ENTERPRISE_API_TOKEN",
        "eyJhbGciOiJIUzUxMiIsInppcCI6IkRFRiJ9.eNpUjM0KgkAURt_lLsXLOKOjjTuRFkJYRC9wmbnWRP6QUxDiu2fLVh-cw_kWoFe4QbnARL8FMU480ORFPzp-zPx8--Eq_oFl1JlJRBRBDPNnDty31PNWN22NVXM6VBesj-c9rDHcg9-EpdRkqmOUhgxmnHRIttOoteXcWZkb57YzTwFKWSgj012h9PoFAAD__w.CxjPBAPUyxsNFb_Ni6v5dodEPk6VVP_v_Y6s1mPO44LTxVP9YbgDSIyzGrinLdUUA-PdFIxhuk-TB-l0-Ry1OQ"
    )
    
    # 模型配置
    DEFAULT_MODEL_NAME = os.getenv("ENTERPRISE_MODEL_NAME", "sql-generation-model")
    
    # 请求配置
    REQUEST_TIMEOUT = int(os.getenv("ENTERPRISE_REQUEST_TIMEOUT", "30"))
    MAX_RETRIES = int(os.getenv("ENTERPRISE_MAX_RETRIES", "3"))
    RETRY_DELAY = int(os.getenv("ENTERPRISE_RETRY_DELAY", "2"))
    
    # SQL生成参数
    SQL_GENERATION_PARAMS = {
        "temperature": float(os.getenv("SQL_TEMPERATURE", "0.1")),
        "max_tokens": int(os.getenv("SQL_MAX_TOKENS", "1000")),
        "sql_dialect": os.getenv("SQL_DIALECT", "standard"),
        "include_explanation": os.getenv("SQL_INCLUDE_EXPLANATION", "true").lower() == "true"
    }
    
    # 日志配置
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = os.getenv("LOG_FILE", "enterprise_sql_api.log")
    
    @classmethod
    def get_headers(cls) -> Dict[str, str]:
        """获取请求头"""
        return {
            'authorization': f"Bearer {cls.ENTERPRISE_API_TOKEN}",
            'content-type': "application/json",
            'user-agent': "sqlgen-enterprise-client/1.0"
        }
    
    @classmethod
    def validate_config(cls) -> bool:
        """验证配置是否完整"""
        if not cls.ENTERPRISE_API_TOKEN or cls.ENTERPRISE_API_TOKEN == "your_token_here":
            print("❌ 错误: 未设置企业API令牌")
            print("请设置环境变量: ENTERPRISE_API_TOKEN")
            return False
        
        if not cls.ENTERPRISE_BASE_URL:
            print("❌ 错误: 未设置企业API地址")
            print("请设置环境变量: ENTERPRISE_API_URL")
            return False
        
        print("✅ 企业API配置验证通过")
        return True
    
    @classmethod
    def get_config_summary(cls) -> Dict[str, Any]:
        """获取配置摘要"""
        return {
            "base_url": cls.ENTERPRISE_BASE_URL,
            "model_name": cls.DEFAULT_MODEL_NAME,
            "timeout": cls.REQUEST_TIMEOUT,
            "max_retries": cls.MAX_RETRIES,
            "sql_params": cls.SQL_GENERATION_PARAMS,
            "token_configured": bool(cls.ENTERPRISE_API_TOKEN and cls.ENTERPRISE_API_TOKEN != "your_token_here")
        }

# 创建配置实例
config = EnterpriseAPIConfig()

# 环境变量配置示例
ENV_EXAMPLE = """
# 企业API配置示例 (.env文件)

# 企业API网关地址
ENTERPRISE_API_URL=http://ai-gateway.sit.sf-express.com/openapi/modelserving/api/modelservice-5490/v1

# 企业API认证令牌
ENTERPRISE_API_TOKEN=your_enterprise_api_token_here

# 模型配置
ENTERPRISE_MODEL_NAME=sql-generation-model

# 请求配置
ENTERPRISE_REQUEST_TIMEOUT=30
ENTERPRISE_MAX_RETRIES=3
ENTERPRISE_RETRY_DELAY=2

# SQL生成参数
SQL_TEMPERATURE=0.1
SQL_MAX_TOKENS=1000
SQL_DIALECT=standard
SQL_INCLUDE_EXPLANATION=true

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=enterprise_sql_api.log
"""

if __name__ == "__main__":
    print("企业API配置信息:")
    print("=" * 50)
    
    config_summary = config.get_config_summary()
    for key, value in config_summary.items():
        print(f"{key}: {value}")
    
    print("\n配置验证:")
    config.validate_config()
    
    print("\n环境变量配置示例:")
    print(ENV_EXAMPLE)
