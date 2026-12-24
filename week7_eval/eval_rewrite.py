"""W7-D3 · 对照实验：打开 W5 条件边改写，跑同一套 25 题

【改前】eval.py（直搜，不改写）：20/20、0.7s、834 token（昨天基线）
        今天加 5 题后：24/25、0.7s、839 token
【改后】本脚本：分数 < 0.55 → 改写问题 → 重检索（最多 2 次，同 W5 条件边）

比三项：答对数 / 平均耗时 / 平均 token（含改写调用）。
有对比数字才允许说「改对了 / 改错了」——W7 验证门槛。

【怎么跑】
    cd G:/DS-Bot/Workspace/learning/week0/code/week7_eval
    ..\\.venv\\Scripts\\Activate.ps1
    $env:PYTHONIOENCODING="utf-8"
    python eval_rewrite.py
"""
import json
import os
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "..", "week4_rag"))

import rag    # noqa: E402
import store  # noqa: E402

TESTSET = os.path.join(BASE_DIR, "testset.json")
BUDGET = 40000

NO_MARKERS = ["没提到", "没有提到", "未提及", "没有相关", "无法根据", "没有这方面", "资料中没有"]
PRICE_IN = 2.0
PRICE_OUT = 8.0

THRESHOLD = 0.55
MAX_TRIES = 2

REWRITE_PROMPT = """下面这个问题在一份技术文档里没有检索到相关内容。
请把它改写成一个更容易在文档中被搜到的问法：换成文档里可能用的术语，或说得更具体。
只输出改写后的问题本身，不要解释，不要引号，不要换行。

原问题：{q}"""


def judge(answer, item):
    if item["kind"] == "has_answer":
        return all(k in answer for k in item["expect"])
    return any(m in answer for m in NO_MARKERS)


def call_llm(messages, model=None):
    """调一次模型，返回 (content, prompt_tokens, completion_tokens)。"""
    resp = rag.llm.chat.completions.create(
        model=model or rag.CHAT_MODEL,
        messages=messages,
        temperature=0,
    )
    u = resp.usage
    return resp.choices[0].message.content, u.prompt_tokens, u.completion_tokens


def ask(question, db):
    """带改写的 RAG：直搜 → 低分改写 → 重搜 → 生成。

    返回 (answer, 耗时, 输入 token, 输出 token, 改写次数)
    """
    t0 = time.time()
    q = question
    tries = 0
    ti = to = 0

    while True:
        hits = store.search(db, q, k=3)
        top = hits[0][1] if hits else 0.0
        if top >= THRESHOLD or tries >= MAX_TRIES:
            break

        # 改写（算进 token）
        content, a, b = call_llm([{"role": "user", "content": REWRITE_PROMPT.format(q=q)}])
        ti += a
        to += b
        q = content.strip().strip('"').strip()
        tries += 1

    # 生成（用改写后的问题 + 最后一次的 hits）
    prompt = rag.build_prompt(q, hits)
    ans, a, b = call_llm([
        {"role": "system", "content": rag.SYSTEM},
        {"role": "user", "content": prompt},
    ])
    ti += a
    to += b

    return ans, time.time() - t0, ti, to, tries


def main():
    with open(TESTSET, "r", encoding="utf-8") as f:
        items = json.load(f)

    db = store.build()

    ok = done = 0
    ti = to = 0
    total_dt = 0.0
    rewrites = 0

    print(f"测试集 {len(items)} 条，预算 {BUDGET} token，改写阈值 {THRESHOLD}（最多 {MAX_TRIES} 次）\n")

    for it in items:
        ans, dt, a, b, tries = ask(it["question"], db)
        passed = judge(ans, it)
        ok += passed
        done += 1
        ti += a
        to += b
        total_dt += dt
        rewrites += tries

        print(f"[{it['id']:02d}] {'✓' if passed else '✗'} {it['kind']:<10} "
              f"{dt:4.1f}s  in={a:<5} out={b:<4} rw={tries}  {it['question']}")

        if ti + to >= BUDGET:
            print(f"\n预算 {BUDGET} 到，停止（已跑 {done}/{len(items)} 条）")
            break

    total = ti + to
    cost = ti / 1e6 * PRICE_IN + to / 1e6 * PRICE_OUT
    print("\n" + "=" * 70)
    print(f"跑完：{done}/{len(items)} 条")
    print(f"答对率：{ok}/{done} = {ok/done*100:.0f}%")
    print(f"平均耗时：{total_dt/done:.1f}s")
    print(f"平均 token：{total/done:.0f}（in {ti/done:.0f} / out {to/done:.0f}）")
    print(f"总 token：{total}   估算花费：约 {cost:.4f} 元")
    print(f"改写总次数：{rewrites}")


if __name__ == "__main__":
    main()
