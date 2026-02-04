"""
健康数据服务模块
Health Data Service Module - 处理健康监测数据和 Agent API 集成
"""
import random
from datetime import datetime, timedelta
from typing import Dict, List
import config


class HealthService:
    """健康数据服务类"""
    
    def __init__(self):
        self.current_metrics = self._generate_mock_metrics()
        self.alerts = self._generate_mock_alerts()
        
    def _generate_mock_metrics(self) -> List[Dict]:
        """生成模拟健康指标数据"""
        return [
            {
                'title': '步数',
                'subtitle': '今日步数',
                'value': random.randint(5000, 12000),
                'unit': '步',
                'status': 'normal',
                'icon': 'steps',
                'decimals': 0,
            },
            {
                'title': '心率',
                'subtitle': '当前心率',
                'value': random.randint(120, 140),  # 异常高值
                'unit': '次/分',
                'status': 'abnormal',
                'icon': 'heart',
                'decimals': 0,
            },
            {
                'title': '血压',
                'subtitle': '血压值',
                'value': random.randint(11080, 13090),
                'unit': 'mmHg',
                'status': 'normal',
                'icon': 'bp',
                'decimals': 0,
            },
            {
                'title': '血氧',
                'subtitle': '饱和度',
                'value': random.randint(95, 99),
                'unit': '%',
                'status': 'normal',
                'icon': 'oxygen',
                'decimals': 0,
            },
            {
                'title': '血糖',
                'subtitle': '血糖值',
                'value': round(random.uniform(5.0, 6.5), 1),
                'unit': 'mmol/L',
                'status': 'normal',
                'icon': 'sugar',
                'decimals': 1,
            },
        ]
    
    def _generate_mock_alerts(self) -> List[Dict]:
        """生成模拟警报"""
        return [
            {
                'type': 'need_detection',
                'message': '该买助听器电池啦！',
                'severity': 'info'
            }
        ]
    
    def get_current_metrics(self) -> List[Dict]:
        """
        获取当前健康指标
        可以接入真实的健康设备 API 或数据库
        """
        return self.current_metrics
    
    def get_current_alert(self) -> Dict:
        """获取当前警报"""
        return self.alerts[0] if self.alerts else None
    
    def get_health_radar_data(self) -> Dict:
        """
        获取健康雷达图数据
        """
        return {
            'categories': ['心血管', '血糖', '血氧', '运动', '睡眠', '营养'],
            'values': [
                random.randint(60, 95),  # 心血管
                random.randint(75, 95),  # 血糖
                random.randint(85, 98),  # 血氧
                random.randint(70, 90),  # 运动
                random.randint(65, 85),  # 睡眠
                random.randint(70, 90),  # 营养
            ]
        }
    
    def get_health_trend_data(self) -> Dict:
        """
        获取7日健康趋势数据
        """
        dates = []
        values = []
        
        for i in range(7):
            date = datetime.now() - timedelta(days=6-i)
            dates.append(date.strftime('%m/%d'))
            values.append(random.randint(75, 95))
        
        return {
            'dates': dates,
            'values': values
        }
    
    def get_suggestions(self) -> List[Dict]:
        """
        获取健康建议
        可以接入 Coze Agent 进行智能分析
        """
        return [
            {
                'title': '行动与沟通建议',
                'content': '''
                <div style="margin-bottom: 12px;">
                    <p style="color: #6b7280; font-size: 12px; margin-bottom: 4px;">关心提醒</p>
                    <p>提醒随餐性食物，建议与其他食物间隔2小时食用，避免肠胃不适。</p>
                </div>
                <div>
                    <p style="color: #6b7280; font-size: 12px; margin-bottom: 4px;">互动建议</p>
                    <p>下次可询问"您的马卡龙做成功了吗？"、"最近还和楼下小张一起打麻将吗？"</p>
                </div>
                '''
            },
            {
                'title': '健康风险干预建议',
                'content': '''
                <div style="margin-bottom: 12px;">
                    <p>鉴于本次心率升高有明确的运动诱因，且您自述无不适症状，目前风险较低。</p>
                </div>
                <div style="margin-bottom: 12px;">
                    <p style="color: #1f2937; font-weight: 600; margin-bottom: 4px;">1. 日常监控</p>
                    <p>运动时及运动后心率升高属正常生理现象，无需过度焦虑。建议在运动结束后休息10-15分钟再测量静息心率，以观察恢复情况。</p>
                </div>
                <div>
                    <p style="color: #1f2937; font-weight: 600; margin-bottom: 4px;">2. 观察重点</p>
                    <p>请关注在非运动、情绪平稳状态下的静息心率。如果静息心率持续高于100次/分，或运动后出现心慌、胸闷、头晕等不适，建议及时就医检查。</p>
                </div>
                '''
            }
        ]
    
    def update_metrics_from_device(self, device_data: Dict):
        """
        从外部健康设备更新指标数据
        
        Args:
            device_data: 设备数据字典，例如：
                {
                    'heart_rate': 130,
                    'blood_pressure': '120/80',
                    'blood_oxygen': 98,
                    'blood_sugar': 5.8,
                    'steps': 8600
                }
        """
        # TODO: 实现从真实设备API获取数据的逻辑
        # 这里可以接入各种健康设备的API
        pass
    
    def analyze_with_agent(self, metrics: Dict) -> Dict:
        """
        使用 Agent API 分析健康数据
        
        Args:
            metrics: 健康指标数据
            
        Returns:
            分析结果和建议
        """
        # TODO: 调用 Coze Agent 进行智能健康分析
        # 可以将健康数据作为上下文发送给 Agent
        pass
    
    def get_chat_context(self) -> str:
        """
        获取当前健康数据作为聊天上下文
        用于 Agent 对话时提供背景信息
        """
        metrics = self.get_current_metrics()
        context = "当前健康数据：\n"
        
        for metric in metrics:
            status_text = "异常" if metric['status'] == 'abnormal' else "正常"
            value_display = f"{metric['value']:.{metric['decimals']}f}" if metric['decimals'] > 0 else f"{metric['value']}"
            context += f"- {metric['title']}: {value_display}{metric['unit']} ({status_text})\n"
        
        return context


# 创建全局服务实例
health_service = HealthService()
