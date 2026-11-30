"""W2-D3 · 2026-11-18 建，11-19 补 date 参数与能力边界 · 5 个工具的 schema 设计
运行：python tools_v2.py

目标：让模型在 5 句话里各自选对工具。
重点不在函数体，在 TOOLS 里每个工具的 description ——
模型只能靠它判断「该不该调、调哪个、参数传什么」。

注意：get_weather 和 read_note 是**假数据 / 本地文件**，不是真实接口。
"""
import datetime
import json
import os

from dotenv import load_dotenv
from openai import OpenAI
from zoneinfo import ZoneInfo

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)
MODEL = "deepseek-chat"

BASE = os.path.dirname(os.path.abspath(__file__))
NOTES_DIR = os.path.join(BASE, "notes_demo")

# ================== 1. 工具本体 ==================

CITY_ZONES = {
    "北京": "Asia/Shanghai",
    "上海": "Asia/Shanghai",
    "纽约": "America/New_York",
    "伦敦": "Europe/London",
    "东京": "Asia/Tokyo",
}


def get_time(city: str) -> str:
    tz = CITY_ZONES.get(city)
    if tz is None:
        return f"不支持 {city}，目前支持：{'、'.join(CITY_ZONES)}"
    now = datetime.datetime.now(ZoneInfo(tz))
    return f"{city} 当前时间：{now:%Y-%m-%d %H:%M:%S}"


def calc(expression: str) -> str:
    try:
        return str(eval(expression, {"__builtins__": {}}, {}))
    except Exception as e:
        return f"算不了：{e}"


def flip_coin() -> str:
    import random
    return random.choice(["正面", "反面"])


def get_weather(city: str,date: str) -> str:
    """假的：写死几组数据，不联网。"""
    fake = {
        "北京": {"今天": "晴，18℃，微风"},
        "上海": {"今天":"小雨，22℃，东风 3 级"},
        "深圳": {"今天":"多云，26℃"}
        }
    return fake.get(city,{}).get(date, f"{city}：暂无数据（这是假数据接口）")


def read_note(name: str) -> str:
    """假的：只读本地 notes_demo 目录，不联网。"""
    path = os.path.join(NOTES_DIR, name)
    if not os.path.exists(path):
        return f"没有找到笔记：{name}"
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


# ================== 2. 工具的 schema（今天的重点）==================

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_time",
            "description": (
                "获取某个城市的当前时间（真时区）。"
                "用户明确问『几点』『现在时间』『今天几号』时使用。"
                "支持：北京、上海、纽约、伦敦、东京。"
                "不要用它回答日期以外的问题。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名，中文，如 北京、纽约"}
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calc",
            "description": (
                "计算四则运算表达式，例如 123*45、(12+8)/4。"
                "只接受数字和 + - * / ( ) . 组成的表达式。"
                "用户问『算一下』『等于多少』时使用；闲聊不要用。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "数学表达式，如 88*3"}
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "flip_coin",
            "description": "抛一次硬币，随机返回『正面』或『反面』。用户要求抛硬币、随机二选一时使用。",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": (
                "查询某个城市某天的天气（假数据，仅供演示，不要声称是实时数据）。"
                "用户问天气、冷暖、要不要带伞时使用。"
                "支持：北京、上海、深圳。"
                "如果用户问的是明天或以后，不要调用本工具，直接告诉用户查不到未来天气。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名，中文"},
                    "date": {"type": "string", "description": "日期，如 今天/明天；本工具只支持今天"}
                },
                "required": ["city","date"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_note",
            "description": (
                "读取本地笔记文件的内容（本地假数据，不是云端）。"
                "用户说『看看我的笔记』『打开 xx 文件』时使用。"
                "参数是文件名，例如 my_note.txt。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "笔记文件名，如 my_note.txt"}
                },
                "required": ["name"],
            },
        },
    },
]

FUNCS = {
    "get_time": get_time,
    "calc": calc,
    "flip_coin": flip_coin,
    "get_weather": get_weather,
    "read_note": read_note,
}

# ================== 3. 五句话，看它选不选对 ==================

DEMO_QUESTIONS = [
    "现在几点？",
    "算一下 88*3 等于多少",
    "帮我抛两次硬币",
    "明天上海要带伞吗",
    "帮我看看 my_note.txt 里写了什么",
]


def main():
    right = 0
    for i, q in enumerate(DEMO_QUESTIONS, 1):
        print(f"\n--- 第 {i} 句：{q}")
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "你是会使用工具的助手。需要信息时先调用工具，再回答。"},
                {"role": "user", "content": q},
            ],
            tools=TOOLS,
        )
        msg = resp.choices[0].message

        if not msg.tool_calls:
            print("  ✗ 没有调用任何工具")
            continue

        for tc in msg.tool_calls:
            name = tc.function.name
            args = json.loads(tc.function.arguments or "{}")
            result = FUNCS[name](**args)
            print(f"  → 选中工具：{name}({args})")
            print(f"    结果：{result}")
            right += 1

    print(f"\n===== 共 {len(DEMO_QUESTIONS)} 句，触发工具 {right} 次 =====")


if __name__ == "__main__":
    main()
