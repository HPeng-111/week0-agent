"""W2-D5 · 2026-11-20 · agent_v2：把工具、校验、重试、记忆拼成一个 Agent
运行：python agent_v2.py
命令：/clear 清空对话历史 ｜ /exit 退出

相比第 1 周的 agent，多了四样东西：
1. 5 个工具（来自 tools_v2.py）
2. 统一校验层 run_tool()：永远返回 {"ok": ...}，永远不抛异常
3. 错误回填重试：模型拿到 ok=false 后能改参数再试，最多 2 轮
4. 多轮记忆：保留 system + 最近 N 条，超出自动裁剪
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

BAD_TOKENS = ("算不了", "不支持", "没有找到", "暂无数据")
MAX_TOOL_ROUNDS = 2  # 每条消息最多几轮工具调用
KEEP_MESSAGES = 12  # 记忆窗口：system 之外只留最近 12 条

SYSTEM = (
    "你是会使用工具的助手。规则：\n"
    "1. 需要时间、计算、天气、查笔记时，调用工具，不要凭空编。\n"
    "2. 工具返回 ok=false 时先读 error：能改参数就改一次再试；"
    "改不了就如实告诉用户，不要拿同样的参数反复重试。\n"
    "3. 最终回答用中文，简洁，不要暴露工具名和 JSON。"
)


# ================== 1. 校验层（和 D4 一样）==================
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
        return {
            "ok": False,
            "error": f"参数不匹配：{e}。请严格按工具的 parameters 传参。",
        }
    except Exception as e:
        return {"ok": False, "error": f"执行出错：{type(e).__name__}: {e}"}

    # 工具自己说做不到，也算失败
    if isinstance(result, str) and any(t in result for t in BAD_TOKENS):
        return {"ok": False, "error": result}

    return {"ok": True, "data": result}


# ================== 2. 记忆裁剪 ==================
def trim(messages, keep=KEEP_MESSAGES):
    """保留 system + 最近 keep 条。切点必须落在 user 消息上，
    否则会把 tool 消息和它对应的那次调用切开，接口会报 400。"""
    if len(messages) <= keep + 1:
        return messages

    cut = len(messages) - keep
    while cut < len(messages) and messages[cut]["role"] != "user":
        cut += 1
    if cut >= len(messages):  # 找不到干净切点，这轮不裁
        return messages
    return [messages[0]] + messages[cut:]


# ================== 3. 一问一答（含工具循环）==================
def chat_once(user_text, messages):
    """把一句话丢给模型，需要工具就执行、回填、再问，直到它给出文字回答。"""
    messages.append({"role": "user", "content": user_text})

    for r in range(1, MAX_TOOL_ROUNDS + 1):
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS
        )
        msg = resp.choices[0].message

        # 统一转成 dict 存进历史，方便裁剪
        asst = {"role": "assistant", "content": msg.content}
        if msg.tool_calls:
            asst["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in msg.tool_calls
            ]
        messages.append(asst)

        if not msg.tool_calls:
            return msg.content

        for tc in msg.tool_calls:
            name = tc.function.name
            raw = tc.function.arguments or "{}"
            try:
                args = json.loads(raw)
            except json.JSONDecodeError as e:
                out = {"ok": False, "error": f"参数不是合法 JSON：{e}"}
            else:
                out = run_tool(name, args)

            print(f"  [第 {r} 轮] {name}({raw}) -> {json.dumps(out, ensure_ascii=False)}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(out, ensure_ascii=False),
                }
            )

    # 工具轮用完：不给工具，逼它用手上已有的结果作答
    print("  [收尾] 工具轮用完，强制出答案")
    resp = client.chat.completions.create(
        model=MODEL, messages=messages, tool_choice="none"
    )
    msg = resp.choices[0].message
    messages.append({"role": "assistant", "content": msg.content})
    return msg.content


# ================== 4. 命令行循环 ==================
def main():
    messages = [{"role": "system", "content": SYSTEM}]
    print("agent_v2 已启动。输入 /clear 清空历史，/exit 退出。")

    while True:
        try:
            text = input("\n你：").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            break

        if not text:
            continue
        if text in ("/exit", "/quit"):
            print("再见。")
            break
        if text == "/clear":
            messages = [messages[0]]
            print("历史已清空（system 保留）。")
            continue

        messages = trim(messages)
        answer = chat_once(text, messages)
        print(f"AI：{answer}")
        print(f"  [当前历史 {len(messages)} 条]")


if __name__ == "__main__":
    main()
