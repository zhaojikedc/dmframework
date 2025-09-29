# sqlGenTools API 使用示例与文档

## 📋 目录
1. [API概览](#api概览)
2. [快速开始](#快速开始)
3. [API接口详细说明](#api接口详细说明)
4. [使用示例](#使用示例)
5. [错误处理](#错误处理)
6. [最佳实践](#最佳实践)

## 🔍 API概览

sqlGenTools提供完整的RESTful API，支持：
- **SQL生成**: 基于自然语言生成SQL查询
- **批量处理**: 批量生成多个SQL查询
- **模型管理**: 切换不同的AI模型提供商
- **知识库管理**: 添加训练数据和数据库模式
- **反馈机制**: 收集用户反馈改进生成质量
- **验证工具**: SQL语法验证和执行

### API基础信息
- **服务地址**: `http://localhost:8000`
- **API文档**: `http://localhost:8000/docs` (Swagger UI)
- **健康检查**: `http://localhost:8000/health`
- **API状态**: `http://localhost:8000/api-status`

## 🚀 快速开始

### 1. 启动API服务
```bash
# 方式一：使用统一启动脚本
python start.py api

# 方式二：直接启动
python start_api_server.py

# 方式三：使用模块方式
python -m vanna_sql_generator.api.main
```

### 2. 验证服务状态
```bash
curl http://localhost:8000/health
```

### 3. 生成第一个SQL
```python
import requests

response = requests.post("http://localhost:8000/generate-sql", json={
    "question": "查询所有用户信息",
    "sql_dialect": "standard"
})

result = response.json()
print(f"生成的SQL: {result['sql']}")
```

## 📡 API接口详细说明

### 核心接口

#### 1. 生成SQL - `POST /generate-sql`
根据自然语言描述生成SQL查询。

**请求体:**
```json
{
    "question": "查询年龄大于25的用户信息",
    "context": "可选的上下文信息",
    "sql_dialect": "standard",
    "model_provider": "deepseek",
    "model_name": "deepseek-coder"
}
```

**响应:**
```json
{
    "question": "查询年龄大于25的用户信息",
    "sql": "SELECT * FROM users WHERE age > 25;",
    "context": "用户提供的上下文信息",
    "is_valid": true,
    "validation_error": null,
    "preview_result": {
        "columns": ["id", "name", "age", "email"],
        "data": [...],
        "row_count": 10
    },
    "relevant_knowledge": [...],
    "query_intent": {
        "type": "SELECT",
        "tables": ["users"],
        "columns": ["*"],
        "confidence": 0.95
    }
}
```

#### 2. 批量生成SQL - `POST /batch-generate-sql`
批量处理多个SQL生成请求。

**请求体:**
```json
[
    "查询所有用户信息",
    "统计订单总数",
    "查询最近一周的销售数据"
]
```

**响应:**
```json
{
    "total_questions": 3,
    "successful": 2,
    "failed": 1,
    "results": [
        {
            "question": "查询所有用户信息",
            "success": true,
            "result": {...}
        },
        {
            "question": "统计订单总数",
            "success": true,
            "result": {...}
        },
        {
            "question": "查询最近一周的销售数据",
            "success": false,
            "error": "无法识别时间范围"
        }
    ]
}
```

#### 3. 执行SQL - `POST /execute-sql`
在数据库中执行SQL查询。

**请求体:**
```json
{
    "sql": "SELECT COUNT(*) FROM users;"
}
```

**响应:**
```json
{
    "columns": ["COUNT(*)"],
    "data": [{"COUNT(*)": 1250}],
    "row_count": 1,
    "success": true,
    "error": null
}
```

#### 4. 验证SQL - `POST /validate-sql`
验证SQL语法的正确性。

**请求体:**
```json
{
    "sql": "SELECT * FROM users WHERE age > 25;"
}
```

**响应:**
```json
{
    "sql": "SELECT * FROM users WHERE age > 25;",
    "is_valid": true,
    "validation_error": null
}
```

### 管理接口

#### 5. 获取模型信息 - `GET /model-info`
获取当前使用的模型信息。

**响应:**
```json
{
    "current_provider": "deepseek",
    "current_model": "deepseek-coder",
    "vector_store_type": "chromadb",
    "database_type": "sqlite",
    "sql_dialect": "standard",
    "available_providers": ["openai", "deepseek", "claude"],
    "knowledge_stats": {...}
}
```

#### 6. 切换模型 - `POST /switch-model`
切换AI模型提供商。

**请求参数:**
- `provider`: 模型提供商 (openai, deepseek, claude等)
- `model_name`: 模型名称 (可选)

**响应:**
```json
{
    "message": "已切换到模型: deepseek - deepseek-coder",
    "current_provider": "deepseek",
    "current_model": "deepseek-coder"
}
```

#### 7. 添加训练数据 - `POST /add-training-data`
添加新的训练数据到知识库。

**请求体:**
```json
{
    "training_data": [
        {
            "question": "查询用户总数",
            "sql": "SELECT COUNT(*) FROM users;"
        },
        {
            "ddl": "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT, amount DECIMAL);"
        },
        {
            "documentation": "用户表包含基本的用户信息，包括姓名、年龄、邮箱等字段。"
        }
    ]
}
```

#### 8. 添加用户反馈 - `POST /add-user-feedback`
添加用户对SQL生成结果的反馈。

**请求参数:**
- `question`: 原始问题
- `sql`: 生成的SQL
- `feedback_type`: 反馈类型 (correct, incorrect, corrected)
- `corrected_sql`: 修正后的SQL (可选)
- `execution_result`: 执行结果 (可选)
- `session_id`: 会话ID (可选)

**响应:**
```json
{
    "vanna_added": true,
    "custom_added": true,
    "quality_score": 85,
    "message": "✅ 反馈已同时添加到Vanna和自定义知识库 (质量分数: 85)"
}
```

### 信息查询接口

#### 9. 获取数据库模式 - `GET /database-schema`
获取数据库表结构信息。

#### 10. 获取可用模型 - `GET /available-models`
获取所有可用的AI模型。

#### 11. 获取SQL方言 - `GET /sql-dialects`
获取支持的SQL方言列表。

#### 12. 获取知识库统计 - `GET /knowledge-stats`
获取知识库的统计信息。

#### 13. 获取反馈统计 - `GET /feedback-stats`
获取用户反馈的统计信息。

#### 14. API状态检查 - `GET /api-status`
获取API服务的详细状态信息。

## 💻 使用示例

### Python调用示例

#### 基础使用
```python
import requests

class SQLGenClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
    
    def generate_sql(self, question, dialect="standard"):
        response = requests.post(f"{self.base_url}/generate-sql", json={
            "question": question,
            "sql_dialect": dialect
        })
        return response.json()
    
    def execute_sql(self, sql):
        response = requests.post(f"{self.base_url}/execute-sql", json={
            "sql": sql
        })
        return response.json()

# 使用示例
client = SQLGenClient()

# 生成SQL
result = client.generate_sql("查询年龄大于30的用户")
print(f"生成的SQL: {result['sql']}")

# 执行SQL
if result['is_valid']:
    exec_result = client.execute_sql(result['sql'])
    print(f"查询结果: {exec_result['data']}")
```

#### 批量处理示例
```python
def batch_process_questions(questions):
    client = SQLGenClient()
    
    # 批量生成
    batch_result = requests.post(f"{client.base_url}/batch-generate-sql", 
                                json=questions).json()
    
    print(f"处理 {batch_result['total_questions']} 个问题")
    print(f"成功: {batch_result['successful']}, 失败: {batch_result['failed']}")
    
    # 处理结果
    for result in batch_result['results']:
        if result['success']:
            print(f"✅ {result['question']}: {result['result']['sql']}")
        else:
            print(f"❌ {result['question']}: {result['error']}")

# 使用示例
questions = [
    "查询所有用户信息",
    "统计订单总数",
    "查询最近一周的销售额"
]
batch_process_questions(questions)
```

#### 反馈循环示例
```python
def interactive_sql_generation():
    client = SQLGenClient()
    
    while True:
        question = input("请输入查询需求 (输入'quit'退出): ")
        if question.lower() == 'quit':
            break
        
        # 生成SQL
        result = client.generate_sql(question)
        print(f"生成的SQL: {result['sql']}")
        
        # 用户反馈
        feedback = input("SQL是否正确? (y/n/修改): ")
        
        if feedback.lower() == 'y':
            # 添加正面反馈
            requests.post(f"{client.base_url}/add-user-feedback", params={
                "question": question,
                "sql": result['sql'],
                "feedback_type": "correct"
            })
            print("✅ 反馈已记录")
        
        elif feedback.lower() == 'n':
            # 添加负面反馈
            requests.post(f"{client.base_url}/add-user-feedback", params={
                "question": question,
                "sql": result['sql'],
                "feedback_type": "incorrect"
            })
            print("❌ 反馈已记录")
        
        else:
            # 用户提供修正
            corrected_sql = input("请输入正确的SQL: ")
            requests.post(f"{client.base_url}/add-user-feedback", params={
                "question": question,
                "sql": result['sql'],
                "feedback_type": "corrected",
                "corrected_sql": corrected_sql
            })
            print("🔧 修正反馈已记录")

# 运行交互式生成
interactive_sql_generation()
```

### JavaScript调用示例

```javascript
class SQLGenAPI {
    constructor(baseURL = 'http://localhost:8000') {
        this.baseURL = baseURL;
    }
    
    async generateSQL(question, dialect = 'standard') {
        const response = await fetch(`${this.baseURL}/generate-sql`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                question: question,
                sql_dialect: dialect
            })
        });
        
        return await response.json();
    }
    
    async executeSQL(sql) {
        const response = await fetch(`${this.baseURL}/execute-sql`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ sql: sql })
        });
        
        return await response.json();
    }
}

// 使用示例
const api = new SQLGenAPI();

async function generateAndExecuteSQL() {
    try {
        // 生成SQL
        const result = await api.generateSQL('查询所有用户信息');
        console.log('生成的SQL:', result.sql);
        
        // 执行SQL
        if (result.is_valid) {
            const execResult = await api.executeSQL(result.sql);
            console.log('查询结果:', execResult.data);
        }
    } catch (error) {
        console.error('错误:', error);
    }
}

generateAndExecuteSQL();
```

### curl调用示例

```bash
# 1. 健康检查
curl -X GET "http://localhost:8000/health"

# 2. 生成SQL
curl -X POST "http://localhost:8000/generate-sql" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "查询年龄大于25的用户信息",
    "sql_dialect": "standard"
  }'

# 3. 批量生成SQL
curl -X POST "http://localhost:8000/batch-generate-sql" \
  -H "Content-Type: application/json" \
  -d '["查询用户信息", "统计订单数量"]'

# 4. 执行SQL
curl -X POST "http://localhost:8000/execute-sql" \
  -H "Content-Type: application/json" \
  -d '{
    "sql": "SELECT COUNT(*) FROM users;"
  }'

# 5. 验证SQL
curl -X POST "http://localhost:8000/validate-sql" \
  -H "Content-Type: application/json" \
  -d '{
    "sql": "SELECT * FROM users WHERE age > 25;"
  }'

# 6. 获取模型信息
curl -X GET "http://localhost:8000/model-info"

# 7. 切换模型
curl -X POST "http://localhost:8000/switch-model?provider=deepseek&model_name=deepseek-coder"

# 8. 添加用户反馈
curl -X POST "http://localhost:8000/add-user-feedback" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "查询用户信息",
    "sql": "SELECT * FROM users;",
    "feedback_type": "correct"
  }'
```

## ⚠️ 错误处理

### 常见错误码

| 状态码 | 错误类型 | 描述 | 解决方案 |
|--------|----------|------|----------|
| 400 | Bad Request | 请求参数错误 | 检查请求体格式和必需参数 |
| 401 | Unauthorized | 认证失败 | 检查API密钥配置 |
| 404 | Not Found | 接口不存在 | 检查API路径是否正确 |
| 500 | Internal Server Error | 服务器内部错误 | 检查服务器日志和配置 |
| 503 | Service Unavailable | 服务不可用 | 检查API服务是否正常启动 |

### 错误响应格式

```json
{
    "detail": "具体的错误信息",
    "error_code": "ERROR_CODE",
    "timestamp": "2024-01-01T12:00:00Z",
    "request_id": "uuid-string"
}
```

### Python错误处理示例

```python
import requests
from requests.exceptions import ConnectionError, Timeout, HTTPError

def safe_api_call(url, method="GET", **kwargs):
    try:
        if method.upper() == "GET":
            response = requests.get(url, timeout=30, **kwargs)
        else:
            response = requests.post(url, timeout=30, **kwargs)
        
        response.raise_for_status()
        return response.json()
        
    except ConnectionError:
        print("❌ 无法连接到API服务器，请检查服务是否启动")
        return None
    except Timeout:
        print("❌ 请求超时，请稍后重试")
        return None
    except HTTPError as e:
        if e.response.status_code == 400:
            print(f"❌ 请求参数错误: {e.response.json().get('detail', '未知错误')}")
        elif e.response.status_code == 500:
            print(f"❌ 服务器内部错误: {e.response.json().get('detail', '未知错误')}")
        else:
            print(f"❌ HTTP错误 {e.response.status_code}: {e.response.json().get('detail', '未知错误')}")
        return None
    except Exception as e:
        print(f"❌ 未知错误: {str(e)}")
        return None

# 使用示例
result = safe_api_call("http://localhost:8000/generate-sql", 
                      method="POST", 
                      json={"question": "查询用户信息"})

if result:
    print(f"✅ 成功: {result}")
else:
    print("🚨 API调用失败")
```

## 🎯 最佳实践

### 1. 性能优化

#### 连接池管理
```python
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

class OptimizedSQLGenClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
        
        # 配置重试策略
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        
        # 配置连接适配器
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # 设置超时
        self.session.timeout = 30
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.session.close()

# 使用上下文管理器
with OptimizedSQLGenClient() as client:
    result = client.generate_sql("查询用户信息")
```

#### 批量处理优化
```python
def efficient_batch_processing(questions, batch_size=10):
    """高效的批量处理"""
    with OptimizedSQLGenClient() as client:
        results = []
        
        # 分批处理
        for i in range(0, len(questions), batch_size):
            batch = questions[i:i + batch_size]
            
            try:
                batch_result = client.batch_generate_sql(batch)
                results.extend(batch_result['results'])
                
                # 显示进度
                print(f"已处理 {min(i + batch_size, len(questions))}/{len(questions)} 个问题")
                
            except Exception as e:
                print(f"批次 {i//batch_size + 1} 处理失败: {str(e)}")
                # 单独处理失败的批次
                for question in batch:
                    try:
                        result = client.generate_sql(question)
                        results.append({
                            "question": question,
                            "success": True,
                            "result": result
                        })
                    except Exception as single_error:
                        results.append({
                            "question": question,
                            "success": False,
                            "error": str(single_error)
                        })
        
        return results
```

### 2. 缓存策略

```python
import hashlib
import json
from functools import lru_cache
from typing import Dict, Any

class CachedSQLGenClient(OptimizedSQLGenClient):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._cache = {}
    
    def _get_cache_key(self, question: str, **params) -> str:
        """生成缓存键"""
        cache_data = {"question": question, **params}
        cache_str = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_str.encode()).hexdigest()
    
    def generate_sql_cached(self, question: str, **params) -> Dict[Any, Any]:
        """带缓存的SQL生成"""
        cache_key = self._get_cache_key(question, **params)
        
        # 检查缓存
        if cache_key in self._cache:
            print(f"🎯 缓存命中: {question[:30]}...")
            return self._cache[cache_key]
        
        # 调用API
        result = self.generate_sql(question, **params)
        
        # 存储到缓存
        if result and result.get('sql'):
            self._cache[cache_key] = result
            print(f"💾 已缓存: {question[:30]}...")
        
        return result
    
    def clear_cache(self):
        """清除缓存"""
        self._cache.clear()
        print("🗑️ 缓存已清除")
```

### 3. 监控和日志

```python
import logging
import time
from datetime import datetime
from typing import Dict, Any

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sql_api_client.log'),
        logging.StreamHandler()
    ]
)

class MonitoredSQLGenClient(CachedSQLGenClient):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.logger = logging.getLogger(self.__class__.__name__)
        self.call_stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "total_time": 0,
            "api_endpoints": {}
        }
    
    def _log_api_call(self, endpoint: str, success: bool, duration: float, **kwargs):
        """记录API调用"""
        self.call_stats["total_calls"] += 1
        self.call_stats["total_time"] += duration
        
        if success:
            self.call_stats["successful_calls"] += 1
            self.logger.info(f"✅ {endpoint} 成功 ({duration:.2f}s)")
        else:
            self.call_stats["failed_calls"] += 1
            self.logger.error(f"❌ {endpoint} 失败 ({duration:.2f}s)")
        
        # 记录端点统计
        if endpoint not in self.call_stats["api_endpoints"]:
            self.call_stats["api_endpoints"][endpoint] = {
                "calls": 0, "success": 0, "failed": 0, "total_time": 0
            }
        
        stats = self.call_stats["api_endpoints"][endpoint]
        stats["calls"] += 1
        stats["total_time"] += duration
        if success:
            stats["success"] += 1
        else:
            stats["failed"] += 1
    
    def generate_sql(self, question: str, **params) -> Dict[Any, Any]:
        """带监控的SQL生成"""
        start_time = time.time()
        success = False
        
        try:
            result = super().generate_sql(question, **params)
            success = result and not result.get('error')
            return result
        except Exception as e:
            self.logger.error(f"SQL生成异常: {str(e)}")
            raise
        finally:
            duration = time.time() - start_time
            self._log_api_call("generate_sql", success, duration, question=question)
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计"""
        total_calls = self.call_stats["total_calls"]
        if total_calls == 0:
            return {"message": "暂无调用记录"}
        
        avg_time = self.call_stats["total_time"] / total_calls
        success_rate = (self.call_stats["successful_calls"] / total_calls) * 100
        
        return {
            "总调用次数": total_calls,
            "成功调用": self.call_stats["successful_calls"],
            "失败调用": self.call_stats["failed_calls"],
            "成功率": f"{success_rate:.1f}%",
            "平均响应时间": f"{avg_time:.2f}s",
            "总耗时": f"{self.call_stats['total_time']:.2f}s",
            "端点统计": self.call_stats["api_endpoints"]
        }
```

### 4. 配置管理

```python
import os
from dataclasses import dataclass
from typing import Optional

@dataclass
class APIConfig:
    """API配置类"""
    base_url: str = "http://localhost:8000"
    timeout: int = 30
    max_retries: int = 3
    batch_size: int = 10
    cache_enabled: bool = True
    log_level: str = "INFO"
    
    @classmethod
    def from_env(cls) -> 'APIConfig':
        """从环境变量创建配置"""
        return cls(
            base_url=os.getenv("SQL_API_URL", "http://localhost:8000"),
            timeout=int(os.getenv("SQL_API_TIMEOUT", "30")),
            max_retries=int(os.getenv("SQL_API_MAX_RETRIES", "3")),
            batch_size=int(os.getenv("SQL_API_BATCH_SIZE", "10")),
            cache_enabled=os.getenv("SQL_API_CACHE", "true").lower() == "true",
            log_level=os.getenv("SQL_API_LOG_LEVEL", "INFO")
        )

# 使用配置
config = APIConfig.from_env()
client = MonitoredSQLGenClient(base_url=config.base_url)
```

### 5. 异步处理

```python
import asyncio
import aiohttp
from typing import List, Dict, Any

class AsyncSQLGenClient:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
    
    async def generate_sql_async(self, session: aiohttp.ClientSession, 
                                question: str, **params) -> Dict[str, Any]:
        """异步生成SQL"""
        async with session.post(
            f"{self.base_url}/generate-sql",
            json={"question": question, **params}
        ) as response:
            return await response.json()
    
    async def batch_generate_async(self, questions: List[str]) -> List[Dict[str, Any]]:
        """异步批量生成SQL"""
        async with aiohttp.ClientSession() as session:
            tasks = [
                self.generate_sql_async(session, question)
                for question in questions
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果
            processed_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    processed_results.append({
                        "question": questions[i],
                        "success": False,
                        "error": str(result)
                    })
                else:
                    processed_results.append({
                        "question": questions[i],
                        "success": True,
                        "result": result
                    })
            
            return processed_results

# 使用示例
async def main():
    client = AsyncSQLGenClient()
    questions = [
        "查询用户信息",
        "统计订单数量",
        "查询销售数据"
    ]
    
    results = await client.batch_generate_async(questions)
    for result in results:
        if result["success"]:
            print(f"✅ {result['question']}: {result['result']['sql']}")
        else:
            print(f"❌ {result['question']}: {result['error']}")

# 运行异步任务
# asyncio.run(main())
```

## 📊 监控和调试

### 启用详细日志
```python
import logging

# 设置日志级别
logging.basicConfig(level=logging.DEBUG)

# 启用requests库的详细日志
import requests
import http.client as http_client

http_client.HTTPConnection.debuglevel = 1
logging.getLogger().setLevel(logging.DEBUG)
requests_log = logging.getLogger("requests.packages.urllib3")
requests_log.setLevel(logging.DEBUG)
requests_log.propagate = True
```

### API性能监控
```python
def performance_test():
    """API性能测试"""
    client = MonitoredSQLGenClient()
    
    # 测试不同类型的查询
    test_cases = [
        "查询所有用户信息",
        "统计订单总数量",
        "查询最近30天的销售额",
        "找出购买次数最多的用户",
        "计算每个产品的平均价格"
    ]
    
    print("🧪 开始性能测试...")
    
    # 运行测试
    for question in test_cases:
        client.generate_sql_cached(question)
    
    # 输出统计信息
    stats = client.get_performance_stats()
    print("\n📊 性能统计:")
    for key, value in stats.items():
        print(f"  {key}: {value}")

# performance_test()
```

---

## 📞 技术支持

如果在使用过程中遇到问题，请：

1. **检查API文档**: `http://localhost:8000/docs`
2. **查看健康状态**: `http://localhost:8000/health`
3. **检查服务日志**: 查看控制台输出
4. **使用测试客户端**: `python enhanced_api_client.py --test`

### 常用诊断命令
```bash
# 检查服务状态
curl http://localhost:8000/health

# 测试API功能
python enhanced_api_client.py --test

# 运行工作流程演示
python enhanced_api_client.py --demo

# 生成单个SQL
python enhanced_api_client.py --question "查询用户信息"
```

---

*最后更新时间: 2024年*
