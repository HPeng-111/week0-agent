"""第 0 周 · 2026-11-08 · mini Agent：会自己决定调用工具的助手
运行：python mini_agent.py
输入 quit 退出。

核心循环（记住这 4 步，面试要考）：
  用户提问 → 模型返回 tool_calls（我要用工具）
           → 代码真的执行工具
           → 结果作为 tool 消息回填
           → 模型给出最终回答
"""
import datetime
import json
import os
import random

from dotenv import load_dotenv
from openai import OpenAI
from zoneinfo import ZoneInfo

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)
MODEL = "deepseek-chat"

CITY_ZONES = {
    "北京": "Asia/Shanghai",
    "上海": "Asia/Shanghai",
    "纽约": "America/New_York",
    "伦敦": "Europe/London",
    "东京": "Asia/Tokyo",
}

# ---------- 1. 工具本体（真正干活的函数）----------
def get_time(city: str = "北京") -> str:
    tz = CITY_ZONES.get(city)
    if tz is None:
        return f"不知道{city}在哪，目前只支持:{','.join(CITY_ZONES)}"
    now = datetime.datetime.now(ZoneInfo(tz))
    return f"{city} 当前时间：{now:%Y-%m-%d %H:%M:%S}"


def calc(expression: str) -> str:
    try:
        return str(eval(expression, {"__builtins__": {}}, {}))
    except Exception as e:  # 除零、语法错都走到这里
        return f"算不了：{e}"


def flip_coin() ->str:
    return random.choice(["正面","反面"])


# ---------- 2. 工具说明书（给模型看的）----------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_time",
            "description": "获取某个城市的当前时间。支持北京、上海、纽约、伦敦、东京。用户问几点、今天几号时使用。",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string", "description": "城市名"}},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calc",
            "description": "计算四则运算表达式，例如 123*45、(12+8)/4。",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "数学表达式"}
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "flip_coin",
            "description": "抛硬币，随机返回正面或反面。用户要抛硬币、随机二选一时使用。",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]

# ---------- 3. 名字 → 函数 的登记表 ----------
FUNCS = {"get_time": get_time, "calc": calc, "flip_coin": flip_coin}


def run(messages):
    """让模型自己决定调几次工具，直到它给出最终文字回答。"""
    for _ in range(5):  # 最多允许 5 轮工具调用，防止死循环
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS
        )
        msg = resp.choices[0].message
        messages.append(msg)

        if not msg.tool_calls:  # 模型说完了
            return msg.content

        for tc in msg.tool_calls:  # 模型说要调工具
            args = json.loads(tc.function.arguments or "{}")
            print(f"  [工具] {tc.function.name}({args})", end=" -> ")
            try:
                result = FUNCS[tc.function.name](**args)
            except Exception as e:
                result = f"执行出错：{e}"
            print(result)
            messages.append(
                {"role": "tool", "tool_call_id": tc.id, "content": str(result)}
            )
    return "（工具调用轮数超限）"


def main():
    messages = [
        {"role": "system", "content": "你是会使用工具的助手。需要信息时先调用工具，再回答。"}
    ]
    print("mini Agent 已启动，输入 quit 退出。")
    while True:
        try:
            q = input("\n你：").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in {"quit", "exit", "q"}:
            break
        if not q:
            continue
        messages.append({"role": "user", "content": q})
        print("Agent 思考中……")
        answer = run(messages)
        messages.append({"role": "assistant", "content": answer})
        print("Agent：", answer)


if __name__ == "__main__":
    main()
