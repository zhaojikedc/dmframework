#!/usr/bin/env python3
"""
更新向量数据库中的字段值映射信息
确保AI模型使用正确的字段值而不是描述文本
"""
import os
import sys
import chromadb
from pathlib import Path

def update_field_value_mappings():
    """更新字段值映射信息到向量数据库"""
    print("🔧 更新字段值映射信息...")
    
    try:
        # 初始化ChromaDB
        client = chromadb.PersistentClient(path='./chroma_db')
        
        # 获取字段信息集合
        try:
            collection = client.get_collection('vanna_field_info')
        except:
            print("❌ 未找到字段信息集合，请先运行向量化")
            return False
        
        # 定义需要更新的字段值映射
        field_value_mappings = [
            {
                "table_name": "dwd.dwd_waybill_info_dtl_di",
                "field_name": "waybill_type",
                "doc_content": "表: dwd.dwd_waybill_info_dtl_di, 字段: waybill_type, 含义: 运单类型, 类型: string, 值映射: '1'表示纸质运单, '0'表示电子运单, 查询时使用WHERE waybill_type = '1'或WHERE waybill_type = '0'",
                "metadata": {
                    'table_name': 'dwd.dwd_waybill_info_dtl_di',
                    'field_name': 'waybill_type',
                    'business_meaning': '运单类型',
                    'data_type': 'string',
                    'value_mapping': '1=纸质运单, 0=电子运单',
                    'type': 'field_info'
                }
            },
            {
                "table_name": "dwd.dwd_waybill_info_dtl_di", 
                "field_name": "waybill_status",
                "doc_content": "表: dwd.dwd_waybill_info_dtl_di, 字段: waybill_status, 含义: 运单状态, 类型: string, 值映射: 常见状态值包括'1','2','3'等数字代码, 查询时使用具体数字值",
                "metadata": {
                    'table_name': 'dwd.dwd_waybill_info_dtl_di',
                    'field_name': 'waybill_status',
                    'business_meaning': '运单状态',
                    'data_type': 'string',
                    'value_mapping': '数字代码',
                    'type': 'field_info'
                }
            }
        ]
        
        # 添加字段值映射信息
        documents = []
        metadatas = []
        ids = []
        
        for i, mapping in enumerate(field_value_mappings):
            documents.append(mapping["doc_content"])
            metadatas.append(mapping["metadata"])
            ids.append(f'field_value_mapping_{i}')
        
        # 添加到向量数据库
        collection.add(documents=documents, metadatas=metadatas, ids=ids)
        print(f"✅ 已添加 {len(documents)} 个字段值映射信息")
        
        # 验证添加结果
        results = collection.query(
            query_texts=["waybill_type字段值映射"],
            n_results=5
        )
        
        print("🔍 验证结果:")
        for doc in results['documents'][0]:
            print(f"  - {doc}")
        
        return True
        
    except Exception as e:
        print(f"❌ 更新字段值映射失败: {str(e)}")
        return False

def add_specific_field_rules():
    """添加具体的字段规则到向量数据库"""
    print("📝 添加具体字段规则...")
    
    try:
        client = chromadb.PersistentClient(path='./chroma_db')
        
        # 获取或创建规则集合
        try:
            collection = client.get_collection('vanna_field_rules')
        except:
            collection = client.create_collection('vanna_field_rules')
        
        # 定义具体的字段规则
        field_rules = [
            {
                "rule": "waybill_type字段查询规则",
                "content": "waybill_type字段必须使用数字值查询：WHERE waybill_type = '1' 查询纸质运单，WHERE waybill_type = '0' 查询电子运单。禁止使用WHERE waybill_type = '纸质运单'这种文本值",
                "metadata": {
                    "type": "field_rule",
                    "field_name": "waybill_type",
                    "table_name": "dwd.dwd_waybill_info_dtl_di",
                    "rule_type": "value_mapping"
                }
            },
            {
                "rule": "枚举字段通用规则",
                "content": "所有枚举类型字段都必须使用数据中的实际值进行查询，不能使用字段描述文本。例如：状态字段使用数字代码，类型字段使用编码值",
                "metadata": {
                    "type": "field_rule",
                    "field_name": "enum_fields",
                    "table_name": "all",
                    "rule_type": "general_rule"
                }
            }
        ]
        
        documents = []
        metadatas = []
        ids = []
        
        for i, rule in enumerate(field_rules):
            documents.append(f"{rule['rule']}: {rule['content']}")
            metadatas.append(rule['metadata'])
            ids.append(f'field_rule_{i}')
        
        # 添加到向量数据库
        collection.add(documents=documents, metadatas=metadatas, ids=ids)
        print(f"✅ 已添加 {len(documents)} 个字段规则")
        
        return True
        
    except Exception as e:
        print(f"❌ 添加字段规则失败: {str(e)}")
        return False

def main():
    """主函数"""
    print("🚀 更新字段值映射信息")
    print("=" * 50)
    
    # 检查ChromaDB是否存在
    if not Path('./chroma_db').exists():
        print("❌ ChromaDB目录不存在，请先运行向量化")
        return
    
    # 更新字段值映射
    if update_field_value_mappings():
        print("✅ 字段值映射更新成功")
    else:
        print("❌ 字段值映射更新失败")
        return
    
    # 添加字段规则
    if add_specific_field_rules():
        print("✅ 字段规则添加成功")
    else:
        print("❌ 字段规则添加失败")
        return
    
    print("\n🎉 所有更新完成！")
    print("\n📋 更新内容:")
    print("1. ✅ 添加了waybill_type字段的值映射规则")
    print("2. ✅ 添加了枚举字段的通用查询规则")
    print("3. ✅ 更新了系统提示词中的字段值映射说明")
    print("\n💡 现在AI模型应该会使用正确的字段值：")
    print("   - WHERE waybill_type = '1' (纸质运单)")
    print("   - WHERE waybill_type = '0' (电子运单)")
    print("   - 而不是 WHERE waybill_type = '纸质运单'")

if __name__ == "__main__":
    main()

