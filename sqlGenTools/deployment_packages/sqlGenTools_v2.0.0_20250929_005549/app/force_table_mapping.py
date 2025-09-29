#!/usr/bin/env python3
"""
强制表名映射 - 确保AI选择正确的表名
"""
import os
import sys
import chromadb
from pathlib import Path

def force_table_mapping():
    """强制表名映射"""
    print("🔧 强制表名映射...")
    
    try:
        # 初始化ChromaDB
        client = chromadb.PersistentClient(path='./chroma_db')
        
        # 获取表信息集合
        try:
            collection = client.get_collection('vanna_table_info')
        except:
            print("❌ 未找到表信息集合")
            return False
        
        # 删除现有的映射（如果有重复）
        try:
            collection.delete(where={"type": "table_info", "table_name": "dm_tdsp.rpt_grd_task_monitor_re_dtl_di"})
            collection.delete(where={"type": "table_info", "table_name": "dm_tdsp_dw.grd_new_task_detail"})
            print("🗑️ 清理了现有映射")
        except:
            pass
        
        # 强制添加高优先级的表名映射
        force_mappings = [
            {
                "table_name": "dm_tdsp.rpt_grd_task_monitor_re_dtl_di",
                "doc_content": "任务监控明细表 表名: dm_tdsp.rpt_grd_task_monitor_re_dtl_di 描述: 任务监控明细报表 用途: 任务监控数据统计 别名: 任务监控明细表、任务明细表、监控明细表 优先级: 最高",
                "metadata": {
                    'table_name': 'dm_tdsp.rpt_grd_task_monitor_re_dtl_di',
                    'description': '任务监控明细报表',
                    'business_purpose': '任务监控数据统计',
                    'aliases': '任务监控明细表、任务明细表、监控明细表',
                    'priority': '最高',
                    'type': 'table_info'
                }
            },
            {
                "table_name": "dm_tdsp_dw.grd_new_task_detail",
                "doc_content": "任务明细表 表名: dm_tdsp_dw.grd_new_task_detail 描述: grd任务明细宽表 用途: 陆运干支线任务明细统计 别名: 任务明细表、运输任务明细表、陆运任务明细 优先级: 最高",
                "metadata": {
                    'table_name': 'dm_tdsp_dw.grd_new_task_detail',
                    'description': 'grd任务明细宽表',
                    'business_purpose': '陆运干支线任务明细统计',
                    'aliases': '任务明细表、运输任务明细表、陆运任务明细',
                    'priority': '最高',
                    'type': 'table_info'
                }
            }
        ]
        
        # 添加强制映射
        documents = []
        metadatas = []
        ids = []
        
        for i, mapping in enumerate(force_mappings):
            documents.append(mapping["doc_content"])
            metadatas.append(mapping["metadata"])
            ids.append(f'force_table_mapping_{i}')
        
        # 添加到向量数据库
        collection.add(documents=documents, metadatas=metadatas, ids=ids)
        print(f"✅ 已添加强制表名映射: {len(documents)} 个")
        
        # 验证结果
        print("\n🔍 验证强制映射:")
        
        # 搜索"任务监控明细表"
        results = collection.query(
            query_texts=["任务监控明细表"],
            n_results=3
        )
        
        print("📋 '任务监控明细表' 强制搜索结果:")
        for i, doc in enumerate(results['documents'][0]):
            print(f"  {i+1}. {doc}")
        
        # 搜索"任务明细表"
        results2 = collection.query(
            query_texts=["任务明细表"],
            n_results=3
        )
        
        print("\n📋 '任务明细表' 强制搜索结果:")
        for i, doc in enumerate(results2['documents'][0]):
            print(f"  {i+1}. {doc}")
        
        return True
        
    except Exception as e:
        print(f"❌ 强制表名映射失败: {str(e)}")
        return False

def main():
    """主函数"""
    print("🚀 强制表名映射")
    print("=" * 50)
    
    if force_table_mapping():
        print("\n🎉 强制表名映射完成！")
        print("\n💡 现在AI应该会优先选择正确的表名")
    else:
        print("\n❌ 强制表名映射失败")

if __name__ == "__main__":
    main()

