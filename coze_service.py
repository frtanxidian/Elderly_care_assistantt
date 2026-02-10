"""
Coze Agent 服务模块
负责与 Coze API 进行交互，处理对话请求
使用官方 cozepy SDK
集成豆包语音模型的 TTS 功能，支持文本转语音
"""
from typing import Generator, Dict, List, Optional, AsyncGenerator, AsyncIterator
from cozepy import Coze, TokenAuth, Message, ChatEventType, COZE_CN_BASE_URL
import asyncio
import config

# 导入语音处理器（按需导入，避免循环依赖）
try:
    from realtime_voice_handler import RealtimeVoiceHandler
    VOICE_HANDLER_AVAILABLE = True
except ImportError:
    VOICE_HANDLER_AVAILABLE = False
    print("⚠️ RealtimeVoiceHandler 未找到，TTS 功能将不可用")


class CozeService:
    """Coze AI 助手服务类，支持文本对话和语音交互"""
    
    def __init__(self):
        self.api_key = config.COZE_API_KEY
        self.bot_id = config.COZE_BOT_ID
        self.user_id = config.COZE_USER_ID
        
        # 初始化 Coze 客户端
        self.coze = Coze(
            auth=TokenAuth(token=self.api_key),
            base_url=COZE_CN_BASE_URL
        )
        
        # 对话上下文管理：session_id -> conversation_history
        self.conversation_contexts: Dict[str, List[Dict]] = {}
        
        # 语音处理器（延迟初始化）
        self.voice_handler: Optional[RealtimeVoiceHandler] = None
        self._voice_handler_initialized = False
    
    def switch_bot(self, new_bot_id: str):
        """
        切换到不同的 bot
        
        Args:
            new_bot_id: 新的 bot ID
        """
        self.bot_id = new_bot_id
        # 清空对话上下文
        self.conversation_contexts.clear()
        print(f"✅ 已切换到 Bot ID: {new_bot_id}")
        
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
    
    # ========================================================================
    # 新增功能：Agent 响应与语音集成
    # ========================================================================
    
    def get_agent_response(
        self, 
        text_input: str, 
        session_id: str = "default",
        use_context: bool = True
    ) -> str:
        """
        获取 Agent 对话回复（支持上下文关联）
        
        Args:
            text_input: 用户输入的文本（来自 ASR 或直接输入）
            session_id: 会话ID，用于区分不同用户/会话的上下文
            use_context: 是否使用历史上下文
            
        Returns:
            str: Agent 的回复文本
            
        Example:
            >>> service = CozeService()
            >>> response = service.get_agent_response("今天天气怎么样？", session_id="user_123")
            >>> print(response)
        """
        try:
            # 获取该会话的历史记录
            chat_history = None
            if use_context and session_id in self.conversation_contexts:
                chat_history = self.conversation_contexts[session_id]
            
            # 调用 Coze API 获取回复
            response = self.chat(
                message=text_input,
                chat_history=chat_history
            )
            
            # 更新上下文历史
            if use_context:
                if session_id not in self.conversation_contexts:
                    self.conversation_contexts[session_id] = []
                
                # 添加用户消息和 AI 回复
                self.conversation_contexts[session_id].append({
                    'role': 'user',
                    'content': text_input
                })
                self.conversation_contexts[session_id].append({
                    'role': 'assistant',
                    'content': response
                })
                
                # 保持历史记录在合理范围内
                max_history = config.MAX_HISTORY_LENGTH * 2  # user + assistant
                if len(self.conversation_contexts[session_id]) > max_history:
                    self.conversation_contexts[session_id] = \
                        self.conversation_contexts[session_id][-max_history:]
            
            return response
            
        except Exception as e:
            error_msg = f"获取 Agent 回复时出错: {str(e)}"
            print(f"❌ {error_msg}")
            return f"抱歉，我遇到了一些问题：{str(e)}"
    
    def get_agent_response_stream(
        self, 
        text_input: str, 
        session_id: str = "default",
        use_context: bool = True
    ) -> Generator[str, None, None]:
        """
        流式获取 Agent 对话回复（支持上下文关联）
        
        Args:
            text_input: 用户输入的文本
            session_id: 会话ID
            use_context: 是否使用历史上下文
            
        Yields:
            str: 流式返回的文本片段
            
        Example:
            >>> service = CozeService()
            >>> for chunk in service.get_agent_response_stream("讲个故事"):
            ...     print(chunk, end='', flush=True)
        """
        try:
            # 获取该会话的历史记录
            chat_history = None
            if use_context and session_id in self.conversation_contexts:
                chat_history = self.conversation_contexts[session_id]
            
            # 流式调用 Coze API
            full_response = ""
            for chunk in self.chat_stream(
                message=text_input,
                chat_history=chat_history
            ):
                full_response += chunk
                yield chunk
            
            # 更新上下文历史
            if use_context:
                if session_id not in self.conversation_contexts:
                    self.conversation_contexts[session_id] = []
                
                self.conversation_contexts[session_id].append({
                    'role': 'user',
                    'content': text_input
                })
                self.conversation_contexts[session_id].append({
                    'role': 'assistant',
                    'content': full_response
                })
                
                # 保持历史记录在合理范围内
                max_history = config.MAX_HISTORY_LENGTH * 2
                if len(self.conversation_contexts[session_id]) > max_history:
                    self.conversation_contexts[session_id] = \
                        self.conversation_contexts[session_id][-max_history:]
            
        except Exception as e:
            error_msg = f"流式获取 Agent 回复时出错: {str(e)}"
            print(f"❌ {error_msg}")
            yield f"抱歉，我遇到了一些问题：{str(e)}"
    
    def clear_context(self, session_id: str = None):
        """
        清除对话上下文
        
        Args:
            session_id: 会话ID，如果为 None 则清除所有会话
            
        Example:
            >>> service.clear_context("user_123")  # 清除特定会话
            >>> service.clear_context()  # 清除所有会话
        """
        if session_id is None:
            self.conversation_contexts.clear()
            print(f"✅ 已清除所有会话的上下文")
        elif session_id in self.conversation_contexts:
            del self.conversation_contexts[session_id]
            print(f"✅ 已清除会话 {session_id} 的上下文")
        else:
            print(f"⚠️ 会话 {session_id} 不存在")
    
    def get_context(self, session_id: str) -> List[Dict]:
        """
        获取指定会话的上下文历史
        
        Args:
            session_id: 会话ID
            
        Returns:
            List[Dict]: 对话历史列表
        """
        return self.conversation_contexts.get(session_id, [])
    
    # ========================================================================
    # TTS 语音合成集成
    # ========================================================================
    
    async def _init_voice_handler(self):
        """初始化语音处理器（延迟初始化）"""
        if not VOICE_HANDLER_AVAILABLE:
            raise RuntimeError("RealtimeVoiceHandler 不可用，无法使用 TTS 功能")
        
        if not self._voice_handler_initialized:
            self.voice_handler = RealtimeVoiceHandler(
                app_id=config.VOLCANO_APP_ID,
                access_token=config.VOLCANO_ACCESS_TOKEN,
                bot_name="智能助手",
                system_role="你是一个友好的AI助手",
                output_sample_rate=24000,
                output_audio_format="pcm"
            )
            
            # 建立连接
            success = await self.voice_handler.connect()
            if not success:
                raise RuntimeError("无法连接到豆包语音服务")
            
            self._voice_handler_initialized = True
            print("✅ 语音处理器初始化成功")
    
    async def get_agent_response_with_tts(
        self,
        text_input: str,
        session_id: str = "default",
        output_audio_path: str = None,
        use_context: bool = True
    ) -> tuple[str, bytes]:
        """
        获取 Agent 回复并转换为语音
        
        Args:
            text_input: 用户输入的文本（来自 ASR）
            session_id: 会话ID
            output_audio_path: 输出音频文件路径（可选，如果提供则保存到文件）
            use_context: 是否使用历史上下文
            
        Returns:
            tuple: (回复文本, 音频数据bytes)
            
        Example:
            >>> service = CozeService()
            >>> text, audio = await service.get_agent_response_with_tts(
            ...     "你好", 
            ...     output_audio_path="output.pcm"
            ... )
            >>> print(f"回复: {text}")
            >>> print(f"音频大小: {len(audio)} 字节")
        """
        try:
            # 1. 获取 Agent 文本回复
            response_text = self.get_agent_response(
                text_input=text_input,
                session_id=session_id,
                use_context=use_context
            )
            
            print(f"📝 Agent 回复: {response_text}")
            
            # 2. 初始化语音处理器
            await self._init_voice_handler()
            
            # 3. 将文本转换为语音
            print(f"🔊 正在将文本转换为语音...")
            await self.voice_handler.send_tts_text(
                text=response_text,
                is_start=True,
                is_end=True
            )
            
            # 4. 接收音频数据
            audio_data = bytearray()
            timeout_counter = 0
            max_timeout = 30
            
            while timeout_counter < max_timeout:
                try:
                    response = await asyncio.wait_for(
                        self.voice_handler.receive_response(),
                        timeout=1.0
                    )
                    
                    message_type = response.get('message_type')
                    event = response.get('event')
                    payload_msg = response.get('payload_msg')
                    
                    # TTS 音频数据在 SERVER_ACK 中，且是 bytes 类型
                    if message_type == 'SERVER_ACK' and isinstance(payload_msg, bytes):
                        audio_data.extend(payload_msg)
                        print(f"🎵 收到音频数据: {len(payload_msg)} 字节")
                    
                    # 检查是否完成
                    if event == 359:  # TTSEnd
                        print(f"[TTS完成]")
                        break
                    
                    if event in [152, 153]:  # SessionFinished or Error
                        break
                        
                except asyncio.TimeoutError:
                    timeout_counter += 1
                    if len(audio_data) > 0:
                        # 已经收到数据，超时也算完成
                        break
                    continue
            
            audio_bytes = bytes(audio_data)
            
            # 5. 保存到文件（如果指定了路径）
            if output_audio_path and audio_bytes:
                with open(output_audio_path, 'wb') as f:
                    f.write(audio_bytes)
                print(f"💾 音频已保存到: {output_audio_path}")
            
            return response_text, audio_bytes
            
        except Exception as e:
            error_msg = f"TTS 转换失败: {str(e)}"
            print(f"❌ {error_msg}")
            return f"抱歉，语音合成失败：{str(e)}", b''
    
    async def get_agent_response_stream_with_tts(
        self,
        text_input: str,
        session_id: str = "default",
        use_context: bool = True
    ) -> AsyncGenerator[tuple[str, Optional[bytes]], None]:
        """
        流式获取 Agent 回复并实时转换为语音
        
        Args:
            text_input: 用户输入的文本
            session_id: 会话ID
            use_context: 是否使用历史上下文
            
        Yields:
            tuple: (文本片段, 音频数据或None)
            
        Example:
            >>> async for text_chunk, audio_chunk in service.get_agent_response_stream_with_tts("你好"):
            ...     print(text_chunk, end='', flush=True)
            ...     if audio_chunk:
            ...         # 播放音频
            ...         play_audio(audio_chunk)
        """
        try:
            # 初始化语音处理器
            await self._init_voice_handler()
            
            # 收集完整回复用于 TTS
            full_response = ""
            
            # 流式获取文本回复
            for text_chunk in self.get_agent_response_stream(
                text_input=text_input,
                session_id=session_id,
                use_context=use_context
            ):
                full_response += text_chunk
                yield (text_chunk, None)
            
            # 文本接收完毕，开始 TTS
            print(f"\n🔊 开始语音合成...")
            await self.voice_handler.send_tts_text(
                text=full_response,
                is_start=True,
                is_end=True
            )
            
            # 流式返回音频数据
            timeout_counter = 0
            max_timeout = 30
            
            while timeout_counter < max_timeout:
                try:
                    response = await asyncio.wait_for(
                        self.voice_handler.receive_response(),
                        timeout=1.0
                    )
                    
                    message_type = response.get('message_type')
                    event = response.get('event')
                    payload_msg = response.get('payload_msg')
                    
                    # TTS 音频数据在 SERVER_ACK 中
                    if message_type == 'SERVER_ACK' and isinstance(payload_msg, bytes):
                        yield ("", payload_msg)
                    
                    # 检查完成事件
                    if event == 359:  # TTSEnd
                        break
                    
                    if event in [152, 153]:
                        break
                        
                except asyncio.TimeoutError:
                    timeout_counter += 1
                    continue
            
        except Exception as e:
            error_msg = f"流式 TTS 转换失败: {str(e)}"
            print(f"❌ {error_msg}")
            yield (f"抱歉，语音合成失败：{str(e)}", None)
    
    async def process_voice_to_voice(
        self,
        input_audio_path: str,
        output_audio_path: str,
        session_id: str = "default",
        use_context: bool = True
    ) -> str:
        """
        完整的语音到语音流程：ASR → Agent → TTS
        
        Args:
            input_audio_path: 输入语音文件路径 (PCM 格式)
            output_audio_path: 输出语音文件路径
            session_id: 会话ID
            use_context: 是否使用上下文
            
        Returns:
            str: Agent 的文本回复
            
        Example:
            >>> service = CozeService()
            >>> response_text = await service.process_voice_to_voice(
            ...     "input.pcm", 
            ...     "output.pcm",
            ...     session_id="user_123"
            ... )
        """
        try:
            # 初始化语音处理器
            await self._init_voice_handler()
            
            # 1. ASR: 语音识别
            print(f"🎤 开始语音识别...")
            await self.voice_handler.send_audio_file(input_audio_path, verbose=False)
            
            recognized_text = ""
            timeout_counter = 0
            max_timeout = 30
            
            while timeout_counter < max_timeout:
                try:
                    response = await asyncio.wait_for(
                        self.voice_handler.receive_response(),
                        timeout=1.0
                    )
                    
                    message_type = response.get('message_type')
                    event = response.get('event')
                    payload_msg = response.get('payload_msg')
                    
                    # ASR 结果在 SERVER_FULL_RESPONSE 中
                    if message_type == 'SERVER_FULL_RESPONSE':
                        if isinstance(payload_msg, dict) and 'text' in payload_msg:
                            text = payload_msg['text']
                            if text:
                                recognized_text = text
                                print(f"📝 识别结果: {recognized_text}")
                    
                    # 检查识别完成
                    if event == 459:  # ASREnd
                        break
                    
                    if event in [152, 153]:
                        break
                        
                except asyncio.TimeoutError:
                    timeout_counter += 1
                    if recognized_text:  # 已经有识别结果
                        break
                    continue
            
            if not recognized_text:
                return "未能识别语音内容"
            
            # 2. 获取 Agent 回复并转换为语音
            response_text, audio_data = await self.get_agent_response_with_tts(
                text_input=recognized_text,
                session_id=session_id,
                output_audio_path=output_audio_path,
                use_context=use_context
            )
            
            return response_text
            
        except Exception as e:
            error_msg = f"语音到语音处理失败: {str(e)}"
            print(f"❌ {error_msg}")
            return f"处理失败：{str(e)}"
    
    async def cleanup_voice_handler(self):
        """清理语音处理器资源"""
        if self.voice_handler and self._voice_handler_initialized:
            await self.voice_handler.disconnect()
            self._voice_handler_initialized = False
            print("✅ 语音处理器已清理")
    
    # ========================================================================
    # Voice Session Orchestrator (ASR → Agent → TTS)
    # ========================================================================
    
    async def run_voice_session(
        self,
        session_id: str,
        audio_frame_iter: AsyncIterator[bytes]
    ) -> AsyncIterator[Dict]:
        """
        Voice session orchestrator: ASR → Agent → TTS event stream
        
        Workflow:
        1. Create RealtimeVoiceHandler with input_mod="audio"
        2. Run two concurrent tasks:
           - Task A: Send audio frames from iterator
           - Task B: Receive and normalize events
        3. When asr_final arrives:
           - Call get_agent_response(text, session_id, use_context=True)
           - Yield {"type": "agent_final", "text": agent_text}
           - Send agent_text to TTS
           - Continue receiving and yielding tts_audio until tts_end
        4. Clean up and close connection
        
        Args:
            session_id: Session identifier for context management
            audio_frame_iter: AsyncIterator yielding PCM16LE 16kHz mono audio frames
            
        Yields:
            dict: Event with structure:
                - {"type": "asr_partial", "text": str, "session_id": str}
                - {"type": "asr_final", "text": str, "session_id": str}
                - {"type": "agent_final", "text": str, "session_id": str}
                - {"type": "tts_audio", "audio": bytes, "session_id": str}
                - {"type": "tts_end", "session_id": str}
                - {"type": "error", "message": str, "session_id": str}
                
        Example:
            >>> async def audio_generator():
            ...     for frame in audio_frames:
            ...         yield frame
            >>> 
            >>> service = CozeService()
            >>> async for event in service.run_voice_session("user_123", audio_generator()):
            ...     if event["type"] == "asr_final":
            ...         print(f"User said: {event['text']}")
            ...     elif event["type"] == "agent_final":
            ...         print(f"Agent replied: {event['text']}")
            ...     elif event["type"] == "tts_audio":
            ...         play_audio(event["audio"])
        """
        handler = None
        send_task = None
        receive_task = None
        
        try:
            # Create and connect RealtimeVoiceHandler
            if not VOICE_HANDLER_AVAILABLE:
                yield {
                    "type": "error",
                    "message": "RealtimeVoiceHandler 不可用",
                    "session_id": session_id
                }
                return
            
            handler = RealtimeVoiceHandler(
                app_id=config.VOLCANO_APP_ID,
                access_token=config.VOLCANO_ACCESS_TOKEN,
                input_mod="audio",
                session_id=session_id
            )
            
            print(f"[VoiceSession] Connecting for session {session_id}...")
            await handler.connect()
            print(f"[VoiceSession] Connected successfully")
            
            # Shared state for coordination
            asr_text_ready = asyncio.Event()
            asr_final_text = {"text": ""}
            stop_flag = {"value": False}
            
            # Task A: Send audio frames
            async def send_audio_task():
                try:
                    frame_count = 0
                    async for audio_frame in audio_frame_iter:
                        if stop_flag["value"]:
                            break
                        await handler.send_audio_frame(audio_frame)
                        frame_count += 1
                        if frame_count % 10 == 0:
                            print(f"[VoiceSession] Sent {frame_count} audio frames")
                    
                    # Signal end of audio input
                    if not stop_flag["value"]:
                        await handler.finish_audio_input()
                    
                    print(f"[VoiceSession] Audio sending complete ({frame_count} frames)")
                except Exception as e:
                    print(f"[VoiceSession] Error in send_audio_task: {e}")
                    stop_flag["value"] = True
            
            # Task B: Receive and process events
            async def receive_events_task():
                try:
                    timeout_duration = 3.0  # Initial timeout
                    while not stop_flag["value"]:
                        try:
                            # Receive raw response
                            raw_resp = await asyncio.wait_for(
                                handler.receive_raw(),
                                timeout=timeout_duration
                            )
                            
                            # Normalize event
                            event = handler.normalize_event(raw_resp)
                            event_type = event.get("type")
                            
                            # Yield ASR partial results
                            if event_type == "asr_partial":
                                yield {
                                    "type": "asr_partial",
                                    "text": event.get("text", ""),
                                    "session_id": session_id
                                }
                            
                            # ASR final result - trigger agent response
                            elif event_type == "asr_final":
                                text = event.get("text", "")
                                print(f"[VoiceSession] ASR final: {text}")
                                
                                yield {
                                    "type": "asr_final",
                                    "text": text,
                                    "session_id": session_id
                                }
                                
                                # Store ASR result and signal readiness
                                asr_final_text["text"] = text
                                asr_text_ready.set()
                                
                                # Call agent to get response
                                print(f"[VoiceSession] Calling agent...")
                                agent_text = self.get_agent_response(
                                    text_input=text,
                                    session_id=session_id,
                                    use_context=True
                                )
                                print(f"[VoiceSession] Agent response: {agent_text}")
                                
                                # Yield agent response
                                yield {
                                    "type": "agent_final",
                                    "text": agent_text,
                                    "session_id": session_id
                                }
                                
                                # Send agent text to TTS
                                print(f"[VoiceSession] Sending text to TTS...")
                                await handler.send_tts_text(
                                    text=agent_text,
                                    is_start=True,
                                    is_end=True
                                )
                                print(f"[VoiceSession] TTS request sent, waiting for audio...")
                                
                                # Increase timeout for TTS response
                                timeout_duration = 10.0
                            
                            # TTS status/control events (informational, don't yield)
                            elif event_type == "tts_status":
                                event_code = event.get("event_code", "")
                                print(f"[VoiceSession] TTS status event: {event_code}")
                                # Don't yield these, just log them
                                continue
                            
                            # TTS audio chunks
                            elif event_type == "tts_audio":
                                audio_chunk = event.get("audio", b"")
                                if audio_chunk:
                                    yield {
                                        "type": "tts_audio",
                                        "audio": audio_chunk,
                                        "session_id": session_id
                                    }
                            
                            # TTS synthesis complete
                            elif event_type == "tts_end":
                                print(f"[VoiceSession] TTS synthesis complete")
                                yield {
                                    "type": "tts_end",
                                    "session_id": session_id
                                }
                                # TTS complete, we can stop
                                stop_flag["value"] = True
                                break
                            
                            # Session end
                            elif event_type == "session_end":
                                print(f"[VoiceSession] Session ended")
                                stop_flag["value"] = True
                                break
                            
                            # Unknown events (log but don't stop)
                            elif event_type == "unknown":
                                print(f"[VoiceSession] Unknown event ignored")
                                continue
                            
                            # Error handling
                            elif event_type == "error":
                                error_msg = event.get("message", "Unknown error")
                                print(f"[VoiceSession] Error event: {error_msg}")
                                yield {
                                    "type": "error",
                                    "message": error_msg,
                                    "session_id": session_id
                                }
                                stop_flag["value"] = True
                                break
                                
                        except asyncio.TimeoutError:
                            # Timeout is normal, continue receiving
                            continue
                        except Exception as e:
                            print(f"[VoiceSession] Error processing event: {e}")
                            yield {
                                "type": "error",
                                "message": str(e),
                                "session_id": session_id
                            }
                            stop_flag["value"] = True
                            break
                    
                except Exception as e:
                    print(f"[VoiceSession] Fatal error in receive_events_task: {e}")
                    yield {
                        "type": "error",
                        "message": str(e),
                        "session_id": session_id
                    }
                    stop_flag["value"] = True
            
            # Run both tasks concurrently
            send_task = asyncio.create_task(send_audio_task())
            
            # Stream events from receive task
            async for event in receive_events_task():
                yield event
            
            # Wait for send task to complete
            await send_task
            
        except Exception as e:
            error_msg = f"Voice session error: {str(e)}"
            print(f"[VoiceSession] {error_msg}")
            yield {
                "type": "error",
                "message": error_msg,
                "session_id": session_id
            }
        
        finally:
            # Cleanup
            print(f"[VoiceSession] Cleaning up...")
            
            # Cancel tasks if still running
            if send_task and not send_task.done():
                send_task.cancel()
                try:
                    await send_task
                except asyncio.CancelledError:
                    pass
            
            # Close handler connection
            if handler:
                try:
                    await handler.close()
                    print(f"[VoiceSession] Handler closed")
                except Exception as e:
                    print(f"[VoiceSession] Error closing handler: {e}")


# 创建全局服务实例
coze_service = CozeService()
