# SQL生成工具详细流程图 - Mermaid代码

## 1. 完整系统架构流程图

```mermaid
graph TD
    A["用户自然语言输入<br/>例: '查询昨天的订单数据'"] --> B["NLP增强器<br/>nlp_enhancer.py"]
    
    B --> C["查询意图分析<br/>analyze_query"]
    C --> D["查询类型识别<br/>SELECT/INSERT/UPDATE/DELETE"]
    C --> E["实体提取<br/>表名、字段名、条件值"]
    C --> F["置信度评估<br/>confidence_score"]
    
    D --> G["向量数据库搜索<br/>ChromaDB"]
    E --> G
    F --> G
    
    G --> H["数据库Schema向量<br/>表结构信息"]
    G --> I["字段信息向量<br/>字段含义和类型"]
    G --> J["SQL示例向量<br/>历史查询模式"]
    G --> K["业务规则向量<br/>数据约束和关系"]
    
    H --> L["向量检索结果<br/>相似度排序"]
    I --> L
    J --> L
    K --> L
    
    L --> M["上下文构建<br/>context_builder"]
    M --> N["Vanna SQL生成引擎<br/>vanna_model.generate_sql"]
    
    N --> O["大模型处理<br/>OpenAI/DeepSeek"]
    O --> P["SQL生成结果<br/>原始SQL代码"]
    
    P --> Q["SQL验证器<br/>_validate_sql"]
    Q --> R["语法检查<br/>SQLAlchemy验证"]
    Q --> S["逻辑检查<br/>表名字段存在性"]
    
    R --> T["SQL优化器<br/>query_optimizer"]
    S --> T
    T --> U["分区条件添加<br/>add_partition_conditions"]
    T --> V["索引提示添加<br/>hint_optimization"]
    
    U --> W["最终SQL输出<br/>可执行查询"]
    V --> W
    
    W --> X["结果执行<br/>execute_sql"]
    X --> Y["返回查询结果<br/>数据展示"]
```

## 2. 向量数据库详细输出流程图

```mermaid
graph TD
    A["用户查询<br/>'查询用户购买记录'"] --> B["向量化处理<br/>text2vec"]
    
    B --> C["ChromaDB搜索<br/>相似度检索"]
    
    C --> D["数据库Schema向量<br/>输出内容"]
    C --> E["字段信息向量<br/>输出内容"]
    C --> F["SQL示例向量<br/>输出内容"]
    C --> G["业务规则向量<br/>输出内容"]
    
    D --> D1["表结构信息<br/>• customers(id, name, email)<br/>• orders(id, customer_id, date)<br/>• 关系: orders.customer_id → customers.id"]
    
    E --> E1["字段业务含义<br/>• customers.name: 客户姓名<br/>• orders.total_amount: 订单金额<br/>• orders.order_date: 购买时间<br/>• 字段类型和约束信息"]
    
    F --> F1["相似SQL示例<br/>• SELECT c.name, o.total_amount FROM customers c JOIN orders o ON c.id = o.customer_id<br/>• SELECT * FROM orders WHERE customer_id = ? ORDER BY order_date DESC<br/>• 历史查询模式和最佳实践"]
    
    G --> G1["业务规则约束<br/>• 查询需要JOIN customers和orders表<br/>• 建议按订单日期倒序排列<br/>• 大数据量需要时间范围限制<br/>• 权限和合规要求"]
    
    D1 --> H["向量检索结果汇总"]
    E1 --> H
    F1 --> H
    G1 --> H
    
    H --> I["相似度排序<br/>• 0.89: SQL示例<br/>• 0.85: 表结构<br/>• 0.82: 字段信息<br/>• 0.78: 业务规则"]
    
    I --> J["上下文构建<br/>生成完整提示词"]
```

## 3. 大模型处理详细流程图

```mermaid
graph TD
    A["Vanna SQL生成引擎"] --> B["上下文输入"]
    
    B --> C["用户问题<br/>'查询用户购买记录'"]
    B --> D["数据库Schema<br/>表结构和关系"]
    B --> E["相关SQL示例<br/>历史查询模式"]
    B --> F["字段业务含义<br/>字段说明和类型"]
    B --> G["业务规则<br/>约束和优化建议"]
    B --> H["SQL方言要求<br/>MySQL/PostgreSQL等"]
    
    C --> I["大模型处理<br/>OpenAI GPT-4 / DeepSeek"]
    D --> I
    E --> I
    F --> I
    G --> I
    H --> I
    
    I --> J["模型输出分析"]
    
    J --> K["SQL代码生成<br/>原始查询语句"]
    J --> L["执行计划解释<br/>查询逻辑说明"]
    J --> M["置信度评估<br/>0.0-1.0分数"]
    J --> N["优化建议<br/>性能改进提示"]
    
    K --> O["SQL验证处理"]
    L --> O
    M --> O
    N --> O
    
    O --> P["语法检查<br/>SQLAlchemy验证"]
    O --> Q["逻辑检查<br/>表字段存在性"]
    O --> R["安全性检查<br/>SQL注入防护"]
    
    P --> S["验证结果"]
    Q --> S
    R --> S
    
    S --> T["SQL优化处理"]
    T --> U["分区条件优化<br/>添加时间范围"]
    T --> V["索引提示优化<br/>USE_INDEX提示"]
    T --> W["查询重写<br/>性能优化"]
    
    U --> X["最终SQL输出"]
    V --> X
    W --> X
    
    X --> Y["可执行SQL查询<br/>带注释和优化"]
```

## 4. 完整输出示例流程图

```mermaid
graph TD
    A["输入: '查询昨天的订单数据'"] --> B["向量数据库检索"]
    
    B --> C["Schema信息<br/>orders表结构"]
    B --> D["字段含义<br/>order_date, total_amount"]
    B --> E["SQL示例<br/>时间范围查询模式"]
    B --> F["业务规则<br/>数据过滤条件"]
    
    C --> G["Vanna引擎处理"]
    D --> G
    E --> G
    F --> G
    
    G --> H["大模型生成"]
    
    H --> I["原始SQL输出<br/>SELECT o.*, c.name FROM orders o LEFT JOIN customers c ON o.customer_id = c.id WHERE DATE(o.order_date) = CURDATE() - INTERVAL 1 DAY"]
    
    I --> J["SQL验证"]
    J --> K["语法正确 ✓"]
    J --> L["表字段存在 ✓"]
    J --> M["安全性检查 ✓"]
    
    K --> N["SQL优化"]
    L --> N
    M --> N
    
    N --> O["分区优化<br/>添加时间范围"]
    N --> P["索引提示<br/>USE_INDEX优化"]
    N --> Q["性能调优<br/>LIMIT限制"]
    
    O --> R["最终SQL输出"]
    P --> R
    Q --> R
    
    R --> S["执行结果<br/>返回数据"]
    
    S --> T["查询结果展示<br/>• 订单ID: 1001<br/>• 客户姓名: 张三<br/>• 订单日期: 2024-01-15<br/>• 订单金额: 299.00"]
```

## 5. 错误处理流程图

```mermaid
graph TD
    A["SQL生成结果"] --> B["验证检查"]
    
    B --> C["语法验证"]
    B --> D["逻辑验证"]
    B --> E["安全性验证"]
    
    C --> F{"语法正确?"}
    F -->|是| G["继续验证"]
    F -->|否| H["语法错误处理"]
    
    D --> I{"表字段存在?"}
    I -->|是| J["继续验证"]
    I -->|否| K["逻辑错误处理"]
    
    E --> L{"安全检查通过?"}
    L -->|是| M["验证通过"]
    L -->|否| N["安全错误处理"]
    
    H --> O["错误修复建议<br/>• 检查SQL语法<br/>• 修正拼写错误<br/>• 提供正确示例"]
    
    K --> P["错误修复建议<br/>• 检查表名拼写<br/>• 确认字段存在<br/>• 提供可用表字段列表"]
    
    N --> Q["错误修复建议<br/>• 移除危险操作<br/>• 添加参数化查询<br/>• 提供安全示例"]
    
    O --> R["重新生成SQL"]
    P --> R
    Q --> R
    
    R --> S["返回修复后SQL"]
    
    G --> M
    J --> M
    M --> T["SQL执行"]
    S --> T
    
    T --> U["执行成功<br/>返回数据"]
    T --> V["执行失败<br/>错误处理"]
    
    V --> W["错误分析<br/>• 数据库连接失败<br/>• 权限不足<br/>• 查询超时"]
    W --> X["错误恢复<br/>• 重试机制<br/>• 降级查询<br/>• 错误提示"]
```

这些详细的流程图展示了SQL生成工具中Vanna的核心作用，以及向量数据库和大模型如何协同工作，提供准确、优化的SQL查询结果。每个步骤都有明确的输入输出内容，便于理解和调试。

