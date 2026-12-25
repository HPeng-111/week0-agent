"""W7-D2 · 评测脚本：跑 20 条测试集，出答对率 / 平均耗时 / 平均 token / 花费

【流程】
    testset.json（20 条） → 逐条跑 RAG → 按规则判对错 → 记录耗时与 token → 汇总
    （每次请求带 usage，可以拿到 prompt_tokens / completion_tokens）

【预算】
    总 token 超过 BUDGET（默认 40,000）就 break，打印已有结果。
    预算到不是失败——先把跑出来的数字当成结果。

【怎么跑】
    cd G:/DS-Bot/Workspace/learning/week0/code/week7_eval
    ..\\.venv\\Scripts\\Activate.ps1
    $env:PYTHONIOENCODING="utf-8"
    python eval.py
"""
import json
import os
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "..", "week4_rag"))

import rag    # noqa: E402   llm / CHAT_MODEL / build_prompt / SYSTEM
import store  # noqa: E402   build / search

TESTSET = os.path.join(BASE_DIR, "testset.json")

# 预算上限（W7-D1 定的）：20 条一轮最多花 40,000 token
BUDGET = 40000

# 判定「没用答案」的标志词（no_answer 题答这些算对）
NO_MARKERS = ["没提到", "没有提到", "未提及", "没有相关", "无法根据", "没有这方面", "资料中没有"]

# 单价（元 / 百万 token），用于估算花费；来源：deepseek-chat 公开价
PRICE_IN = 2.0
PRICE_OUT = 8.0


def judge(answer: str, item: dict) -> bool:
    """按规则判对错。

    has_answer：答案含 expect 里**全部**关键词 → 对
    no_answer ：答案出现「没提到」等 → 对（说明没编）
    """
    if item["kind"] == "has_answer":
        return all(k in answer for k in item["expect"])
    return any(m in answer for m in NO_MARKERS)


def ask(question: str):
    """跑一次 RAG：检索 top-3 → 拼 prompt → 生成。

    返回： (answer, 耗时秒, 输入 token, 输出 token)
    """
    db = store.build()
    hits = store.search(db, question, k=5)   # k=3→5：修 [25] 检索没召回（24/25→25/25），token +54%
    prompt = rag.build_prompt(question, hits)

    t0 = time.time()
    resp = rag.llm.chat.completions.create(
        model=rag.CHAT_MODEL,
        messages=[
            {"role": "system", "content": rag.SYSTEM},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    dt = time.time() - t0

    answer = resp.choices[0].message.content
    u = resp.usage
    return answer, dt, u.prompt_tokens, u.completion_tokens


def main():
    with open(TESTSET, "r", encoding="utf-8") as f:
        items = json.load(f)

    store.build()   # 预热，别把建库/读缓存时间算进第一条

    ok = 0
    tok_in = 0
    tok_out = 0
    total_dt = 0.0
    done = 0

    print(f"测试集 {len(items)} 条，预算 {BUDGET} token\n")

    for it in items:
        answer, dt, ti, to = ask(it["question"])
        passed = judge(answer, it)
        ok += passed
        tok_in += ti
        tok_out += to
        total_dt += dt
        done += 1

        print(f"[{it['id']:02d}] {'✓' if passed else '✗'} {it['kind']:<10} "
              f"{dt:4.1f}s  in={ti:<5} out={to:<4}  {it['question']}")

        if tok_in + tok_out >= BUDGET:
            print(f"\n预算 {BUDGET} 到，停止（已跑 {done}/{len(items)} 条）")
            break

    # ── 汇总 ──
    total = tok_in + tok_out
    cost = tok_in / 1e6 * PRICE_IN + tok_out / 1e6 * PRICE_OUT
    print("\n" + "=" * 70)
    print(f"跑完：{done}/{len(items)} 条")
    print(f"答对率：{ok}/{done} = {ok/done*100:.0f}%")
    print(f"平均耗时：{total_dt/done:.1f}s")
    print(f"平均 token：{total/done:.0f}（in {tok_in/done:.0f} / out {tok_out/done:.0f}）")
    print(f"总 token：{total}   估算花费：约 {cost:.4f} 元")
    print(f"折合单次：约 {cost/done:.4f} 元")


if __name__ == "__main__":
    main()
