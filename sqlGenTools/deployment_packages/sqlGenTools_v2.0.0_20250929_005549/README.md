# sqlGenTools v2.0.0 部署包

## 📋 简介
sqlGenTools是一个基于AI和向量搜索的智能SQL生成工具，支持自然语言到SQL的转换。

## 🚀 快速开始

### Windows用户
1. 解压部署包到目标目录
2. 双击运行 `scripts/start.bat`
3. 选择启动方式 (推荐选择1-Web界面)
4. 浏览器访问 http://localhost:8501

### Linux/Mac用户
1. 解压部署包到目标目录
2. 运行 `chmod +x scripts/start.sh`
3. 执行 `./scripts/start.sh`
4. 选择启动方式 (推荐选择1-Web界面)
5. 浏览器访问 http://localhost:8501

## ⚙️ 配置

### 必需配置
1. 复制 `config/env_example.env` 为 `app/.env`
2. 编辑 `.env` 文件，配置至少一个AI模型的API密钥

### 推荐配置
- **DeepSeek**: 性价比最高，推荐使用
- **OpenAI**: 功能强大，需要稳定网络
- **Claude**: 理解能力优秀

## 📡 服务端点

| 服务 | 地址 | 说明 |
|------|------|------|
| Web界面 | http://localhost:8501 | 用户交互界面 |
| API服务 | http://localhost:8000 | REST API接口 |
| API文档 | http://localhost:8000/docs | Swagger文档 |

## 📚 文档

详细文档请查看 `app/doc/` 目录:
- `README.md` - 文档导航
- `部署和使用指南.md` - 完整部署指南
- `API使用示例与文档.md` - API接口文档
- `功能测试报告.md` - 功能测试报告

## 🛠️ 故障排除

1. **Python未找到**: 请安装Python 3.8+
2. **依赖安装失败**: 检查网络连接，或使用国内镜像源
3. **API密钥错误**: 检查 `.env` 文件中的API密钥配置
4. **端口被占用**: 修改 `.env` 文件中的端口配置

## 📞 技术支持

如有问题，请查看:
1. `app/doc/安装问题解决指南.md`
2. `app/doc/网络问题解决指南.md`
3. `app/doc/功能测试报告.md`

---

**版本**: 2.0.0  
**构建时间**: 2025-09-29 00:55:49  
**构建平台**: Python 3.12+
