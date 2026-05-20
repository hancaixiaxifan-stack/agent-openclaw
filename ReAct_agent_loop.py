from dotenv import load_dotenv
import os
import json
import re

from langchain_community.utilities import SearchApiAPIWrapper
from langchain_core.tools import Tool
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate

load_dotenv()  
minimaxi_api_key = os.getenv('MINIMAXI_API_KEY')

# 实例化SerpAPIWrapper
search = SearchApiAPIWrapper()

def calculate_power(inputs:str) -> str:
    """计算一个数的乘方   
    """
    try:
        print("inputs:", inputs )

        json_data = json.loads(inputs)
        base = json_data["base"]
        exponent = json_data["exponent"]
        result = base ** exponent
        return f"{base}的{exponent}次方等于{result}"

    except (ValueError, KeyError) as e:
        return f"计算出错：请确保输入了有效的底数和指数。错误信息：{str(e)}"

# 准备工具列表
tools = [
    Tool(
        name="Search",
        func=search.run,
        description="当大模型没有相关知识时，用于搜索知识",
    ),
    Tool(
        name="Power",
        func=calculate_power,  
        description="计算一个数的乘方。输入应为{\"base\": 数值,表示乘方的底数, \"exponent\": 数值,表示乘方的指数}"
    )
]

# 构建工具描述字符串
tool_descriptions = "\n".join([f"{tool.name}: {tool.description}" for tool in tools])
tool_names = ", ".join([tool.name for tool in tools])

# 定义模板
template = """尽你所能回答以下问题。你可以使用以下工具:

{tools}

使用以下严格的格式输出：

Question: 输入的问题
Thought: 你对下一步行动的思考
Action: 必须是 [{tool_names}] 其中之一
Action Input: 要传递给工具的输入
Observation: 工具的结果
... (这个 Thought/Action/Action Input/Observation 可以重复多次)
Thought: 我现在知道最终答案了
Final Answer: 对原始输入问题的最终答案

注意：每个思考后必须跟随一个动作（Action）或最终答案（Final Answer）。不要只输出思考。

开始！

Question: {input}
{agent_scratchpad}"""

# 创建提示模板
prompt = PromptTemplate(
    template=template,
    input_variables=["input", "agent_scratchpad", "tools", "tool_names"]
)

# 选择要使用的LLM
llm = ChatOpenAI(temperature=0.7,
            base_url="https://api.minimaxi.com/v1",
            api_key=minimaxi_api_key,  # 替换成自己的 api_key
            model_name="MiniMax-M2.5-highspeed",
            streaming=True,  # 启用流式输出
            timeout=60,
            max_retries=3)

# 实现Agent Loop
def agent_loop(input_question):
    """实现Agent Loop功能"""
    # 初始化对话历史
    agent_scratchpad = ""
    
    while True:
        # 1. 将任务、工具的名字和描述发送给大模型
        formatted_prompt = prompt.format(
            input=input_question,
            agent_scratchpad=agent_scratchpad,
            tools=tool_descriptions,
            tool_names=tool_names
        )
        
        # 调用大模型获取响应
        response = llm.invoke(formatted_prompt)
        response_text = response.content
        print("Model response:", response_text)
        
        # 2. 等待大模型带回工具的名字和参数，或者大模型回答Final Answer
        # 检查是否包含Final Answer
        if "Final Answer:" in response_text:
            # 提取Final Answer
            final_answer = re.search(r"Final Answer: (.*)", response_text).group(1)
            print("Final Answer:", final_answer)
            return final_answer
        
        # 提取Action和Action Input
        action_match = re.search(r"Action: \[(.*?)\]", response_text)
        action_input_match = re.search(r"Action Input: (.*)", response_text)
        
        if action_match and action_input_match:
            action_name = action_match.group(1)
            action_input = action_input_match.group(1)
            
            print(f"Action: [{action_name}]")
            print(f"Action Input: {action_input}")
            
            # 3. 如果是大模型带回工具的名字和参数，则调用工具
            # 查找对应的工具
            selected_tool = None
            for tool in tools:
                if tool.name == action_name:
                    selected_tool = tool
                    break
            
            if selected_tool:
                # 调用工具
                try:
                    observation = selected_tool.func(action_input)
                    print(f"Observation: {observation}")
                    
                    # 4. 将工具执行的结果带给大模型
                    # 更新agent_scratchpad，添加历史对话记录
                    thought_match = re.search(r'Thought: (.*?)\n', response_text)
                    if thought_match:
                        thought_text = thought_match.group(1)
                        agent_scratchpad += f"Thought: {thought_text}\n"
                    agent_scratchpad += f"Action: [{action_name}]\n"
                    agent_scratchpad += f"Action Input: {action_input}\n"
                    agent_scratchpad += f"Observation: {observation}\n"
                except Exception as e:
                    print(f"Error executing tool: {str(e)}")
                    # 将错误信息添加到agent_scratchpad
                    thought_match = re.search(r'Thought: (.*?)\n', response_text)
                    if thought_match:
                        thought_text = thought_match.group(1)
                        agent_scratchpad += f"Thought: {thought_text}\n"
                    agent_scratchpad += f"Action: [{action_name}]\n"
                    agent_scratchpad += f"Action Input: {action_input}\n"
                    agent_scratchpad += f"Observation: 执行工具时出错: {str(e)}\n"
            else:
                print(f"Unknown tool: {action_name}")
                # 将错误信息添加到agent_scratchpad
                thought_match = re.search(r'Thought: (.*?)\n', response_text)
                if thought_match:
                    thought_text = thought_match.group(1)
                    agent_scratchpad += f"Thought: {thought_text}\n"
                agent_scratchpad += f"Action: [{action_name}]\n"
                agent_scratchpad += f"Action Input: {action_input}\n"
                agent_scratchpad += f"Observation: 未知工具: {action_name}\n"
        else:
            print("Invalid response format")
            # 将错误信息添加到agent_scratchpad
            agent_scratchpad += f"{response_text}\n"
            agent_scratchpad += "Observation: 响应格式无效，请使用正确的格式\n"

# 测试Agent Loop
if __name__ == "__main__":
    # 测试计算乘方
    # agent_loop("5的10次方是多少？")
    
    # 测试搜索功能
    # agent_loop("当前Agent的最新进展是什么？请用中文回答。")
    
    # 测试搜索功能
    # agent_loop("什么是openclaw？请用中文回答。")
    agent_loop("2的10次方是多少？")
