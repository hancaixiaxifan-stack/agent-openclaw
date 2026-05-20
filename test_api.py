import requests
import json
import os

api_key = os.getenv('MINIMAX_API_KEY')
url = "https://api.minimaxi.com/v1/chat/completions"

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

payload = {
    "model": "MiniMax-M2.7",
    "messages": [
        {"role": "user", "content": "你好"}
    ]
}

print("正在发送请求到 MiniMax API...")
try:
    response = requests.post(url, headers=headers, json=payload, timeout=30)
    print(f"状态码: {response.status_code}")
    print(f"响应内容:\n{json.dumps(response.json(), ensure_ascii=False, indent=2)}")
except Exception as e:
    print(f"错误: {e}")
