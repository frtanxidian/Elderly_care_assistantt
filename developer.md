# 本地运行指南

本文档介绍如何在本地环境运行老年人智能助手项目。

## 前置要求

- Python 3.8 或更高版本
- pip 包管理器
- Git（可选）

## 快速开始

### 1. 获取项目代码

```bash
# 如果使用 Git
git clone <your-repository-url>
cd Elderly_care_assistant

# 或直接下载项目压缩包并解压
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

主要依赖包括：
- `gradio` - Web 界面框架
- `cozepy` - Coze AI SDK
- `pandas` - 数据处理
- `plotly` - 数据可视化
- `python-dotenv` - 环境变量管理

### 3. 配置环境变量

在项目根目录创建 `.env` 文件：

```bash
# Windows PowerShell
Copy-Item .env.example .env

# 或手动创建 .env 文件
```

编辑 `.env` 文件，填入你的配置信息：

```env
# Coze API 配置（必需）
COZE_API_KEY=你的_Coze_API_密钥
COZE_BOT_ID=你的_机器人ID

# 可选配置
COZE_API_BASE_URL=https://api.coze.cn/open_api
COZE_USER_ID=elderly_user_123
MODELSCOPE_TOKEN=你的_ModelScope_Token（如需语音识别）

# Gradio 服务器配置
GRADIO_SERVER_NAME=127.0.0.1
GRADIO_SERVER_PORT=7860
GRADIO_SHARE=false
```

#### 如何获取 API 密钥：

1. **Coze API Key**：
   - 访问 [https://www.coze.cn/open/oauth/pats](https://www.coze.cn/open/oauth/pats)
   - 创建 Personal Access Token (PAT)
   - 复制生成的 token

2. **Coze Bot ID**：
   - 在 [Coze 平台](https://www.coze.cn/) 创建你的机器人
   - 在机器人设置中找到 Bot ID

### 4. 运行项目

有两个可用的应用程序：

#### 方式一：运行健康监测仪表盘（推荐）

```bash
python app_dashboard.py
```

功能包括：
- 实时健康数据监测
- 数据可视化图表
- AI 对话助手
- 语音交互功能


### 5. 访问应用

程序启动后，在浏览器中打开：

```
http://127.0.0.1:7860
```

## 常见问题

### 问题 1：端口被占用

**错误信息**：`OSError: Cannot find empty port in range: 7860-7860`

**解决方案**：
```bash
# 停止占用端口的进程
Get-Process python | Where-Object {$_.Path -like "*miniconda*"} | Stop-Process -Force

# 或修改 .env 文件中的端口
GRADIO_SERVER_PORT=7861
```

### 问题 2：Coze API Token 错误

**错误信息**：`code: 4101, msg: The token you entered is incorrect`

**解决方案**：
1. 检查 `.env` 文件中的 `COZE_API_KEY` 是否正确
2. 确认 token 没有多余的空格或换行
3. 重新生成新的 Personal Access Token
4. 确保 token 有 chat 权限

### 问题 3：导入模块失败

**错误信息**：`ModuleNotFoundError: No module named 'xxx'`

**解决方案**：
```bash
# 重新安装依赖
pip install -r requirements.txt

# 或单独安装缺失的包
pip install gradio cozepy pandas plotly python-dotenv
```

### 问题 4：Python 缓存问题

**错误信息**：`KeyboardInterrupt` 或导入时卡住

**解决方案**：
```bash
# 清理 Python 缓存
Remove-Item -Recurse -Force __pycache__ -ErrorAction SilentlyContinue
Get-ChildItem -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force
Get-ChildItem -Recurse -Filter "*.pyc" | Remove-Item -Force

# 重新运行程序
python app_dashboard.py
```

## 项目结构

```
Elderly_care_assistant/
├── app.py                 # 简单对话应用
├── app_dashboard.py       # 仪表盘应用（推荐）
├── config.py              # 配置文件
├── coze_service.py        # Coze AI 服务
├── health_service.py      # 健康数据服务
├── requirements.txt       # 项目依赖
├── .env                   # 环境变量（需自己创建）
├── README.md              # 项目说明
└── data/
    ├── datagenerator.py   # 健康数据生成器
    └── healthydata.csv    # 健康数据文件
```

## 功能说明

### 健康监测仪表盘
- 📊 实时健康指标监测（血压、心率、血糖、体温、血氧）
- 📈 历史数据可视化
- 🤖 AI 健康建议
- 🎤 语音交互支持

### AI 对话助手
- 💬 自然语言对话
- 🎤 语音输入/输出
- 📝 对话历史记录
- 🔄 流式回复

## 开发调试

### 测试 Coze 连接

```bash
python -c "from coze_service import coze_service; print('测试 Coze 连接...'); result = coze_service.chat('你好'); print(f'回复: {result[:100]}...')"
```

### 查看配置

```python
python -c "import config; config.validate_config()"
```

## 技术支持

如遇到其他问题，请检查：
1. Python 版本是否正确（3.8+）
2. 所有依赖是否正确安装
3. `.env` 文件配置是否正确
4. 网络连接是否正常
5. API 密钥是否有效

---

**祝你使用愉快！** 🎉
