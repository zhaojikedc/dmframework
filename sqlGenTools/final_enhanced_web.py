# -*- coding: utf-8 -*-
"""
Final Enhanced Web Interface
Based on ChromaDB vector search for intelligent SQL generation
"""
import streamlit as st
import pandas as pd
import sqlite3
import os
from datetime import datetime
from vector_enhanced_client import VectorEnhancedAIClient
import html
import re

# Configure page
st.set_page_config(
    page_title="HIVE SQL 生成器",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_resource
def get_vector_ai_client():
    """Get vector enhanced AI client（便携包安全版本）"""
    try:
        print("[INFO] 正在初始化AI客户端...")
        client = VectorEnhancedAIClient()
        print("[SUCCESS] AI客户端初始化成功")
        return client
    except Exception as e:
        print(f"[ERROR] AI客户端初始化失败: {str(e)}")
        # 显示错误但不让Streamlit崩溃
        st.error(f"🔧 初始化失败: {str(e)}")
        st.info("💡 系统将尝试在基础模式下运行，部分功能可能受限")
        
        # 返回一个最小的客户端实例，避免None返回
        try:
            # 尝试创建一个最基础的客户端
            import os
            from dotenv import load_dotenv
            load_dotenv()
            
            class MinimalAIClient:
                def __init__(self):
                    self.providers = {
                        "deepseek": {
                            "api_key": os.getenv("DEEPSEEK_API_KEY"),
                            "base_url": os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
                            "model": "deepseek-coder"
                        }
                    }
                    self.default_provider = "deepseek"
                    self.chroma_client = None
                    self.collections = {}
                
                def generate_sql(self, query, provider="deepseek", sql_dialect="hive"):
                    return {
                        "error": "ChromaDB初始化失败，请检查向量数据库",
                        "status": "error",
                        "details": "系统正在基础模式下运行，向量搜索功能不可用"
                    }
            
            return MinimalAIClient()
        except Exception as minimal_error:
            print(f"[CRITICAL] 连最小客户端都无法创建: {str(minimal_error)}")
            st.error("🚨 系统初始化完全失败，请检查环境配置")
            st.stop()

def initialize_chat_history():
    """初始化聊天历史"""
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "conversation_context" not in st.session_state:
        st.session_state.conversation_context = ""

def add_to_chat_history(user_query, sql_result, success=True):
    """添加对话到历史记录"""
    import uuid
    timestamp = datetime.now().strftime("%H:%M:%S")
    chat_id = str(uuid.uuid4())[:8]  # 短ID用于反馈
    
    chat_entry = {
        "id": chat_id,
        "timestamp": timestamp,
        "user_query": user_query,
        "sql_result": sql_result,
        "success": success
    }
    
    st.session_state.chat_history.append(chat_entry)
    
    # 保持最近20条对话记录
    if len(st.session_state.chat_history) > 20:
        st.session_state.chat_history = st.session_state.chat_history[-20:]
    
    # 更新对话上下文（用于AI理解）
    update_conversation_context()

def update_conversation_context():
    """更新对话上下文，供AI参考"""
    recent_conversations = st.session_state.chat_history[-5:]  # 最近5条对话
    
    context_parts = []
    for conv in recent_conversations:
        if conv["success"]:
            context_parts.append(f"用户问题: {conv['user_query']}")
            if isinstance(conv['sql_result'], dict) and conv['sql_result'].get('success'):
                context_parts.append(f"生成的SQL: {conv['sql_result']['sql']}")
    
    st.session_state.conversation_context = "\n".join(context_parts[-10:])  # 最多10行上下文

def execute_sql(sql: str):
    """Execute SQL query with smart table name handling"""
    try:
        # Find database file
        db_files = ["test.db", "vanna_sql.db", "vanna.db"]
        db_path = None
        
        for db_file in db_files:
            if os.path.exists(db_file):
                db_path = db_file
                break
        
        if not db_path:
            return {"success": False, "error": "数据库文件不存在"}
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get actual table names in database
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")
        actual_tables = [row[0] for row in cursor.fetchall()]
        
        # Adapt HIVE-style table names to SQLite table names
        modified_sql = sql
        if actual_tables:
            import re
            
            # Replace HIVE-style table references with simple table names
            for table in actual_tables:
                # Match patterns like "dwd.dwd_waybill_info_dtl_di" -> "dwd_waybill_info_dtl_di"
                pattern = r'\b\w+\.' + re.escape(table) + r'\b'
                modified_sql = re.sub(pattern, table, modified_sql, flags=re.IGNORECASE)
                
                # Also try partial matches for similar table names
                table_parts = table.split('_')
                if len(table_parts) > 2:
                    # For table like "dwd_waybill_info_dtl_di", try matching "waybill_info"
                    for i in range(len(table_parts)-1):
                        partial = '_'.join(table_parts[i:i+2])
                        if len(partial) > 3:  # Avoid very short matches
                            pattern = r'\b\w+\.\w*' + re.escape(partial) + r'\w*\b'
                            modified_sql = re.sub(pattern, table, modified_sql, flags=re.IGNORECASE)
        
        # Execute the modified SQL
        cursor.execute(modified_sql)
        
        # Get column names
        columns = [description[0] for description in cursor.description] if cursor.description else []
        
        # Get data
        rows = cursor.fetchall()
        conn.close()
        
        return {
            "success": True,
            "columns": columns,
            "data": [dict(zip(columns, row)) for row in rows],
            "row_count": len(rows),
            "original_sql": sql,
            "executed_sql": modified_sql if modified_sql != sql else None
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

def validate_sql(sql: str):
    """Validate SQL syntax with smart table name handling"""
    try:
        # Find database file
        db_files = ["test.db", "vanna_sql.db", "vanna.db"]
        db_path = None
        
        for db_file in db_files:
            if os.path.exists(db_file):
                db_path = db_file
                break
        
        if not db_path:
            return False, "数据库文件不存在"
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get actual table names in database
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")
        actual_tables = [row[0] for row in cursor.fetchall()]
        
        if not actual_tables:
            conn.close()
            return False, "数据库中没有找到任何表"
        
        # For HIVE-style SQL, try to map schema.table to simple table name
        modified_sql = sql
        if sql.strip().upper().startswith('SELECT'):
            # Replace HIVE-style table references with simple table names
            import re
            
            # Find patterns like "schema.table_name" and replace with closest match
            for table in actual_tables:
                # Match patterns like "dwd.dwd_waybill_info_dtl_di" -> "dwd_waybill_info_dtl_di"
                pattern = r'\b\w+\.' + re.escape(table) + r'\b'
                modified_sql = re.sub(pattern, table, modified_sql, flags=re.IGNORECASE)
                
                # Also try partial matches
                table_parts = table.split('_')
                if len(table_parts) > 2:
                    # For table like "dwd_waybill_info_dtl_di", try matching "waybill_info"
                    for i in range(len(table_parts)-1):
                        partial = '_'.join(table_parts[i:i+2])
                        if len(partial) > 3:  # Avoid very short matches
                            pattern = r'\b\w+\.\w*' + re.escape(partial) + r'\w*\b'
                            modified_sql = re.sub(pattern, table, modified_sql, flags=re.IGNORECASE)
            
            try:
                # Try to validate the modified SQL
                cursor.execute(f"EXPLAIN QUERY PLAN {modified_sql}")
                conn.close()
                return True, "SQL语法正确，已自动适配表名"
            except Exception as e:
                # If validation fails, just return a warning instead of error
                conn.close()
                return True, f"SQL语法可能有问题但允许执行: {str(e)}"
        else:
            conn.close()
            return True, "非SELECT语句，跳过验证"
            
    except Exception as e:
        return False, f"验证失败: {str(e)}"

def main():
    """Main function"""
    # 数据库查询工具风格的CSS样式 - 优化后去除空白框
    st.markdown("""
    <style>
    /* 全局布局样式 - 去除默认边距 */
    .main .block-container {
        padding-top: 0.5rem;
        padding-left: 0.5rem;
        padding-right: 0.5rem;
        max-width: 100%;
    }
    
    /* 隐藏streamlit默认元素 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* 深色数据库工具风格 */
    .database-header {
        background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%);
        color: #ecf0f1;
        padding: 0.8rem 1.2rem;
        margin: -0.5rem -0.5rem 1rem -0.5rem;
        border-radius: 0;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        border-bottom: 3px solid #3498db;
    }
    
    .database-header h1 {
        margin: 0;
        font-size: 1.6rem;
        font-weight: 600;
        color: #ecf0f1;
    }
    
    .database-header p {
        margin: 0.3rem 0 0 0;
        font-size: 0.85rem;
        color: #bdc3c7;
    }
    
    /* 侧边栏数据库树形结构风格 */
    .css-1d391kg {
        background: linear-gradient(180deg, #2c3e50 0%, #34495e 100%);
        border-right: 1px solid #34495e;
    }
    
    /* 侧边栏标题 */
    .sidebar-header {
        background: #1a252f;
        color: #ecf0f1;
        padding: 1rem;
        margin: -1rem -1rem 1rem -1rem;
        font-weight: 600;
        font-size: 1.1rem;
        border-bottom: 2px solid #3498db;
    }
    
    /* 数据库连接状态卡片 */
    .db-connection-card {
        /* 隐藏绿色状态卡片 */
        display: none !important;
    }
    
    .db-error-card {
        background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%);
        color: white;
        padding: 0.8rem;
        border-radius: 6px;
        margin-bottom: 1rem;
        border-left: 4px solid #a93226;
        font-size: 0.9rem;
    }
    
    /* 数据表树形结构 */
    .table-tree {
        background: #2c3e50;
        color: #ecf0f1;
        padding: 0.6rem;
        border-radius: 6px;
        margin-bottom: 0.5rem;
        border-left: 3px solid #3498db;
        font-size: 0.85rem;
        font-family: 'Consolas', 'Monaco', monospace;
    }
    
    /* 主查询区域 */
    .query-workspace {
        background: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 8px;
        padding: 1.2rem;
        margin-bottom: 1rem;
    }
    
    .query-header {
        background: #495057;
        color: white;
        padding: 0.6rem 1rem;
        margin: -1.2rem -1.2rem 1rem -1.2rem;
        border-radius: 8px 8px 0 0;
        font-weight: 600;
        font-size: 1rem;
        border-bottom: 2px solid #6c757d;
    }
    
    /* SQL编辑器区域样式 */
    .sql-editor-container {
        background: #ffffff;
        border: 2px solid #dee2e6;
        border-radius: 6px;
        margin: 1rem 0;
        overflow: hidden;
    }
    
    .sql-editor-header {
        background: #f8f9fa;
        color: #495057;
        padding: 0.5rem 1rem;
        border-bottom: 1px solid #dee2e6;
        font-size: 0.9rem;
        font-weight: 600;
    }
    
    /* 文本输入区域 */
    .stTextArea > div > div > textarea {
        background: #ffffff;
        border: 1px solid #ced4da;
        border-radius: 4px;
        font-family: 'Consolas', 'Monaco', monospace;
        font-size: 0.9rem;
        color: #495057;
    }
    
    /* 配置区域 */
    .config-panel {
        background: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 6px;
        padding: 1rem;
        margin-bottom: 1rem;
    }
    
    .config-header {
        color: #495057;
        font-weight: 600;
        font-size: 0.95rem;
        margin-bottom: 0.8rem;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid #dee2e6;
    }
    
    /* 执行按钮 */
    .execute-button {
        background: linear-gradient(135deg, #007bff 0%, #0056b3 100%);
        color: white;
        border: none;
        border-radius: 6px;
        padding: 0.7rem 2rem;
        font-weight: 600;
        font-size: 0.9rem;
        cursor: pointer;
        transition: all 0.2s ease;
        box-shadow: 0 2px 4px rgba(0,123,255,0.3);
    }
    
    .execute-button:hover {
        background: linear-gradient(135deg, #0056b3 0%, #004085 100%);
        transform: translateY(-1px);
        box-shadow: 0 4px 8px rgba(0,123,255,0.4);
    }
    
    /* SQL结果区域 */
    .sql-result-container {
        background: #ffffff;
        border: 1px solid #dee2e6;
        border-radius: 6px;
        margin: 1rem 0;
        overflow: hidden;
    }
    
    .sql-result-header {
        background: #28a745;
        color: white;
        padding: 0.6rem 1rem;
        font-weight: 600;
        font-size: 0.9rem;
    }
    
    .sql-error-header {
        background: #dc3545;
        color: white;
        padding: 0.6rem 1rem;
        font-weight: 600;
        font-size: 0.9rem;
    }
    
    /* 代码块样式 */
    .stCodeBlock {
        border: 1px solid #dee2e6;
        border-radius: 6px;
        background: #f8f9fa;
    }
    
    /* 工具栏样式 */
    .toolbar {
        background: #e9ecef;
        padding: 0.5rem 1rem;
        border-radius: 6px;
        margin-bottom: 1rem;
        border: 1px solid #ced4da;
    }
    
    /* 优化后的SQL容器 - 紧凑无空白 */
    .sql-container-optimized {
        background: #ffffff !important;
        border: 1px solid #e9ecef !important;
        border-radius: 12px !important;
        margin: 1rem 0 !important;
        overflow: hidden !important;
        padding: 0 !important; /* 移除容器padding */
    }
    
    .sql-code-block {
        position: relative !important;
        padding: 1rem !important;
        margin: 0 !important; /* 确保没有额外margin */
        background: transparent !important;
    }
    
    .sql-code-pre {
        margin: 0 !important; /* 关键：去除pre标签的默认margin */
        padding: 0 !important;
        font-family: 'Consolas', 'Monaco', monospace !important;
        font-size: 14px !important;
        line-height: 1.5 !important;
        color: #2d3748 !important;
        white-space: pre-wrap !important;
        background: transparent !important;
        border: none !important;
    }
    
    .copy-button-container {
        position: absolute !important;
        top: 0.5rem !important;
        right: 0.5rem !important;
        z-index: 10 !important;
    }
    
    .copy-btn {
        width: 32px !important;
        height: 32px !important;
        border: 1px solid #e5e7eb !important;
        border-radius: 8px !important;
        background: rgba(255, 255, 255, 0.9) !important;
        backdrop-filter: blur(10px) !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        cursor: pointer !important;
        transition: all 0.2s ease !important;
        color: #6b7280 !important;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1) !important;
        padding: 0 !important;
        margin: 0 !important;
    }
    
    .copy-btn:hover {
        background: rgba(255, 255, 255, 1) !important;
        border-color: #3b82f6 !important;
        color: #3b82f6 !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1) !important;
    }
    
    .copy-btn svg {
        width: 14px !important;
        height: 14px !important;
        stroke: currentColor !important;
        fill: none !important;
    }
    
    /* 状态指示器 */
    .status-indicator {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        margin-right: 0.5rem;
    }
    
    .status-online {
        background: #28a745;
        box-shadow: 0 0 8px rgba(40, 167, 69, 0.6);
    }
    
    .status-offline {
        background: #dc3545;
        box-shadow: 0 0 8px rgba(220, 53, 69, 0.6);
    }
    
    /* 选择框样式 */
    .stSelectbox > div > div {
        border-radius: 4px;
        border: 1px solid #ced4da;
        background: #ffffff;
    }
    
    /* 按钮样式统一 */
    .stButton > button {
        background: linear-gradient(135deg, #007bff 0%, #0056b3 100%);
        color: white;
        border: none;
        border-radius: 6px;
        padding: 0.6rem 1.5rem;
        font-weight: 600;
        font-size: 0.9rem;
        transition: all 0.2s ease;
        box-shadow: 0 2px 4px rgba(0,123,255,0.3);
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, #0056b3 0%, #004085 100%);
        transform: translateY(-1px);
        box-shadow: 0 4px 8px rgba(0,123,255,0.4);
    }
    
    /* 表格样式 */
    .dataframe {
        border: 1px solid #dee2e6;
        border-radius: 6px;
        overflow: hidden;
    }
    
    /* 小字体统一样式 */
    .small-text {
        font-size: 0.85rem;
        color: #6c757d;
    }

    /* SQL助手气泡式标签 */
    .assistant-label {
        display: flex !important;
        align-items: center !important;
        gap: 8px !important;
        padding: 0.5rem 0.75rem !important;
        color: #6b7280 !important;
        font-size: 0.9rem !important;
        margin: 0 !important; /* 确保标签没有多余margin */
    }
    .assistant-avatar {
        width: 24px !important;
        height: 24px !important;
        border-radius: 999px !important;
        background: linear-gradient(135deg, #e0f2fe 0%, #dbeafe 100%) !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        color: #1f2937 !important;
        font-weight: 700 !important;
        font-size: 12px !important;
    }
    
    /* Form容器样式 - 与对话消息宽度保持一致 */
    .stForm {
        position: relative !important;
        max-width: 800px !important;
        width: calc(100% - 2rem) !important;
        margin: 2rem auto 1rem auto !important;
        background: #ffffff !important;
        border: 1.5px solid #e5e7eb !important;
        border-radius: 16px !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08) !important;
        transition: all 0.3s ease !important;
        overflow: hidden !important;
        padding: 8px !important;
    }
    
    /* 响应式设计 */
    @media (max-width: 768px) {
        .stForm {
            width: calc(100% - 1rem) !important;
            margin: 1rem auto 0.5rem auto !important;
        }
    }
    
    .stForm:focus-within {
        border-color: #22c55e !important;
        box-shadow: 0 4px 16px rgba(34, 197, 94, 0.15) !important;
        transform: translateY(-1px) !important;
    }
    
    /* 文本输入框样式 */
    .stTextArea > div > div > textarea {
        border: none !important;
        background: transparent !important;
        resize: none !important;
        border-radius: 12px !important;
        padding: 20px 70px 70px 20px !important;  /* 底部留出更多空间给按钮 */
        font-size: 15px !important;
        line-height: 1.6 !important;
        min-height: 100px !important;
        max-height: 250px !important;
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
        color: #374151 !important;
    }
    
    .stTextArea > div > div > textarea::placeholder {
        color: #9ca3af !important;
        font-weight: 400 !important;
    }
    
    .stTextArea > div > div > textarea:focus {
        outline: none !important;
        box-shadow: none !important;
    }
    
    /* 发送按钮定位 - 确保在Form容器内部 */
    .stButton {
        position: absolute !important;
        right: 12px !important;
        bottom: 12px !important;
        z-index: 100 !important;
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        width: 40px !important;
        height: 40px !important;
        padding: 0 !important;
        min-height: 40px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        font-size: 18px !important;
        transition: all 0.2s ease !important;
        box-shadow: 0 2px 6px rgba(34, 197, 94, 0.25) !important;
        cursor: pointer !important;
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, #16a34a 0%, #15803d 100%) !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 4px 8px rgba(34, 197, 94, 0.3) !important;
    }
    
    .stButton > button:focus {
        outline: none !important;
        box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.2) !important;
    }
    
    .stButton > button:active {
        transform: translateY(0) !important;
        box-shadow: 0 2px 4px rgba(34, 197, 94, 0.2) !important;
    }
    
    /* 禁用状态 */
    .stButton > button:disabled {
        background: #d1d5db !important;
        cursor: not-allowed !important;
        box-shadow: none !important;
    }
    
    /* 调整textarea容器和标签 */
    .stTextArea {
        margin-bottom: 0 !important;
        position: relative !important;
    }
    
    .stTextArea > label {
        display: none !important;
    }
    
    /* 确保form内容的正确布局 */
    .stForm > div {
        position: relative !important;
        margin-bottom: 0 !important;
    }
    </style>
    <script>
        function copyToClipboard(text) {
            const plain = (text || '').replace(/<[^>]+>/g, '');
            const doNotify = (ok) => showNotification(ok ? 'SQL已复制到剪贴板' : '复制失败', ok ? 'success' : 'error');
            const pulse = () => {
                try {
                    const btn = event && event.currentTarget ? event.currentTarget : null;
                    if (btn) {
                        btn.style.transform = 'scale(0.95)';
                        setTimeout(()=>{ btn.style.transform = 'scale(1)'; }, 120);
                    }
                } catch(e) {}
            };
            // Modern API
            if (navigator.clipboard && navigator.clipboard.writeText) {
                navigator.clipboard.writeText(plain).then(()=>{ pulse(); doNotify(true); }).catch(()=>{ // Fallback
                    try {
                        const ta = document.createElement('textarea');
                        ta.value = plain;
                        ta.style.position = 'fixed';
                        ta.style.opacity = '0';
                        document.body.appendChild(ta);
                        ta.focus();
                        ta.select();
                        const ok = document.execCommand('copy');
                        document.body.removeChild(ta);
                        pulse();
                        doNotify(!!ok);
                    } catch(err) { pulse(); doNotify(false); }
                });
            } else {
                // Legacy fallback
                try {
                    const ta = document.createElement('textarea');
                    ta.value = plain;
                    ta.style.position = 'fixed';
                    ta.style.opacity = '0';
                    document.body.appendChild(ta);
                    ta.focus();
                    ta.select();
                    const ok = document.execCommand('copy');
                    document.body.removeChild(ta);
                    pulse();
                    doNotify(!!ok);
                } catch(err) { pulse(); doNotify(false); }
            }
        }
        
        function showNotification(message, type) {
            const notification = document.createElement('div');
            notification.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                padding: 12px 20px;
                background: ${type === 'success' ? '#22c55e' : '#ef4444'};
                color: white;
                border-radius: 8px;
                font-size: 14px;
                z-index: 10000;
                animation: slideIn 0.3s ease;
            `;
            notification.textContent = message;
            document.body.appendChild(notification);
            setTimeout(() => { notification.remove(); }, 1500);
        }
        
        // 移除未使用的下载函数
        // function downloadSQL(sqlContent, filename) { /* removed */ }
    </script>
    """, unsafe_allow_html=True)
    
    # 初始化聊天历史
    initialize_chat_history()
    
    # Get vector enhanced AI client
    ai_client = get_vector_ai_client()
    
    # 数据库对象浏览器侧边栏
    with st.sidebar:
        st.markdown("""
        <div class="sidebar-header">
            <span class="status-indicator status-online"></span>
            📂 Database Explorer
        </div>
        """, unsafe_allow_html=True)
        
        # 向量知识库连接状态
        st.markdown("**🔍 Vector Knowledge Base**", unsafe_allow_html=True)
        try:
            chromadb_status = {}
            for name, collection in ai_client.collections.items():
                try:
                    count = collection.count()
                    chromadb_status[name] = count
                except:
                    chromadb_status[name] = 0
            
            total_vectors = sum(chromadb_status.values())
            
            if total_vectors > 0:
                st.markdown(f"""
                <div class="db-connection-card">
                    <span class="status-indicator status-online"></span>
                    <strong>ChromaDB Connected</strong><br>
                    <small>Total Vectors: {total_vectors}</small>
                </div>
                """, unsafe_allow_html=True)
                
                # 简化的集合统计显示
                st.markdown(f"""
                <div style="padding: 0.5rem; font-size: 0.85rem; color: #bdc3c7;">
                    📊 Collections: {len([k for k, v in chromadb_status.items() if v > 0])}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div class="db-error-card">
                    <span class="status-indicator status-offline"></span>
                    <strong>Vector DB Empty</strong><br>
                    <small>Run: python simple_vectorize_safe.py</small>
                </div>
                """, unsafe_allow_html=True)
        except Exception as e:
            st.markdown("""
            <div class="db-error-card">
                <span class="status-indicator status-offline"></span>
                <strong>ChromaDB Error</strong><br>
                <small>Check vector database config</small>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # 本地数据库状态
        st.markdown("**🗄️ Local Database**", unsafe_allow_html=True)
        db_files = ["test.db", "vanna_sql.db", "vanna.db"]
        db_found = False
        
        for db_file in db_files:
            if os.path.exists(db_file):
                db_found = True
                st.markdown(f"""
                <div class="db-connection-card">
                    <span class="status-indicator status-online"></span>
                    <strong>Database Online</strong><br>
                    <small>File: {db_file}</small>
                </div>
                """, unsafe_allow_html=True)
                
                try:
                    conn = sqlite3.connect(db_file)
                    cursor = conn.cursor()
                    
                    # Get all tables
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")
                    tables = [row[0] for row in cursor.fetchall()]
                    
                    if tables:
                        # 简化的表统计显示
                        total_rows = 0
                        for table in tables:
                            cursor.execute(f"SELECT COUNT(*) FROM {table}")
                            total_rows += cursor.fetchone()[0]
                        
                        st.markdown(f"""
                        <div style="padding: 0.5rem; font-size: 0.85rem; color: #bdc3c7;">
                            📋 Tables: {len(tables)} | Rows: {total_rows:,}
                        </div>
                        """, unsafe_allow_html=True)
                    
                    conn.close()
                    break
                except Exception as e:
                    st.markdown(f"""
                    <div class="db-error-card">
                        <span class="status-indicator status-offline"></span>
                        <strong>Database Error</strong><br>
                        <small>{str(e)}</small>
                    </div>
                    """, unsafe_allow_html=True)
        
        if not db_found:
            st.markdown("""
            <div class="db-error-card">
                <span class="status-indicator status-offline"></span>
                <strong>No Database Found</strong><br>
                <small>Run: python init_database.py</small>
            </div>
            """, unsafe_allow_html=True)
    
        st.markdown("---")
        
        # 模型设置区域
        st.markdown("**⚙️ Settings**", unsafe_allow_html=True)
        
        # 模型选择
        model_provider = st.selectbox(
            "AI Model",
            ["deepseek", "openai", "moonshot", "enterprise"],
            index=0,
            key="sidebar_model_provider"
        )
        
        # SQL方言选择
        sql_dialect = st.selectbox(
            "SQL Dialect",
            ["Hive SQL", "Presto SQL", "Spark SQL"],
            index=0,
            key="sidebar_sql_dialect"
        )
        
        st.markdown("---")

        # 对话历史区域
        st.markdown("**💬 Chat History**", unsafe_allow_html=True)
        
        if st.session_state.chat_history:
            # 简约的清空历史按钮
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown("**Recent Conversations**")
            with col2:
                if st.button("🗑️", key="clear_history", help="Clear chat history"):
                    st.session_state.chat_history = []
                    st.session_state.conversation_context = ""
                    st.rerun()
            
            # 显示最近的5条对话
            recent_chats = st.session_state.chat_history[-5:]
            for i, chat in enumerate(reversed(recent_chats)):
                with st.expander(f"🕐 {chat['timestamp']} - Query {len(recent_chats)-i}", expanded=False):
                    st.markdown(f"**Question:** {chat['user_query'][:50]}...")
                    if chat['success'] and isinstance(chat['sql_result'], dict):
                        if chat['sql_result'].get('success'):
                            st.code(chat['sql_result']['sql'][:200] + "..." if len(chat['sql_result']['sql']) > 200 else chat['sql_result']['sql'], language="sql")
                        else:
                            st.error(f"Error: {chat['sql_result'].get('error', 'Unknown error')}")
                    else:
                        st.error("Generation failed")
        else:
            st.markdown("""
            <div style="padding: 1rem; color: #6c757d; text-align: center; font-style: italic;">
                No chat history yet.<br>
                Start a conversation above! 💭
            </div>
            """, unsafe_allow_html=True)
    
    # GPT风格的对话界面
    st.markdown("""
    <div style="max-width: 800px; margin: 0 auto;">
        <div style="text-align: center; margin-bottom: 2rem;">
            <h1 style="font-size: 2rem; font-weight: 600; color: #1f2937; margin: 0;">
                💬 SQL Assistant
            </h1>
            <p style="color: #6b7280; font-size: 1rem; margin: 0.5rem 0;">
                Ask me anything about your data in natural language
            </p>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # 对话历史显示区域
    chat_container = st.container()
    
    with chat_container:
        # 显示对话历史
        if st.session_state.chat_history:
            for chat in st.session_state.chat_history:
                # 用户消息（按行过滤纯标签；其余转义后渲染）
                raw_user_text = chat['user_query'] or ""
                lines = raw_user_text.splitlines()
                filtered_lines = [
                    html.escape(line) for line in lines
                    if not re.fullmatch(r"\s*</?\w+[^>]*>\s*", (line or "").strip())
                ]
                safe_text = "<br>".join(filtered_lines).strip()
                if safe_text:
                    st.markdown(f"""
                    <div style="display: flex; justify-content: flex-end; margin: 1rem 0;">
                        <div style="background: #3b82f6; color: white; padding: 0.75rem 1rem; 
                                    border-radius: 1rem; max-width: 70%; word-wrap: break-word;">
                            {safe_text}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                
                # AI回复
                if chat['success'] and isinstance(chat['sql_result'], dict) and chat['sql_result'].get('success'):
                    sql = chat['sql_result']['sql']
                    chat_id = chat['id']
                    
                    # 安全地转义SQL内容用于JavaScript
                    sql_escaped = sql.replace('\\', '\\\\').replace('`', '\\`').replace("'", "\\'").replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r')
                    
                    # SQL助手标签（紧贴SQL区域，无额外空白）
                    st.markdown(
                        """
                        <div class="assistant-label"> 
                            <span class="assistant-avatar">AI</span>
                            <span>SQL Assistant</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    # 优化后的SQL容器 - 简化结构，去除多余空白
                    st.markdown(f"""
                    <div class="sql-container-optimized">
                        <div class="sql-code-block">
                            <pre class="sql-code-pre"><code>{html.escape(sql)}</code></pre>
                            <div class="copy-button-container">
                                <button class="copy-btn" onclick="copyToClipboard('{sql_escaped}')" title="复制">
                                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                        <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                                        <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                                    </svg>
                                </button>
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    error_msg = "Generation failed"
                    if isinstance(chat['sql_result'], dict):
                        error_msg = chat['sql_result'].get('error', 'Generation failed')
                        
                    st.markdown(f"""
                    <div style="display: flex; justify-content: flex-start; margin: 1rem 0;">
                        <div style="background: #fef2f2; color: #dc2626; padding: 0.75rem 1rem; 
                                    border-radius: 1rem; max-width: 70%; border: 1px solid #fecaca;">
                            <strong>❌ Error:</strong> {html.escape(error_msg)}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            # 欢迎消息
            st.markdown("""
            <div style="text-align: center; margin: 3rem 0; color: #6b7280;">
                <div style="font-size: 3rem; margin-bottom: 1rem;">🤖</div>
                <h3 style="margin: 0;">Welcome to SQL Assistant!</h3>
                <p>Ask me anything about your database in natural language.</p>
                <div style="margin-top: 2rem; padding: 1rem; background: #f9fafb; border-radius: 0.5rem; text-align: left; max-width: 500px; margin-left: auto; margin-right: auto;">
                    <strong>💡 Try asking:</strong><br>
                    • "Show me all waybill information from yesterday"<br>
                    • "Get employee names and their departments"<br>
                    • "Find orders between two dates"
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    # 底部输入区域 - GPT风格
    st.markdown("<div style='margin-top: 2rem;'></div>", unsafe_allow_html=True)
    
    # 创建form来处理输入
    with st.form(key="chat_form", clear_on_submit=True):
        user_query = st.text_area(
            "Message",
            placeholder="Ask me anything about your database...",
            height=135,
            label_visibility="collapsed",
            key="chat_input"
        )
        
        # 发送按钮 - 使用发送图标
        send_button = st.form_submit_button("↗", help="Send message")
    
    # 处理消息发送
    if send_button and user_query.strip():
        with st.spinner("🔄 Generating SQL..."):
            try:
                # Generate SQL
                # 将SQL方言转换为标准格式
                dialect_mapping = {
                    "Hive SQL": "hive",
                    "Presto SQL": "presto", 
                    "Spark SQL": "spark"
                }
                dialect = dialect_mapping.get(st.session_state.get('sidebar_sql_dialect', 'Hive SQL'), "hive")
                
                # 使用对话上下文增强查询（使用侧边栏的设置）
                response = ai_client.generate_sql(
                    user_query,
                    st.session_state.get('sidebar_model_provider', 'deepseek'),
                    dialect
                )
                
                # 安全检查response类型
                if not isinstance(response, dict):
                    raise TypeError(f"API返回了意外的数据类型: {type(response)}")
                
                # 添加到聊天历史并重新运行以显示新消息
                add_to_chat_history(user_query, response, success=response.get("success", False))
                st.rerun()
            except Exception as e:
                # 添加系统错误到聊天历史
                error_response = {"error": str(e), "success": False}
                add_to_chat_history(user_query, error_response, success=False)
                st.rerun()

if __name__ == "__main__":
    main()