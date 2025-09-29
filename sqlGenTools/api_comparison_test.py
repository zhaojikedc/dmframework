#!/usr/bin/env python3
"""
API对比测试脚本
比较本地sqlGenTools API和企业API的功能差异
"""
import time
from typing import Dict, List
from datetime import datetime


def test_local_api():
    """测试本地sqlGenTools API"""
    print("🏠 测试本地sqlGenTools API")
    print("-" * 40)
    
    try:
        from enhanced_api_client import EnhancedAPIClient
        
        # 创建本地API客户端
        local_client = EnhancedAPIClient("http://localhost:8000")
        
        # 测试健康检查
        print("1️⃣ 健康检查...")
        health = local_client.health_check()
        print(f"   状态: {health.get('status', '未知')}")
        
        # 测试SQL生成
        print("2️⃣ SQL生成测试...")
        test_question = "查询所有用户信息"
        result = local_client.generate_sql(test_question)
        
        if result.get('success'):
            print(f"   ✅ 成功生成SQL")
            print(f"   SQL: {result.get('sql', '')[:100]}...")
        else:
            print(f"   ❌ 生成失败: {result.get('error', '未知错误')}")
        
        # 测试批量生成
        print("3️⃣ 批量生成测试...")
        questions = ["查询用户信息", "统计订单数量"]
        batch_result = local_client.batch_generate_sql(questions)
        print(f"   批量结果: 成功{batch_result.get('successful', 0)}, 失败{batch_result.get('failed', 0)}")
        
        return {
            "api_type": "本地API",
            "available": True,
            "health_status": health.get('status'),
            "sql_generation": result.get('success', False),
            "batch_processing": batch_result.get('successful', 0) > 0,
            "features": [
                "健康检查", "SQL生成", "批量处理", "SQL验证", 
                "用户反馈", "模型切换", "知识库统计"
            ]
        }
        
    except ImportError:
        print("   ❌ 本地API客户端不可用")
        return {"api_type": "本地API", "available": False, "error": "客户端模块未找到"}
    except Exception as e:
        print(f"   ❌ 本地API测试失败: {str(e)}")
        return {"api_type": "本地API", "available": False, "error": str(e)}


def test_enterprise_api():
    """测试企业API"""
    print("\n🏢 测试企业API")
    print("-" * 40)
    
    try:
        from simple_enterprise_sql_client import SimpleEnterpriseSQLClient
        
        # 创建企业API客户端
        enterprise_client = SimpleEnterpriseSQLClient()
        
        # 测试连接
        print("1️⃣ 连接测试...")
        connection_success = enterprise_client.test_connection()
        
        if connection_success:
            print("   ✅ 连接成功")
            
            # 测试SQL生成
            print("2️⃣ SQL生成测试...")
            test_question = "查询所有用户信息"
            result = enterprise_client.generate_sql(test_question)
            
            if result.get('success'):
                print(f"   ✅ 成功生成SQL")
                print(f"   SQL: {result.get('sql', '')[:100]}...")
            else:
                print(f"   ❌ 生成失败: {result.get('error', '未知错误')}")
            
            return {
                "api_type": "企业API",
                "available": True,
                "connection_status": "成功",
                "sql_generation": result.get('success', False),
                "features": ["连接测试", "SQL生成", "批量处理"]
            }
        else:
            print("   ❌ 连接失败")
            return {
                "api_type": "企业API",
                "available": False,
                "connection_status": "失败",
                "error": "无法连接到企业API网关"
            }
    
    except ImportError:
        print("   ❌ 企业API客户端不可用")
        return {"api_type": "企业API", "available": False, "error": "客户端模块未找到"}
    except Exception as e:
        print(f"   ❌ 企业API测试失败: {str(e)}")
        return {"api_type": "企业API", "available": False, "error": str(e)}


def performance_comparison():
    """性能对比测试"""
    print("\n⚡ 性能对比测试")
    print("-" * 40)
    
    test_questions = [
        "查询所有用户信息",
        "统计订单总数",
        "查询最近一周的销售数据"
    ]
    
    results = {
        "local_api": {"times": [], "success_count": 0},
        "enterprise_api": {"times": [], "success_count": 0}
    }
    
    # 测试本地API性能
    print("测试本地API性能...")
    try:
        from enhanced_api_client import EnhancedAPIClient
        local_client = EnhancedAPIClient("http://localhost:8000")
        
        for question in test_questions:
            start_time = time.time()
            result = local_client.generate_sql(question)
            end_time = time.time()
            
            response_time = end_time - start_time
            results["local_api"]["times"].append(response_time)
            
            if result.get('success'):
                results["local_api"]["success_count"] += 1
            
            print(f"   {question}: {response_time:.2f}s {'✅' if result.get('success') else '❌'}")
    
    except Exception as e:
        print(f"   本地API性能测试失败: {str(e)}")
    
    # 测试企业API性能
    print("\n测试企业API性能...")
    try:
        from simple_enterprise_sql_client import SimpleEnterpriseSQLClient
        enterprise_client = SimpleEnterpriseSQLClient()
        
        for question in test_questions:
            start_time = time.time()
            result = enterprise_client.generate_sql(question)
            end_time = time.time()
            
            response_time = end_time - start_time
            results["enterprise_api"]["times"].append(response_time)
            
            if result.get('success'):
                results["enterprise_api"]["success_count"] += 1
            
            print(f"   {question}: {response_time:.2f}s {'✅' if result.get('success') else '❌'}")
    
    except Exception as e:
        print(f"   企业API性能测试失败: {str(e)}")
    
    return results


def generate_comparison_report(local_result: Dict, enterprise_result: Dict, performance_results: Dict):
    """生成对比报告"""
    print("\n" + "="*60)
    print("📊 API对比报告")
    print("="*60)
    
    # 基本信息对比
    print("\n🔍 基本信息对比")
    print("-" * 30)
    print(f"{'项目':<15} {'本地API':<20} {'企业API':<20}")
    print("-" * 60)
    print(f"{'可用性':<15} {'✅' if local_result.get('available') else '❌':<20} {'✅' if enterprise_result.get('available') else '❌':<20}")
    print(f"{'连接状态':<15} {local_result.get('health_status', 'N/A'):<20} {enterprise_result.get('connection_status', 'N/A'):<20}")
    print(f"{'SQL生成':<15} {'✅' if local_result.get('sql_generation') else '❌':<20} {'✅' if enterprise_result.get('sql_generation') else '❌':<20}")
    
    # 功能对比
    print("\n🚀 功能对比")
    print("-" * 30)
    
    all_features = set()
    if 'features' in local_result:
        all_features.update(local_result['features'])
    if 'features' in enterprise_result:
        all_features.update(enterprise_result['features'])
    
    print(f"{'功能':<20} {'本地API':<15} {'企业API':<15}")
    print("-" * 50)
    
    for feature in sorted(all_features):
        local_has = feature in local_result.get('features', [])
        enterprise_has = feature in enterprise_result.get('features', [])
        print(f"{feature:<20} {'✅' if local_has else '❌':<15} {'✅' if enterprise_has else '❌':<15}")
    
    # 性能对比
    if performance_results:
        print("\n⚡ 性能对比")
        print("-" * 30)
        
        for api_type, data in performance_results.items():
            if data['times']:
                avg_time = sum(data['times']) / len(data['times'])
                success_rate = (data['success_count'] / len(data['times'])) * 100
                api_name = "本地API" if api_type == "local_api" else "企业API"
                print(f"{api_name}:")
                print(f"  平均响应时间: {avg_time:.2f}s")
                print(f"  成功率: {success_rate:.1f}%")
                print(f"  总请求数: {len(data['times'])}")
    
    # 使用建议
    print("\n💡 使用建议")
    print("-" * 30)
    
    if local_result.get('available') and enterprise_result.get('available'):
        print("✅ 两种API都可用，建议:")
        print("   - 开发测试: 使用本地API，功能完整，响应快速")
        print("   - 生产环境: 使用企业API，符合企业安全规范")
        print("   - 离线场景: 使用本地API，不依赖外部网络")
    
    elif local_result.get('available'):
        print("✅ 本地API可用，企业API不可用")
        print("   - 优先使用本地API")
        print("   - 检查企业API网络连接和配置")
    
    elif enterprise_result.get('available'):
        print("✅ 企业API可用，本地API不可用")
        print("   - 使用企业API")
        print("   - 考虑启动本地API服务作为备选")
    
    else:
        print("❌ 两种API都不可用")
        print("   - 检查本地API服务是否启动")
        print("   - 检查企业API网络连接和认证配置")
        print("   - 查看错误日志进行故障排除")
    
    # 错误信息
    if not local_result.get('available') or not enterprise_result.get('available'):
        print("\n🚨 错误信息")
        print("-" * 30)
        
        if 'error' in local_result:
            print(f"本地API错误: {local_result['error']}")
        
        if 'error' in enterprise_result:
            print(f"企业API错误: {enterprise_result['error']}")


def main():
    """主函数"""
    print("🔄 开始API对比测试...")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 执行测试
    local_result = test_local_api()
    enterprise_result = test_enterprise_api()
    performance_results = performance_comparison()
    
    # 生成报告
    generate_comparison_report(local_result, enterprise_result, performance_results)
    
    print("\n" + "="*60)
    print("✅ API对比测试完成")
    print("="*60)


if __name__ == "__main__":
    main()
