# 长SQL支持配置指南

## 问题描述

当查询包含大量字段的表时，生成的SQL可能会被截断，例如：

```sql
SELECT declared_value_currency_code, src_hq_name, consign_tag, ... (被截断)
```

## 解决方案

### 1. 增加Token限制

设置环境变量 `MAX_TOKENS` 来增加AI模型的输出限制：

```bash
# Windows
set MAX_TOKENS=8000

# Linux/Mac
export MAX_TOKENS=8000
```

### 2. 推荐配置

根据SQL复杂度选择不同的token限制：

| SQL复杂度 | 推荐MAX_TOKENS | 支持字段数 | 说明 |
|-----------|----------------|------------|------|
| 简单查询 | 2000 | ~50个字段 | 基础SELECT查询 |
| 中等查询 | 4000 | ~100个字段 | 包含JOIN的查询 |
| 复杂查询 | 8000 | ~200个字段 | 多表复杂查询 |
| 超长查询 | 16000 | ~400个字段 | 包含所有字段的查询 |

### 3. 配置示例

#### 方法一：环境变量（推荐）

```bash
# 设置更高的token限制
set MAX_TOKENS=8000

# 启动应用
python -m streamlit run final_enhanced_web.py --server.port 8501 --server.headless true
```

#### 方法二：创建.env文件

在项目根目录创建 `.env` 文件：

```env
# AI模型配置
MAX_TOKENS=8000
MAX_RETRIES=3
REQUEST_TIMEOUT=120
RETRY_DELAY=2

# 提示词配置
PROMPT_MODE=append
PROMPT_TABLE_LIST_LIMIT=50
```

### 4. 调试信息

应用现在会输出详细的调试信息，帮助诊断token使用情况：

```
🔢 [DEBUG] 最大token限制: 8000
📏 [DEBUG] 系统提示词token估算: 625
📏 [DEBUG] 用户提示词token估算: 25

🔢 [DEBUG] Token使用情况:
📊 提示词token: 650
📊 完成token: 1200
📊 总token: 1850
📊 剩余token: 6800

✅ [DEBUG] SQL看起来完整（以分号结尾）
```

### 5. 自动修复

如果检测到SQL被截断，系统会自动尝试修复：

```
⚠️ [DEBUG] SQL可能被截断（不以分号结尾）
🔚 [DEBUG] SQL结尾: ...addressee_de;
🔧 [DEBUG] 检测到SQL被截断，尝试修复...
✅ [DEBUG] 已添加分号修复截断
```

### 6. 性能考虑

- 更高的token限制会增加API调用成本
- 建议根据实际需求调整
- 可以通过调试信息监控token使用情况

### 7. 故障排除

如果仍然出现截断问题：

1. 检查API密钥是否有token限制
2. 尝试使用更高级的模型（如GPT-4）
3. 考虑将复杂查询拆分为多个简单查询
4. 检查网络连接和超时设置

---

*最后更新: 2025-09-25*



