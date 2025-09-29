# sqlGenTools独立API密钥使用指南

## 📋 概述

sqlGenTools现在支持客户端独立配置API密钥，无需在服务端预配置.env文件。这种方式特别适合：

- 🔐 API密钥需要保密的场景
- 🏢 多用户共享服务端，各自使用不同密钥
- 🚀 快速部署和测试
- 📱 客户端应用集成

## 🚀 快速开始

### 1. 启动无配置API服务器

使用新的启动脚本，无需预配置.env文件：

```bash
python start_api_no_env.py
```

**启动输出示例：**
```
🚀 sqlGenTools API服务器 - 免配置启动
==================================================
💡 特性:
   ✅ 无需预配置.env文件
   ✅ 支持客户端独立配置API密钥
   ✅ 向量搜索和SQL修复功能
   ✅ 完整的REST API接口

📍 服务地址:
   API文档: http://localhost:8000/docs
   健康检查: http://localhost:8000/health
```

### 2. 使用独立API密钥客户端

#### 方式1: 命令行调用

```bash
# 生成单个SQL查询
python enhanced_api_client_with_key.py --api-key "your-api-key" --question "查询用户信息"

# 指定模型提供商
python enhanced_api_client_with_key.py --api-key "sk-xxx" --provider "openai" --question "统计订单数量"

# 测试连接
python enhanced_api_client_with_key.py --test
```

#### 方式2: 交互式演示

```bash
python enhanced_api_client_with_key.py --demo
```

系统会提示输入API密钥和选择模型：
```
请输入您的API密钥（DeepSeek推荐）: sk-xxxxx
请选择模型提供商 (deepseek/openai/claude): deepseek
```

## 🔧 配置说明

### 支持的模型提供商

| 提供商 | 参数值 | API密钥格式 | 推荐度 |
|--------|--------|-------------|--------|
| DeepSeek | `deepseek` | `sk-xxx` | ⭐⭐⭐⭐⭐ |
| OpenAI | `openai` | `sk-xxx` | ⭐⭐⭐⭐ |
| Claude | `claude` | `sk-ant-xxx` | ⭐⭐⭐ |
| 通义千问 | `qwen` | `xxx` | ⭐⭐⭐ |
| 智谱AI | `zhipu` | `xxx` | ⭐⭐ |
| 月之暗面 | `moonshot` | `sk-xxx` | ⭐⭐ |

### API密钥获取

#### DeepSeek (推荐)
- 🌐 网站: https://platform.deepseek.com/
- 💰 价格: 非常便宜，性价比高
- 🚀 速度: 快速响应
- 📝 注册即可获得免费额度

#### OpenAI
- 🌐 网站: https://platform.openai.com/
- 💰 价格: 相对较贵
- 🎯 质量: 高质量输出
- 🔧 需要信用卡验证

## 📚 API接口说明

### 健康检查
```bash
GET /health
```

**响应示例：**
```json
{
  "status": "healthy",
  "service": "sqlGenTools Enhanced API",
  "version": "2.0.0",
  "api_keys_configured": false,
  "message": "API服务已启动，但需要配置AI模型密钥才能生成SQL"
}
```

### SQL生成
```bash
POST /generate-sql
Content-Type: application/json

{
  "question": "查询用户信息",
  "model_provider": "deepseek",
  "sql_dialect": "standard"
}
```

## 🔍 使用示例

### 示例1: 基础查询

```bash
python enhanced_api_client_with_key.py \
  --api-key "sk-your-deepseek-key" \
  --question "查询所有用户的基本信息"
```

**输出：**
```
💡 已设置 DEEPSEEK_API_KEY 环境变量
问题: 查询所有用户的基本信息
SQL: SELECT * FROM dim.dim_customer_info;
```

### 示例2: 复杂查询

```bash
python enhanced_api_client_with_key.py \
  --api-key "sk-your-deepseek-key" \
  --question "运单宽表关联产品维表，统计各产品板块的运费"
```

**输出：**
```
SQL: SELECT 
    p.plate_name AS product_plate,
    SUM(CAST(w.freight_rmb AS DECIMAL(15,2))) AS total_freight
FROM dwd.dwd_waybill_info_dtl_di w
LEFT JOIN dim.dim_prod_info_df p ON w.product_code = p.prod_code
WHERE w.inc_day = '20250125'
GROUP BY p.plate_name
ORDER BY total_freight DESC;
```

### 示例3: 程序化调用

```python
from enhanced_api_client_with_key import EnhancedAPIClientWithKey

# 创建客户端
client = EnhancedAPIClientWithKey(
    api_key="sk-your-api-key",
    model_provider="deepseek"
)

# 生成SQL
result = client.generate_sql("查询昨天的订单数据")
if result.get('success'):
    print(f"SQL: {result['sql']}")
else:
    print(f"错误: {result['error']}")
```

## 🛡️ 安全考虑

### API密钥保护

1. **环境变量**: 推荐使用环境变量存储密钥
   ```bash
   export DEEPSEEK_API_KEY="sk-your-key"
   python enhanced_api_client_with_key.py --question "查询数据"
   ```

2. **配置文件**: 创建客户端专用配置文件
   ```bash
   echo "DEEPSEEK_API_KEY=sk-your-key" > client.env
   source client.env
   ```

3. **程序化设置**: 在代码中动态设置
   ```python
   import os
   os.environ['DEEPSEEK_API_KEY'] = get_api_key_from_secure_storage()
   ```

### 最佳实践

- ✅ 不要在代码中硬编码API密钥
- ✅ 使用不同密钥区分开发/测试/生产环境
- ✅ 定期轮换API密钥
- ✅ 监控API密钥使用情况和费用
- ❌ 不要将密钥提交到版本控制系统
- ❌ 不要在日志中记录敏感信息

## 🚨 故障排除

### 常见问题

#### 1. 连接失败
```
❌ 无法连接到API服务器: http://localhost:8000
```
**解决方案：**
- 确认API服务器已启动: `python start_api_no_env.py`
- 检查端口是否被占用
- 确认防火墙设置

#### 2. API密钥无效
```
错误: 未配置AI模型API密钥
```
**解决方案：**
- 检查API密钥格式是否正确
- 确认API密钥有效且有余额
- 尝试不同的模型提供商

#### 3. SQL生成失败
```
错误: 向量增强客户端不可用
```
**解决方案：**
- 检查ChromaDB是否正常初始化
- 运行: `python simple_vectorize_safe.py`
- 查看详细错误日志

### 调试模式

启用详细日志：
```bash
# 设置环境变量
export DEBUG=true

# 或在客户端中查看详细响应
python enhanced_api_client_with_key.py --api-key "xxx" --question "测试" --verbose
```

## 🎯 高级功能

### 批量SQL生成

```python
client = EnhancedAPIClientWithKey(api_key="sk-xxx")

questions = [
    "查询用户信息",
    "统计订单数量", 
    "分析销售趋势"
]

result = client.batch_generate_sql(questions)
for i, sql_result in enumerate(result['results']):
    print(f"问题{i+1}: {sql_result['sql']}")
```

### SQL验证

```python
sql = "SELECT * FROM users WHERE id = 1"
result = client.validate_sql(sql)
print(f"SQL有效性: {result['is_valid']}")
```

### 自定义SQL方言

```python
result = client.generate_sql(
    question="查询数据",
    sql_dialect="mysql"  # 或 postgresql, oracle, etc.
)
```

## 📈 性能优化

### 1. 连接复用
```python
# 创建一次客户端，复用连接
client = EnhancedAPIClientWithKey(api_key="xxx")

# 多次调用SQL生成
for question in questions:
    result = client.generate_sql(question)
```

### 2. 异步处理
```python
import asyncio
import aiohttp

async def generate_sql_async(questions):
    async with aiohttp.ClientSession() as session:
        tasks = []
        for question in questions:
            task = session.post('/generate-sql', json={'question': question})
            tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        return results
```

### 3. 本地缓存
```python
import hashlib
import json

cache = {}

def cached_generate_sql(client, question):
    # 生成缓存键
    cache_key = hashlib.md5(question.encode()).hexdigest()
    
    if cache_key in cache:
        return cache[cache_key]
    
    # 生成SQL并缓存
    result = client.generate_sql(question)
    cache[cache_key] = result
    return result
```

## 🔄 迁移指南

### 从传统方式迁移

#### 旧方式 (需要.env配置)
```bash
# 1. 创建.env文件
echo "DEEPSEEK_API_KEY=sk-xxx" > .env

# 2. 启动服务器
python simple_api_server_enhanced.py

# 3. 使用标准客户端
python enhanced_api_client.py --question "查询数据"
```

#### 新方式 (独立API密钥)
```bash
# 1. 无需.env文件，直接启动
python start_api_no_env.py

# 2. 使用带密钥的客户端
python enhanced_api_client_with_key.py --api-key "sk-xxx" --question "查询数据"
```

### 兼容性说明

- ✅ 新客户端向后兼容旧服务器
- ✅ 旧客户端可以继续使用
- ✅ 新服务器支持两种方式
- ✅ 无需修改现有代码

## 📞 技术支持

如遇问题，请检查：

1. **服务器状态**: `curl http://localhost:8000/health`
2. **客户端连接**: `python enhanced_api_client_with_key.py --test`
3. **日志输出**: 查看控制台错误信息
4. **文档参考**: 查看 `/docs` 接口文档

---

**更新日期**: 2024年9月29日  
**版本**: sqlGenTools v2.0.0  
**状态**: ✅ 生产就绪
