"""
Streamlit Web界面主应用
提供用户友好的Web界面
"""
import streamlit as st
import pandas as pd
import json
import requests
from typing import Dict, Any, List
import logging

# 配置页面
st.set_page_config(
    page_title="Vanna SQL生成器",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# API配置
API_BASE_URL = "http://localhost:8000"

class SQLGeneratorUI:
    """SQL生成器Web界面类"""
    
    def __init__(self):
        self.api_base_url = API_BASE_URL
    
    def call_api(self, endpoint: str, method: str = "GET", data: Dict = None) -> Dict[str, Any]:
        """调用API接口"""
        try:
            url = f"{self.api_base_url}{endpoint}"
            
            if method == "GET":
                response = requests.get(url, timeout=5)
            elif method == "POST":
                response = requests.post(url, json=data, timeout=10)
            else:
                raise ValueError(f"不支持的HTTP方法: {method}")
            
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError:
            return {"error": "API服务未运行", "connection_error": True}
        except requests.exceptions.Timeout:
            return {"error": "API请求超时", "timeout_error": True}
        except requests.exceptions.RequestException as e:
            return {"error": f"API调用失败: {str(e)}"}
        except Exception as e:
            return {"error": f"请求处理失败: {str(e)}"}
    
    def generate_sql(self, question: str, context: str = None, sql_dialect: str = "standard", model_provider: str = None, model_name: str = None) -> Dict[str, Any]:
        """生成SQL"""
        data = {
            "question": question, 
            "context": context, 
            "sql_dialect": sql_dialect,
            "model_provider": model_provider,
            "model_name": model_name
        }
        return self.call_api("/generate-sql", "POST", data)
    
    def execute_sql(self, sql: str) -> Dict[str, Any]:
        """执行SQL"""
        data = {"sql": sql}
        return self.call_api("/execute-sql", "POST", data)
    
    def get_database_schema(self) -> Dict[str, Any]:
        """获取数据库模式"""
        return self.call_api("/database-schema")
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return self.call_api("/model-info")
    
    def get_knowledge_stats(self) -> Dict[str, Any]:
        """获取知识库统计"""
        return self.call_api("/knowledge-stats")
    
    def get_available_models(self) -> Dict[str, Any]:
        """获取可用模型"""
        return self.call_api("/available-models")
    
    def switch_model(self, provider: str, model_name: str = None) -> Dict[str, Any]:
        """切换模型"""
        data = {"provider": provider, "model_name": model_name}
        return self.call_api("/switch-model", "POST", data)

def main():
    """主函数"""
    ui = SQLGeneratorUI()
    
    # 页面标题
    st.title("🔍 Vanna SQL生成器")
    st.markdown("基于Vanna和向量数据库的智能SQL生成工具")
    
    # 侧边栏
    with st.sidebar:
        st.header("📊 系统状态")
        
        # 健康检查
        health = ui.call_api("/health")
        if "error" not in health:
            st.success("✅ 系统运行正常")
            if "model_info" in health:
                model_info = health["model_info"]
                st.info(f"模型: {model_info.get('model_name', 'N/A')}")
                st.info(f"向量数据库: {model_info.get('vector_store_type', 'N/A')}")
                st.info(f"数据库类型: {model_info.get('database_type', 'N/A')}")
        else:
            if health.get("connection_error"):
                st.warning("⚠️ API服务未运行")
                st.info("请先启动API服务: `python start.py api`")
                st.info("或者使用: `python start.py both` 同时启动API和Web服务")
            else:
                st.error("❌ 系统异常")
                st.error(health["error"])
        
        st.divider()
        
        # 知识库统计
        st.header("📚 知识库统计")
        stats = ui.get_knowledge_stats()
        if "error" not in stats:
            st.metric("文档数量", stats.get("document_count", 0))
            st.metric("集合类型", stats.get("type", "N/A"))
        else:
            st.error("获取知识库统计失败")
    
    # 主界面
    tab1, tab2, tab3, tab4 = st.tabs(["🔍 SQL生成", "📊 数据库模式", "📚 知识库管理", "⚙️ 系统设置"])
    
    with tab1:
        st.header("SQL生成")
        
        # 输入区域
        question = st.text_area(
            "请输入您的自然语言问题:",
            placeholder="例如: 查询所有用户的姓名和邮箱",
            height=120
        )
        
        context = st.text_area(
            "上下文信息 (可选):",
            placeholder="提供额外的上下文信息，帮助生成更准确的SQL",
            height=80
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            # SQL方言选择
            sql_dialect = st.selectbox(
                "SQL方言:",
                options=["standard", "spark", "hive"],
                format_func=lambda x: {
                    "standard": "标准SQL (ANSI SQL)",
                    "spark": "SparkSQL (Apache Spark)",
                    "hive": "Hive SQL (Apache Hive)"
                }[x],
                index=0
            )
            
            # 模型选择
            available_models = ui.get_available_models()
            if "error" not in available_models:
                model_options = []
                model_mapping = {}
                
                for provider, models in available_models.get("available_models", {}).items():
                    for model in models:
                        display_name = f"{provider.upper()} - {model}"
                        model_options.append(display_name)
                        model_mapping[display_name] = (provider, model)
                
                if model_options:
                    current_provider = available_models.get("current_provider", "")
                    current_model = available_models.get("current_model", "")
                    current_display = f"{current_provider.upper()} - {current_model}"
                    
                    default_index = 0
                    if current_display in model_options:
                        default_index = model_options.index(current_display)
                    
                    selected_model = st.selectbox(
                        "选择模型:",
                        options=model_options,
                        index=default_index,
                        help="选择要使用的大模型"
                    )
                    
                    selected_provider, selected_model_name = model_mapping[selected_model]
                else:
                    selected_provider, selected_model_name = None, None
                    st.warning("没有可用的模型")
            else:
                selected_provider, selected_model_name = None, None
                if available_models.get("connection_error"):
                    st.warning("⚠️ 无法获取模型列表 - API服务未运行")
                    st.info("使用默认模型设置")
                    # 提供默认选项
                    selected_provider = st.selectbox(
                        "选择模型提供商:",
                        options=["openai", "deepseek", "claude", "qwen", "zhipu", "moonshot"],
                        index=1,  # 默认选择deepseek
                        help="API服务未运行时的模型选择"
                    )
                    selected_model_name = None
                else:
                    st.error("获取可用模型失败")
        
        
        # 生成SQL按钮
        if st.button("🚀 生成SQL", type="primary"):
            if question:
                with st.spinner("正在生成SQL..."):
                    result = ui.generate_sql(
                        question, 
                        context, 
                        sql_dialect, 
                        selected_provider, 
                        selected_model_name
                    )
                
                if "error" not in result:
                    # 显示生成的SQL
                    st.subheader("生成的SQL:")
                    st.code(result["sql"], language="sql")
                    
                    # 显示验证结果
                    if result.get("is_valid"):
                        st.success("✅ SQL语法验证通过")
                    else:
                        st.error(f"❌ SQL语法错误: {result.get('validation_error', '未知错误')}")
                    
                    # 显示相关知识
                    if result.get("relevant_knowledge"):
                        with st.expander("📚 相关知识"):
                            for knowledge in result["relevant_knowledge"]:
                                st.text(knowledge["document"])
                    
                    # 预览结果
                    if result.get("preview_result"):
                        st.subheader("查询结果预览:")
                        preview = result["preview_result"]
                        if preview["data"]:
                            df = pd.DataFrame(preview["data"])
                            st.dataframe(df, use_container_width=True)
                            if preview.get("has_more"):
                                st.info(f"显示前 {preview['row_count']} 条记录，实际结果可能更多")
                        else:
                            st.info("查询无结果")
                    
                    # 执行错误
                    if result.get("execution_error"):
                        st.error(f"执行错误: {result['execution_error']}")
                else:
                    st.error(f"生成SQL失败: {result['error']}")
            else:
                st.warning("请输入问题")
        
        # SQL执行区域
        st.divider()
        st.subheader("SQL执行")
        
        sql_to_execute = st.text_area(
            "输入要执行的SQL:",
            height=100,
            placeholder="SELECT * FROM users LIMIT 10;"
        )
        
        if st.button("▶️ 执行SQL"):
            if sql_to_execute:
                with st.spinner("正在执行SQL..."):
                    result = ui.execute_sql(sql_to_execute)
                
                if result.get("success"):
                    st.success("SQL执行成功!")
                    if result.get("data"):
                        df = pd.DataFrame(result["data"])
                        st.dataframe(df, use_container_width=True)
                        st.info(f"共 {result['row_count']} 条记录")
                    else:
                        st.info("查询无结果")
                else:
                    st.error(f"SQL执行失败: {result.get('error', '未知错误')}")
            else:
                st.warning("请输入要执行的SQL")
    
    with tab2:
        st.header("数据库模式")
        
        if st.button("🔄 刷新模式信息"):
            with st.spinner("正在获取数据库模式..."):
                schema = ui.get_database_schema()
            
            if "error" not in schema:
                st.success("数据库模式获取成功!")
                
                # 显示表信息
                for table_name, table_info in schema.items():
                    with st.expander(f"📋 表: {table_name}"):
                        # 列信息
                        st.subheader("列信息:")
                        columns_df = pd.DataFrame(table_info["columns"])
                        st.dataframe(columns_df, use_container_width=True)
                        
                        # 主键
                        if table_info.get("primary_keys"):
                            st.subheader("主键:")
                            st.write(", ".join(table_info["primary_keys"]))
                        
                        # 外键
                        if table_info.get("foreign_keys"):
                            st.subheader("外键:")
                            fk_df = pd.DataFrame(table_info["foreign_keys"])
                            st.dataframe(fk_df, use_container_width=True)
            else:
                st.error(f"获取数据库模式失败: {schema['error']}")
    
    with tab3:
        st.header("知识库管理")
        
        # 知识库统计
        st.subheader("知识库统计")
        stats = ui.get_knowledge_stats()
        if "error" not in stats:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("文档数量", stats.get("document_count", 0))
            with col2:
                st.metric("集合名称", stats.get("collection_name", "N/A"))
            with col3:
                st.metric("存储类型", stats.get("type", "N/A"))
        else:
            st.error("获取知识库统计失败")
        
        # 训练数据上传
        st.subheader("添加训练数据")
        
        training_data_text = st.text_area(
            "输入训练数据 (JSON格式):",
            height=200,
            placeholder='''[
  {
    "question": "查询所有用户",
    "sql": "SELECT * FROM users;"
  },
  {
    "question": "统计用户数量",
    "sql": "SELECT COUNT(*) FROM users;"
  }
]'''
        )
        
        if st.button("📚 添加训练数据"):
            if training_data_text:
                try:
                    training_data = json.loads(training_data_text)
                    data = {"training_data": training_data}
                    result = ui.call_api("/add-training-data", "POST", data)
                    
                    if "error" not in result:
                        st.success(f"成功添加 {result.get('count', 0)} 条训练数据")
                    else:
                        st.error(f"添加训练数据失败: {result['error']}")
                except json.JSONDecodeError:
                    st.error("JSON格式错误，请检查输入")
            else:
                st.warning("请输入训练数据")
        
        # 数据库训练
        st.subheader("数据库训练")
        st.info("基于当前数据库模式自动生成训练数据")
        
        if st.button("🎯 开始数据库训练"):
            with st.spinner("正在进行数据库训练..."):
                result = ui.call_api("/train-on-database", "POST")
            
            if "error" not in result:
                st.success("数据库训练完成!")
            else:
                st.error(f"数据库训练失败: {result['error']}")
    
    with tab4:
        st.header("系统设置")
        
        # 模型信息
        st.subheader("模型信息")
        model_info = ui.get_model_info()
        if "error" not in model_info:
            info_df = pd.DataFrame([model_info])
            st.dataframe(info_df, use_container_width=True)
        else:
            st.error("获取模型信息失败")
        
        # 系统配置
        st.subheader("系统配置")
        st.info("系统配置通过环境变量设置，请查看 .env 文件")

if __name__ == "__main__":
    main()
