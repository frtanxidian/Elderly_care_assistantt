"""
Coze Agent 服务模块
负责与 Coze API 进行交互，处理对话请求
使用官方 cozepy SDK
"""
from typing import Generator, Dict, List
from cozepy import Coze, TokenAuth, Message, ChatEventType, COZE_CN_BASE_URL
import config


class CozeService:
    """Coze AI 助手服务类"""
    
    def __init__(self):
        self.api_key = config.COZE_API_KEY
        self.bot_id = config.COZE_BOT_ID
        self.user_id = config.COZE_USER_ID
        
        # 初始化 Coze 客户端
        self.coze = Coze(
            auth=TokenAuth(token=self.api_key),
            base_url=COZE_CN_BASE_URL
        )
        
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
            # 构建消息
            additional_messages = [Message.build_user_question_text(message)]
            
            # 如果有历史对话，添加到上下文（最多保留最近几轮）
            if chat_history:
                history_messages = []
                for msg in chat_history[-config.MAX_HISTORY_LENGTH:]:
                    if msg['role'] == 'user':
                        history_messages.append(Message.build_user_question_text(msg['content']))
                    elif msg['role'] == 'assistant':
                        history_messages.append(Message.build_assistant_answer(msg['content']))
                
                additional_messages = history_messages + additional_messages
            
            # 调用流式对话
            for event in self.coze.chat.stream(
                bot_id=self.bot_id,
                user_id=self.user_id,
                additional_messages=additional_messages,
            ):
                # 处理消息增量事件
                if event.event == ChatEventType.CONVERSATION_MESSAGE_DELTA:
                    if event.message.content:
                        yield event.message.content
                
                # 处理完成事件
                if event.event == ChatEventType.CONVERSATION_CHAT_COMPLETED:
                    # 可以在这里记录 token 使用情况
                    if hasattr(event.chat, 'usage') and event.chat.usage:
                        print(f"Token 使用: {event.chat.usage.token_count}")
                    break
                    
        except Exception as e:
            yield f"❌ 调用 Coze Agent 时发生错误: {str(e)}"
    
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
            # 收集所有流式响应
            full_response = ""
            for chunk in self.chat_stream(message, conversation_id, chat_history):
                full_response += chunk
            
            return full_response if full_response else "抱歉，我没有理解您的问题。"
                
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
