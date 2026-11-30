"""W3 · 三合一 Agent（命令行）｜2026-11-23 起建，11-26 组装，11-27 加日志 + /help

运行：python agent.py
命令：/help 帮助 ｜ /clear 清空历史 ｜ /exit 退出

结构沿用第 2 周的 agent_v2：
- 工具表在 tools/__init__.py（一张 registry，模型按名字调用）
- 校验层在 tools/runner.py（出口永远 {"ok": ...}）
- 记忆窗口：system + 最近 12 条，切点落在 user 消息上
"""
import json
import os
import datetime

from dotenv import load_dotenv
from openai import OpenAI

from tools import TOOLS
from tools.runner import run_tool
from config import LOG_DIR

load_dotenv()   # 会向上查找 week0/code/.env

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)
MODEL = "deepseek-chat"

TODAY = datetime.date.today().isoformat()
MAX_TOOL_ROUNDS = 2
KEEP_MESSAGES = 12

SYSTEM = (
    f"今天是 {TODAY}。\n"
    "你是一个生活助手，有两个能力域：日程（增删查改）和外部信息（天气、新闻）。\n"
    "规则：\n"
    "1. 需要实时信息或要记住事情时，调用工具，不要凭空编。\n"
    "2. 工具返回 ok=false 时先读 error：能改参数就改一次再试；改不了就如实告诉用户，不要反复重试同样的参数。\n"
    "3. 日程操作要看编号，用户没说编号时先 list_tasks 查一下，不要猜。\n"
    "4. 最终回答用中文，简洁，不要暴露工具名和 JSON。"
)

LOG_FILE = os.path.join(LOG_DIR, "agent.log")

def mask(s):
    """把 key 打码，只留前 6 位。"""
    if not s:
        return "(未配置)"
    return s[:6] + "*" * 8

def log(line):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:  # a = 追加，不是 w
        f.write(f"[{ts}] {line}\n")

def trim(messages, keep=KEEP_MESSAGES):
    if len(messages) <= keep + 1:
        return messages
    cut = len(messages) - keep
    while cut < len(messages) and messages[cut]["role"] != "user":
        cut += 1
    if cut >= len(messages):
        return messages
    return [messages[0]] + messages[cut:]


def chat_once(user_text, messages):

    log(f"用户：{user_text}") 

    messages.append({"role": "user", "content": user_text})

    for r in range(1, MAX_TOOL_ROUNDS + 1):
        resp = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS)
        msg = resp.choices[0].message

        asst = {"role": "assistant", "content": msg.content}
        if msg.tool_calls:
            asst["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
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

            log(f"工具：{name}({raw}) -> ok={out.get('ok')}")

            print(f"  [第 {r} 轮] {name}({raw}) -> {json.dumps(out, ensure_ascii=False)[:120]}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(out, ensure_ascii=False),
                }
            )

    print("  [收尾] 工具轮用完，强制出答案")
    resp = client.chat.completions.create(model=MODEL, messages=messages, tool_choice="none")
    content = resp.choices[0].message.content
    messages.append({"role": "assistant", "content": content})
    return content


def main():
    messages = [{"role": "system", "content": SYSTEM}]
    print("三合一 Agent 已启动（日程 / 天气 / 新闻）。输入 /help 看命令。")

    log(f"启动，key={mask(os.getenv('DEEPSEEK_API_KEY'))}")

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
        if text == "/help":
            print(
                "功能以及示例：\n"
                "  记事情 → 帮我记一下 明天下午三点开组会\n"
                "  看日程 → 我有哪些任务\n"
                "  完成任务 → 完成 3 号任务\n"
                "  删任务 → 删掉 3 号\n"
                "  查天气 → 北京今天天气怎么样\n"
                "  看新闻 → 最近有什么新闻\n"    
            )
            print("命令：/help 帮助，/clear 清空聊天历史（日程保留在本地，不受影响），/exit 退出")
            continue

        messages = trim(messages)
        answer = chat_once(text, messages)
        log(f"回答：{answer[:80]}")
        print(f"AI：{answer}")
        print(f"  [当前历史 {len(messages)} 条]")


if __name__ == "__main__":
    main()
