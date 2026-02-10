import os
from cozepy import COZE_CN_BASE_URL
from cozepy import Coze, TokenAuth, Message, ChatStatus, MessageContentType, ChatEventType  # noqa
# from inputimeout import inputimeout, TimeoutOccurred
import pandas as pd
from health_service import health_service
import json
from typing import List, Tuple, Dict, Any

class Health_Agent:
    def __init__(self):
        self.coze_api_token = "pat_QVYgkIh2xyCBt9BmaAqMiwe2SOT0tBDiRzUydNXagdbmFrExqhGqrOantyA42kWi"
        self.coze_api_base = COZE_CN_BASE_URL
        self.coze = Coze(auth=TokenAuth(token=self.coze_api_token), base_url=self.coze_api_base)
        self.bot_id = '7599504420556046379'
        self.user_id = '2769013378917996'
        self.history = []

    def _excel_to_natural_language(self, file_path):
        df = pd.read_excel(file_path, header=1)
        all_reports = []

        for _, row in df.iterrows():
            heart_rate = row.get('心率 (次/分)', '未知')
            oxygen = row.get('血氧饱和度 (%)', '未知')
            blood_pressure = row.get('血压 (收缩压/舒张压 mmHg)', '未知')
            sugar = row.get('血糖 (mmol/L)', '未知')
            steps = row.get('步数', '未知')

            # 构造自然语言字符串
            report = f"心率{heart_rate}，血氧{oxygen}，血压{blood_pressure}，血糖{sugar}，步数{steps}"
            all_reports.append(report)

        return all_reports

    def _load_complex_prompt(self, task_type):
        with open(f"prompt/{task_type}.md", "r", encoding="utf-8") as f:
            re = f.read()
            return re

    def save_history_to_jsonl(self, history_list: list, filename="chat_history.jsonl"):
   
        if not history_list:
            print("列表为空，无需保存。")
            return
            
        try:
            # 'w' 模式表示写入（覆盖），如果文件存在则覆盖，不存在则创建
            # encoding='utf-8' 确保支持中文等特殊字符
            with open(filename, "w", encoding="utf-8") as f:
                for turn in history_list:
                    # 确保每个 turn 是一个字典
                    if isinstance(turn, dict):
                        # json.dumps() 将 Python 字典转换为 JSON 字符串
                        # ensure_ascii=False 保证中文不被转义为 \uXXXX 格式
                        json_line = json.dumps(turn, ensure_ascii=False)
                        
                        # 将 JSON 字符串写入文件，并加上换行符
                        f.write(json_line + '\n')
                    else:
                        print(f"警告: 列表中的元素不是字典，跳过: {turn}")
            print(f"成功将 {len(history_list)} 条记录保存到 {filename}")
            
        except Exception as e:
            print(f"保存历史记录到 {filename} 时发生错误: {e}")
    
    
    def gradio_to_agent_history(self, gradio_history: List[Tuple[str, str]]) -> List[Dict]:
    
        agent_history = []
        if not gradio_history:
            return agent_history # 如果 Gradio 历史为空，返回空列表

        for user_msg, assistant_msg in gradio_history:
            if user_msg is not None:
                agent_history.append({"role": "user", "content": user_msg})
            if assistant_msg is not None:
                agent_history.append({"role": "assistant", "content": assistant_msg})
                
        return agent_history

    def agent_to_gradio_history(self, agent_history: List[Dict]) -> List[Tuple[str, str]]:
        """
        将 Agent 返回的 List[Dict] 格式历史，转换为 Gradio Chatbot 期望的 List[Tuple[str, str]] 格式。
        """
        gradio_history = []
        current_user_msg = None # 暂存最新的用户消息

        if not agent_history:
            return []

        for turn in agent_history:
            role = turn.get("role")
            content = turn.get("content")

            if role == "user":
                # 存储用户消息，助手的回复占位符为 None
                current_user_msg = content
                gradio_history.append([current_user_msg, None])
            elif role == "assistant":
                # 如果是助手的消息
                if gradio_history:
                    # 找到最后一项（应该是用户消息），更新其助手回复部分
                    # 确保最后一次是 (user_msg, assistant_msg) 的形式
                    last_turn = list(gradio_history[-1]) # 复制元组为列表以便修改
                    last_turn[1] = content
                    gradio_history[-1] = tuple(last_turn) # 转换回元组（如果需要）
                else:
                    # 如果助手消息是第一条，用户消息是 None
                    gradio_history.append([None, content])
            # else: 忽略其他角色，或根据需要处理

        return gradio_history
    
    
    def _health_chat(self, msg, history):
        # bot_prompt = self._load_complex_prompt("health_prompt")
        # prompt_msg = Message.build_assistant_answer(bot_prompt)

        # history_messages = [prompt_msg]
        # health_reports = self._excel_to_natural_language("health_data.xlsx")[health_service.random_num]
        # health_msg = Message.build_user_question_text(f"以下是我的健康数据：{health_reports}，请帮我分析。")
        # history_messages.append(health_msg)

        print(type(history))
        
        history = self.gradio_to_agent_histor() ##List[Tuple[str,str]]转为List[Dict]
        self.history = history
        # history.append({"role": "user", "content": msg})
        # history.append({"role": "assistant", "content": ""})
        print(type(history))
        
        answer_by_bot = ""
        for event in self.coze.chat.stream(
            bot_id=self.bot_id,
            user_id=self.user_id,
            additional_messages=history,
        ):
            if event.event == ChatEventType.CONVERSATION_MESSAGE_DELTA:
                answer_by_bot += event.message.content
                print(event.message.content, end="", flush=True)

            if event.event == ChatEventType.CONVERSATION_CHAT_COMPLETED:
                # history.append(Message.build_assistant_answer(answer_by_bot))
                history.append({"role": "user", "content": msg})
                history.append({"role": "assistant", "content": Message.build_assistant_answer(answer_by_bot)})
                print()
                # print("token usage:", event.chat.usage.token_count)
        history = self.agent_to_gradio_history(history)
        self.save_history_to_jsonl(history)

        print(type(history))

        return '', history[2:]



health_agent = Health_Agent()