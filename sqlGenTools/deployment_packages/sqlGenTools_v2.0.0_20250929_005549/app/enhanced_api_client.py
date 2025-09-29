#!/usr/bin/env python3
"""
增强版API客户端
提供完整的API调用功能，支持所有SQL生成API接口
"""
import requests
import json
import time
from typing import Dict, List, Any, Optional
from datetime import datetime


class EnhancedAPIClient:
    """增强版API客户端"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json"
        })
    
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
    
    def health_check(self) -> Dict:
        """健康检查"""
        return self._make_request("GET", "/health")
    
    def get_api_status(self) -> Dict:
        """获取API状态"""
        return self._make_request("GET", "/api-status")
    
    def generate_sql(self, question: str, context: str = None, sql_dialect: str = "standard", 
                    model_provider: str = None, model_name: str = None) -> Dict:
        """生成SQL查询"""
        data = {
            "question": question,
            "sql_dialect": sql_dialect
        }
        
        if context:
            data["context"] = context
        if model_provider:
            data["model_provider"] = model_provider
        if model_name:
            data["model_name"] = model_name
            
        return self._make_request("POST", "/generate-sql", data)
    
    def batch_generate_sql(self, questions: List[str]) -> Dict:
        """批量生成SQL查询"""
        data = {"questions": questions}
        return self._make_request("POST", "/batch-generate-sql", data)
    
    def execute_sql(self, sql: str) -> Dict:
        """执行SQL查询"""
        data = {"sql": sql}
        return self._make_request("POST", "/execute-sql", data)
    
    def validate_sql(self, sql: str) -> Dict:
        """验证SQL语法"""
        data = {"sql": sql}
        return self._make_request("POST", "/validate-sql", data)
    
    def add_training_data(self, training_data: List[Dict[str, str]]) -> Dict:
        """添加训练数据"""
        data = {"training_data": training_data}
        return self._make_request("POST", "/add-training-data", data)
    
    def add_schema(self, schema_info: Dict[str, Any]) -> Dict:
        """添加数据库模式信息"""
        data = {"schema_info": schema_info}
        return self._make_request("POST", "/add-schema", data)
    
    def train_on_database(self) -> Dict:
        """基于数据库进行训练"""
        return self._make_request("POST", "/train-on-database")
    
    def get_database_schema(self) -> Dict:
        """获取数据库模式信息"""
        return self._make_request("GET", "/database-schema")
    
    def get_model_info(self) -> Dict:
        """获取模型信息"""
        return self._make_request("GET", "/model-info")
    
    def get_available_models(self) -> Dict:
        """获取所有可用模型"""
        return self._make_request("GET", "/available-models")
    
    def switch_model(self, provider: str, model_name: str = None) -> Dict:
        """切换模型"""
        params = {"provider": provider}
        if model_name:
            params["model_name"] = model_name
        return self._make_request("POST", "/switch-model", params=params)
    
    def get_sql_dialects(self) -> Dict:
        """获取支持的SQL方言列表"""
        return self._make_request("GET", "/sql-dialects")
    
    def set_sql_dialect(self, dialect: str) -> Dict:
        """设置SQL方言"""
        params = {"dialect": dialect}
        return self._make_request("POST", "/set-sql-dialect", params=params)
    
    def get_knowledge_stats(self) -> Dict:
        """获取知识库统计信息"""
        return self._make_request("GET", "/knowledge-stats")
    
    def add_user_feedback(self, question: str, sql: str, feedback_type: str = "correct",
                         corrected_sql: str = None, execution_result: str = None,
                         session_id: str = None) -> Dict:
        """添加用户反馈"""
        params = {
            "question": question,
            "sql": sql,
            "feedback_type": feedback_type
        }
        if corrected_sql:
            params["corrected_sql"] = corrected_sql
        if execution_result:
            params["execution_result"] = execution_result
        if session_id:
            params["session_id"] = session_id
            
        return self._make_request("POST", "/add-user-feedback", params=params)
    
    def get_feedback_stats(self) -> Dict:
        """获取反馈统计信息"""
        return self._make_request("GET", "/feedback-stats")


class APITestRunner:
    """API测试运行器"""
    
    def __init__(self, client: EnhancedAPIClient):
        self.client = client
        self.results = []
    
    def run_test(self, test_name: str, test_func, *args, **kwargs):
        """运行单个测试"""
        print(f"\n🧪 测试: {test_name}")
        print("-" * 50)
        
        start_time = time.time()
        try:
            result = test_func(*args, **kwargs)
            elapsed_time = time.time() - start_time
            
            print(f"✅ 成功 (耗时: {elapsed_time:.2f}s)")
            print(f"📄 结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
            
            self.results.append({
                "test_name": test_name,
                "success": True,
                "elapsed_time": elapsed_time,
                "result": result
            })
            
            return result
            
        except Exception as e:
            elapsed_time = time.time() - start_time
            print(f"❌ 失败 (耗时: {elapsed_time:.2f}s)")
            print(f"🚨 错误: {str(e)}")
            
            self.results.append({
                "test_name": test_name,
                "success": False,
                "elapsed_time": elapsed_time,
                "error": str(e)
            })
            
            return None
    
    def run_comprehensive_test(self):
        """运行综合测试"""
        print("\n" + "="*80)
        print("🚀 sqlGenTools API 综合功能测试")
        print("="*80)
        
        # 1. 健康检查
        health = self.run_test("健康检查", self.client.health_check)
        
        # 2. API状态
        self.run_test("API状态检查", self.client.get_api_status)
        
        # 3. 模型信息
        model_info = self.run_test("获取模型信息", self.client.get_model_info)
        
        # 4. 可用模型
        self.run_test("获取可用模型", self.client.get_available_models)
        
        # 5. SQL方言
        self.run_test("获取SQL方言", self.client.get_sql_dialects)
        
        # 6. 数据库模式
        self.run_test("获取数据库模式", self.client.get_database_schema)
        
        # 7. 知识库统计
        self.run_test("知识库统计", self.client.get_knowledge_stats)
        
        # 8. 生成SQL - 基础测试
        test_questions = [
            "查询所有用户信息",
            "统计订单总数",
            "查询最近一周的销售数据",
            "找出销售额最高的产品"
        ]
        
        for question in test_questions:
            sql_result = self.run_test(
                f"生成SQL: {question}", 
                self.client.generate_sql, 
                question
            )
            
            # 如果SQL生成成功，尝试验证语法
            if sql_result and sql_result.get("sql"):
                self.run_test(
                    f"验证SQL语法: {question}", 
                    self.client.validate_sql, 
                    sql_result["sql"]
                )
        
        # 9. 批量生成SQL
        self.run_test(
            "批量生成SQL", 
            self.client.batch_generate_sql, 
            test_questions[:2]
        )
        
        # 10. 反馈统计
        self.run_test("反馈统计", self.client.get_feedback_stats)
        
        # 打印测试总结
        self.print_test_summary()
    
    def print_test_summary(self):
        """打印测试总结"""
        print("\n" + "="*80)
        print("📊 测试总结")
        print("="*80)
        
        total_tests = len(self.results)
        successful_tests = len([r for r in self.results if r["success"]])
        failed_tests = total_tests - successful_tests
        
        print(f"总测试数: {total_tests}")
        print(f"成功: {successful_tests}")
        print(f"失败: {failed_tests}")
        print(f"成功率: {(successful_tests/total_tests*100):.1f}%")
        
        if failed_tests > 0:
            print(f"\n❌ 失败的测试:")
            for result in self.results:
                if not result["success"]:
                    print(f"  - {result['test_name']}: {result['error']}")
        
        total_time = sum(r["elapsed_time"] for r in self.results)
        print(f"\n⏱️  总耗时: {total_time:.2f}s")
        print("="*80)


def demo_sql_generation_workflow():
    """演示完整的SQL生成工作流程"""
    print("\n" + "="*80)
    print("🎯 SQL生成工作流程演示")
    print("="*80)
    
    client = EnhancedAPIClient()
    
    try:
        # 1. 检查服务状态
        print("\n1️⃣ 检查API服务状态...")
        health = client.health_check()
        print(f"✅ 服务状态: {health['status']}")
        
        # 2. 获取可用模型
        print("\n2️⃣ 获取可用模型...")
        models = client.get_available_models()
        print(f"📋 可用模型: {list(models['available_models'].keys())}")
        
        # 3. 生成SQL查询
        print("\n3️⃣ 生成SQL查询...")
        questions = [
            "查询用户表中年龄大于25的用户姓名和邮箱",
            "统计每个部门的员工数量",
            "查询最近30天的订单总金额"
        ]
        
        for i, question in enumerate(questions, 1):
            print(f"\n   查询 {i}: {question}")
            result = client.generate_sql(question)
            
            if result.get("sql"):
                print(f"   📝 生成的SQL: {result['sql']}")
                
                # 验证SQL语法
                validation = client.validate_sql(result["sql"])
                print(f"   ✅ 语法验证: {'通过' if validation['is_valid'] else '失败'}")
                
                if not validation['is_valid']:
                    print(f"   🚨 验证错误: {validation['validation_error']}")
                
            else:
                print(f"   ❌ 生成失败: {result.get('error', '未知错误')}")
        
        # 4. 批量处理
        print("\n4️⃣ 批量生成SQL...")
        batch_result = client.batch_generate_sql(questions[:2])
        print(f"   📊 批量结果: 成功 {batch_result['successful']}, 失败 {batch_result['failed']}")
        
        # 5. 获取统计信息
        print("\n5️⃣ 获取统计信息...")
        stats = client.get_knowledge_stats()
        print(f"   📈 知识库统计: {json.dumps(stats, ensure_ascii=False, indent=2)}")
        
        print("\n✅ 工作流程演示完成!")
        
    except Exception as e:
        print(f"\n❌ 演示过程中出现错误: {str(e)}")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="sqlGenTools API客户端")
    parser.add_argument("--url", default="http://localhost:8000", help="API服务地址")
    parser.add_argument("--test", action="store_true", help="运行综合测试")
    parser.add_argument("--demo", action="store_true", help="运行工作流程演示")
    parser.add_argument("--question", help="生成单个SQL查询")
    
    args = parser.parse_args()
    
    client = EnhancedAPIClient(args.url)
    
    if args.test:
        # 运行综合测试
        runner = APITestRunner(client)
        runner.run_comprehensive_test()
        
    elif args.demo:
        # 运行工作流程演示
        demo_sql_generation_workflow()
        
    elif args.question:
        # 生成单个SQL查询
        try:
            result = client.generate_sql(args.question)
            print(f"问题: {args.question}")
            print(f"SQL: {result.get('sql', '生成失败')}")
            if result.get('error'):
                print(f"错误: {result['error']}")
        except Exception as e:
            print(f"调用失败: {str(e)}")
    
    else:
        # 默认显示帮助信息
        print("sqlGenTools API客户端")
        print("\n使用示例:")
        print(f"  python {__file__} --test                    # 运行综合测试")
        print(f"  python {__file__} --demo                    # 运行工作流程演示")
        print(f"  python {__file__} --question '查询用户信息'   # 生成单个SQL")
        print(f"  python {__file__} --url http://localhost:8001 --test  # 指定API地址")


if __name__ == "__main__":
    main()
