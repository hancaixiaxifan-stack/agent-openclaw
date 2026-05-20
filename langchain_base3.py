from dotenv import load_dotenv
import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts import (
    ChatPromptTemplate,
    HumanMessagePromptTemplate,
)
# LLMChain 已被弃用，使用新的管道语法 (chat_prompt | chat) 替代

load_dotenv(dotenv_path='.vscode/.env') 
minimax_api_key = os.getenv('MINIMAX_API_KEY')

# 定义模型
# chat = ChatOpenAI(
#     temperature=0.7,
#     base_url="https://open.bigmodel.cn/api/paas/v4",
#     api_key=glm_api_key,
#     model_name="glm-4.5",
#     streaming=True,  # 启用流式输出
#     timeout=60,
#     max_retries=3
# )

# 选择要使用的LLM
chat = ChatOpenAI(
    temperature=0.7,
    base_url="https://api.minimaxi.com/v1",
    api_key=os.getenv('MINIMAX_API_KEY'),
    model_name="MiniMax-M2.7",
    streaming=False,
    timeout=60,
    max_retries=3,
    http_client=None)

# 定义模版
system_prompt = """你是一个专业的助手。  """
human_template = "系统提示：{system_prompt}\n\n用户问题：{text}"
human_message_prompt = HumanMessagePromptTemplate.from_template(human_template)
chat_prompt = ChatPromptTemplate.from_messages([human_message_prompt])


# 创建链条
# 使用新的管道语法
chain = chat_prompt | chat
r = chain.invoke({
    "system_prompt": system_prompt,
    "text": "五一什么时候放假？"
})
print("result:", r.content)
