from dotenv import load_dotenv
import os
import json

from langchain_community.utilities import SearchApiAPIWrapper
from langchain_openai import ChatOpenAI

# 从 .env 文件加载环境变量（如 MINIMAXI_API_KEY、SEARCHAPI_API_KEY）
load_dotenv()

# 从环境变量读取 MiniMax 的 API Key
minimaxi_api_key = os.getenv('MINIMAXI_API_KEY')

# 初始化 SearchApiAPIWrapper（需要 SEARCHAPI_API_KEY 环境变量）
search = SearchApiAPIWrapper()

# 计算乘方函数
def calculate_power(base: int, exponent: int) -> str:
    """计算一个数的乘方"""
    result = base ** exponent
    return f"{base}的{exponent}次方等于{result}"

# 搜索知识函数
def search_knowledge(query: str) -> str:
    """搜索知识"""
    try:
        result = search.run(query)
        return result
    except Exception as e:
        return f"搜索出错：{str(e)}"

# ============================================================
# OpenAI Function Calling Schema —— 完整参数 schema，传给大模型
# ============================================================
# 这个 JSON 描述了大模型可以调用的函数（tools）的接口
# 大模型会根据用户问题决定是否调用以及传入什么参数
functions = [
    {
        "type": "function",
        "function": {
            "name": "search_knowledge",
            "description": "当大模型没有相关知识时，用于搜索知识",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索查询关键词"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_power",
            "description": "计算一个数的乘方",
            "parameters": {
                "type": "object",
                "properties": {
                    "base": {
                        "type": "number",
                        "description": "乘方的底数"
                    },
                    "exponent": {
                        "type": "number",
                        "description": "乘方的指数"
                    }
                },
                "required": ["base", "exponent"]
            }
        }
    }
]

# 函数名 → 实际函数对象的映射，用于根据大模型返回的函数名执行对应代码
function_map = {
    "search_knowledge": search_knowledge,
    "calculate_power": calculate_power
}

# 初始化 ChatOpenAI 实例，连接 MiniMax API
llm = ChatOpenAI(
    temperature=0.7,                      # 控制随机性，越高越有创意
    base_url="https://api.minimaxi.com/v1",  # MiniMax API 地址
    api_key=minimaxi_api_key,             # 认证密钥
    model_name="MiniMax-M2.5-highspeed",  # 使用的模型名称
    timeout=60,                           # 请求超时时间（秒）
    max_retries=3,                        # 失败最大重试次数
)

def agent_loop(input_question: str):
    """真正的 Function Calling Agent Loop。

    消息历史维护标准的 OpenAI 多轮格式：
      user → assistant(tool_calls) → tool(结果) → assistant(最终回答)
    """
    # 初始化消息历史，以用户提问开头
    messages = [{"role": "user", "content": input_question}]

    while True:
        # 1. 将完整 functions schema 传给大模型，让它决定是否调用工具
        #    tools=functions: 告诉大模型有哪些工具可用
        #    tool_choice="auto": 让大模型自己决定是否调用工具
        response = llm.invoke(messages, tools=functions, tool_choice="auto")

        print("=" * 60)
        print("Model response:", response)
        print("Model response content:", response.content)
        print("tool_calls:", getattr(response, "tool_calls", None))
        print("=" * 60)

        # 提取大模型返回的 tool_calls（可能为 None）
        tool_calls = getattr(response, "tool_calls", None)

        # 2. 没有工具调用 → 大模型已经知道答案，直接返回
        if not tool_calls:
            final_answer = response.content
            print(f"\n✅ 最终答案: {final_answer}")
            return final_answer

        # 3. 有工具调用 → 把 assistant 消息（含 tool_calls）追加进历史
        messages.append(response)        

        # 4. 逐个执行工具，把结果以 tool 角色追加进历史
        for call in tool_calls:
            func_name = call["name"]          # 要调用的函数名
            func_args = call["args"]          # 函数参数（字典）
            tool_call_id = call.get("id", func_name)  # 工具调用的唯一 ID

            print(f"\n🔧 调用工具: {func_name}")
            print(f"📥 参数: {func_args}")

            # 根据函数名找到对应的实际函数并执行
            if func_name in function_map:
                try:
                    observation = function_map[func_name](**func_args)
                except Exception as e:
                    observation = f"工具执行出错: {str(e)}"
            else:
                observation = f"未知工具: {func_name}"

            print(f"📤 返回: {observation}")

            # 将工具执行结果以 tool 角色加入消息历史
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call_id,
                "content": observation,
            })

            print("messages:", messages)

        # 5. 携带工具结果再次调用大模型，进入下一轮循环
        #    大模型看到工具结果后，可能会继续调用工具或给出最终答案


if __name__ == "__main__":
    print("-" * 40)
    # 测试问题：计算 5 的 10 次方
    # 由于有 calculate_power 工具，大模型会调用它来计算
    agent_loop("5的10次方是多少？")

    # 另一个测试问题：搜索最新知识
    # 大模型如果没有相关知识，会调用 search_knowledge 工具搜索
    # agent_loop("2026年agent的最新进展是什么？")
