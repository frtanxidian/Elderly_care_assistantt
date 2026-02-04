"""
Coze Agent 服务模块
负责与 Coze API 进行交互，处理对话请求
"""
import requests
import json
import time
from typing import Generator, Dict, List
import config


class CozeService:
    """Coze AI 助手服务类"""
    
    def __init__(self):
        self.api_key = config.COZE_API_KEY
        self.bot_id = config.COZE_BOT_ID
        self.base_url = config.COZE_API_BASE_URL
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
    def chat_stream(self, message: str, conversation_id: str = None, 
                   chat_history: List[Dict] = None) -> Generator[str, None, None]:
        """
        流式对话接口
        
        Args:
            message: 用户消息
            conversation_id: 会话ID（可选）
            chat_history: 历史对话记录（可选）
            
        Yields:
            str: 流式返回的文本片段
        """
        try:
            # 构建请求数据
            payload = {
                "bot_id": self.bot_id,
                "user_id": "elderly_user",
                "query": message,
                "stream": True
            }
            
            # 如果有会话ID，添加到请求中
            if conversation_id:
                payload["conversation_id"] = conversation_id
            
            # 如果有历史记录，添加到上下文
            if chat_history:
                payload["chat_history"] = chat_history[-config.MAX_HISTORY_LENGTH:]
            
            # 发送请求
            url = f"{self.base_url}/chat"
            response = requests.post(
                url,
                headers=self.headers,
                json=payload,
                stream=True,
                timeout=60
            )
            
            if response.status_code != 200:
                yield f"❌ 错误: API返回状态码 {response.status_code}"
                return
            
            # 处理流式响应
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    
                    # 跳过空行或注释
                    if not line_str.strip() or line_str.startswith(':'):
                        continue
                    
                    # 解析 SSE 格式
                    if line_str.startswith('data: '):
                        data_str = line_str[6:]  # 移除 "data: " 前缀
                        
                        # 跳过 [DONE] 标记
                        if data_str == '[DONE]':
                            break
                        
                        try:
                            data = json.loads(data_str)
                            
                            # 提取消息内容
                            if 'choices' in data and len(data['choices']) > 0:
                                delta = data['choices'][0].get('delta', {})
                                content = delta.get('content', '')
                                if content:
                                    yield content
                                    time.sleep(config.STREAM_DELAY)
                        except json.JSONDecodeError:
                            continue
                            
        except requests.exceptions.Timeout:
            yield "⏱️ 请求超时，请稍后重试"
        except requests.exceptions.RequestException as e:
            yield f"❌ 网络错误: {str(e)}"
        except Exception as e:
            yield f"❌ 系统错误: {str(e)}"
    
    def chat(self, message: str, conversation_id: str = None, 
             chat_history: List[Dict] = None) -> str:
        """
        非流式对话接口
        
        Args:
            message: 用户消息
            conversation_id: 会话ID（可选）
            chat_history: 历史对话记录（可选）
            
        Returns:
            str: AI 的完整回复
        """
        try:
            # 构建请求数据
            payload = {
                "bot_id": self.bot_id,
                "user_id": "elderly_user",
                "query": message,
                "stream": False
            }
            
            if conversation_id:
                payload["conversation_id"] = conversation_id
            
            if chat_history:
                payload["chat_history"] = chat_history[-config.MAX_HISTORY_LENGTH:]
            
            # 发送请求
            url = f"{self.base_url}/chat"
            response = requests.post(
                url,
                headers=self.headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code != 200:
                return f"❌ 错误: API返回状态码 {response.status_code}"
            
            # 解析响应
            result = response.json()
            
            if 'choices' in result and len(result['choices']) > 0:
                return result['choices'][0].get('message', {}).get('content', '抱歉，我没有理解您的问题。')
            else:
                return "抱歉，服务暂时不可用。"
                
        except requests.exceptions.Timeout:
            return "⏱️ 请求超时，请稍后重试"
        except requests.exceptions.RequestException as e:
            return f"❌ 网络错误: {str(e)}"
        except Exception as e:
            return f"❌ 系统错误: {str(e)}"
    
    def health_check(self) -> bool:
        """
        健康检查
        
        Returns:
            bool: 服务是否可用
        """
        try:
            # 发送简单的健康检查请求
            test_message = "你好"
            response = self.chat(test_message)
            return "错误" not in response
        except:
            return False


# 创建全局服务实例
coze_service = CozeService()
