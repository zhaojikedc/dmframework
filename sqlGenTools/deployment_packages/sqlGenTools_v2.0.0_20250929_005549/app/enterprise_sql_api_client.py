#!/usr/bin/env python3
"""
企业SQL生成API客户端
基于企业内部API网关的SQL生成服务调用脚本
"""
import requests
import json
import time
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class EnterpriseSQLAPIClient:
    """企业SQL生成API客户端"""
    
    def __init__(self, base_url: str = None, api_token: str = None):
        # 企业API网关配置
        self.base_url = base_url or "http://ai-gateway.sit.sf-express.com/openapi/modelserving/api/modelservice-5490/v1"
        
        # API认证令牌
        self.api_token = api_token or "eyJhbGciOiJIUzUxMiIsInppcCI6IkRFRiJ9.eNpUjM0KgkAURt_lLsXLcXLOKOjjTuRFkJYRC9wmbnWRP6QUxDiu2fLVh-cw_kWoFe4QbnARL8FMU480ORFPzp-zPx8--Eq_oFl1JlJRBRDPNnDty31PNWN22NVXM6VBesj-c9rDHcg9-EpdRkqmOUhgxmnHRIttOoteXcWZkb57YzTwFKWSgj012h9PoFAAD__w.CxjPBAPUyxsNFb_Ni6v5dodEPk6VVP_v_Y6s1mPO44LTxVP9YbgDSIyzGrinLdUUA-PdFIxhuk-TB-l0-Ry1OQ"
        
        # 请求会话配置
        self.session = requests.Session()
        self.session.headers.update({
            'authorization': f"Bearer {self.api_token}",
            'content-type': "application/json",
            'user-agent': "sqlgen-enterprise-client/1.0"
        })
        
        # 请求配置
        self.timeout = 30
        self.max_retries = 3
        self.retry_delay = 2
    
    def _make_request(self, method: str, endpoint: str, data: Dict = None, params: Dict = None) -> Dict:
        """发送HTTP请求"""
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        for attempt in range(self.max_retries):
            try:
                logger.info(f"发送请求: {method} {url}")
                
                if method.upper() == "GET":
                    response = self.session.get(url, params=params, timeout=self.timeout)
                elif method.upper() == "POST":
                    response = self.session.post(url, json=data, params=params, timeout=self.timeout)
                else:
                    raise ValueError(f"不支持的HTTP方法: {method}")
                
                # 检查响应状态
                response.raise_for_status()
                
                # 尝试解析JSON响应
                try:
                    result = response.json()
                    logger.info(f"请求成功: {response.status_code}")
                    return result
                except json.JSONDecodeError:
                    # 如果不是JSON响应，返回文本内容
                    return {"text": response.text, "status_code": response.status_code}
                
            except requests.exceptions.Timeout:
                logger.warning(f"请求超时 (尝试 {attempt + 1}/{self.max_retries})")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
                else:
                    raise Exception(f"请求超时: 已重试{self.max_retries}次")
                    
            except requests.exceptions.ConnectionError:
                logger.warning(f"连接错误 (尝试 {attempt + 1}/{self.max_retries})")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
                else:
                    raise Exception(f"连接失败: 已重试{self.max_retries}次")
                    
            except requests.exceptions.HTTPError as e:
                error_msg = f"HTTP错误 [{response.status_code}]"
                try:
                    error_detail = response.json()
                    error_msg += f": {error_detail}"
                except:
                    error_msg += f": {response.text[:200]}"
                raise Exception(error_msg)
                
            except Exception as e:
                if attempt < self.max_retries - 1:
                    logger.warning(f"请求失败，重试中 (尝试 {attempt + 1}/{self.max_retries}): {str(e)}")
                    time.sleep(self.retry_delay)
                    continue
                else:
                    raise Exception(f"请求失败: {str(e)}")
    
    def test_connection(self) -> Dict:
        """测试API连接"""
        try:
            logger.info("测试企业API连接...")
            result = self._make_request("GET", "models")
            logger.info("✅ 企业API连接成功")
            return {"success": True, "result": result}
        except Exception as e:
            logger.error(f"❌ 企业API连接失败: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def generate_sql(self, question: str, model_name: str = "sql-generation-model", **kwargs) -> Dict:
        """生成SQL查询"""
        try:
            # 构建请求数据
            request_data = {
                "model": model_name,
                "prompt": question,
                "task_type": "sql_generation",
                "parameters": {
                    "temperature": kwargs.get("temperature", 0.1),
                    "max_tokens": kwargs.get("max_tokens", 1000),
                    "sql_dialect": kwargs.get("sql_dialect", "standard"),
                    "include_explanation": kwargs.get("include_explanation", True)
                },
                "context": kwargs.get("context", ""),
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"生成SQL查询: {question}")
            result = self._make_request("POST", "generate", request_data)
            
            # 处理响应
            if result.get("status") == "success" or result.get("success"):
                sql_content = result.get("generated_text", result.get("sql", ""))
                
                # 清理SQL内容
                sql_content = self._clean_sql_response(sql_content)
                
                return {
                    "success": True,
                    "question": question,
                    "sql": sql_content,
                    "model": model_name,
                    "metadata": {
                        "timestamp": datetime.now().isoformat(),
                        "request_id": result.get("request_id", ""),
                        "processing_time": result.get("processing_time", 0)
                    }
                }
            else:
                error_msg = result.get("error", result.get("message", "未知错误"))
                return {
                    "success": False,
                    "question": question,
                    "error": error_msg
                }
                
        except Exception as e:
            logger.error(f"生成SQL失败: {str(e)}")
            return {
                "success": False,
                "question": question,
                "error": str(e)
            }
    
    def _clean_sql_response(self, sql_text: str) -> str:
        """清理SQL响应内容"""
        if not sql_text:
            return ""
        
        # 移除代码块标记
        if "```sql" in sql_text:
            sql_text = sql_text.split("```sql")[1].split("```")[0].strip()
        elif "```" in sql_text:
            sql_text = sql_text.split("```")[1].split("```")[0].strip()
        
        # 移除多余的说明文字
        lines = sql_text.split('\n')
        sql_lines = []
        for line in lines:
            line = line.strip()
            if line and not line.startswith('--') and not line.startswith('#'):
                sql_lines.append(line)
        
        return '\n'.join(sql_lines)
    
    def batch_generate_sql(self, questions: List[str], model_name: str = "sql-generation-model") -> Dict:
        """批量生成SQL查询"""
        logger.info(f"批量生成SQL，共 {len(questions)} 个问题")
        
        results = []
        successful = 0
        failed = 0
        
        for i, question in enumerate(questions, 1):
            logger.info(f"处理问题 {i}/{len(questions)}: {question}")
            result = self.generate_sql(question, model_name)
            
            if result["success"]:
                successful += 1
            else:
                failed += 1
            
            results.append(result)
            
            # 添加请求间隔，避免频率限制
            if i < len(questions):
                time.sleep(1)
        
        return {
            "total_questions": len(questions),
            "successful": successful,
            "failed": failed,
            "results": results,
            "summary": {
                "success_rate": f"{(successful/len(questions)*100):.1f}%",
                "completion_time": datetime.now().isoformat()
            }
        }
    
    def validate_sql(self, sql: str) -> Dict:
        """验证SQL语法（简单版本）"""
        try:
            # 基础SQL验证
            sql = sql.strip()
            
            if not sql:
                return {"valid": False, "error": "SQL语句不能为空"}
            
            # 检查基本SQL关键词
            sql_upper = sql.upper()
            valid_keywords = ["SELECT", "INSERT", "UPDATE", "DELETE", "CREATE", "DROP", "ALTER", "WITH"]
            
            has_valid_keyword = any(keyword in sql_upper for keyword in valid_keywords)
            if not has_valid_keyword:
                return {"valid": False, "error": "SQL语句必须包含有效的SQL关键词"}
            
            # 检查基本语法
            if sql_upper.startswith("SELECT") and "FROM" not in sql_upper:
                return {"valid": False, "error": "SELECT语句缺少FROM子句"}
            
            # 检查括号匹配
            if sql.count('(') != sql.count(')'):
                return {"valid": False, "error": "括号不匹配"}
            
            return {
                "valid": True,
                "sql": sql,
                "message": "SQL语法验证通过"
            }
            
        except Exception as e:
            return {"valid": False, "error": f"验证过程中出错: {str(e)}"}
    
    def get_model_info(self) -> Dict:
        """获取模型信息"""
        try:
            logger.info("获取模型信息...")
            result = self._make_request("GET", "models")
            return {"success": True, "models": result}
        except Exception as e:
            logger.error(f"获取模型信息失败: {str(e)}")
            return {"success": False, "error": str(e)}


class SQLGenerationWorkflow:
    """SQL生成工作流程"""
    
    def __init__(self, client: EnterpriseSQLAPIClient):
        self.client = client
        self.session_id = f"session_{int(time.time())}"
        self.generation_history = []
    
    def interactive_generation(self):
        """交互式SQL生成"""
        print("\n" + "="*60)
        print("🚀 企业SQL生成工具 - 交互式模式")
        print("="*60)
        print("输入自然语言查询需求，系统将生成对应的SQL语句")
        print("输入 'quit' 或 'exit' 退出，输入 'history' 查看历史记录")
        print("="*60 + "\n")
        
        while True:
            try:
                question = input("请输入查询需求: ").strip()
                
                if question.lower() in ['quit', 'exit', '退出']:
                    print("\n👋 感谢使用企业SQL生成工具！")
                    break
                
                if question.lower() == 'history':
                    self._show_history()
                    continue
                
                if not question:
                    print("⚠️  请输入有效的查询需求")
                    continue
                
                print(f"\n🔄 正在生成SQL...")
                result = self.client.generate_sql(question)
                
                if result["success"]:
                    print(f"✅ SQL生成成功:")
                    print(f"📝 问题: {result['question']}")
                    print(f"💻 SQL: \n{result['sql']}")
                    
                    # 验证SQL
                    validation = self.client.validate_sql(result['sql'])
                    if validation["valid"]:
                        print("✅ SQL语法验证通过")
                    else:
                        print(f"⚠️  SQL语法问题: {validation['error']}")
                    
                    # 记录历史
                    self.generation_history.append({
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "question": question,
                        "sql": result['sql'],
                        "success": True
                    })
                    
                    # 询问是否继续
                    feedback = input("\n是否继续生成其他SQL? (y/n): ").strip().lower()
                    if feedback in ['n', 'no', '否']:
                        break
                
                else:
                    print(f"❌ SQL生成失败: {result['error']}")
                    self.generation_history.append({
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "question": question,
                        "error": result['error'],
                        "success": False
                    })
                
                print("\n" + "-"*60)
                
            except KeyboardInterrupt:
                print("\n\n👋 用户中断，退出程序")
                break
            except Exception as e:
                print(f"\n❌ 程序异常: {str(e)}")
    
    def _show_history(self):
        """显示生成历史"""
        if not self.generation_history:
            print("📝 暂无历史记录")
            return
        
        print(f"\n📚 SQL生成历史 (共 {len(self.generation_history)} 条记录):")
        print("-"*80)
        
        for i, record in enumerate(self.generation_history, 1):
            print(f"{i}. 【{record['timestamp']}】")
            print(f"   问题: {record['question']}")
            if record['success']:
                print(f"   SQL: {record['sql']}")
            else:
                print(f"   错误: {record['error']}")
            print("-"*80)
    
    def batch_generation_demo(self):
        """批量生成演示"""
        demo_questions = [
            "查询所有用户信息",
            "统计每个部门的员工数量",
            "查询最近30天的订单总金额",
            "找出销售额最高的产品",
            "查询年龄大于25岁的员工信息"
        ]
        
        print("\n🎯 批量SQL生成演示")
        print("="*60)
        
        result = self.client.batch_generate_sql(demo_questions)
        
        print(f"📊 批量生成结果:")
        print(f"   总问题数: {result['total_questions']}")
        print(f"   成功: {result['successful']}")
        print(f"   失败: {result['failed']}")
        print(f"   成功率: {result['summary']['success_rate']}")
        print("\n📝 详细结果:")
        
        for i, res in enumerate(result['results'], 1):
            print(f"\n{i}. {res['question']}")
            if res['success']:
                print(f"   ✅ SQL: {res['sql']}")
            else:
                print(f"   ❌ 错误: {res['error']}")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="企业SQL生成API客户端")
    parser.add_argument("--url", help="API基础URL")
    parser.add_argument("--token", help="API认证令牌")
    parser.add_argument("--test", action="store_true", help="测试API连接")
    parser.add_argument("--interactive", action="store_true", help="交互式SQL生成")
    parser.add_argument("--batch-demo", action="store_true", help="批量生成演示")
    parser.add_argument("--question", help="生成单个SQL查询")
    parser.add_argument("--model", default="sql-generation-model", help="指定模型名称")
    
    args = parser.parse_args()
    
    # 创建客户端
    client = EnterpriseSQLAPIClient(
        base_url=args.url,
        api_token=args.token
    )
    
    if args.test:
        # 测试连接
        print("🔍 测试企业API连接...")
        result = client.test_connection()
        if result["success"]:
            print("✅ API连接测试成功")
            print(f"📋 可用模型: {result['result']}")
        else:
            print(f"❌ API连接测试失败: {result['error']}")
    
    elif args.interactive:
        # 交互式模式
        workflow = SQLGenerationWorkflow(client)
        workflow.interactive_generation()
    
    elif args.batch_demo:
        # 批量演示
        workflow = SQLGenerationWorkflow(client)
        workflow.batch_generation_demo()
    
    elif args.question:
        # 单个查询
        print(f"🔄 生成SQL查询: {args.question}")
        result = client.generate_sql(args.question, args.model)
        
        if result["success"]:
            print(f"✅ 生成成功:")
            print(f"SQL: {result['sql']}")
            
            # 验证SQL
            validation = client.validate_sql(result['sql'])
            print(f"验证结果: {'✅ 通过' if validation['valid'] else '❌ ' + validation['error']}")
        else:
            print(f"❌ 生成失败: {result['error']}")
    
    else:
        # 默认显示帮助
        print("企业SQL生成API客户端")
        print("\n🔧 使用示例:")
        print(f"  python {__file__} --test                          # 测试API连接")
        print(f"  python {__file__} --interactive                   # 交互式SQL生成")
        print(f"  python {__file__} --batch-demo                    # 批量生成演示")
        print(f"  python {__file__} --question '查询用户信息'         # 生成单个SQL")
        print(f"  python {__file__} --url http://your-api.com --token your_token --test  # 指定API地址和令牌")
        
        print("\n📚 快速开始:")
        print("1. 测试连接: python enterprise_sql_api_client.py --test")
        print("2. 交互使用: python enterprise_sql_api_client.py --interactive")


if __name__ == "__main__":
    main()
