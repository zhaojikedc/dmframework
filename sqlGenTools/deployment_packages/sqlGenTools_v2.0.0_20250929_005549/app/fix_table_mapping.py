#!/usr/bin/env python3
"""
修复表名映射问题
确保AI选择正确的表名，特别是任务监控明细表的映射
"""
import os
import sys
import chromadb
from pathlib import Path

def fix_table_name_mapping():
    """修复表名映射问题"""
    print("🔧 修复表名映射问题...")
    
    try:
        # 初始化ChromaDB
        client = chromadb.PersistentClient(path='./chroma_db')
        
        # 获取表信息集合
        try:
            collection = client.get_collection('vanna_table_info')
        except:
            print("❌ 未找到表信息集合，请先运行向量化")
            return False
        
        # 定义正确的表名映射
        correct_table_mappings = [
            {
                "table_name": "dm_tdsp.rpt_grd_task_monitor_re_dtl_di",
                "doc_content": "表名: dm_tdsp.rpt_grd_task_monitor_re_dtl_di, 描述: 任务监控明细报表, 用途: 任务监控数据统计, 别名: 任务监控明细表、任务明细表、监控明细表",
                "metadata": {
                    'table_name': 'dm_tdsp.rpt_grd_task_monitor_re_dtl_di',
                    'description': '任务监控明细报表',
                    'business_purpose': '任务监控数据统计',
                    'aliases': '任务监控明细表、任务明细表、监控明细表',
                    'type': 'table_info'
                }
            },
            {
                "table_name": "dm_tdsp_dw.grd_new_task_detail",
                "doc_content": "表名: dm_tdsp_dw.grd_new_task_detail, 描述: grd任务明细宽表, 用途: 陆运干支线任务明细统计, 别名: 任务明细表、运输任务明细表、陆运任务明细",
                "metadata": {
                    'table_name': 'dm_tdsp_dw.grd_new_task_detail',
                    'description': 'grd任务明细宽表',
                    'business_purpose': '陆运干支线任务明细统计',
                    'aliases': '任务明细表、运输任务明细表、陆运任务明细',
                    'type': 'table_info'
                }
            }
        ]
        
        # 添加正确的表名映射信息
        documents = []
        metadatas = []
        ids = []
        
        for i, mapping in enumerate(correct_table_mappings):
            documents.append(mapping["doc_content"])
            metadatas.append(mapping["metadata"])
            ids.append(f'correct_table_mapping_{i}')
        
        # 添加到向量数据库
        collection.add(documents=documents, metadatas=metadatas, ids=ids)
        print(f"✅ 已添加 {len(documents)} 个正确的表名映射")
        
        # 验证添加结果
        print("\n🔍 验证表名映射:")
        
        # 搜索"任务监控明细表"
        results = collection.query(
            query_texts=["任务监控明细表"],
            n_results=3
        )
        
        print("📋 '任务监控明细表' 搜索结果:")
        for i, doc in enumerate(results['documents'][0]):
            print(f"  {i+1}. {doc}")
        
        # 搜索"任务明细表"
        results2 = collection.query(
            query_texts=["任务明细表"],
            n_results=3
        )
        
        print("\n📋 '任务明细表' 搜索结果:")
        for i, doc in enumerate(results2['documents'][0]):
            print(f"  {i+1}. {doc}")
        
        return True
        
    except Exception as e:
        print(f"❌ 修复表名映射失败: {str(e)}")
        return False

def add_table_selection_rules():
    """添加表选择规则"""
    print("📝 添加表选择规则...")
    
    try:
        client = chromadb.PersistentClient(path='./chroma_db')
        
        # 获取或创建规则集合
        try:
            collection = client.get_collection('vanna_table_rules')
        except:
            collection = client.create_collection('vanna_table_rules')
        
        # 定义表选择规则
        table_rules = [
            {
                "rule": "任务监控明细表选择规则",
                "content": "当用户查询'任务监控明细表'时，应该选择dm_tdsp.rpt_grd_task_monitor_re_dtl_di表，因为这个表的描述就是'任务监控明细报表'，完全匹配用户查询意图",
                "metadata": {
                    "type": "table_selection_rule",
                    "query_keywords": "任务监控明细表",
                    "correct_table": "dm_tdsp.rpt_grd_task_monitor_re_dtl_di",
                    "rule_type": "exact_match"
                }
            },
            {
                "rule": "任务明细表选择规则", 
                "content": "当用户查询'任务明细表'时，应该选择dm_tdsp_dw.grd_new_task_detail表，因为这个表的描述包含'任务明细表'，更匹配用户查询意图",
                "metadata": {
                    "type": "table_selection_rule",
                    "query_keywords": "任务明细表",
                    "correct_table": "dm_tdsp_dw.grd_new_task_detail",
                    "rule_type": "partial_match"
                }
            },
            {
                "rule": "表名匹配优先级规则",
                "content": "表名匹配优先级：1)完全匹配的表描述 > 2)部分匹配的表描述 > 3)语义相似的表描述。避免选择语义相关但描述不匹配的表",
                "metadata": {
                    "type": "table_selection_rule",
                    "rule_type": "priority_rule"
                }
            }
        ]
        
        documents = []
        metadatas = []
        ids = []
        
        for i, rule in enumerate(table_rules):
            documents.append(f"{rule['rule']}: {rule['content']}")
            metadatas.append(rule['metadata'])
            ids.append(f'table_rule_{i}')
        
        # 添加到向量数据库
        collection.add(documents=documents, metadatas=metadatas, ids=ids)
        print(f"✅ 已添加 {len(documents)} 个表选择规则")
        
        return True
        
    except Exception as e:
        print(f"❌ 添加表选择规则失败: {str(e)}")
        return False

def main():
    """主函数"""
    print("🚀 修复表名映射问题")
    print("=" * 50)
    
    # 检查ChromaDB是否存在
    if not Path('./chroma_db').exists():
        print("❌ ChromaDB目录不存在，请先运行向量化")
        return
    
    # 修复表名映射
    if fix_table_name_mapping():
        print("✅ 表名映射修复成功")
    else:
        print("❌ 表名映射修复失败")
        return
    
    # 添加表选择规则
    if add_table_selection_rules():
        print("✅ 表选择规则添加成功")
    else:
        print("❌ 表选择规则添加失败")
        return
    
    print("\n🎉 所有修复完成！")
    print("\n📋 修复内容:")
    print("1. ✅ 添加了正确的表名映射关系")
    print("2. ✅ 明确了任务监控明细表应该对应 dm_tdsp.rpt_grd_task_monitor_re_dtl_di")
    print("3. ✅ 明确了任务明细表应该对应 dm_tdsp_dw.grd_new_task_detail")
    print("4. ✅ 添加了表选择优先级规则")
    print("\n💡 现在AI应该会正确选择表名：")
    print("   - '任务监控明细表' → dm_tdsp.rpt_grd_task_monitor_re_dtl_di")
    print("   - '任务明细表' → dm_tdsp_dw.grd_new_task_detail")

if __name__ == "__main__":
    main()

