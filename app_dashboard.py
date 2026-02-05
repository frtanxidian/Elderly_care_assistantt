"""
Demo界面，包含老人端和子女端，Gradio 实现
Elderly Health Monitoring Dashboard - Gradio Interface
"""
import gradio as gr
import pandas as pd
import plotly.graph_objects as go
import time
from typing import List, Tuple, Dict, Any, Optional
from datetime import datetime, timedelta
import numpy as np

import config
from coze_service import coze_service
from health_service import health_service
from volcano_speech_service import volcano_speech_service


class HealthDashboard:
    """健康监测仪表盘应用类"""
    
    def __init__(self):
        self.conversation_id = None
        self.chat_history = []
        self.is_recording = False
        
    def get_metrics_html(self) -> str:
        """生成指标卡片的 HTML"""
        metrics = health_service.get_current_metrics()
        
        html = '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 16px; margin: 20px 0;">'
        
        for metric in metrics:
            # 优化配色方案
            if metric['status'] == 'abnormal':
                status_color = "#dc2626"  # 鲜红色
                bg_color = "#fee2e2"       # 浅红背景
                border_color = "#fca5a5"  # 红色边框
            else:
                status_color = "#059669"  # 翠绿色
                bg_color = "#d1fae5"       # 浅绿背景
                border_color = "#6ee7b7"  # 绿色边框
            
            value_display = f"{metric['value']:.{metric['decimals']}f}" if metric['decimals'] > 0 else f"{metric['value']}"
            
            html += f'''
            <div style="background: {bg_color}; border-radius: 12px; padding: 18px; border: 2px solid {border_color}; box-shadow: 0 2px 4px rgba(0,0,0,0.05);">
                <div style="color: #64748b; font-size: 11px; font-weight: 500; margin-bottom: 8px; text-transform: uppercase;">{metric['subtitle']}</div>
                <div style="font-size: 36px; font-weight: 700; color: {status_color}; margin-bottom: 4px; line-height: 1;">
                    {value_display}<span style="font-size: 14px; font-weight: 500; margin-left: 4px; color: #64748b;">{metric['unit']}</span>
                </div>
                <div style="color: #0f172a; font-weight: 600; font-size: 15px;">{metric['title']}</div>
            </div>
            '''
        
        html += '</div>'
        return html
    
    def get_alert_banner_html(self) -> str:
        """生成警报横幅的 HTML"""
        alert = health_service.get_current_alert()
        if not alert:
            return ""
        
        return f'''
        <div style="background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%); 
                    border-radius: 12px; padding: 20px; margin: 16px 0; 
                    display: flex; justify-content: space-between; align-items: center; 
                    flex-wrap: wrap; gap: 16px; box-shadow: 0 4px 6px rgba(59, 130, 246, 0.15);">
            <div>
                <span style="background: rgba(255,255,255,0.25); color: white; padding: 4px 12px; 
                             border-radius: 20px; font-size: 11px; font-weight: 700; 
                             text-transform: uppercase; letter-spacing: 0.5px;">智能需求检测</span>
                <h2 style="color: white; font-size: 22px; font-weight: 700; margin-top: 10px; margin-bottom: 0;">
                    {alert['message']}
                </h2>
            </div>
            <button style="background: white; color: #2563eb; padding: 10px 20px; 
                          border-radius: 8px; font-weight: 600; border: none; 
                          cursor: pointer; font-size: 14px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                          transition: all 0.2s;">
                ✓ 标记处理
            </button>
        </div>
        '''
    
    def create_radar_chart(self) -> go.Figure:
        """创建健康雷达图"""
        data = health_service.get_health_radar_data()
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatterpolar(
            r=data['values'],
            theta=data['categories'],
            fill='toself',
            fillcolor='rgba(59, 130, 246, 0.2)',
            line=dict(color='rgb(59, 130, 246)', width=2),
            name='健康指标'
        ))
        
        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 100],
                    tickfont=dict(size=10)
                ),
                angularaxis=dict(
                    tickfont=dict(size=12)
                )
            ),
            showlegend=False,
            title=dict(
                text="健康雷达图",
                font=dict(size=16, color="#1f2937"),
                x=0.5,
                xanchor='center'
            ),
            height=400,
            margin=dict(l=80, r=80, t=80, b=40),
            paper_bgcolor='white',
            plot_bgcolor='white'
        )
        
        return fig
    
    def create_bar_chart(self) -> go.Figure:
        """创建健康趋势柱状图"""
        data = health_service.get_health_trend_data()
        
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            x=data['dates'],
            y=data['values'],
            marker=dict(
                color=data['values'],
                colorscale='Blues',
                line=dict(color='rgb(59, 130, 246)', width=1)
            ),
            text=data['values'],
            textposition='outside',
            name='综合健康评分'
        ))
        
        fig.update_layout(
            title=dict(
                text="7日健康趋势",
                font=dict(size=16, color="#1f2937"),
                x=0.5,
                xanchor='center'
            ),
            xaxis=dict(
                title="日期",
                showgrid=False,
                tickfont=dict(size=10)
            ),
            yaxis=dict(
                title="评分",
                range=[0, 100],
                showgrid=True,
                gridcolor='rgba(0,0,0,0.05)'
            ),
            height=400,
            margin=dict(l=60, r=40, t=80, b=60),
            paper_bgcolor='white',
            plot_bgcolor='white',
            showlegend=False
        )
        
        return fig
    
    def get_suggestions_html(self) -> str:
        """生成建议面板的 HTML"""
        suggestions = health_service.get_suggestions()
        
        html = '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 20px; margin: 20px 0;">'
        
        for suggestion in suggestions:
            html += f'''
            <div style="background: white; border-radius: 12px; padding: 24px; 
                        box-shadow: 0 2px 8px rgba(0,0,0,0.08); 
                        border: 1px solid #e2e8f0;">
                <h3 style="color: #0f172a; font-size: 17px; font-weight: 700; 
                           margin-bottom: 16px; padding-bottom: 12px; 
                           border-bottom: 2px solid #e2e8f0;">
                    {suggestion['title']}
                </h3>
                <div style="color: #475569; font-size: 14px; line-height: 1.7;">
                    {suggestion['content']}
                </div>
            </div>
            '''
        
        html += '</div>'
        return html
    
    def chat_response(self, message: str, history: List[Dict]) -> Tuple[str, List[Dict]]:
        """
        处理聊天对话 - 流式输出
        Gradio 6.0 格式：history 是字典列表，每个字典包含 'role' 和 'content'
        """
        if not message or not message.strip():
            return "", history
        
        # 验证配置
        if not config.validate_config():
            error_msg = "⚠️ 系统配置不完整，请检查 .env 文件"
            history.append({"role": "user", "content": message})
            history.append({"role": "assistant", "content": error_msg})
            return "", history
        
        # 添加用户消息
        history.append({"role": "user", "content": message})
        # 添加空的助手消息用于流式更新
        history.append({"role": "assistant", "content": ""})
        
        # 调用 Coze 服务获取流式响应
        full_response = ""
        
        try:
            for chunk in coze_service.chat_stream(message, self.conversation_id, self.chat_history):
                full_response += chunk
                # 更新最后一条助手消息
                history[-1]["content"] = full_response
                yield "", history
                
            # 更新会话历史
            self.chat_history.append({"role": "user", "content": message})
            self.chat_history.append({"role": "assistant", "content": full_response})
            
        except Exception as e:
            error_msg = f"❌ 发生错误: {str(e)}"
            history[-1]["content"] = error_msg
            yield "", history
        
        return "", history
    
    def voice_input_handler(self, audio) -> str:
        """
        处理语音输入
        使用火山引擎进行语音识别（ASR）
        """
        if audio is None:
            return "❌ 未检测到音频，请重试"
        
        try:
            # 检查火山引擎服务是否可用
            if volcano_speech_service is None:
                return "❌ 火山引擎服务未配置，请检查 APP ID 和 Access Token"
            
            print(f"[语音输入] 处理音频文件: {audio}")
            
            # 使用火山引擎进行语音识别
            success, result = volcano_speech_service.process_voice_input(audio)
            
            if success:
                print(f"✓ 语音识别成功: {result}")
                return result
            else:
                print(f"❌ 语音识别失败: {result}")
                return result
            
        except Exception as e:
            error_msg = f"❌ 处理语音时发生异常: {str(e)}"
            print(error_msg)
            return error_msg
    
    def text_to_speech_handler(self, text: str) -> Tuple[Optional[int], Optional[str]]:
        """
        处理文本转语音
        使用火山引擎将文本合成为语音
        
        Args:
            text: 要合成的文本
            
        Returns:
            Tuple[int, str]: (采样率, 音频文件路径) 用于 Gradio Audio 组件
        """
        if not text or not text.strip():
            return None, None
        
        try:
            # 检查火山引擎服务是否可用
            if volcano_speech_service is None:
                print("❌ 火山引擎服务未配置")
                return None, None
            
            print(f"[语音合成] 合成文本: {text[:50]}...")
            
            # 生成输出文件路径
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"./temp/output_{timestamp}.wav"
            
            # 使用火山引擎进行文本转语音
            success, audio_bytes = volcano_speech_service.process_text_output(text, output_file)
            
            if success:
                print(f"✓ 语音合成成功: {output_file}")
                return config.AUDIO_SAMPLE_RATE, output_file
            else:
                print(f"❌ 语音合成失败")
                return None, None
            
        except Exception as e:
            error_msg = f"❌ 合成语音时发生异常: {str(e)}"
            print(error_msg)
            return None, None
    
    def refresh_data(self):
        """刷新所有数据"""
        return (
            self.get_alert_banner_html(),
            self.get_metrics_html(),
            self.create_radar_chart(),
            self.create_bar_chart(),
            self.get_suggestions_html()
        )


def create_dashboard():
    """创建健康监测仪表盘界面"""
    
    config.validate_config()
    dashboard = HealthDashboard()
    
    # 自定义 CSS 样式
    custom_css = """
    /* 全局样式 */
    .gradio-container {
        font-family: "Microsoft YaHei", "Segoe UI", sans-serif !important;
    }
    
    /* 标题样式 */
    h1 {
        color: #1e293b !important;
        font-size: 28px !important;
        font-weight: 700 !important;
        margin-bottom: 8px !important;
    }
    
    /* 副标题样式 */
    .markdown-text p {
        color: #64748b !important;
        font-size: 15px !important;
    }
    
    /* 左侧健康数据区域 */
    .health-dashboard {
        background: #f8fafc;
        padding: 20px;
        border-radius: 12px;
        border-right: 2px solid #e2e8f0;
    }
    
    /* 右侧聊天区域 */
    .chat-sidebar {
        background: #ffffff;
        padding: 20px;
        border-radius: 12px;
        height: 100vh;
        position: sticky;
        top: 0;
    }
    
    /* 聊天标题 */
    .chat-title {
        color: #0f172a !important;
        font-size: 20px !important;
        font-weight: 600 !important;
        margin-bottom: 16px !important;
        padding-bottom: 12px !important;
        border-bottom: 2px solid #e2e8f0 !important;
    }
    
    /* 按钮样式优化 */
    .primary-btn {
        background: #3b82f6 !important;
        color: white !important;
        font-weight: 600 !important;
    }
    
    /* 输入框样式 */
    textarea {
        border: 2px solid #e2e8f0 !important;
        border-radius: 8px !important;
        font-size: 15px !important;
        color: #1e293b !important;
    }
    
    textarea:focus {
        border-color: #3b82f6 !important;
    }
    
    /* 图表标题颜色 */
    .plot-container text {
        fill: #1e293b !important;
    }
    """
    
    with gr.Blocks(title=config.DASHBOARD_TITLE) as demo:
        
        # 顶部标题栏
        with gr.Row():
            with gr.Column():
                gr.Markdown(f"# {config.DASHBOARD_TITLE}")
                gr.Markdown("*实时监测健康数据，AI智能分析与建议*")
        
        # 主要内容区域 - 左右布局
        with gr.Row(equal_height=True):
            # ===== 左侧：健康数据仪表盘 =====
            with gr.Column(scale=7, elem_classes="health-dashboard"):
                
                # 刷新按钮
                with gr.Row():
                    refresh_btn = gr.Button("🔄 刷新数据", size="sm", variant="secondary")
                
                # 警报横幅
                alert_banner = gr.HTML(dashboard.get_alert_banner_html())
                
                # 指标卡片
                metrics_display = gr.HTML(dashboard.get_metrics_html())
                
                # 图表区域
                with gr.Row():
                    radar_chart = gr.Plot(
                        dashboard.create_radar_chart(), 
                        label="健康雷达图",
                        show_label=True
                    )
                    bar_chart = gr.Plot(
                        dashboard.create_bar_chart(), 
                        label="7日健康趋势",
                        show_label=True
                    )
                
                # 建议面板
                suggestions_display = gr.HTML(dashboard.get_suggestions_html())
                
                # 使用说明（折叠）
                with gr.Accordion("📋 使用说明", open=False):
                    gr.Markdown("""
                    ### 健康监测功能
                    - **实时指标**：显示步数、心率、血压、血氧、血糖等关键数据
                    - **异常提示**：异常数据用红色高亮显示，需要特别关注
                    - **趋势分析**：通过图表查看健康数据的历史趋势
                    - **智能建议**：AI自动分析并提供个性化健康建议
                    
                    ### 使用提示
                    - 点击"刷新数据"可更新最新的健康指标
                    - 如有异常数据，请及时咨询医生
                    - 右侧可与AI助手对话，获取健康建议
                    """)
            
            # ===== 右侧：AI 聊天助手 =====
            with gr.Column(scale=3, elem_classes="chat-sidebar", min_width=380):
                
                # 聊天标题
                gr.Markdown("### 💬 AI 健康助手", elem_classes="chat-title")
                
                # 聊天框
                chatbot = gr.Chatbot(
                    label="对话窗口",
                    height=500,
                    avatar_images=(None, "🤖"),
                    show_label=False
                )
                
                # 输入区域
                with gr.Row():
                    msg = gr.Textbox(
                        label="",
                        placeholder="💭 输入您的问题，我会帮您分析健康数据...",
                        lines=3,
                        max_lines=5,
                        show_label=False,
                        container=False
                    )
                
                # 按钮行
                with gr.Row():
                    send_btn = gr.Button(
                        "📤 发送", 
                        variant="primary", 
                        scale=3,
                        elem_classes="primary-btn"
                    )
                    clear_btn = gr.Button(
                        "🗑️ 清空", 
                        variant="secondary", 
                        scale=1
                    )
                
                # 语音输入（折叠）
                with gr.Accordion("🎤 语音输入", open=False):
                    audio_input = gr.Audio(
                        sources=["microphone"],
                        type="filepath",
                        label="点击录音",
                        show_label=False
                    )
                
                # 提示信息
                gr.Markdown("""
                <div style="background: #f1f5f9; padding: 12px; border-radius: 8px; margin-top: 12px; font-size: 13px; color: #64748b;">
                <strong>💡 提示：</strong>您可以询问：<br/>
                • "我的心率为什么这么高？"<br/>
                • "血压正常吗？需要注意什么？"<br/>
                • "今天的健康状况怎么样？"
                </div>
                """)
        
        # 事件绑定
        refresh_btn.click(
            dashboard.refresh_data,
            outputs=[alert_banner, metrics_display, radar_chart, bar_chart, suggestions_display]
        )
        
        msg.submit(
            dashboard.chat_response,
            inputs=[msg, chatbot],
            outputs=[msg, chatbot]
        )
        
        send_btn.click(
            dashboard.chat_response,
            inputs=[msg, chatbot],
            outputs=[msg, chatbot]
        )
        
        audio_input.stop_recording(
            dashboard.voice_input_handler,
            inputs=[audio_input],
            outputs=[msg]
        )
        
        clear_btn.click(
            lambda: ("", []),
            outputs=[msg, chatbot]
        )
    
    return demo


if __name__ == "__main__":
    # 创建并启动应用
    demo = create_dashboard()
    demo.launch(
        server_name="127.0.0.1",  # 本地访问
        server_port=config.GRADIO_SERVER_PORT,
        share=config.GRADIO_SHARE,
        show_error=True
    )

