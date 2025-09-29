"""
简单的Excel数据向量化脚本 - Windows编码安全版本
"""
import pandas as pd
import chromadb
import os
import sys

def print_vector_error(message, solution=None):
    """打印向量化错误信息"""
    try:
        print("\n" + "="*50)
        print(f"❌ {message}")
        if solution:
            print(f"💡 解决方案: {solution}")
        print("="*50 + "\n")
    except UnicodeEncodeError:
        print("\n" + "="*50)
        print(f"[ERROR] {message}")
        if solution:
            print(f"[SOLUTION] {solution}")
        print("="*50 + "\n")
    except Exception:
        print("[ERROR] Vector operation failed")

def print_vector_success(message):
    """打印向量化成功信息"""
    try:
        print(f"✅ {message}")
    except UnicodeEncodeError:
        print(f"[SUCCESS] {message}")
    except Exception:
        print("[SUCCESS] Vector operation completed")

def print_vector_info(message):
    """打印向量化提示信息"""
    try:
        print(f"ℹ️  {message}")
    except UnicodeEncodeError:
        print(f"[INFO] {message}")
    except Exception:
        print("[INFO] Vector operation")

def vectorize_excel_data():
    """向量化Excel数据到ChromaDB"""
    print_vector_info("开始向量化Excel数据到ChromaDB")
    
    # 禁用ChromaDB遥测以避免posthog兼容性问题
    os.environ['ANONYMIZED_TELEMETRY'] = 'false'
    os.environ['CHROMA_TELEMETRY'] = 'false'
    
    client = None
    try:
        # 初始化ChromaDB
        client = chromadb.PersistentClient(path='./chroma_db')
        print_vector_info("ChromaDB初始化成功")
    except Exception as e:
        error_msg = str(e)
        if "not subscriptable" in error_msg or "posthog" in error_msg or "TypedDict" in error_msg:
            print_vector_error(
                "ChromaDB版本与Python 3.8不兼容",
                "请升级到Python 3.9+或降级chromadb版本: pip install chromadb==0.4.24"
            )
            # 尝试使用较老版本的兼容方式
            try:
                from chromadb.config import Settings
                client = chromadb.Client(Settings(
                    chroma_db_impl="duckdb+parquet",
                    persist_directory="./chroma_db",
                    anonymized_telemetry=False
                ))
                print_vector_info("使用兼容模式初始化ChromaDB")
            except Exception as e2:
                print_vector_error(f"兼容模式也失败: {str(e2)}", "请检查chromadb版本或Python版本")
                return False
        else:
            print_vector_error(f"ChromaDB初始化失败: {str(e)}")
            return False
    
    if client is None:
        print_vector_error("ChromaDB客户端初始化失败")
        return False
    
    # 1. 处理表基本信息
    try:
        print_vector_info("处理表基本信息...")
        collection = client.get_or_create_collection('vanna_table_info')
        
        # 读取Excel
        df = pd.read_excel('knowledge_parts_template_v2.xlsx', sheet_name='表基本信息')
        
        # 清空现有数据
        try:
            collection.delete(where={})
        except:
            pass
        
        documents = []
        metadatas = []
        ids = []
        
        for i, row in df.iterrows():
            table_name = str(row.get('table_name', ''))
            table_description = str(row.get('table_description', '')) if pd.notna(row.get('table_description')) else ''
            business_purpose = str(row.get('business_purpose', '')) if pd.notna(row.get('business_purpose')) else ''
            # 新增: 数据主题/主题域（兼容中英文列名）
            data_topic = ''
            for col in ['data_topic', '数据主题', '主题', '主题域']:
                if col in df.columns:
                    val = row.get(col)
                    if pd.notna(val):
                        data_topic = str(val)
                        break
            
            topic_part = f", 主题: {data_topic}" if data_topic else ''
            doc = f"表名: {table_name}, 描述: {table_description}, 用途: {business_purpose}{topic_part}"
            meta = {
                'table_name': table_name,
                'description': table_description,
                'business_purpose': business_purpose,
                'data_topic': data_topic,
                'type': 'table_info'
            }
            
            documents.append(doc)
            metadatas.append(meta)
            ids.append(f'table_{i}')
        
        # 添加到ChromaDB
        collection.add(documents=documents, metadatas=metadatas, ids=ids)
        print_vector_success(f"表信息向量化完成: {len(documents)} 条")
        
    except Exception as e:
        print_vector_error(
            f"表信息向量化失败: {str(e)}",
            "检查Excel文件是否存在且格式正确"
        )
    
    # 2. 处理字段信息（处理所有字段）
    try:
        print_vector_info("处理字段信息...")
        collection = client.get_or_create_collection('vanna_field_info')
        
        # 读取Excel
        df = pd.read_excel('field_info_template.xlsx', sheet_name='字段信息')
        
        # 清空现有数据
        try:
            collection.delete(where={})
        except:
            pass
        
        # 处理所有字段信息
        df_sample = df
        
        documents = []
        metadatas = []
        ids = []
        
        for i, row in df_sample.iterrows():
            table_name = str(row['table_name'])
            field_name = str(row['field_name'])
            business_meaning = str(row['business_meaning']) if pd.notna(row['business_meaning']) else ''
            field_description = str(row['field_description']) if pd.notna(row['field_description']) else ''
            data_type = str(row['data_type']) if pd.notna(row['data_type']) else ''
            
            # 合并含义和描述信息
            meaning_full = business_meaning
            if field_description and field_description != business_meaning:
                meaning_full = f"{business_meaning}({field_description})" if business_meaning else field_description
            
            doc = f"表: {table_name}, 字段: {field_name}, 含义: {meaning_full}, 类型: {data_type}"
            meta = {
                'table_name': table_name,
                'field_name': field_name,
                'business_meaning': business_meaning,
                'data_type': data_type,
                'type': 'field_info'
            }
            
            documents.append(doc)
            metadatas.append(meta)
            ids.append(f'field_{i}')
        
        # 添加到ChromaDB
        collection.add(documents=documents, metadatas=metadatas, ids=ids)
        print_vector_success(f"字段信息向量化完成: {len(documents)} 条")
        
    except Exception as e:
        print_vector_error(
            f"字段信息向量化失败: {str(e)}",
            "检查Excel文件是否存在且格式正确"
        )
    
    # 3. 处理表关系信息（可选的新sheet）
    try:
        print_vector_info("处理表关系信息...")
        rel_collection = client.get_or_create_collection('vanna_table_relations')
        # 清空
        try:
            rel_collection.delete(where={})
        except:
            pass

        # 优先按常用命名尝试读取sheet
        relation_df = None
        for sheet_name in ['表关系信息', '表关系', '关系', 'relations', 'table_relations']:
            try:
                relation_df = pd.read_excel('knowledge_parts_template_v2.xlsx', sheet_name=sheet_name)
                break
            except Exception:
                continue
        if relation_df is not None:
            documents, metadatas, ids = [], [], []
            # 列名兼容
            def first_col(cols):
                for c in cols:
                    if c in relation_df.columns:
                        return c
                return None
            c_left = first_col(['left_table', 'source_table', '左表', '源表'])
            c_right = first_col(['right_table', 'target_table', '右表', '目标表'])
            c_keys = first_col(['join_keys', 'join_key', '关联字段', '连接键', 'source_column', 'target_column'])
            c_type = first_col(['relation', 'join_type', '关系', '连接类型', 'relation_type'])
            c_desc = first_col(['description', 'desc', '备注', '说明', 'relation_description'])

            for i, row in relation_df.iterrows():
                # 标准列名逻辑
                source_table = str(row.get('source_table', '')) if 'source_table' in relation_df.columns else ''
                target_table = str(row.get('target_table', '')) if 'target_table' in relation_df.columns else ''
                source_column = str(row.get('source_column', '')) if 'source_column' in relation_df.columns else ''
                target_column = str(row.get('target_column', '')) if 'target_column' in relation_df.columns else ''
                relation_type = str(row.get('relation_type', '')) if 'relation_type' in relation_df.columns else ''
                description = str(row.get('relation_description', '')) if 'relation_description' in relation_df.columns else ''
                
                # 构建连接键: source_table.source_column = target_table.target_column
                if source_column and target_column:
                    jk = f"{source_table}.{source_column} = {target_table}.{target_column}"
                elif source_column:
                    jk = f"{source_table}.{source_column}"
                elif target_column:
                    jk = f"{target_table}.{target_column}"
                else:
                    jk = ''
                
                if not source_table or not target_table:
                    continue
                    
                doc = f"表关系: {source_table} ⇄ {target_table}, 关系: {relation_type}, 键: {jk}, 说明: {description}"
                meta = {
                    'left_table': source_table,
                    'right_table': target_table,
                    'join_keys': jk,
                    'relation': relation_type,
                    'description': description,
                    'type': 'table_relation'
                }
                documents.append(doc)
                metadatas.append(meta)
                ids.append(f'relation_{i}')
            if documents:
                rel_collection.add(documents=documents, metadatas=metadatas, ids=ids)
                print_vector_success(f"表关系向量化完成: {len(documents)} 条")
            else:
                print_vector_info("表关系sheet存在但无有效数据")
        else:
            print_vector_info("未检测到表关系sheet，跳过")
    except Exception as e:
        print_vector_error(
            f"表关系向量化失败: {str(e)}",
            "检查Excel中是否存在‘表关系’sheet并确认列名"
        )

    # 4. 显示最终状态
    try:
        collections = client.list_collections()
        print(f"\nℹ️  ChromaDB最终状态:")
        print(f"📋 存储位置: {os.path.abspath('./chroma_db')}")
        
        total_docs = 0
        for col in collections:
            count = col.count()
            total_docs += count
            print(f"  📋 {col.name}: {count} 条记录")
        
        print_vector_success(f"总计: {total_docs} 条记录")
        
        # 测试搜索
        print(f"\nℹ️  测试向量搜索:")
        table_collection = client.get_collection('vanna_table_info')
        results = table_collection.query(query_texts=["运单"], n_results=2)
        
        if results['documents'] and results['documents'][0]:
            for doc in results['documents'][0]:
                print(f"  🔍 找到: {doc}")
        
    except Exception as e:
        print_vector_error(
            f"状态检查失败: {str(e)}",
            "检查ChromaDB数据库文件是否损坏"
        )

if __name__ == "__main__":
    # 设置输出编码为UTF-8（如果支持）
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass
    
    vectorize_excel_data()

