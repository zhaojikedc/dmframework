"""
独立Web界面
不依赖API服务，直接使用核心模块
"""
import streamlit as st
import pandas as pd
import json
import sys
import os
import logging

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# 配置页面
st.set_page_config(
    page_title="Vanna SQL生成器 - 独立版",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@st.cache_resource
def get_sql_generator():
    """获取SQL生成器实例（缓存）"""
    try:
        # 动态导入以避免导入问题
        import importlib.util
        
        # 导入配置
        config_spec = importlib.util.spec_from_file_location(
            "config", os.path.join(project_root, "config.py")
        )
        config_module = importlib.util.module_from_spec(config_spec)
        config_spec.loader.exec_module(config_module)
        
        # 检查配置
        if not config_module.config.validate_config():
            st.error("配置验证失败，请检查 .env 文件")
            return None
        
        # 导入SQL生成器
        generator_spec = importlib.util.spec_from_file_location(
            "vanna_sql_generator", 
            os.path.join(project_root, "core", "vanna_sql_generator.py")
        )
        generator_module = importlib.util.module_from_spec(generator_spec)
        generator_spec.loader.exec_module(generator_module)
        
        # 创建生成器实例
        generator = generator_module.VannaSQLGenerator()
        return generator
        
    except Exception as e:
        st.error(f"初始化SQL生成器失败: {str(e)}")
        st.info("请确保已正确配置环境变量和依赖包")
        return None

def main():
    """主函数"""
    # 页面标题
    st.title("🔍 Vanna SQL生成器 - 独立版")
    st.markdown("基于Vanna和向量数据库的智能SQL生成工具（独立运行，无需API服务）")
    
    # 获取生成器
    generator = get_sql_generator()
    
    if generator is None:
        st.stop()
    
    # 侧边栏
    with st.sidebar:
        st.header("📊 系统状态")
        st.success("✅ 独立模式运行")
        
        # 显示模型信息
        try:
            model_info = generator.get_model_info()
            st.info(f"当前模型: {model_info.get('current_provider', 'N/A')}")
            st.info(f"SQL方言: {model_info.get('sql_dialect', 'N/A')}")
            st.info(f"数据库: {model_info.get('database_type', 'N/A')}")
        except Exception as e:
            st.error(f"获取模型信息失败: {str(e)}")
        
        st.divider()
        
        # 模型切换
        st.header("🤖 模型设置")
        try:
            available_models = generator.get_available_models()
            if available_models:
                provider_options = list(available_models.keys())
                current_provider = generator.provider_enum.value
                
                if current_provider in provider_options:
                    default_idx = provider_options.index(current_provider)
                else:
                    default_idx = 0
                
                new_provider = st.selectbox(
                    "模型提供商:",
                    options=provider_options,
                    index=default_idx
                )
                
                if new_provider != current_provider:
                    if st.button("🔄 切换模型"):
                        try:
                            generator.switch_model(new_provider)
                            st.success(f"已切换到 {new_provider}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"切换失败: {str(e)}")
            else:
                st.warning("没有可用的模型")
        except Exception as e:
            st.error(f"模型管理失败: {str(e)}")
    
    # 主界面
    tab1, tab2 = st.tabs(["🔍 SQL生成", "📊 数据库信息"])
    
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
        
        
        # 生成SQL按钮
        if st.button("🚀 生成SQL", type="primary"):
            if question:
                with st.spinner("正在生成SQL..."):
                    try:
                        # 设置SQL方言
                        generator.set_sql_dialect(sql_dialect)
                        
                        # 生成SQL
                        result = generator.generate_sql(question, context)
                        
                        if result.get("error"):
                            st.error(f"生成SQL失败: {result['error']}")
                        else:
                            # 显示生成的SQL
                            st.subheader("生成的SQL:")
                            st.code(result["sql"], language="sql")
                            
                            # 显示验证结果
                            if result.get("is_valid"):
                                st.success("✅ SQL语法验证通过")
                            else:
                                st.error(f"❌ SQL语法错误: {result.get('validation_error', '未知错误')}")
                            
                            # 显示查询意图
                            if result.get("query_intent"):
                                intent = result["query_intent"]
                                with st.expander("🧠 查询意图分析"):
                                    st.write(f"查询类型: {intent.get('type', 'unknown')}")
                                    st.write(f"涉及表: {', '.join(intent.get('tables', []))}")
                                    st.write(f"涉及列: {', '.join(intent.get('columns', []))}")
                                    st.write(f"置信度: {intent.get('confidence', 0):.2f}")
                            
                            # 显示建议
                            if result.get("suggestions"):
                                with st.expander("💡 查询建议"):
                                    for suggestion in result["suggestions"]:
                                        st.write(f"• {suggestion}")
                            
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
                    
                    except Exception as e:
                        st.error(f"生成SQL时发生错误: {str(e)}")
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
                    try:
                        result = generator.execute_sql(sql_to_execute)
                        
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
                    except Exception as e:
                        st.error(f"执行SQL时发生错误: {str(e)}")
            else:
                st.warning("请输入要执行的SQL")
    
    with tab2:
        st.header("数据库信息")
        
        if st.button("🔄 刷新数据库信息"):
            try:
                schema = generator.get_database_schema()
                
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
            except Exception as e:
                st.error(f"刷新数据库信息失败: {str(e)}")

if __name__ == "__main__":
    main()
