"""D7 · 2026-11-13 建，11-14 回炉修（流式判空 + JSONDecodeError）· 命令行 AI 问答工具 v1
运行：python day7_chat_v1.py
输入 /clear 清空对话记忆，quit 退出。

第 1 周收口版本：流式输出 + 多轮记忆 + 历史截断。
"""
from encodings import utf_8
import os
import json
from re import L

from dotenv import load_dotenv
from openai import OpenAI

BASE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(BASE, "chat_log.json")

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)
MODEL = "deepseek-chat"

messages = [
    {"role": "system", "content": "你是简洁的助手，用中文回答。"}
]

if os.path.exists(LOG):
    
    try:
        with open(LOG, "r", encoding= "utf_8") as f:
            messages = json.load(f)
            print(f"已读回{len(messages)}条历史")
    except(json.JSONDecodeError):
        print("json文件损坏，已备份，从头开始")
        try:
            os.replace(LOG,LOG+".bad")
        except OSError as err:
            print("备份失败：",err)
        messages = [
            {"role": "system", "content": "你是简洁的助手，用中文回答。"}
        ]

print("已启动。输入 /clear 清空记忆，quit 退出。")
print("-" * 50)

while True:
    try:
        q = input("\n你：").strip()
    except (EOFError, KeyboardInterrupt):
        break

    if not q:
        continue
    if q.lower() in {"quit", "exit", "q"}:
        break
    if q == "/clear":
        del messages[1:]
        print("（记忆已清空）")
        continue

    messages.append({"role": "user", "content": q})

    # 只保留 system + 最近 10 条
    if len(messages) > 11:
        messages = [messages[0]] + messages[-10:]

    # 流式输出：一个字一个字打出来
    print("\nAI：", end="", flush=True)
    stream = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        stream=True,
    )

    pieces = []
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            pieces.append(delta)
            print(delta, end="", flush=True)

    print()  # 换行

    answer = "".join(pieces)
    messages.append({"role": "assistant", "content": answer})

print("\n再见。")

with open(LOG, "w", encoding ="utf_8") as f:
    json.dump(messages, f, ensure_ascii=False, indent=2)
print(f"对话已存{len(messages)}条")