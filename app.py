"""
老年人智能助手 - Gradio 界面
Elderly Care Assistant - Gradio Interface
"""
import gradio as gr
import time
from typing import List, Tuple
from coze_service import coze_service
import config


class ElderlyAssistant:
    """老年人助手应用类"""
    
    def __init__(self):
        self.conversation_id = None
        self.chat_history = []
        
    def process_audio(self, audio) -> str:
        """
        处理语音输入
        
        Args:
            audio: 音频文件路径或音频数据
            
        Returns:
            str: 识别的文本
        """
        if audio is None:
            return ""
        
        # TODO: 集成语音识别服务 (如 ModelScope 的 ASR 模型)
        # 这里返回提示信息
        return "语音识别功能待集成..."
    
    def chat_response(self, message: str, history: List[List[str]]) -> Tuple[str, List[List[str]]]:
        """
        处理文字对话 - 流式输出
        
        Args:
            message: 用户输入的消息
            history: 历史对话记录
            
        Returns:
            Tuple[str, List[List[str]]]: 空字符串和更新后的历史记录
        """
        if not message or not message.strip():
            return "", history
        
        # 验证配置
        if not config.validate_config():
            error_msg = "⚠️ 系统配置不完整，请检查 .env 文件"
            history.append([message, error_msg])
            return "", history
        
        # 调用 Coze 服务获取流式响应
        full_response = ""
        history.append([message, ""])
        
        try:
            for chunk in coze_service.chat_stream(message, self.conversation_id, self.chat_history):
                full_response += chunk
                history[-1][1] = full_response
                yield "", history
                
            # 更新会话历史
            self.chat_history.append({"role": "user", "content": message})
            self.chat_history.append({"role": "assistant", "content": full_response})
            
        except Exception as e:
            error_msg = f"❌ 发生错误: {str(e)}"
            history[-1][1] = error_msg
            yield "", history
        
        return "", history
    
    def voice_input_handler(self, audio, history: List[List[str]]) -> Tuple[str, List[List[str]]]:
        """
        处理语音输入并转换为文字对话
        
        Args:
            audio: 音频数据
            history: 历史对话记录
            
        Returns:
            Tuple[str, List[List[str]]]: 识别的文本和历史记录
        """
        if audio is None:
            return "", history
        
        # 将音频转换为文字
        text = self.process_audio(audio)
        
        if not text or text.startswith("语音识别"):
            # 如果语音识别失败或未实现，返回提示
            history.append(["[语音输入]", text])
            return "", history
        
        # 使用识别的文字进行对话
        return self.chat_response(text, history)
    
    def clear_history(self) -> Tuple[str, List]:
        """
        清空对话历史
        
        Returns:
            Tuple[str, List]: 空字符串和空列表
        """
        self.chat_history = []
        self.conversation_id = None
        return "", []


def create_ui():
    """创建 Gradio 界面"""
    
    # 验证配置
    config.validate_config()
    
    assistant = ElderlyAssistant()
    
    # 自定义 CSS 样式 - 大字体、高对比度，适合老年人
    custom_css = """
    .gradio-container {
        font-family: "Microsoft YaHei", "SimHei", sans-serif !important;
        max-width: 1200px !important;
    }
    .message {
        font-size: 20px !important;
        line-height: 1.8 !important;
    }
    button {
        font-size: 18px !important;
        padding: 15px 30px !important;
        min-height: 60px !important;
    }
    .input-text textarea {
        font-size: 20px !important;
        line-height: 1.6 !important;
    }
    h1 {
        font-size: 32px !important;
        color: #2c3e50 !important;
    }
    .description {
        font-size: 18px !important;
    }
    """
    
    # 创建界面
    with gr.Blocks(
        theme=gr.themes.Soft(),
        css=custom_css,
        title=config.UI_TITLE
    ) as demo:
        
        gr.Markdown(f"# {config.UI_TITLE}")
        gr.Markdown(f"*{config.UI_DESCRIPTION}*")
        
        # 聊天界面
        chatbot = gr.Chatbot(
            label="对话窗口",
            height=500,
            bubble_full_width=False,
            avatar_images=(None, "🤖"),
            show_label=True
        )
        
        # 输入区域
        with gr.Row():
            with gr.Column(scale=4):
                msg = gr.Textbox(
                    label="输入您的问题",
                    placeholder="在这里输入文字...",
                    lines=2,
                    container=True,
                    elem_classes=["input-text"]
                )
            with gr.Column(scale=1):
                audio_input = gr.Audio(
                    sources=["microphone"],
                    type="filepath",
                    label="语音输入",
                    container=True
                )
        
        # 按钮区域
        with gr.Row():
            submit_btn = gr.Button("📤 发送", variant="primary", size="lg")
            clear_btn = gr.Button("🗑️ 清空对话", variant="secondary", size="lg")
        
        # 状态提示
        with gr.Accordion("ℹ️ 使用说明", open=False):
            gr.Markdown("""
            ### 如何使用：
            1. **文字输入**: 在下方文本框输入您的问题，点击"发送"按钮
            2. **语音输入**: 点击麦克风图标🎤，说出您的问题（需要浏览器允许麦克风权限）
            3. **查看回复**: AI助手会在上方对话窗口流式显示回复内容
            4. **清空对话**: 点击"清空对话"按钮可以开始新的对话
            
            ### 提示：
            - 请用清晰的语言描述您的问题
            - 可以询问健康、生活、娱乐等各方面的问题
            - 如遇到问题，请联系技术支持
            """)
        
        # 事件绑定
        msg.submit(
            assistant.chat_response,
            inputs=[msg, chatbot],
            outputs=[msg, chatbot]
        )
        
        submit_btn.click(
            assistant.chat_response,
            inputs=[msg, chatbot],
            outputs=[msg, chatbot]
        )
        
        audio_input.stop_recording(
            assistant.voice_input_handler,
            inputs=[audio_input, chatbot],
            outputs=[msg, chatbot]
        )
        
        clear_btn.click(
            assistant.clear_history,
            outputs=[msg, chatbot]
        )
    
    return demo


if __name__ == "__main__":
    # 创建并启动应用
    demo = create_ui()
    demo.launch(
        server_name=config.GRADIO_SERVER_NAME,
        server_port=config.GRADIO_SERVER_PORT,
        share=config.GRADIO_SHARE,
        show_error=True
    )