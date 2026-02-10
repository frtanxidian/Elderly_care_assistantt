"""
健康数据服务模块
Health Data Service Module - 处理健康监测数据和 Agent API 集成
"""
import random
from datetime import datetime, timedelta
from typing import Dict, List
import config
import pandas as pd


class HealthService:
    """健康数据服务类"""
    
    def __init__(self, random_num):
        self.random_num = random_num
        self.normal_times = {'heart_rate':0, 'oxygen':0, 'blood_pressure':0, 'sugar':0, 'steps':'normal'}
        self.current_metrics = self._generate_mock_metrics()
        self.alerts = self._generate_mock_alerts()
       
        

    def _acquire_data(self, file_path):
        df = pd.read_excel(file_path, header=1)
        all_reports = []

        for _, row in df.iterrows():
            heart_rate = row.get('心率 (次/分)', '未知')
            oxygen = row.get('血氧饱和度 (%)', '未知')
            blood_pressure = row.get('血压 (收缩压/舒张压 mmHg)', '未知')
            sugar = row.get('血糖 (mmol/L)', '未知')
            steps = row.get('步数', '未知')

            # 构造自然语言字符串
            report = {'heart_rate':heart_rate, 'oxygen':oxygen, 'blood_pressure':blood_pressure, 'sugar':sugar, 'steps':steps}
            all_reports.append(report)

        return all_reports
    
    def _condition_whether_normal(self, conditions, whether_normal):
        if conditions['heart_rate'] > 100 or conditions['heart_rate'] < 60:
            whether_normal['heart_rate'] = 1
        else:
            whether_normal['heart_rate'] = 0

        if conditions['oxygen'] > 100 or conditions['oxygen'] < 95:
            whether_normal['oxygen'] = 1
        else:
            whether_normal['oxygen'] = 0

        systolic_blood_pressure = int(conditions['blood_pressure'].split('/')[0])
        diastolic_blood_pressure = int(conditions['blood_pressure'].split('/')[1])

        if systolic_blood_pressure < 90 or systolic_blood_pressure > 130 or diastolic_blood_pressure < 60 or diastolic_blood_pressure > 90:
            whether_normal['blood_pressure'] = 1
        else:
            whether_normal['blood_pressure'] = 0

        if conditions['sugar'] > 6.1 or conditions['sugar'] < 3.9:
            whether_normal['sugar'] = 1
        else:
            whether_normal['sugar'] = 0

        
        return whether_normal

        

        
        
    def _generate_mock_metrics(self) -> List[Dict]:
        """生成模拟健康指标数据"""
        conditions = self._acquire_data('health_data.xlsx')[self.random_num]
        whether_normal = {'heart_rate':'', 'oxygen':'', 'blood_pressure':'', 'sugar':'', 'steps':'normal'}
        whether_normal = self._condition_whether_normal(conditions, whether_normal)
        for condition in whether_normal:
            if condition == 'steps':
                continue
            else:
                self.normal_times[condition] = self.normal_times.get(condition, 0) + whether_normal[condition]
        return [
            {
                'title': '步数',
                'subtitle': '今日步数',
                'value': conditions['steps'],
                'unit': '步',
                'status': whether_normal['steps'],
                'icon': 'steps',
                'decimals': 0,
            },
            {
                'title': '心率',
                'subtitle': '当前心率',
                'value': conditions['heart_rate'],  
                'unit': '次/分',
                'status': 'abnormal' if whether_normal['heart_rate'] else 'normal',
                'icon': 'heart',
                'decimals': 0,
            },
            {
                'title': '血压',
                'subtitle': '血压值',
                'value': conditions['blood_pressure'],
                'unit': 'mmHg',
                'status': 'abnormal' if whether_normal['blood_pressure'] else 'normal',
                'icon': 'bp',
                'decimals': 0,
            },
            {
                'title': '血氧',
                'subtitle': '饱和度',
                'value': conditions['oxygen'],
                'unit': '%',
                'status': 'abnormal' if whether_normal['oxygen'] else 'normal',
                'icon': 'oxygen',
                'decimals': 0,
            },
            {
                'title': '血糖',
                'subtitle': '血糖值',
                'value': conditions['sugar'],
                'unit': 'mmol/L',
                'status': 'abnormal' if whether_normal['sugar'] else 'normal',
                'icon': 'sugar',
                'decimals': 1,
            },
        ]
    
    def _generate_mock_alerts(self) -> List[Dict]:
        """生成模拟警报"""
        return [
            {
                'type': 'need_detection',
                'message': '暂无需求！',
                'severity': 'info'
            }
        ]
    
    def get_current_metrics(self) -> List[Dict]:
        """
        获取当前健康指标
        可以接入真实的健康设备 API 或数据库
        """
        return self._generate_mock_metrics()
    
    def get_current_alert(self) -> Dict:
        """获取当前警报"""
        return self.alerts[0] if self.alerts else None
    
    def get_health_radar_score(self, conditions):
        score = {'oxygen': 0, 'blood_pressure': 0, 'sugar': 0, 'steps': 0}
        if conditions['oxygen']  >= 98:
            score['oxygen']  = 100
        elif conditions['oxygen']  >= 95:
            score['oxygen']  = round(60 + (conditions['oxygen'] - 95) * 40 / 3) # 95-98分给 95-99分
        else:
            score['oxygen'] = round(max(0, conditions['oxygen'] * 60 / 95)) # 95以下线性衰减

        systolic_blood_pressure = int(conditions['blood_pressure'].split('/')[0])
        diastolic_blood_pressure = int(conditions['blood_pressure'].split('/')[1])

        score_sys = max(0, 100 - abs(systolic_blood_pressure - 110) * 1.5)
        score_dia = max(0, 100 - abs(diastolic_blood_pressure - 75) * 2)

        score['blood_pressure'] = int(score_sys * 0.5 + score_dia * 0.5)

        score['sugar'] = round(max(0, 100 - abs(conditions['sugar'] - 5) * 30 / 1.1))

        if conditions['steps'] > 2000:
            score['steps'] = 100
        
        else:
            score['steps'] = conditions['steps'] / 20
        print(score)
        return score

        
    
    def get_health_radar_data(self) -> Dict:
        """
        获取健康雷达图数据
        """
        # 固定数据展示昨日情况
        return {
            'categories': ['Health', 'Social', 'Information', 'Emotion'],
            'values': [17, 17, 67, 0],  # Health: 17%, Social: 17%, Information: 67%, Emotion: 0%
            'hover_texts': [
                '''<b>健康关注度</b><br>提及比例：（1/6，17%）<br>主要议题：提及 "降压药" 药物存量问题（1 次）。''',
                '''<b>社交互动与需求</b><br>提及比例：（1/6，17%）<br>高频互动行为：无。<br>潜在需求：需要购买药品（需求：降压药存量不足，仅剩两天用量）。''',
                '''<b>信息与兴趣偏好</b><br>提及比例：（4/6，67%）<br>新闻关注领域：询问 "今日财经新闻"（1 次）；关注 "黄金" 市场动态及投资建议（1 次）。<br>生活知识兴趣：询问 "杭州天气"（1 次）；询问 "红烧鱼怎么做" 烹饪方法（1 次）。''',
                '''<b>情绪状态分析</b><br>提及比例：（0/6，0%）<br>情感归因：<br>正向情绪：无。<br>负向情绪：无。'''
            ]
        }
    
    def get_health_trend_data(self) -> Dict:
        """
        获取7日健康趋势数据
        """
        data = ['心率', '血压', '血氧', '血糖']
        conditions = self._acquire_data('health_data.xlsx')[self.random_num]
        whether_normal = {'heart_rate':'', 'oxygen':'', 'blood_pressure':'', 'sugar':'', 'steps':'normal'}
        whether_normal = self._condition_whether_normal(conditions, whether_normal)
        values = [self.normal_times['heart_rate'], self.normal_times['blood_pressure'], self.normal_times['oxygen'], self.normal_times['sugar']]
        
        return {
            'dates': data,
            'values': [item / 2 for item in values]
        }
    
    def get_suggestions(self) -> List[Dict]:
        """
        获取健康建议
        可以接入 Coze Agent 进行智能分析
        初始状态为空，通过 AI 分析后由 app_dashboard 填充
        """
        return [
            {
                'title': '行动与沟通建议',
                'content': ''
            },
            {
                'title': '健康风险干预建议',
                'content': ''
            }
        ]
    
    def refresh_metrics(self):
        """刷新健康指标数据"""
        self.current_metrics = self._generate_mock_metrics()
        self.alerts = self._generate_mock_alerts()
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
random_num = random.randint(0,9)
health_service = HealthService(random_num)
