import os

from cozepy import COZE_CN_BASE_URL




from cozepy import Coze, TokenAuth, Message, ChatStatus, MessageContentType, ChatEventType  # noqa

# from inputimeout import inputimeout, TimeoutOccurred




class Chat_Agent:
    def __init__(self):
        self.coze_api_token = "pat_QVYgkIh2xyCBt9BmaAqMiwe2SOT0tBDiRzUydNXagdbmFrExqhGqrOantyA42kWi"
        self.coze_api_base = COZE_CN_BASE_URL
        self.coze = Coze(auth=TokenAuth(token=self.coze_api_token), base_url=self.coze_api_base)
        self.bot_id = '7598857269626896434'
        self.user_id = '2769013378917996'



    def _load_complex_prompt(self,task_type):
        with open(f"prompt/{task_type}.md", "r", encoding="utf-8") as f:
            return f.read()

    def _chat(self):
        bot_prompt = self._load_complex_prompt("chat_prompt")
        prompt_msg = Message.build_assistant_answer(bot_prompt)

        history_messages = [prompt_msg]


        while True:

            # try:
            #     user_input = Message.build_user_question_text(inputimeout('您想说什么：', timeout=60))
            #     history_messages.append(user_input)
            # except TimeoutOccurred:
            #     print("输入超时，程序结束。")
            #     break

            answer_by_bot = ""
            for event in self.coze.chat.stream(
                bot_id=self.bot_id,
                user_id=self.user_id,
                additional_messages=history_messages,
            ):
                if event.event == ChatEventType.CONVERSATION_MESSAGE_DELTA:
                    answer_by_bot += event.message.content
                    print(event.message.content, end="", flush=True)

                if event.event == ChatEventType.CONVERSATION_CHAT_COMPLETED:
                    history_messages.append(Message.build_assistant_answer(answer_by_bot))
                    print()
                    # print("token usage:", event.chat.usage.token_count)



chat_agent = Chat_Agent()


            
            
            