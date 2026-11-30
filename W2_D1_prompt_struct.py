"""W2-D1 · 2026-11-16 · 结构化 Prompt：让模型稳定输出 JSON
运行：python W2_D1_prompt_struct.py

今天的任务：把这个脚本改到「5 句话全部 json.loads 成功」。
要改的只有 SYSTEM_PROMPT 那一段文字，代码逻辑一行都不用动。

目标格式（固定）：
    {"topic": "工作|学习|生活", "urgency": 1-3 的整数}
"""
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)
MODEL = "deepseek-chat"

# ===== 你要改的就是这里 =====
SYSTEM_PROMPT = """你是一个任务分类器,不作任何解释,只输出json,输出示例:{"topic": "工作|学习|生活", "urgency": 1-3 的整数}"""
# =========================

CASES = [
    "明天要交年度总结，我还没动笔",
    "周末想去爬山，想看看天气怎么样",
    "三个月内我要能独立做一个 RAG 项目",
    "房东说明天来收房租",
    "帮我想三个公众号标题",
]


def main():
    ok = 0
    for i, text in enumerate(CASES, 1):
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
        )
        raw = resp.choices[0].message.content
        print(f"\n--- 第 {i} 条 ---")
        print("输入：", text)
        print("原始：", raw)
        try:
            data = json.loads(raw)
            print("解析成功：", data)
            ok += 1
        except json.JSONDecodeError as e:
            print("解析失败：", e)

    print(f"\n===== 结果：{ok}/{len(CASES)} 条解析成功 =====")


if __name__ == "__main__":
    main()
