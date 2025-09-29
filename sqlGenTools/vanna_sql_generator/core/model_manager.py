"""
大模型管理器
支持多种大模型提供商：OpenAI、DeepSeek、Claude、Qwen等
"""
import os
import json
import logging
from typing import Dict, Any, Optional, List
from abc import ABC, abstractmethod
from enum import Enum

logger = logging.getLogger(__name__)

class ModelProvider(Enum):
    """模型提供商枚举"""
    OPENAI = "openai"
    DEEPSEEK = "deepseek"
    CLAUDE = "claude"
    QWEN = "qwen"
    BAIDU = "baidu"
    ZHIPU = "zhipu"
    MOONSHOT = "moonshot"
    MINIMAX = "minimax"

class BaseModelClient(ABC):
    """模型客户端抽象基类"""
    
    def __init__(self, api_key: str, model_name: str, base_url: Optional[str] = None):
        self.api_key = api_key
        self.model_name = model_name
        self.base_url = base_url
    
    @abstractmethod
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """生成响应"""
        pass
    
    @abstractmethod
    def validate_connection(self) -> bool:
        """验证连接"""
        pass

class OpenAIClient(BaseModelClient):
    """OpenAI模型客户端"""
    
    def __init__(self, api_key: str, model_name: str = "gpt-3.5-turbo", base_url: Optional[str] = None):
        super().__init__(api_key, model_name, base_url)
        try:
            import openai
            self.client = openai.OpenAI(
                api_key=api_key,
                base_url=base_url
            )
        except ImportError:
            raise ImportError("请安装OpenAI库: pip install openai")
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """生成响应"""
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.1,
                max_tokens=2048
            )
            
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI生成响应失败: {str(e)}")
            raise
    
    def validate_connection(self) -> bool:
        """验证连接"""
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10
            )
            return True
        except Exception as e:
            logger.error(f"OpenAI连接验证失败: {str(e)}")
            return False

class DeepSeekClient(BaseModelClient):
    """DeepSeek模型客户端"""
    
    def __init__(self, api_key: str, model_name: str = "deepseek-coder", base_url: Optional[str] = None):
        super().__init__(api_key, model_name, base_url or "https://api.deepseek.com")
        try:
            import openai  # DeepSeek使用OpenAI兼容接口
            self.client = openai.OpenAI(
                api_key=api_key,
                base_url=self.base_url
            )
        except ImportError:
            raise ImportError("请安装OpenAI库: pip install openai")
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """生成响应"""
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.1,
                max_tokens=2048
            )
            
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"DeepSeek生成响应失败: {str(e)}")
            raise
    
    def validate_connection(self) -> bool:
        """验证连接"""
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10
            )
            return True
        except Exception as e:
            logger.error(f"DeepSeek连接验证失败: {str(e)}")
            return False

class ClaudeClient(BaseModelClient):
    """Claude模型客户端"""
    
    def __init__(self, api_key: str, model_name: str = "claude-3-sonnet-20240229", base_url: Optional[str] = None):
        super().__init__(api_key, model_name, base_url)
        try:
            import anthropic
            self.client = anthropic.Anthropic(api_key=api_key)
        except ImportError:
            raise ImportError("请安装Anthropic库: pip install anthropic")
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """生成响应"""
        try:
            response = self.client.messages.create(
                model=self.model_name,
                max_tokens=2048,
                temperature=0.1,
                system=system_prompt or "You are a helpful assistant.",
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.content[0].text
        except Exception as e:
            logger.error(f"Claude生成响应失败: {str(e)}")
            raise
    
    def validate_connection(self) -> bool:
        """验证连接"""
        try:
            response = self.client.messages.create(
                model=self.model_name,
                max_tokens=10,
                messages=[{"role": "user", "content": "Hello"}]
            )
            return True
        except Exception as e:
            logger.error(f"Claude连接验证失败: {str(e)}")
            return False

class QwenClient(BaseModelClient):
    """通义千问模型客户端"""
    
    def __init__(self, api_key: str, model_name: str = "qwen-turbo", base_url: Optional[str] = None):
        super().__init__(api_key, model_name, base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1")
        try:
            import openai  # 使用OpenAI兼容接口
            self.client = openai.OpenAI(
                api_key=api_key,
                base_url=self.base_url
            )
        except ImportError:
            raise ImportError("请安装OpenAI库: pip install openai")
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """生成响应"""
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.1,
                max_tokens=2048
            )
            
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Qwen生成响应失败: {str(e)}")
            raise
    
    def validate_connection(self) -> bool:
        """验证连接"""
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10
            )
            return True
        except Exception as e:
            logger.error(f"Qwen连接验证失败: {str(e)}")
            return False

class ZhipuClient(BaseModelClient):
    """智谱AI模型客户端"""
    
    def __init__(self, api_key: str, model_name: str = "glm-4", base_url: Optional[str] = None):
        super().__init__(api_key, model_name, base_url or "https://open.bigmodel.cn/api/paas/v4")
        try:
            import openai  # 使用OpenAI兼容接口
            self.client = openai.OpenAI(
                api_key=api_key,
                base_url=self.base_url
            )
        except ImportError:
            raise ImportError("请安装OpenAI库: pip install openai")
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """生成响应"""
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.1,
                max_tokens=2048
            )
            
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Zhipu生成响应失败: {str(e)}")
            raise
    
    def validate_connection(self) -> bool:
        """验证连接"""
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10
            )
            return True
        except Exception as e:
            logger.error(f"Zhipu连接验证失败: {str(e)}")
            return False

class MoonshotClient(BaseModelClient):
    """月之暗面模型客户端"""
    
    def __init__(self, api_key: str, model_name: str = "moonshot-v1-8k", base_url: Optional[str] = None):
        super().__init__(api_key, model_name, base_url or "https://api.moonshot.cn/v1")
        try:
            import openai
            self.client = openai.OpenAI(
                api_key=api_key,
                base_url=self.base_url
            )
        except ImportError:
            raise ImportError("请安装OpenAI库: pip install openai")
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """生成响应"""
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.1,
                max_tokens=2048
            )
            
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Moonshot生成响应失败: {str(e)}")
            raise
    
    def validate_connection(self) -> bool:
        """验证连接"""
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10
            )
            return True
        except Exception as e:
            logger.error(f"Moonshot连接验证失败: {str(e)}")
            return False

class ModelManager:
    """模型管理器"""
    
    # 支持的模型配置
    SUPPORTED_MODELS = {
        ModelProvider.OPENAI: {
            "client_class": OpenAIClient,
            "models": ["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo", "gpt-4o"],
            "env_key": "OPENAI_API_KEY",
            "base_url_env": "OPENAI_BASE_URL"
        },
        ModelProvider.DEEPSEEK: {
            "client_class": DeepSeekClient,
            "models": ["deepseek-coder", "deepseek-chat"],
            "env_key": "DEEPSEEK_API_KEY",
            "base_url_env": "DEEPSEEK_BASE_URL"
        },
        ModelProvider.CLAUDE: {
            "client_class": ClaudeClient,
            "models": ["claude-3-sonnet-20240229", "claude-3-opus-20240229", "claude-3-haiku-20240307"],
            "env_key": "CLAUDE_API_KEY",
            "base_url_env": "CLAUDE_BASE_URL"
        },
        ModelProvider.QWEN: {
            "client_class": QwenClient,
            "models": ["qwen-turbo", "qwen-plus", "qwen-max"],
            "env_key": "QWEN_API_KEY",
            "base_url_env": "QWEN_BASE_URL"
        },
        ModelProvider.ZHIPU: {
            "client_class": ZhipuClient,
            "models": ["glm-4", "glm-3-turbo"],
            "env_key": "ZHIPU_API_KEY",
            "base_url_env": "ZHIPU_BASE_URL"
        },
        ModelProvider.MOONSHOT: {
            "client_class": MoonshotClient,
            "models": ["moonshot-v1-8k", "moonshot-v1-32k", "moonshot-v1-128k"],
            "env_key": "MOONSHOT_API_KEY",
            "base_url_env": "MOONSHOT_BASE_URL"
        }
    }
    
    def __init__(self):
        self.clients = {}
        self._load_clients()
    
    def _load_clients(self):
        """加载可用的客户端"""
        for provider, config in self.SUPPORTED_MODELS.items():
            api_key = os.getenv(config["env_key"])
            if api_key:
                try:
                    base_url = os.getenv(config["base_url_env"])
                    default_model = config["models"][0]
                    
                    client = config["client_class"](
                        api_key=api_key,
                        model_name=default_model,
                        base_url=base_url
                    )
                    
                    # 验证连接
                    if client.validate_connection():
                        self.clients[provider] = client
                        logger.info(f"成功加载 {provider.value} 模型客户端")
                    else:
                        logger.warning(f"{provider.value} 模型客户端连接验证失败")
                        
                except Exception as e:
                    logger.error(f"加载 {provider.value} 模型客户端失败: {str(e)}")
    
    def get_client(self, provider: ModelProvider) -> Optional[BaseModelClient]:
        """获取模型客户端"""
        return self.clients.get(provider)
    
    def get_available_providers(self) -> List[ModelProvider]:
        """获取可用的模型提供商"""
        return list(self.clients.keys())
    
    def get_available_models(self, provider: ModelProvider) -> List[str]:
        """获取指定提供商的可用模型"""
        if provider in self.SUPPORTED_MODELS:
            return self.SUPPORTED_MODELS[provider]["models"]
        return []
    
    def create_client(self, provider: ModelProvider, model_name: str, api_key: str, base_url: Optional[str] = None) -> BaseModelClient:
        """创建新的模型客户端"""
        if provider not in self.SUPPORTED_MODELS:
            raise ValueError(f"不支持的模型提供商: {provider}")
        
        config = self.SUPPORTED_MODELS[provider]
        client_class = config["client_class"]
        
        return client_class(
            api_key=api_key,
            model_name=model_name,
            base_url=base_url
        )
    
    def generate_sql(self, provider: ModelProvider, question: str, context: Optional[str] = None, sql_dialect: str = "standard") -> str:
        """使用指定模型生成SQL"""
        client = self.get_client(provider)
        if not client:
            raise ValueError(f"模型提供商 {provider.value} 不可用")
        
        # 构建系统提示（优先外部模板）
        system_prompt = self._build_sql_system_prompt(sql_dialect)
        
        # 构建用户提示
        user_prompt = self._build_sql_user_prompt(question, context, sql_dialect)
        
        # 生成响应
        response = client.generate_response(user_prompt, system_prompt)
        
        # 提取SQL
        sql = self._extract_sql_from_response(response)
        
        return sql
    
    def _build_sql_system_prompt(self, sql_dialect: str) -> str:
        """构建SQL生成的系统提示（文件化模板优先）。"""
        import os
        template_path = os.getenv("PROMPT_SYSTEM_FILE", "prompts/system_prompt.txt")
        if os.path.exists(template_path):
            try:
                with open(template_path, 'r', encoding='utf-8') as tf:
                    text = tf.read()
                variables = {
                    "SQL_DIALECT": sql_dialect.upper(),
                    "DATABASE_SCHEMA": "",
                    "VECTOR_CONTEXT": "",
                    "DYNAMIC_TABLES_SECTION": "",
                    "PROMPT_SYSTEM_EXTRA": os.getenv("PROMPT_SYSTEM_EXTRA", "")
                }
                for k, v in variables.items():
                    text = text.replace(f"${{{k}}}", v)
                return text
            except Exception:
                pass
        # 回退到简单系统提示
        dialect_info = {
            "standard": "标准SQL (ANSI SQL)",
            "spark": "SparkSQL (Apache Spark)",
            "hive": "Hive SQL (Apache Hive)"
        }
        return f"请使用{dialect_info.get(sql_dialect, '标准SQL')}语法生成正确且仅包含SQL的查询语句。"
    
    def _build_sql_user_prompt(self, question: str, context: Optional[str], sql_dialect: str) -> str:
        """构建SQL生成的用户提示"""
        prompt_parts = [f"请根据以下描述生成SQL查询:\n{question}"]
        
        if context:
            prompt_parts.append(f"\n上下文信息:\n{context}")
        
        if sql_dialect != "standard":
            prompt_parts.append(f"\n请使用{sql_dialect.upper()}语法。")
        
        return "\n".join(prompt_parts)
    
    def _extract_sql_from_response(self, response: str) -> str:
        """从响应中提取SQL"""
        # 移除代码块标记
        if "```sql" in response:
            start = response.find("```sql") + 6
            end = response.find("```", start)
            if end != -1:
                return response[start:end].strip()
        elif "```" in response:
            start = response.find("```") + 3
            end = response.find("```", start)
            if end != -1:
                return response[start:end].strip()
        
        # 如果没有代码块，返回整个响应
        return response.strip()
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        info = {
            "available_providers": [p.value for p in self.get_available_providers()],
            "total_providers": len(self.clients),
            "supported_providers": list(self.SUPPORTED_MODELS.keys()),
            "provider_details": {}
        }
        
        for provider in self.get_available_providers():
            client = self.get_client(provider)
            info["provider_details"][provider.value] = {
                "model_name": client.model_name,
                "base_url": client.base_url,
                "available_models": self.get_available_models(provider)
            }
        
        return info

# 全局模型管理器实例
model_manager = ModelManager()

def get_model_manager() -> ModelManager:
    """获取模型管理器实例"""
    return model_manager
