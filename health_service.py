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
            whether_normal['heart_rate'] = 'abnormal'
        else:
            whether_normal['heart_rate'] = 'normal'

        if conditions['oxygen'] > 100 or conditions['oxygen'] < 95:
            whether_normal['oxygen'] = 'abnormal'
        else:
            whether_normal['oxygen'] = 'normal'

        systolic_blood_pressure = int(conditions['blood_pressure'].split('/')[0])
        diastolic_blood_pressure = int(conditions['blood_pressure'].split('/')[1])

        if systolic_blood_pressure < 90 or systolic_blood_pressure > 130 or diastolic_blood_pressure < 60 or diastolic_blood_pressure > 90:
            whether_normal['blood_pressure'] = 'abnormal'
        else:
            whether_normal['blood_pressure'] = 'normal'

        if conditions['sugar'] > 6.1 or conditions['sugar'] < 3.9:
            whether_normal['sugar'] = 'abnormal'
        else:
            whether_normal['sugar'] = 'normal'

        
        return whether_normal

        

        
        
    def _generate_mock_metrics(self) -> List[Dict]:
        """生成模拟健康指标数据"""
        conditions = self._acquire_data('health_data.xlsx')[self.random_num]
        whether_normal = {'heart_rate':'', 'oxygen':'', 'blood_pressure':'', 'sugar':'', 'steps':'normal'}
        whether_normal = self._condition_whether_normal(conditions, whether_normal)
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
                'status': whether_normal['heart_rate'],
                'icon': 'heart',
                'decimals': 0,
            },
            {
                'title': '血压',
                'subtitle': '血压值',
                'value': conditions['blood_pressure'],
                'unit': 'mmHg',
                'status': whether_normal['blood_pressure'],
                'icon': 'bp',
                'decimals': 0,
            },
            {
                'title': '血氧',
                'subtitle': '饱和度',
                'value': conditions['oxygen'],
                'unit': '%',
                'status': whether_normal['oxygen'],
                'icon': 'oxygen',
                'decimals': 0,
            },
            {
                'title': '血糖',
                'subtitle': '血糖值',
                'value': conditions['sugar'],
                'unit': 'mmol/L',
                'status': whether_normal['sugar'],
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
            'values': [17, 17, 67, 5],  # Health: 17%, Social: 17%, Information: 67%, Emotion: 5%
            'hover_texts': [
                '''健康 (Health) - 17%<br>饮食禁忌：螃蟹与西红柿同食禁忌（1次）<br>身体状况：年龄大消化能力下降（1次）''',
                '''社交 (Social) - 17%<br>高频互动行为：<br>• 分享生活琐事：打麻将输钱（1次）、与退休同事社交（1次）<br>• 习惯性问候：饮食情况（2次）<br>• 主动表达兴趣：想做马卡龙（1次）<br>• 潜在需求：寻求情感支持、生活指导、社交联系''',
                '''信息 (Information) - 67%<br>新闻关注领域：<br>• 体育赛事（足球比赛结果 1次）<br>• 天气预报（1次）<br>生活知识兴趣：<br>• 烹饪烘焙（马卡龙制作 1次）<br>• 饮食健康（1次）<br>• 退休社交（1次）''',
                '''情感 (Emotion) - 5%<br>正向情绪：心情不错（1次）、表达感谢（1次）<br>负向情绪：打麻将输钱怕被老伴责备（1次）'''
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
            if i!= 6:
                values.append(random.randint(65, 90))
            else:
                all_score = sum(self.get_health_radar_data()['values'])
                leng = len(self.get_health_radar_data()['values'])
                values.append(round(all_score/leng))
        
        return {
            'dates': dates,
            'values': values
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
