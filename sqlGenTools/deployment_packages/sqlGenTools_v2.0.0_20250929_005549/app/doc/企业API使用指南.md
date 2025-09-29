# 企业SQL生成API使用指南

## 📋 概述

本指南介绍如何使用企业内部API网关调用SQL生成服务，基于您提供的API访问标准。

## 🔧 API配置信息

### 基础配置
- **API网关地址**: `http://ai-gateway.sit.sf-express.com/openapi/modelserving/api/modelservice-5490/v1`
- **认证方式**: Bearer Token
- **Content-Type**: `application/json`
- **User-Agent**: `vscode-restclient`

### 认证令牌
```
Bearer eyJhbGciOiJIUzUxMiIsInppcCI6IkRFRiJ9.eNpUjM0KgkAURt_lLsXLOKOjjTuRFkJYRC9wmbnWRP6QUxDiu2fLVh-cw_kWoFe4QbnARL8FMU480ORFPzp-zPx8--Eq_oFl1JlJRBRBDPNnDty31PNWN22NVXM6VBesj-c9rDHcg9-EpdRkqmOUhgxmnHRIttOoteXcWZkb57YzTwFKWSgj012h9PoFAAD__w.CxjPBAPUyxsNFb_Ni6v5dodEPk6VVP_v_Y6s1mPO44LTxVP9YbgDSIyzGrinLdUUA-PdFIxhuk-TB-l0-Ry1OQ
```

## 📁 文件说明

### 1. `simple_enterprise_sql_client.py`
**简化版企业API客户端** - 推荐使用
- 直接基于您提供的API调用标准
- 简单易用，适合快速集成
- 包含连接测试、单个SQL生成、批量生成功能

### 2. `enterprise_sql_api_client.py`
**完整版企业API客户端**
- 功能全面，包含错误处理、重试机制
- 支持交互式使用和批量处理
- 适合生产环境使用

### 3. `enterprise_api_config.py`
**配置管理模块**
- 统一管理API配置参数
- 支持环境变量配置
- 配置验证功能

### 4. `enterprise.env`
**环境配置文件**
- 包含所有可配置参数
- 复制为`.env`文件使用
- 根据实际环境调整配置

## 🚀 使用方法

### 快速开始

#### 1. 测试API连接
```bash
python simple_enterprise_sql_client.py test
```

#### 2. 生成单个SQL
```bash
python simple_enterprise_sql_client.py generate:查询所有用户信息
```

#### 3. 交互式使用
```bash
python simple_enterprise_sql_client.py interactive
```

#### 4. 运行演示
```bash
python simple_enterprise_sql_client.py demo
```

### Python代码示例

#### 基础使用
```python
from simple_enterprise_sql_client import SimpleEnterpriseSQLClient

# 创建客户端
client = SimpleEnterpriseSQLClient()

# 测试连接
success = client.test_connection()

# 生成SQL
if success:
    result = client.generate_sql("查询所有用户的姓名和邮箱")
    if result["success"]:
        print(f"生成的SQL: {result['sql']}")
    else:
        print(f"生成失败: {result['error']}")
```

#### 批量处理
```python
# 批量生成SQL
questions = [
    "查询所有用户信息",
    "统计订单总数",
    "查询最近一周的销售数据"
]

batch_result = client.batch_generate_sql(questions)
print(f"成功率: {batch_result['success_rate']}")

for result in batch_result['results']:
    if result['success']:
        print(f"问题: {result['question']}")
        print(f"SQL: {result['sql']}")
    else:
        print(f"失败: {result['question']} - {result['error']}")
```

#### 使用完整版客户端
```python
from enterprise_sql_api_client import EnterpriseSQLAPIClient

# 创建客户端（可自定义配置）
client = EnterpriseSQLAPIClient(
    base_url="http://your-api-gateway.com/v1",
    api_token="your_token_here"
)

# 生成SQL（支持更多参数）
result = client.generate_sql(
    question="查询用户信息",
    model_name="sql-generation-model",
    temperature=0.1,
    max_tokens=1000,
    sql_dialect="mysql"
)
```

## 🔧 配置说明

### 环境变量配置
创建`.env`文件（复制`enterprise.env`）：

```env
# 企业API配置
ENTERPRISE_API_URL=http://ai-gateway.sit.sf-express.com/openapi/modelserving/api/modelservice-5490/v1
ENTERPRISE_API_TOKEN=your_actual_token_here

# 模型配置
ENTERPRISE_MODEL_NAME=sql-generation-model

# 请求配置
ENTERPRISE_REQUEST_TIMEOUT=30
ENTERPRISE_MAX_RETRIES=3

# SQL生成参数
SQL_TEMPERATURE=0.1
SQL_MAX_TOKENS=1000
SQL_DIALECT=standard
```

### 代码中使用配置
```python
from enterprise_api_config import config

# 验证配置
if config.validate_config():
    # 使用配置创建客户端
    client = EnterpriseSQLAPIClient(
        base_url=config.ENTERPRISE_BASE_URL,
        api_token=config.ENTERPRISE_API_TOKEN
    )
```

## 📊 API接口说明

### 1. 模型查询接口
```http
GET /models
Authorization: Bearer {token}
Content-Type: application/json
```

### 2. SQL生成接口
```http
POST /completions
Authorization: Bearer {token}
Content-Type: application/json

{
    "model": "sql-generation-model",
    "prompt": "根据以下自然语言描述生成SQL查询:\n查询用户信息\n\nSQL:",
    "max_tokens": 500,
    "temperature": 0.1,
    "stop": [";", "\n\n"]
}
```

### 响应格式
```json
{
    "choices": [
        {
            "text": "SELECT * FROM users;",
            "index": 0,
            "finish_reason": "stop"
        }
    ],
    "usage": {
        "prompt_tokens": 20,
        "completion_tokens": 10,
        "total_tokens": 30
    }
}
```

## ⚠️ 故障排除

### 常见错误及解决方案

#### 1. HTTP 502 Bad Gateway
**可能原因**:
- API网关服务不可用
- 后端服务故障
- 网络连接问题

**解决方案**:
```python
# 检查网络连接
import requests
response = requests.get("http://ai-gateway.sit.sf-express.com")
print(f"网关状态: {response.status_code}")

# 检查具体服务
client = SimpleEnterpriseSQLClient()
client.test_connection()
```

#### 2. HTTP 401 Unauthorized
**可能原因**:
- API令牌过期或无效
- 认证头格式错误

**解决方案**:
```python
# 验证令牌格式
token = "your_token_here"
headers = {
    'authorization': f"Bearer {token}",
    'content-type': "application/json"
}

# 测试认证
response = requests.get(api_url, headers=headers)
```

#### 3. HTTP 403 Forbidden
**可能原因**:
- 权限不足
- API访问限制

**解决方案**:
- 联系管理员检查API权限
- 确认令牌的访问范围

#### 4. 连接超时
**解决方案**:
```python
# 增加超时时间
client = SimpleEnterpriseSQLClient()
client.headers['timeout'] = '60'  # 60秒超时

# 或在请求中指定
response = requests.get(url, headers=headers, timeout=60)
```

### 调试技巧

#### 启用详细日志
```python
import logging
logging.basicConfig(level=logging.DEBUG)

# 使用客户端时会显示详细的请求信息
client = SimpleEnterpriseSQLClient()
client.test_connection()
```

#### 检查网络连接
```bash
# 测试网关连通性
curl -I http://ai-gateway.sit.sf-express.com

# 测试具体API
curl -X GET "http://ai-gateway.sit.sf-express.com/openapi/modelserving/api/modelservice-5490/v1/models" \
  -H "authorization: Bearer your_token" \
  -H "content-type: application/json"
```

## 🔐 安全注意事项

1. **API令牌安全**
   - 不要在代码中硬编码令牌
   - 使用环境变量或配置文件
   - 定期更换令牌

2. **网络安全**
   - 在生产环境使用HTTPS
   - 配置防火墙规则
   - 限制API访问来源

3. **数据安全**
   - 不在日志中记录敏感信息
   - 对SQL结果进行脱敏处理
   - 定期清理缓存文件

## 📈 性能优化

### 1. 请求优化
```python
# 使用连接池
import requests
from requests.adapters import HTTPAdapter

session = requests.Session()
adapter = HTTPAdapter(pool_connections=10, pool_maxsize=20)
session.mount('http://', adapter)
session.mount('https://', adapter)
```

### 2. 缓存机制
```python
import json
import hashlib
from datetime import datetime, timedelta

class SQLCache:
    def __init__(self, cache_file='sql_cache.json'):
        self.cache_file = cache_file
        self.cache = self._load_cache()
    
    def get_cache_key(self, question):
        return hashlib.md5(question.encode()).hexdigest()
    
    def get(self, question):
        key = self.get_cache_key(question)
        if key in self.cache:
            cached_item = self.cache[key]
            # 检查是否过期（1小时）
            cached_time = datetime.fromisoformat(cached_item['timestamp'])
            if datetime.now() - cached_time < timedelta(hours=1):
                return cached_item['sql']
        return None
    
    def set(self, question, sql):
        key = self.get_cache_key(question)
        self.cache[key] = {
            'sql': sql,
            'timestamp': datetime.now().isoformat()
        }
        self._save_cache()
```

### 3. 并发处理
```python
import asyncio
import aiohttp

async def generate_sql_async(session, question):
    async with session.post(url, json=data) as response:
        return await response.json()

# 批量异步处理
async def batch_generate_async(questions):
    async with aiohttp.ClientSession() as session:
        tasks = [generate_sql_async(session, q) for q in questions]
        results = await asyncio.gather(*tasks)
        return results
```

## 📞 支持与联系

### 技术支持
- **API文档**: 查看企业内部API文档
- **测试工具**: 使用`python simple_enterprise_sql_client.py test`
- **日志分析**: 检查`enterprise_sql_api.log`文件

### 问题反馈
如遇到问题，请提供以下信息：
1. 错误信息和状态码
2. 请求的完整URL和参数
3. 使用的客户端版本
4. 网络环境信息

---

*最后更新: 2024年9月*
