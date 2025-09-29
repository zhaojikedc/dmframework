#!/usr/bin/env python3
"""
简化版企业SQL生成API客户端
直接基于提供的API调用标准
"""
import requests
import json
import time
from typing import Dict, List, Optional


class SimpleEnterpriseSQLClient:
    """简化版企业SQL API客户端"""
    
    def __init__(self):
        # 基于您提供的API配置
        self.base_url = "http://ai-gateway.sit.sf-express.com/openapi/modelserving/api/modelservice-5490/v1"
        
        # 使用您提供的认证令牌
        self.headers = {
            'authorization': "Bearer eyJhbGciOiJIUzUxMiIsInppcCI6IkRFRiJ9.eNpUjM0KgkAURt_lLsXLOKOjjTuRFkJYRC9wmbnWRP6QUxDiu2fLVh-cw_kWoFe4QbnARL8FMU480ORFPzp-zPx8--Eq_oFl1JlJRBRBDPNnDty31PNWN22NVXM6VBesj-c9rDHcg9-EpdRkqmOUhgxmnHRIttOoteXcWZkb57YzTwFKWSgj012h9PoFAAD__w.CxjPBAPUyxsNFb_Ni6v5dodEPk6VVP_v_Y6s1mPO44LTxVP9YbgDSIyzGrinLdUUA-PdFIxhuk-TB-l0-Ry1OQ",
            'content-type': "application/json",
            'user-agent': "vscode-restclient"
        }
    
    def test_connection(self):
        """测试API连接 - 复制您的示例代码"""
        print("🔍 测试企业API连接...")
        
        url = f"{self.base_url}/models"
        
        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            
            # 打印响应信息（与您的示例一致）
            print(f"状态码: {response.status_code}")
            print(f"响应内容: {response.text}")
            
            if response.status_code == 200:
                print("✅ API连接成功")
                return True
            else:
                print(f"❌ API连接失败: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ 连接异常: {str(e)}")
            return False
    
    def generate_sql(self, question: str, model_name: str = "default") -> Dict:
        """生成SQL查询"""
        print(f"🔄 生成SQL查询: {question}")
        
        # 构建SQL生成请求
        url = f"{self.base_url}/completions"
        
        # 请求数据
        data = {
            "model": model_name,
            "prompt": f"根据以下自然语言描述生成SQL查询:\n{question}\n\nSQL:",
            "max_tokens": 500,
            "temperature": 0.1,
            "stop": [";", "\n\n"]
        }
        
        try:
            response = requests.post(url, headers=self.headers, json=data, timeout=30)
            
            print(f"请求状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                
                # 提取SQL内容
                if "choices" in result and len(result["choices"]) > 0:
                    sql_text = result["choices"][0].get("text", "").strip()
                    
                    # 清理SQL内容
                    if sql_text:
                        # 移除多余的标点和换行
                        sql_text = sql_text.replace("```sql", "").replace("```", "").strip()
                        if not sql_text.endswith(";"):
                            sql_text += ";"
                    
                    return {
                        "success": True,
                        "question": question,
                        "sql": sql_text,
                        "model": model_name,
                        "raw_response": result
                    }
                else:
                    return {
                        "success": False,
                        "question": question,
                        "error": "响应中未找到生成的SQL",
                        "raw_response": result
                    }
            else:
                error_text = response.text
                print(f"API调用失败: {error_text}")
                return {
                    "success": False,
                    "question": question,
                    "error": f"HTTP {response.status_code}: {error_text}"
                }
                
        except Exception as e:
            error_msg = str(e)
            print(f"请求异常: {error_msg}")
            return {
                "success": False,
                "question": question,
                "error": error_msg
            }
    
    def batch_generate_sql(self, questions: List[str]) -> Dict:
        """批量生成SQL"""
        print(f"📊 批量生成SQL，共 {len(questions)} 个问题")
        
        results = []
        successful = 0
        failed = 0
        
        for i, question in enumerate(questions, 1):
            print(f"\n进度: {i}/{len(questions)}")
            result = self.generate_sql(question)
            
            if result["success"]:
                successful += 1
                print(f"✅ 成功: {result['sql']}")
            else:
                failed += 1
                print(f"❌ 失败: {result['error']}")
            
            results.append(result)
            
            # 添加延迟避免请求过于频繁
            if i < len(questions):
                time.sleep(1)
        
        return {
            "total": len(questions),
            "successful": successful,
            "failed": failed,
            "success_rate": f"{(successful/len(questions)*100):.1f}%",
            "results": results
        }


def demo_usage():
    """使用演示"""
    print("🚀 企业SQL生成API客户端演示")
    print("=" * 50)
    
    # 创建客户端
    client = SimpleEnterpriseSQLClient()
    
    # 1. 测试连接
    print("\n1️⃣ 测试API连接")
    client.test_connection()
    
    # 2. 生成单个SQL
    print("\n2️⃣ 生成单个SQL查询")
    test_question = "查询所有用户的姓名和邮箱"
    result = client.generate_sql(test_question)
    
    if result["success"]:
        print(f"✅ SQL生成成功:")
        print(f"   问题: {result['question']}")
        print(f"   SQL: {result['sql']}")
    else:
        print(f"❌ SQL生成失败: {result['error']}")
    
    # 3. 批量生成
    print("\n3️⃣ 批量SQL生成")
    test_questions = [
        "查询所有用户信息",
        "统计订单总数",
        "查询最近一周的销售数据"
    ]
    
    batch_result = client.batch_generate_sql(test_questions)
    print(f"\n📊 批量生成结果:")
    print(f"   总数: {batch_result['total']}")
    print(f"   成功: {batch_result['successful']}")
    print(f"   失败: {batch_result['failed']}")
    print(f"   成功率: {batch_result['success_rate']}")


def interactive_mode():
    """交互模式"""
    print("\n🎮 交互式SQL生成模式")
    print("输入自然语言查询需求，输入 'quit' 退出")
    print("-" * 40)
    
    client = SimpleEnterpriseSQLClient()
    
    while True:
        try:
            question = input("\n请输入查询需求: ").strip()
            
            if question.lower() in ['quit', 'exit', '退出']:
                print("👋 退出程序")
                break
            
            if not question:
                print("⚠️  请输入有效的查询需求")
                continue
            
            result = client.generate_sql(question)
            
            if result["success"]:
                print(f"✅ 生成的SQL:")
                print(f"   {result['sql']}")
            else:
                print(f"❌ 生成失败: {result['error']}")
        
        except KeyboardInterrupt:
            print("\n\n👋 用户中断，退出程序")
            break
        except Exception as e:
            print(f"❌ 程序异常: {str(e)}")


def main():
    """主函数"""
    import sys
    
    if len(sys.argv) > 1:
        mode = sys.argv[1]
        
        if mode == "test":
            # 仅测试连接
            client = SimpleEnterpriseSQLClient()
            client.test_connection()
        
        elif mode == "demo":
            # 运行演示
            demo_usage()
        
        elif mode == "interactive":
            # 交互模式
            interactive_mode()
        
        elif mode.startswith("generate:"):
            # 生成指定SQL
            question = mode.split(":", 1)[1]
            client = SimpleEnterpriseSQLClient()
            result = client.generate_sql(question)
            
            if result["success"]:
                print(f"SQL: {result['sql']}")
            else:
                print(f"错误: {result['error']}")
        
        else:
            print("❌ 未知参数")
            print("使用方法:")
            print("  python simple_enterprise_sql_client.py test           # 测试连接")
            print("  python simple_enterprise_sql_client.py demo           # 运行演示")
            print("  python simple_enterprise_sql_client.py interactive    # 交互模式")
            print("  python simple_enterprise_sql_client.py generate:查询用户信息  # 生成指定SQL")
    
    else:
        # 默认运行演示
        demo_usage()


if __name__ == "__main__":
    main()
