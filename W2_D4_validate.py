"""W2-D4 · 参数校验：别信模型给的参数
运行：python W2_D4_validate.py

核心：所有工具调用都走 run_tool()，出口只有两种形状：
    {"ok": True,  "data": ...}
    {"ok": False, "error": "..."}
工具层永远不往外抛异常，模型拿不到 traceback，只拿到一句能读懂的错误。
"""
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from tools_v2 import FUNCS, TOOLS

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)
MODEL = "deepseek-chat"

# 工具「做不到」时返回的文本特征，统一转成 ok=False
BAD_TOKENS = ("算不了", "不支持", "没有找到", "暂无数据")


def run_tool(name, args):
    """统一的工具入口。永远返回 dict，永远不抛异常。"""
    fn = FUNCS.get(name)
    if fn is None:
        return {
            "ok": False,
            "error": f"没有名为 {name} 的工具，可用工具：{', '.join(FUNCS)}",
        }

    try:
        result = fn(**args)
    except TypeError as e:
        # 缺参数 / 参数名写错 / 多余参数
        return {
            "ok": False,
            "error": f"参数不匹配：{e}。请严格按工具的 parameters 传参。",
        }
    except Exception as e:
        # 任何其它异常，一律兜住
        return {"ok": False, "error": f"执行出错：{type(e).__name__}: {e}"}

    # 工具自己说做不到，也算失败
    if isinstance(result, str) and any(t in result for t in BAD_TOKENS):
        return {"ok": False, "error": result}

    return {"ok": True, "data": result}


def chat(question, max_rounds=3):
    """一轮问答，最多 max_rounds 轮工具调用。"""
    messages = [
        {
            "role": "system",
            "content": (
                "你是会使用工具的助手。"
                "工具返回 ok=false 时，读懂 error，修正参数后再试一次；"
                "如果确实做不到，就如实告诉用户，不要编。"
            ),
        },
        {"role": "user", "content": question},
    ]
    print(f"\n用户：{question}")

    for r in range(1, max_rounds + 1):
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS
        )
        msg = resp.choices[0].message
        messages.append(msg)

        if not msg.tool_calls:
            print(f"  [第 {r} 轮] 最终回答：{msg.content}")
            return

        for tc in msg.tool_calls:
            name = tc.function.name
            raw_args = tc.function.arguments or "{}"
            try:
                args = json.loads(raw_args)
            except json.JSONDecodeError as e:
                out = {"ok": False, "error": f"参数不是合法 JSON：{e}"}
            else:
                out = run_tool(name, args)

            print(f"  [第 {r} 轮] {name}({raw_args}) -> {json.dumps(out, ensure_ascii=False)}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(out, ensure_ascii=False),
                }
            )

    print("  [到上限] 3 轮内没解决")


def selftest():
    """不经过模型，直接测校验层。"""
    print("=== 校验自检（不经过模型）===")
    print("① 未知工具：", run_tool("search_web", {}))
    print("② 缺参数：  ", run_tool("get_time", {}))
    print("③ 类型错：  ", run_tool("get_weather", {"city": 123, "date": "今天"}))
    print("④ 能力错：  ", run_tool("calc", {"expression": "abc"}))


CASES = [
    "算一下 十二乘八 等于多少",      # 表达式是中文，calc 会算不了
    "帮我查一下火星的天气",          # 城市不支持
    "现在巴黎几点？",                # 城市不在支持列表
    "帮我读一下 不存在.txt",         # 文件不存在
    "帮我读一下我的笔记",
]


if __name__ == "__main__":
    selftest()
    for q in CASES:
        chat(q)
