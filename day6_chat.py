"""D6 · 2026-11-12 · 多轮对话：让 AI 记住上文
运行：python day6_chat.py
输入 quit 退出。

核心：模型自己没有记忆。它能"记住"你说的名字，是因为我们每次都把
      整段历史 messages 重新发给它。
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)
MODEL = "deepseek-chat"

messages = [
    {"role": "system", "content": "你是简洁的助手，用中文回答。"}
]

print("已启动。输入 quit 退出。")
print("-" * 40)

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
        del messages[1:]          # 只留 system，清掉对话历史（不能用 del messages，那会删掉变量本身）
        print("记忆已清空")
        continue

    # 把用户这句加进历史
    messages.append({"role": "user", "content": q})
    if len(messages) > 11:
        messages = [messages[0]] + messages[-10:]
    resp = client.chat.completions.create(model=MODEL, messages=messages)
    answer = resp.choices[0].message.content

    # 把模型的回答也加进历史 —— 这一行就是"记忆"
    messages.append({"role": "assistant", "content": answer})

    print("AI：", answer)
    print(f"   （当前历史 {len(messages)} 条）")

print("\n再见。")
