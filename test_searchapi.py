import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv("D:/文档/code/agent/.env")

from langchain_community.utilities import SearchApiAPIWrapper

print("Testing SearchApiAPIWrapper...")
print("SEARCHAPI_API_KEY:", os.getenv("SEARCHAPI_API_KEY")[:5] + "..." if os.getenv("SEARCHAPI_API_KEY") else "Not set")

search = SearchApiAPIWrapper()
result = search.run("今天AI界发生了什么")

print("\n=== Result ===")
print("Type:", type(result))
print("Result:", result)
