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
import re

import random
import config
from coze_service import coze_service
from health_service import health_service
# from volcano_speech_service import volcano_speech_service

from health_API import health_agent
# from chat_API import chat_agent

from cozepy import Message

class HealthDashboard:
    """健康监测仪表盘应用类"""
    
    def __init__(self):
        self.conversation_id = None
        self.chat_history = []
        self.is_recording = False
        self.current_agent_index = 0  # 当前agent索引（0表示第一个，1表示第二个）
        self.last_suggestions_html = None  # 存储上一次的建议面板内容
        # 初始化时使用第一个 bot_id
        coze_service.switch_bot(config.COZE_BOT_ID[0])
    
    def switch_agent(self, agent_index: int = None):
        """
        切换 agent
        
        Args:
            agent_index: agent索引（0或1）；如果为None，在两个agent间切换
        """
        if agent_index is None:
            # 在两个 agent 间切换
            self.current_agent_index = 1 - self.current_agent_index
        else:
            self.current_agent_index = agent_index
        
        # 获取对应的 bot_id
        if self.current_agent_index < len(config.COZE_BOT_ID):
            new_bot_id = config.COZE_BOT_ID[self.current_agent_index]
            coze_service.switch_bot(new_bot_id)
            print(f"✅ 已切换到 Agent {self.current_agent_index + 1} (Bot ID: {new_bot_id})")
        
        # 清空聊天历史，但保留建议面板内容
        self.chat_history = []
    def clear_and_switch_agent(self):
        """清空聊天并切换 agent：第一个bot切换到第二个，第二个bot保持不变"""
        # 只有在第一个 bot 时才切换到第二个 bot
        if self.current_agent_index == 0:
            self.switch_agent(1)  # 切换到第二个 bot
        # 如果已经是第二个 bot，则保持不变，只清空聊天历史
        self.chat_history = []
        return "", []
        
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
    
    # def get_alert_banner_html(self) -> str:
    #     """生成警报横幅的 HTML"""
    #     alert = health_service.get_current_alert()
    #     if not alert:
    #         return ""
        
    #     return f'''
    #     <div style="background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%); 
    #                 border-radius: 12px; padding: 20px; margin: 16px 0; 
    #                 display: flex; justify-content: space-between; align-items: center; 
    #                 flex-wrap: wrap; gap: 16px; box-shadow: 0 4px 6px rgba(59, 130, 246, 0.15);">
    #         <div>
    #             <span style="background: rgba(255,255,255,0.25); color: white; padding: 4px 12px; 
    #                          border-radius: 20px; font-size: 11px; font-weight: 700; 
    #                          text-transform: uppercase; letter-spacing: 0.5px;">智能需求检测</span>
    #             <h2 style="color: white; font-size: 22px; font-weight: 700; margin-top: 10px; margin-bottom: 0;">
    #                 {alert['message']}
    #             </h2>
    #         </div>
    #         <button style="background: white; color: #2563eb; padding: 10px 20px; 
    #                       border-radius: 8px; font-weight: 600; border: none; 
    #                       cursor: pointer; font-size: 14px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    #                       transition: all 0.2s;">
    #             ✓ 标记处理
    #         </button>
    #     </div>
    #     '''
    
    def create_radar_chart(self) -> go.Figure:
        """创建健康雷达图"""
        data = health_service.get_health_radar_data()
        
        fig = go.Figure()
        
        # 为了确保闭合连接，添加第一个点到末尾
        values_closed = data['values'] + [data['values'][0]]
        categories_closed = data['categories'] + [data['categories'][0]]
        
        # 添加标签位置的透明点用于显示hover信息（必须先添加，这样才在底层）
        fig.add_trace(go.Scatterpolar(
            r=[115, 115, 115, 115],  # 放在外围标签文字位置
            theta=data['categories'],
            mode='markers',
            marker=dict(size=50, color='rgba(0,0,0,0)', opacity=0),  # 完全透明且较大
            hovertext=data['hover_texts'],
            hoverinfo='text',
            hoverlabel=dict(
                bgcolor='white',
                bordercolor='#e2e8f0',
                font=dict(size=12, color='#1f2937', family='Arial')
            ),
            showlegend=False,
            name=''
        ))
        
        # 主雷达图 - 不显示hover
        fig.add_trace(go.Scatterpolar(
            r=values_closed,
            theta=categories_closed,
            fill='toself',
            fillcolor='rgba(59, 130, 246, 0.2)',
            line=dict(color='rgb(59, 130, 246)', width=2),
            mode='lines+markers+text',
            marker=dict(size=8, color='rgb(59, 130, 246)'),
            text=[f'{v}%' for v in values_closed],
            textposition='top center',
            textfont=dict(size=14, color='#1f2937', family='Arial Black'),
            hoverinfo='skip',
            name='健康指标'
        ))
        
        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 120],  # 扩大范围以包含hover点
                    showticklabels=False  # 隐藏刻度标签数字
                ),
                angularaxis=dict(
                    tickfont=dict(size=12, family='Arial')
                )
            ),
            showlegend=False,
            title=dict(
                text="HEIS（昨日）",
                font=dict(size=20, color="#1f2937", family='Arial Black'),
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
                color='red',
                # colorscale='red',
                line=dict(color='rgb(220, 38, 103)', width=1)
            ),
            text=data['values'],
            textposition='outside',
            name='综合健康评分'
        ))
        
        fig.update_layout(
            title=dict(
                text="身体指标异常次数(今日)",
                font=dict(size=16, color="#1f2937"),
                x=0.5,
                xanchor='center'
            ),
            xaxis=dict(
                title="",
                showgrid=False,
                tickfont=dict(size=10)
            ),
            yaxis=dict(
                title="次数",
                range=[0, 10],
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
        
        for idx, suggestion in enumerate(suggestions):
            # 如果是"行动与沟通建议"面板（第一个），添加额外内容
            if idx == 0 and suggestion['title'] == '行动与沟通建议':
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
                        <div style="margin-top: 20px; padding-top: 16px; border-top: 1px dashed #e2e8f0;">
                            <p style="margin-bottom: 12px; color: #000000;"><strong style="color: #0f172a;">关心提醒：</strong>对话中提及降压药存量紧张，应尽快协助补充药品，并提醒按时服药、监测血压。</p>
                            <p style="margin-bottom: 0; color: #000000;"><strong style="color: #0f172a;">互动建议：</strong>用户表现出对财经、天气及烹饪信息的广泛兴趣，下次对话可主动分享相关资讯，如 "今天黄金价格如何？" 或 "最近降温，您尝试做那道红烧鱼了吗？"。</p>
                        </div>
                    </div>
                </div>
                '''
            else:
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
    
    def format_response_as_suggestions(self, response: str, preserve_previous: bool = False) -> str:
        """
        将 AI 输出格式化为建议面板 HTML
        自动分点呈现内容，放入现有的两个面板结构中
        
        根据当前 agent 判断填充哪个面板：
        - Agent 1 (索引0)：填充"健康风险干预建议"面板，"行动与沟通建议"为空
        - Agent 2 (索引1)：填充"行动与沟通建议"面板，"健康风险干预建议"为空
        
        支持多种分割方式：
        - 数字编号（1. 2. 3.）
        - 破折号（- ）
        - 换行符（\n）
        - 中文句号、感叹号等
        
        Args:
            response: AI 模型的输出文本
            preserve_previous: 是否保留之前的建议内容（用于Agent 2）
            
        Returns:
            格式化后的 HTML（包含两个面板）
        """
        import re
        
        html = '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 20px; margin: 20px 0;">'
        

        # 智能分割：识别和提取所有类型的列表项
        paragraphs = []
        
        # 1. 先提取所有 "- " 开头的列表项
        dash_items = re.findall(r'-\s+([^\n-]+)', response)
        
        # 2. 提取所有 "数字. " 开头的列表项
        numbered_items = re.findall(r'\d+\.\s+([^\n]+)', response)
        
        # 如果有破折号列表项，优先使用
        if dash_items:
            paragraphs = [item.strip() for item in dash_items if item.strip()]
        # 否则如果有编号列表项，使用编号列表
        elif numbered_items:
            paragraphs = [item.strip() for item in numbered_items if item.strip()]
        else:
            # 降级方案：按双换行、单换行、句号分割
            if '\n\n' in response:
                paragraphs = response.split('\n\n')
            elif '\n' in response:
                paragraphs = response.split('\n')
            else:
                # 按中文句号、句号、感叹号分割
                paragraphs = re.split(r'[。！?？]', response)
        
        # 清理空段落
        paragraphs = [p.strip() for p in paragraphs if p.strip()]
        
        # 生成格式化的建议内容 HTML
        suggestions_html = ""
        point_num = 1
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # 移除可能残留的 "- " 前缀
            para = re.sub(r'^-\s+', '', para)
            
            # 检查是否以数字开头（如"1."、"2."等）
            if para and para[0].isdigit() and '.' in para[:3]:
                # 已经是分点格式，保持原样
                suggestions_html += f'<div style="margin-bottom: 12px;"><p style="color: #1f2937; font-weight: 600; margin-bottom: 4px;">{para}</p></div>'
            else:
                # 自动添加分点
                suggestions_html += f'<div style="margin-bottom: 12px;"><p style="color: #1f2937; font-weight: 600; margin-bottom: 4px;">{point_num}. {para}</p></div>'
                point_num += 1
        
        # 根据当前 agent 决定哪个面板显示建议
        if self.current_agent_index == 1:
            # Agent 2：填充"行动与沟通建议"面板
            # 如果需要保留之前的内容，则追加
            if preserve_previous and self.last_suggestions_html and '行动与沟通建议' in self.last_suggestions_html:
                # 提取之前"行动与沟通建议"面板中的内容
                import re as regex
                prev_match = regex.search(r'行动与沟通建议</h3>\s*<div[^>]*>([^<]*(?:<[^>]*>[^<]*)*)</div>\s*</div>', self.last_suggestions_html)
                if prev_match:
                    prev_content = prev_match.group(1)
                    combined_suggestions = prev_content + suggestions_html
                else:
                    combined_suggestions = suggestions_html
            else:
                combined_suggestions = suggestions_html
            
            html += f'''
            <div style="background: white; border-radius: 12px; padding: 24px; 
                        box-shadow: 0 2px 8px rgba(0,0,0,0.08); 
                        border: 1px solid #e2e8f0;">
                <h3 style="color: #0f172a; font-size: 17px; font-weight: 700; 
                           margin-bottom: 16px; padding-bottom: 12px; 
                           border-bottom: 2px solid #e2e8f0;">
                    行动与沟通建议
                </h3>
                <div style="color: #475569; font-size: 14px; line-height: 1.8;">
                    {combined_suggestions}
                    <div style="margin-top: 20px; padding-top: 16px; border-top: 1px dashed #e2e8f0;">
                        <p style="margin-bottom: 12px; color: #000000;"><strong style="color: #0f172a;">关心提醒：</strong>对话中提及降压药存量紧张，应尽快协助补充药品，并提醒按时服药、监测血压。</p>
                        <p style="margin-bottom: 0; color: #000000;"><strong style="color: #0f172a;">互动建议：</strong>用户表现出对财经、天气及烹饪信息的广泛兴趣，下次对话可主动分享相关资讯，如 "今天黄金价格如何？" 或 "最近降温，您尝试做那道红烧鱼了吗？"。</p>
                    </div>
                </div>
            </div>
            '''
            
            # 第二个面板：健康风险干预建议（为空）
            html += '''
            <div style="background: white; border-radius: 12px; padding: 24px; 
                        box-shadow: 0 2px 8px rgba(0,0,0,0.08); 
                        border: 1px solid #e2e8f0;">
                <h3 style="color: #0f172a; font-size: 17px; font-weight: 700; 
                           margin-bottom: 16px; padding-bottom: 12px; 
                           border-bottom: 2px solid #e2e8f0;">
                    健康风险干预建议
                </h3>
                <div style="color: #475569; font-size: 14px; line-height: 1.8; min-height: 60px;">
                </div>
            </div>
            '''
        else:
            # Agent 1：填充"健康风险干预建议"面板（原来的行为）
            html += '''
            <div style="background: white; border-radius: 12px; padding: 24px; 
                        box-shadow: 0 2px 8px rgba(0,0,0,0.08); 
                        border: 1px solid #e2e8f0;">
                <h3 style="color: #0f172a; font-size: 17px; font-weight: 700; 
                           margin-bottom: 16px; padding-bottom: 12px; 
                           border-bottom: 2px solid #e2e8f0;">
                    行动与沟通建议
                </h3>
                <div style="color: #475569; font-size: 14px; line-height: 1.8; min-height: 60px;">
                </div>
            </div>
            '''
            
            html += f'''
            <div style="background: white; border-radius: 12px; padding: 24px; 
                        box-shadow: 0 2px 8px rgba(0,0,0,0.08); 
                        border: 1px solid #e2e8f0;">
                <h3 style="color: #0f172a; font-size: 17px; font-weight: 700; 
                           margin-bottom: 16px; padding-bottom: 12px; 
                           border-bottom: 2px solid #e2e8f0;">
                    健康风险干预建议
                </h3>
                <div style="color: #475569; font-size: 14px; line-height: 1.8;">
                    {suggestions_html}
                </div>
            </div>
            '''
        
        html += '</div>'
        self.last_suggestions_html = html  # 保存当前的建议面板内容
        return html
    
    def chat_response(self, message: str, history: List[Dict]) :
        """
        处理聊天对话 - 流式输出
        Gradio 6.0 格式：history 是字典列表，每个字典包含 'role' 和 'content'
        
        当消息包含'建议'时，同时更新建议面板
        """
        if not message or not message.strip():
            return "", history, self.get_suggestions_html()
        
        # 验证配置
        if not config.validate_config():
            error_msg = "⚠️ 系统配置不完整，请检查 .env 文件"
            history.append({"role": "user", "content": message})
            history.append({"role": "assistant", "content": error_msg})
            return "", history, self.get_suggestions_html()
        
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
                
                # 如果消息包含'建议'，同时更新建议面板
                if '总结' in message:
                    print('-------------------------------------------------------------------------')
                    if '健康风险干预建议：' in full_response:
                        print(len(re.split('健康风险干预建议：', full_response)))
                        suggstions = re.split('健康风险干预建议：', full_response)[1]
                        # 如果是第二个 bot，保留之前的建议内容；第一个 bot 则不保留
                        preserve = (self.current_agent_index == 1)
                        suggestions_panel = self.format_response_as_suggestions(suggstions, preserve_previous=preserve)

                        yield "", history, suggestions_panel
                else:
                    yield "", history, self.get_suggestions_html()
                
            # 更新会话历史
            self.chat_history.append({"role": "user", "content": message})
            self.chat_history.append({"role": "assistant", "content": full_response})
            
        except Exception as e:
            error_msg = f"❌ 发生错误: {str(e)}"
            history[-1]["content"] = error_msg
            yield "", history, self.get_suggestions_html()
        
        return "", history, self.get_suggestions_html()
    
    # def voice_input_handler(self, audio) -> str:
    #     """
    #     处理语音输入
    #     使用火山引擎进行语音识别（ASR）
    #     """
    #     if audio is None:
    #         return "❌ 未检测到音频，请重试"
        
    #     try:
    #         # 检查火山引擎服务是否可用
    #         if volcano_speech_service is None:
    #             return "❌ 火山引擎服务未配置，请检查 APP ID 和 Access Token"
            
    #         print(f"[语音输入] 处理音频文件: {audio}")
            
    #         # 使用火山引擎进行语音识别
    #         success, result = volcano_speech_service.process_voice_input(audio)
            
    #         if success:
    #             print(f"✓ 语音识别成功: {result}")
    #             return result
    #         else:
    #             print(f"❌ 语音识别失败: {result}")
    #             return result
            
    #     except Exception as e:
    #         error_msg = f"❌ 处理语音时发生异常: {str(e)}"
    #         print(error_msg)
    #         return error_msg
    
    # def text_to_speech_handler(self, text: str) -> Tuple[Optional[int], Optional[str]]:
    #     """
    #     处理文本转语音
    #     使用火山引擎将文本合成为语音
        
    #     Args:
    #         text: 要合成的文本
            
    #     Returns:
    #         Tuple[int, str]: (采样率, 音频文件路径) 用于 Gradio Audio 组件
    #     """
    #     if not text or not text.strip():
    #         return None, None
        
    #     try:
    #         # 检查火山引擎服务是否可用
    #         if volcano_speech_service is None:
    #             print("❌ 火山引擎服务未配置")
    #             return None, None
            
    #         print(f"[语音合成] 合成文本: {text[:50]}...")
            
    #         # 生成输出文件路径
    #         timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    #         output_file = f"./temp/output_{timestamp}.wav"
            
    #         # 使用火山引擎进行文本转语音
    #         success, audio_bytes = volcano_speech_service.process_text_output(text, output_file)
            
    #         if success:
    #             print(f"✓ 语音合成成功: {output_file}")
    #             return config.AUDIO_SAMPLE_RATE, output_file
    #         else:
    #             print(f"❌ 语音合成失败")
    #             return None, None
            
    #     except Exception as e:
    #         error_msg = f"❌ 合成语音时发生异常: {str(e)}"
    #         print(error_msg)
    #         return None, None
    
    def on_msg_change(self, message: str) -> str:
        """
        监听输入框变化，如果包含'建议'字样则更新建议面板
        
        Args:
            message: 用户输入的消息
            
        Returns:
            更新后的建议面板 HTML
        """
        if message and '总结' in message:
            # 如果输入包含'建议'，生成基于用户输入的动态建议
            html = '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 20px; margin: 20px 0;">'
            
            # 根据输入内容生成特定的建议
            dynamic_suggestions = [
                {
                    'title': '🎯 针对您的建议',
                    'content': f'您询问了关于"{message}"的建议。根据当前的健康数据，我们已为您分析了最相关的健康干预措施。'
                },
                {
                    'title': '📊 数据指标分析',
                    'content': '系统正在基于您的最新健康数据进行实时分析，生成个性化的健康建议。'
                }
            ]
            
            for suggestion in dynamic_suggestions:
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
        else:
            # 否则返回默认建议面板
            return self.get_suggestions_html()
    
    def refresh_data(self):
        """刷新所有数据，并强制使用第一个 bot_id"""
        # 强制切换到第一个 agent
        self.switch_agent(0)
        
        health_service.random_num = random.randint(0,9)
        # 刷新健康指标
        health_service.refresh_metrics()
        # 生成新的输入框初始值
        new_msg_value = f'''以下是我的健康数据：{health_agent._excel_to_natural_language("health_data.xlsx")[health_service.random_num]},请帮我分析'''
        return (
            # self.get_alert_banner_html(),
            self.get_metrics_html(),
            self.create_radar_chart(),
            self.create_bar_chart(),
            self.get_suggestions_html(),
            new_msg_value,  # 返回新的输入框值
        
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

    /* 刷新按钮样式 */
    .my-right-aligned-button {
    /* --- 宽度控制 --- */
    /* 1. 设置一个固定的宽度，例如你之前看到的 820px */
    /* width: 820px !important; */ 
    
    /* 或者，你可以设置一个你期望的固定宽度，例如 200px */
    width: 200px !important; 

    /* 2. 确保按钮不会被压缩（在 Row 空间不足时） */
    flex-shrink: 0 !important; 

    /* 3. 将按钮推到右侧 --- 关键点 --- */
    margin-left: auto !important; 

    /* 确保按钮本身是 Flex 项目，即使在 Row 里，以使 margin-left auto 生效 */
    display: inline-flex; /* 继承自 .svelte-xzq5jh 的基础样式 */
    justify-content: center;
    align-items: center;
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
                    refresh_btn = gr.Button("🔄 刷新数据", size="sm", variant="secondary", elem_classes="my-right-aligned-button",scale=0)
                
                # 警报横幅
                # alert_banner = gr.HTML(dashboard.get_alert_banner_html())
                
                # 指标卡片
                metrics_display = gr.HTML(dashboard.get_metrics_html())
                
                # 图表区域
                with gr.Row():
                    radar_chart = gr.Plot(
                        dashboard.create_radar_chart(), 
                        label="HEIS（昨日）",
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
                
                prompt_text = health_agent._load_complex_prompt("health_prompt")

                # 打印类型和值，确认是否是字符串
                print(f"Prompt text: {prompt_text}")
                print(f"Type of prompt text: {type(prompt_text)}")
                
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
                        container=False,
                        value=f'''以下是我的健康数据：{health_agent._excel_to_natural_language("health_data.xlsx")[health_service.random_num]},请帮我分析'''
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
        #     outputs=[alert_banner, metrics_display, radar_chart, bar_chart, suggestions_display, msg, chatbot]
            outputs=[metrics_display, radar_chart, bar_chart, suggestions_display, msg]
        )
        
        # 监听输入框变化
        msg.change(
            dashboard.on_msg_change,
            inputs=[msg],
            outputs=[suggestions_display]
        )
        
        msg.submit(
            dashboard.chat_response,
            inputs=[msg, chatbot],
            outputs=[msg, chatbot, suggestions_display]
        )
        
        send_btn.click(
            dashboard.chat_response,
            inputs=[msg, chatbot],
            outputs=[msg, chatbot, suggestions_display]
        )
        
        # audio_input.stop_recording(
        #     dashboard.voice_input_handler,
        #     inputs=[audio_input],
        #     outputs=[msg]
        # )
        
        clear_btn.click(
            dashboard.clear_and_switch_agent,
            outputs=[msg, chatbot]
        )
    
    return demo


if __name__ == "__main__":
    # 创建并启动应用
    demo = create_dashboard()
    try:
        demo.launch(
            server_name="127.0.0.1",  # 本地访问
            server_port=config.GRADIO_SERVER_PORT,
            share=config.GRADIO_SHARE,
            show_error=True,
            inbrowser=False,  # 不自动打开浏览器
            quiet=False  # 显示日志信息
        )
    except Exception as e:
        # 捕获启动检查错误，但服务器实际已启动
        if "startup-events" in str(e) and "502" in str(e):
            print("\n⚠️  Gradio 启动检查失败，但服务器已成功运行！")
            print(f"✅ 请访问: http://127.0.0.1:{config.GRADIO_SERVER_PORT}")
            print("   按 Ctrl+C 停止服务器\n")
            # 保持程序运行
            import time
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n👋 服务器已停止")
        else:
            raise

