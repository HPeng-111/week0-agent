"""第 0 周 · 第一个 API 调用
运行：python hello_llm.py
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # 从同目录的 .env 读 DEEPSEEK_API_KEY

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)

resp = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": "你是耐心的老师，用一句大白话回答。"},
        {"role": "user", "content": "用一句话解释什么是 AI Agent"},
    ],
)

print("回答：", resp.choices[0].message.content)
print("用量：", resp.usage)  # 看 token 数，认识成本
