"""W4-D5 · 最小 RAG 闭环：检索 -> 塞进 prompt -> 生成回答

链路：问题 -> search 拿 top-k 块 -> 拼成【资料】-> 模型只根据资料回答
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

import store

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 第 2 周的教训：必须给路径，否则静默不加载
load_dotenv(os.path.join(BASE_DIR, "..", ".env"))

# 生成用 DeepSeek，embedding 用百炼（在 store.py 里），两把 key 各管各的
llm = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)
CHAT_MODEL = "deepseek-chat"

SYSTEM = """你是一个只根据给定资料回答问题的助手。

规则：
1. 只使用【资料】里的内容回答，不要用你自己的知识补充。
2. 资料里没有答案时，直接回答「资料里没提到」，不要猜、也不要编。
3. 回答里标出你用的是哪个片段，例如 [片段2]。"""


def build_prompt(question, hits):
    """把检索到的块拼成【资料】+【问题】。hits: [(块号, 分数, 文本)]"""
    parts = []
    for n, (sid, score, text) in enumerate(hits, 1):
        parts.append(f"【片段{n}】(块号 {sid}，相似度 {score:.3f})\n{text}")
    return "【资料】\n" + "\n\n".join(parts) + f"\n\n【问题】{question}"


def answer(question, k=3):
    """完整走一遍：检索 -> 拼 prompt -> 生成。返回 (回答, 用到的块)。"""
    db = store.build()
    hits = store.search(db, question, k=k)
    prompt = build_prompt(question, hits)

    resp = llm.chat.completions.create(
        model=CHAT_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    return resp.choices[0].message.content, hits


if __name__ == "__main__":
    questions = [
        "第 5 周学什么？",
        "评测和部署要花多少小时？",
        "第 4 周做 RAG 时用了什么向量库？",
    ]
    for q in questions:
        ans, hits = answer(q)
        print(f"=== 问题：{q}")
        print(f"用到块：{[h[0] for h in hits]}  分数：{[round(h[1], 3) for h in hits]}")
        print(f"回答：{ans}\n")
