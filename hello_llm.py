"""第 0 周 · 2026-11-08 · 第一个 API 调用
运行：python hello_llm.py
"""
from ast import Not
import os
from pyexpat.errors import messages

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # 从同目录的 .env 读 DEEPSEEK_API_KEY

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)
SYSTEM_PROMPT = "用一句话回答问题"

def ask(client: OpenAI, question: str, history = None):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        messages.extend(history)
    messages.append({"role":"user", "content": question})
    return

resp = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": "你是耐心的老师，用一句大白话回答。"},
        {"role": "user", "content": "现在北京时间几点"},
    ],
)

print("回答：", resp.choices[0].message.content)
print("用量：", resp.usage)  # 看 token 数，认识成本
