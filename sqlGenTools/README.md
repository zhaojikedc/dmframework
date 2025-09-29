# sqlGenTools

一个基于AI的智能SQL生成工具，支持自然语言转SQL查询。

## 主要功能

-  自然语言转SQL查询
-  向量数据库增强的智能搜索
-  Web界面和API双重支持
-  多种SQL方言支持（Hive、Presto、Spark等）
-  SQL自动修复和优化
-  批量SQL生成
-  用户反馈收集和优化

## 快速开始

### 环境要求
- Python 3.8+
- 所需依赖见requirements.txt

### 安装
\\\ash
# 克隆仓库
git clone https://github.com/zhaojikedc/sqlGenTools.git
cd sqlGenTools

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp env_example.env .env
# 编辑.env文件，配置AI模型API密钥
\\\

### 启动Web界面
\\\ash
python -m streamlit run final_enhanced_web.py --server.port 8501
\\\

### 启动API服务
\\\ash
python simple_api_server_enhanced.py
\\\

## 项目结构

- \inal_enhanced_web.py\ - Streamlit Web界面
- \simple_api_server_enhanced.py\ - FastAPI服务器
- \ector_enhanced_client.py\ - 增强版AI客户端
- \anna_sql_generator/\ - 核心SQL生成引擎
- \prompts/\ - 提示词配置
- \doc/\ - 详细文档

## 技术特性

- 支持多种AI模型提供商（OpenAI、DeepSeek、Claude等）
- 基于ChromaDB的向量搜索
- SQL兼容性自动修复
- 分区条件自动优化
- 英文字段别名规范
- Python 3.8兼容性支持

## 文档

详细文档请查看 [doc/README.md](doc/README.md)

## 许可证

MIT License
