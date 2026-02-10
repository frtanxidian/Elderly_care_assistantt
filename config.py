"""
配置文件 - 存储所有API密钥和系统配置
Configuration File - Store all API keys and system settings
"""
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# Coze API 配置
COZE_API_KEY = os.getenv("COZE_API_KEY", "pat_QVYgkIh2xyCBt9BmaAqMiwe2SOT0tBDiRzUydNXagdbmFrExqhGqrOantyA42kWi")
COZE_BOT_ID = [os.getenv("COZE_BOT_ID", "7599504420556046379"), os.getenv("COZE_BOT_ID", "7598857269626896434")]
COZE_API_BASE_URL = os.getenv("COZE_API_BASE_URL", "https://api.coze.cn/open_api")
COZE_USER_ID = os.getenv("COZE_USER_ID", "2769013378917996")

# ModelScope 配置
MODELSCOPE_TOKEN = os.getenv("MODELSCOPE_TOKEN", "")

# 火山引擎语音服务配置
VOLCANO_APP_ID = os.getenv("VOLCANO_APP_ID", "8939362752")
VOLCANO_ACCESS_TOKEN = os.getenv("VOLCANO_ACCESS_TOKEN", "jp-ndUgdU0CFkH9mFSDV1oA8Jd8Hz94Q")

# Gradio 配置
GRADIO_SERVER_NAME = os.getenv("GRADIO_SERVER_NAME", "127.0.0.1")
GRADIO_SERVER_PORT = int(os.getenv("GRADIO_SERVER_PORT", "7860"))
GRADIO_SHARE = os.getenv("GRADIO_SHARE", "false").lower() == "true"

# 语音识别配置
AUDIO_SAMPLE_RATE = 16000
AUDIO_CHANNELS = 1

# 对话配置
MAX_HISTORY_LENGTH = 10  # 保留的历史对话轮数
STREAM_DELAY = 0.02  # 流式输出延迟（秒）

# 界面配置
UI_TITLE = "老年人智能助手 | Elderly Care Assistant"
UI_DESCRIPTION = "点击麦克风按钮说话，或在下方输入文字。AI助手将帮助您解答问题。"
UI_THEME = "soft"  # Gradio主题

# 仪表盘配置
DASHBOARD_TITLE = "智能健康监测仪表盘 | Health Monitoring Dashboard"
DASHBOARD_DESCRIPTION = "实时监测健康数据，AI智能分析与建议"

def validate_config():
    """验证必要的配置是否已设置"""
    required_configs = {
        "COZE_API_KEY": COZE_API_KEY,
        "COZE_BOT_ID": COZE_BOT_ID,
    }
    
    missing = [key for key, value in required_configs.items() if not value]
    
    if missing:
        print(f"⚠️ 警告: 以下配置项未设置: {', '.join(missing)}")
        print("请在 .env 文件中配置这些值")
        return False
    return True
