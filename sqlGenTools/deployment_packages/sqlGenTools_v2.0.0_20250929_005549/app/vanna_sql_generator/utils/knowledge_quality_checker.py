"""
知识库质量检查和优化工具
检查问题与答案SQL的一致性和准确性
"""
import pandas as pd
import re
import sqlite3
from typing import Dict, List, Any, Tuple

def analyze_sql_complexity(sql: str) -> Dict[str, Any]:
    """分析SQL复杂度"""
    sql_upper = sql.upper()
    
    complexity_score = 0
    features = []
    
    # 基础查询
    if "SELECT" in sql_upper:
        complexity_score += 1
        features.append("基础查询")
    
    # 条件查询
    if "WHERE" in sql_upper:
        complexity_score += 1
        features.append("条件过滤")
    
    # 连接查询
    if any(join in sql_upper for join in ["JOIN", "INNER JOIN", "LEFT JOIN", "RIGHT JOIN"]):
        complexity_score += 2
        features.append("表连接")
    
    # 聚合查询
    if any(agg in sql_upper for agg in ["GROUP BY", "COUNT", "SUM", "AVG", "MAX", "MIN"]):
        complexity_score += 2
        features.append("聚合统计")
    
    # 窗口函数
    if "OVER" in sql_upper:
        complexity_score += 3
        features.append("窗口函数")
        
        # 具体窗口函数
        if "ROW_NUMBER()" in sql_upper:
            features.append("行号函数")
        if "RANK()" in sql_upper:
            features.append("排名函数")
        if "DENSE_RANK()" in sql_upper:
            features.append("密集排名")
        if "LAG(" in sql_upper or "LEAD(" in sql_upper:
            features.append("偏移函数")
    
    # 子查询
    if sql_upper.count("SELECT") > 1:
        complexity_score += 2
        features.append("子查询")
    
    # CTE
    if "WITH" in sql_upper:
        complexity_score += 2
        features.append("公共表表达式")
    
    # 确定难度级别
    if complexity_score <= 2:
        difficulty = "easy"
    elif complexity_score <= 5:
        difficulty = "medium"
    else:
        difficulty = "hard"
    
    return {
        "complexity_score": complexity_score,
        "difficulty": difficulty,
        "features": features
    }

def extract_tables_from_sql(sql: str) -> List[str]:
    """从SQL中提取表名"""
    tables = []
    
    # 简单的表名提取（可以进一步优化）
    sql_upper = sql.upper()
    
    # FROM子句
    from_pattern = r'FROM\s+(\w+)'
    from_matches = re.findall(from_pattern, sql_upper)
    tables.extend(from_matches)
    
    # JOIN子句
    join_pattern = r'JOIN\s+(\w+)'
    join_matches = re.findall(join_pattern, sql_upper)
    tables.extend(join_matches)
    
    return list(set(tables))

def check_question_sql_consistency(question: str, sql: str) -> Dict[str, Any]:
    """检查问题与SQL的一致性"""
    issues = []
    suggestions = []
    
    question_lower = question.lower()
    sql_upper = sql.upper()
    
    # 检查窗口函数一致性
    if "窗口函数" in question_lower or "排名" in question_lower:
        if "OVER" not in sql_upper:
            issues.append("问题提到窗口函数，但SQL中没有OVER子句")
            suggestions.append("添加窗口函数: ROW_NUMBER() OVER (...) 或 RANK() OVER (...)")
        
        # 检查具体函数类型
        if "排名" in question_lower:
            if "ROW_NUMBER" not in sql_upper and "RANK" not in sql_upper:
                issues.append("问题要求排名，但SQL中没有排名函数")
                suggestions.append("使用 RANK() 或 ROW_NUMBER() 函数")
    
    # 检查聚合一致性
    if any(word in question_lower for word in ["统计", "计算", "总数", "平均"]):
        if not any(agg in sql_upper for agg in ["COUNT", "SUM", "AVG", "GROUP BY"]):
            issues.append("问题要求统计，但SQL中没有聚合函数")
            suggestions.append("添加聚合函数: COUNT(), SUM(), AVG() 等")
    
    # 检查表连接一致性
    if any(word in question_lower for word in ["用户订单", "订单用户", "关联", "连接"]):
        tables_in_sql = extract_tables_from_sql(sql)
        if len(tables_in_sql) < 2 and "JOIN" not in sql_upper:
            issues.append("问题涉及多表关联，但SQL只查询单表")
            suggestions.append("考虑使用JOIN连接相关表")
    
    return {
        "issues": issues,
        "suggestions": suggestions,
        "consistency_score": max(0, 100 - len(issues) * 20)  # 每个问题扣20分
    }

def optimize_qa_sql_examples():
    """优化问题与答案SQL示例"""
    print("🔧 优化问题与答案SQL示例")
    print("=" * 50)
    
    # 原始示例
    original_examples = [
        {
            "question": "使用窗口函数计算用户订单排名",
            "sql_answer": "SELECT u.name, o.amount, ROW_NUMBER() OVER (PARTITION BY u.id ORDER BY o.amount DESC) as order_rank FROM users u JOIN orders o ON u.id = o.user_id;",
            "issue": "问题不够具体，SQL复杂度与问题不匹配"
        }
    ]
    
    # 优化后的示例
    optimized_examples = [
        {
            "question": "按时间排序计算用户订单排名",
            "sql_answer": "SELECT id, user_id, product_name, amount, order_date, RANK() OVER (PARTITION BY user_id ORDER BY order_date DESC) as order_rank FROM orders;",
            "question_type": "window",
            "difficulty": "hard",
            "tags": ["window_function", "rank", "partition_by_user", "order_by_date"],
            "related_tables": ["orders"],
            "sql_dialect": "spark",
            "explanation": "按订单时间降序排列，为每个用户的订单计算排名"
        },
        {
            "question": "按金额排序计算用户订单排名",
            "sql_answer": "SELECT u.name, o.amount, o.order_date, ROW_NUMBER() OVER (PARTITION BY u.id ORDER BY o.amount DESC) as amount_rank FROM users u JOIN orders o ON u.id = o.user_id;",
            "question_type": "window",
            "difficulty": "hard",
            "tags": ["window_function", "row_number", "join", "partition_by_user", "order_by_amount"],
            "related_tables": ["users", "orders"],
            "sql_dialect": "spark",
            "explanation": "连接用户表和订单表，按订单金额为每个用户计算排名"
        },
        {
            "question": "计算用户订单数量排名",
            "sql_answer": "SELECT user_id, COUNT(*) as order_count, RANK() OVER (ORDER BY COUNT(*) DESC) as user_rank FROM orders GROUP BY user_id;",
            "question_type": "window",
            "difficulty": "medium",
            "tags": ["window_function", "rank", "group_by", "count"],
            "related_tables": ["orders"],
            "sql_dialect": "spark",
            "explanation": "统计每个用户的订单数量，并按订单数量排名"
        },
        {
            "question": "分析用户订单趋势变化",
            "sql_answer": "SELECT user_id, amount, order_date, LAG(amount) OVER (PARTITION BY user_id ORDER BY order_date) as prev_amount, amount - LAG(amount) OVER (PARTITION BY user_id ORDER BY order_date) as amount_change FROM orders;",
            "question_type": "window",
            "difficulty": "hard",
            "tags": ["window_function", "lag", "trend_analysis", "partition_by_user"],
            "related_tables": ["orders"],
            "sql_dialect": "spark",
            "explanation": "使用LAG函数分析每个用户订单金额的变化趋势"
        }
    ]
    
    print("📊 优化前后对比:")
    print("\n❌ 原始示例问题:")
    for example in original_examples:
        print(f"  问题: {example['question']}")
        print(f"  SQL: {example['sql_answer']}")
        print(f"  问题: {example['issue']}")
        print()
    
    print("✅ 优化后示例:")
    for example in optimized_examples:
        print(f"  问题: {example['question']}")
        print(f"  SQL: {example['sql_answer']}")
        print(f"  说明: {example['explanation']}")
        print(f"  标签: {', '.join(example['tags'])}")
        print()
    
    return optimized_examples

def validate_sql_examples():
    """验证SQL示例的正确性"""
    print("\n✅ SQL示例验证")
    print("=" * 50)
    
    # 测试SQL示例
    test_sqls = [
        {
            "name": "按时间排序的订单排名",
            "sql": "SELECT id, user_id, product_name, amount, order_date, RANK() OVER (PARTITION BY user_id ORDER BY order_date DESC) as order_rank FROM orders;",
            "expected_features": ["窗口函数", "排名函数", "分区", "时间排序"]
        },
        {
            "name": "按金额排序的订单排名", 
            "sql": "SELECT u.name, o.amount, o.order_date, ROW_NUMBER() OVER (PARTITION BY u.id ORDER BY o.amount DESC) as amount_rank FROM users u JOIN orders o ON u.id = o.user_id;",
            "expected_features": ["窗口函数", "行号函数", "表连接", "金额排序"]
        }
    ]
    
    for test in test_sqls:
        print(f"\n🔍 验证: {test['name']}")
        
        # 分析SQL复杂度
        analysis = analyze_sql_complexity(test['sql'])
        print(f"  复杂度评分: {analysis['complexity_score']}")
        print(f"  难度级别: {analysis['difficulty']}")
        print(f"  检测到的特性: {', '.join(analysis['features'])}")
        
        # 检查是否包含预期特性
        missing_features = []
        for expected in test['expected_features']:
            if not any(expected in feature for feature in analysis['features']):
                missing_features.append(expected)
        
        if missing_features:
            print(f"  ⚠️ 缺少特性: {', '.join(missing_features)}")
        else:
            print(f"  ✅ 特性完整")

def generate_comprehensive_examples():
    """生成全面的窗口函数示例"""
    print("\n📚 生成全面的窗口函数示例")
    print("=" * 50)
    
    comprehensive_examples = [
        # 排名函数系列
        {
            "category": "排名函数",
            "examples": [
                ("按订单时间排名", "SELECT *, RANK() OVER (PARTITION BY user_id ORDER BY order_date DESC) as time_rank FROM orders;"),
                ("按订单金额排名", "SELECT *, ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY amount DESC) as amount_rank FROM orders;"),
                ("按订单数量排名", "SELECT user_id, COUNT(*) as order_count, DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) as count_rank FROM orders GROUP BY user_id;")
            ]
        },
        # 偏移函数系列
        {
            "category": "偏移函数",
            "examples": [
                ("订单趋势分析", "SELECT *, LAG(amount) OVER (PARTITION BY user_id ORDER BY order_date) as prev_amount FROM orders;"),
                ("下一订单预测", "SELECT *, LEAD(amount) OVER (PARTITION BY user_id ORDER BY order_date) as next_amount FROM orders;"),
                ("首末订单对比", "SELECT *, FIRST_VALUE(amount) OVER (PARTITION BY user_id ORDER BY order_date) as first_order FROM orders;")
            ]
        },
        # 聚合函数系列
        {
            "category": "聚合函数",
            "examples": [
                ("累计金额计算", "SELECT *, SUM(amount) OVER (PARTITION BY user_id ORDER BY order_date) as cumulative_amount FROM orders;"),
                ("移动平均计算", "SELECT *, AVG(amount) OVER (PARTITION BY user_id ORDER BY order_date ROWS 2 PRECEDING) as moving_avg FROM orders;"),
                ("订单占比分析", "SELECT *, amount / SUM(amount) OVER (PARTITION BY user_id) * 100 as amount_percentage FROM orders;")
            ]
        }
    ]
    
    for category_info in comprehensive_examples:
        print(f"\n📋 {category_info['category']}:")
        for name, sql in category_info['examples']:
            print(f"  - {name}:")
            print(f"    {sql}")
            
            # 分析SQL
            analysis = analyze_sql_complexity(sql)
            print(f"    特性: {', '.join(analysis['features'])}")
            print(f"    难度: {analysis['difficulty']}")
    
    return comprehensive_examples

def suggest_question_improvements():
    """建议问题描述改进"""
    print("\n💡 问题描述改进建议")
    print("=" * 50)
    
    improvements = [
        {
            "原问题": "使用窗口函数计算用户订单排名",
            "问题": "太宽泛，不明确排名依据",
            "改进建议": [
                "按时间排序计算用户订单排名",
                "按金额排序计算用户订单排名", 
                "按订单数量计算用户排名"
            ]
        },
        {
            "原问题": "查询用户信息",
            "问题": "范围不明确",
            "改进建议": [
                "查询所有用户的基本信息",
                "查询活跃用户的详细信息",
                "查询指定城市的用户信息"
            ]
        },
        {
            "原问题": "统计数据",
            "问题": "统计对象不明确",
            "改进建议": [
                "统计每个城市的用户数量",
                "统计每个产品类别的销量",
                "统计每月的订单总金额"
            ]
        }
    ]
    
    for improvement in improvements:
        print(f"\n❌ 原问题: {improvement['原问题']}")
        print(f"   问题: {improvement['问题']}")
        print("   💡 改进建议:")
        for suggestion in improvement['改进建议']:
            print(f"     - {suggestion}")

def main():
    """主函数"""
    print("🎯 知识库质量检查和优化工具")
    print("=" * 60)
    
    # 1. 优化窗口函数示例
    optimized_examples = optimize_qa_sql_examples()
    
    # 2. 验证SQL示例
    validate_sql_examples()
    
    # 3. 生成全面示例
    comprehensive_examples = generate_comprehensive_examples()
    
    # 4. 建议问题改进
    suggest_question_improvements()
    
    print("\n" + "=" * 60)
    print("🎉 知识库质量检查完成!")
    
    print("\n📚 主要发现:")
    print("1. ✅ 问题描述需要更具体和精确")
    print("2. ✅ SQL示例应该与问题语义完全匹配")
    print("3. ✅ 需要提供多样化的窗口函数示例")
    print("4. ✅ 标签体系需要更细粒度的分类")
    
    print("\n🚀 优化建议:")
    print("1. 🎯 精确化问题描述 (明确排序字段、分区方式)")
    print("2. 🔧 多样化SQL示例 (同一问题提供多种实现)")
    print("3. 📊 标准化标签体系 (统一标签命名规范)")
    print("4. ✅ 一致性验证 (问题与SQL的语义一致性)")
    
    print("\n📖 实施步骤:")
    print("1. 编辑 knowledge_parts_template_v2.xlsx")
    print("2. 使用优化后的问题描述和SQL示例")
    print("3. 重新导入知识库")
    print("4. 测试SQL生成效果")

if __name__ == "__main__":
    main()
