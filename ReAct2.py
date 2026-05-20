from dotenv import load_dotenv  # 导入加载环境变量的库
import os  # 导入操作系统接口库，用于读取环境变量
import json  # 导入JSON处理库，用于解析和生成JSON数据

from langchain_community.utilities import SearchApiAPIWrapper  # 导入SearchApi搜索工具包装器
from langchain.tools import Tool  # 导入Tool类，用于定义代理可用的工具
from langchain_openai import ChatOpenAI  # 导入OpenAI兼容的聊天模型
from langchain.agents import create_react_agent  # 导入创建ReAct代理的函数
from langchain.agents import AgentExecutor  # 导入代理执行器，用于执行代理
from langchain_core.prompts import PromptTemplate  # 导入提示模板类


load_dotenv(dotenv_path='.vscode/.env')  # 加载.vscode目录下的.env环境变量文件
minimax_api_key = os.getenv('MINIMAX_API_KEY')  # 从环境变量中读取MiniMax的API密钥

# 定义ReAct代理的提示模板
template = """尽你所能回答以下问题。你可以使用以下工具:

{tools}  # 这里会被替换成实际可用的工具列表

使用以下严格的格式输出：

Question: 输入的问题  # 用户的原始问题
Thought: 你对下一步行动的思考  # 代理的思考过程
Action: 必须是 [{tool_names}] 其中之一  # 决定使用哪个工具
Action Input: 要传递给工具的输入  # 给工具的参数
Observation: 工具的结果  # 工具返回的结果
... (这个 Thought/Action/Action Input/Observation 可以重复多次)  # 可以多次循环
Thought: 我现在知道最终答案了  # 思考结束，准备输出答案
Final Answer: 对原始输入问题的最终答案  # 最终答案

注意：每个思考后必须跟随一个动作（Action）或最终答案（Final Answer）。不要只输出思考。

开始！

Question: {input}  # 用户的问题会填充到这里
Thought: {agent_scratchpad}"""  # 代理的思考过程会填充到这里

# 根据模板创建提示模板对象
prompt = PromptTemplate.from_template(template)
print("prompt:", prompt)  # 打印提示模板，用于调试

# 选择要使用的LLM（大语言模型）
llm = ChatOpenAI(temperature=0.7,  # 温度参数，控制随机性（0-1）
            base_url="https://api.minimaxi.com/v1",  # MiniMax API的基础URL
            api_key=os.getenv('MINIMAX_API_KEY'),  # 使用从环境变量读取的API密钥
            model_name="MiniMax-M2.7",  # 使用的模型名称
            streaming=False,  # 关闭流式输出（MiniMax用流式会卡住）
            timeout=60,  # 请求超时时间（秒）
            max_retries=3)  # 最大重试次数


# 实例化SearchApi搜索工具包装器
search = SearchApiAPIWrapper()

# 定义一个计算乘方的函数工具
def calculate_power(inputs:str) -> str:
    """计算一个数的乘方   
    """
    try:
        print("inputs:", inputs )  # 打印输入，用于调试

        json_data = json.loads(inputs)  # 将输入的JSON字符串解析为字典
        base = json_data["base"]  # 获取底数
        exponent = json_data["exponent"]  # 获取指数
        result = base ** exponent  # 计算乘方
        return f"{base}的{exponent}次方等于{result}"  # 返回格式化的结果字符串

    except (ValueError, KeyError) as e:  # 捕获值错误或键错误
        return f"计算出错：请确保输入了有效的底数和指数。错误信息：{str(e)}"  # 返回错误信息

# 定义一个加法计算函数工具
def add_numbers(inputs:str) -> str:
    """计算两个数的和
    """
    try:
        print("inputs:", inputs )  # 打印输入，用于调试

        json_data = json.loads(inputs)  # 将输入的JSON字符串解析为字典
        num1 = json_data["num1"]  # 获取第一个数
        num2 = json_data["num2"]  # 获取第二个数
        result = num1 + num2  # 计算和
        return f"{num1}加{num2}等于{result}"  # 返回格式化的结果字符串

    except (ValueError, KeyError) as e:  # 捕获值错误或键错误
        return f"计算出错：请确保输入了有效的两个数。错误信息：{str(e)}"  # 返回错误信息

# 准备工具列表，代理可以使用这些工具
tools = [
    Tool(  # 创建搜索工具
        name="Search",  # 工具名称
        func=search.run,  # 工具执行的函数
        description="当大模型没有相关知识时，用于搜索知识",  # 工具描述，告诉代理什么时候用这个工具
     
    ),
    Tool(  # 创建乘方计算工具
        name="Power",  # 工具名称
        func=calculate_power,  # 工具执行的函数（就是上面定义的那个）
        description='计算一个数的乘方。输入应为{"base": 数值,表示乘方的底数, "exponent": 数值,表示乘方的指数}'  # 工具描述，说明输入格式
     
    ),
    Tool(  # 创建加法计算工具
        name="Add",  # 工具名称
        func=add_numbers,  # 工具执行的函数（就是上面定义的那个）
        description='计算两个数的和。输入应为{"num1": 数值,表示第一个数, "num2": 数值,表示第二个数}'  # 工具描述，说明输入格式
     
    )
]

# 构建ReAct代理，传入LLM、工具列表和提示模板
agent = create_react_agent(llm, tools, prompt)

# 创建代理执行器，传入代理和工具，verbose=True表示打印详细执行过程，handle_parsing_errors=True处理解析错误
agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, handle_parsing_errors=True)

# agent_executor.invoke({"input": "5的10次方是多少？"})  # 测试乘方计算工具
# agent_executor.invoke({"input": "当前Agent的最新进展是什么？请用中文回答。"})  # 测试搜索工具（已注释）
# agent_executor.invoke({"input": "什么是openclaw？请用中文回答。"})  # 执行代理，询问openclaw是什么（已注释）
agent_executor.invoke({"input": "123加456等于多少？"})  # 测试加法工具
