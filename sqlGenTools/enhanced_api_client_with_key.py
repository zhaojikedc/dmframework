#!/usr/bin/env python3
"""
增强版API客户端 - 支持独立API密钥配置
可以在不依赖服务端.env配置的情况下使用自己的API密钥
"""
import requests
import json
import time
import os
from typing import Dict, List, Any, Optional
from datetime import datetime

class EnhancedAPIClientWithKey:
    """增强版API客户端 - 支持独立API密钥"""
    
    def __init__(self, base_url: str = "http://localhost:8000", api_key: str = None, model_provider: str = "deepseek"):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.model_provider = model_provider
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json"
        })
        
        # 如果提供了API密钥，设置到环境变量中（仅在当前进程中有效）
        if api_key:
            key_name = f"{model_provider.upper()}_API_KEY"
            os.environ[key_name] = api_key
            print(f"💡 已设置 {key_name} 环境变量")
    
    def _make_request(self, method: str, endpoint: str, data: Dict = None, params: Dict = None) -> Dict:
        """发送HTTP请求"""
        url = f"{self.base_url}{endpoint}"
        
        try:
            if method.upper() == "GET":
                response = self.session.get(url, params=params)
            elif method.upper() == "POST":
                response = self.session.post(url, json=data, params=params)
            else:
                raise ValueError(f"不支持的HTTP方法: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.ConnectionError:
            raise Exception(f"无法连接到API服务器: {self.base_url}")
        except requests.exceptions.Timeout:
            raise Exception("请求超时")
        except requests.exceptions.HTTPError as e:
            try:
                error_detail = response.json()
                raise Exception(f"API错误 [{response.status_code}]: {error_detail.get('detail', str(e))}")
            except:
                raise Exception(f"API错误 [{response.status_code}]: {str(e)}")
        except Exception as e:
            raise Exception(f"请求失败: {str(e)}")
    
    def check_server_status(self) -> Dict:
        """检查服务器状态"""
        return self._make_request("GET", "/health")
    
    def generate_sql(self, question: str, context: str = None, sql_dialect: str = "standard") -> Dict:
        """生成SQL查询"""
        data = {
            "question": question,
            "model_provider": self.model_provider,
            "sql_dialect": sql_dialect
        }
        if context:
            data["context"] = context
            
        return self._make_request("POST", "/generate-sql", data)
    
    def batch_generate_sql(self, questions: List[str]) -> Dict:
        """批量生成SQL查询"""
        data = {
            "questions": questions,
            "model_provider": self.model_provider
        }
        return self._make_request("POST", "/batch-generate-sql", data)
    
    def validate_sql(self, sql: str) -> Dict:
        """验证SQL语法"""
        data = {"sql": sql}
        return self._make_request("POST", "/validate-sql", data)
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            status = self.check_server_status()
            print(f"✅ 服务器连接成功")
            print(f"   状态: {status.get('status')}")
            print(f"   服务: {status.get('service')}")
            print(f"   版本: {status.get('version')}")
            print(f"   API密钥配置: {'是' if status.get('api_keys_configured') else '否'}")
            if status.get('configured_providers'):
                print(f"   已配置的模型: {', '.join(status.get('configured_providers', []))}")
            if status.get('message'):
                print(f"   信息: {status.get('message')}")
            return True
        except Exception as e:
            print(f"❌ 服务器连接失败: {str(e)}")
            return False

def demo_with_custom_key():
    """使用自定义API密钥的演示"""
    print("🔧 使用自定义API密钥演示")
    print("=" * 50)
    
    # 从用户输入获取API密钥
    api_key = input("请输入您的API密钥（DeepSeek推荐）: ").strip()
    if not api_key:
        print("❌ 未提供API密钥，退出演示")
        return
    
    model_provider = input("请选择模型提供商 (deepseek/openai/claude): ").strip() or "deepseek"
    
    # 创建客户端
    client = EnhancedAPIClientWithKey(
        api_key=api_key,
        model_provider=model_provider
    )
    
    # 测试连接
    if not client.test_connection():
        return
    
    # 测试SQL生成
    test_questions = [
        "查询所有用户信息",
        "统计每个城市的订单数量",
        "查询昨天的销售数据"
    ]
    
    print(f"\n🧪 测试SQL生成功能")
    for i, question in enumerate(test_questions, 1):
        print(f"\n📝 测试 {i}: {question}")
        try:
            result = client.generate_sql(question)
            if result.get('success'):
                print(f"✅ 生成成功")
                print(f"   SQL: {result.get('sql', '')[:100]}...")
            else:
                print(f"❌ 生成失败: {result.get('error', '未知错误')}")
        except Exception as e:
            print(f"❌ 请求失败: {str(e)}")
    
    print(f"\n🎉 演示完成！")

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="sqlGenTools API客户端 - 支持自定义API密钥")
    parser.add_argument("--url", default="http://localhost:8000", help="API服务地址")
    parser.add_argument("--api-key", help="AI模型API密钥")
    parser.add_argument("--provider", default="deepseek", help="模型提供商 (deepseek/openai/claude)")
    parser.add_argument("--question", help="生成单个SQL查询")
    parser.add_argument("--demo", action="store_true", help="运行交互式演示")
    parser.add_argument("--test", action="store_true", help="测试连接")
    
    args = parser.parse_args()
    
    if args.demo:
        demo_with_custom_key()
        return
    
    if not args.api_key and not args.test:
        print("❌ 请提供API密钥 (--api-key) 或运行演示 (--demo)")
        return
    
    # 创建客户端
    client = EnhancedAPIClientWithKey(
        base_url=args.url,
        api_key=args.api_key,
        model_provider=args.provider
    )
    
    if args.test:
        # 测试连接
        client.test_connection()
        
    elif args.question:
        # 生成单个SQL查询
        try:
            result = client.generate_sql(args.question)
            print(f"问题: {args.question}")
            if result.get('success'):
                print(f"SQL: {result.get('sql', '生成失败')}")
                if result.get('metadata'):
                    print(f"元数据: {result['metadata']}")
            else:
                print(f"错误: {result.get('error', '未知错误')}")
        except Exception as e:
            print(f"调用失败: {str(e)}")
    
    else:
        # 显示帮助信息
        print("sqlGenTools API客户端 - 支持自定义API密钥")
        print("\n使用示例:")
        print(f"  python {__file__} --demo                                    # 交互式演示")
        print(f"  python {__file__} --test --url http://localhost:8000       # 测试连接")
        print(f"  python {__file__} --api-key sk-xxx --question '查询用户'     # 生成SQL")
        print(f"  python {__file__} --api-key sk-xxx --provider openai --question '查询订单'  # 指定模型")

if __name__ == "__main__":
    main()
