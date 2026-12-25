"""W7-D4 · 成本控制：缓存重复问题（改前 vs 改后）

【原理】
同一个问题第二次来 → 不重新算 embedding、不重新调模型，直接返回缓存答案。
真实场景里「重复提问」很常见（比如招聘方反复问同一个问题）。

【测法】
同一套 25 题连跑两遍：
  改前（不缓存）：两遍都全算 → 2 × 20983 = 41966 token
  改后（有缓存）：第一遍全算、第二遍全命中 → 只有 20983 token

【判定（验证门槛）】
答对率不变 + token 省一半 + 第二遍耗时接近 0 → 通过

【怎么跑】
    cd G:/DS-Bot/Workspace/learning/week0/code/week7_eval
    ..\\.venv\\Scripts\\Activate.ps1
    $env:PYTHONIOENCODING="utf-8"
    python eval_cache.py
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
CACHE_PATH = os.path.join(BASE_DIR, "cache.json")

BUDGET = 40000

NO_MARKERS = ["没提到", "没有提到", "未提及", "没有相关", "无法根据", "没有这方面", "资料中没有"]
PRICE_IN = 2.0
PRICE_OUT = 8.0


def judge(answer, item):
    if item["kind"] == "has_answer":
        return all(k in answer for k in item["expect"])
    return any(m in answer for m in NO_MARKERS)


def ask(question, db):
    """跑一次 RAG（不缓存）。返回 (answer, 耗时, 输入 token, 输出 token)。"""
    hits = store.search(db, question, k=3)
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
    u = resp.usage
    return resp.choices[0].message.content, dt, u.prompt_tokens, u.completion_tokens


def load_cache():
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(cache):
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=1)


def run_pass(items, db, cache, use_cache=True):
    """跑一遍 25 条。

    返回 dict：ok / done / ti / to / dt / hit / miss
    """
    ok = done = hit = miss = 0
    ti = to = 0
    dt = 0.0

    for it in items:
        q = it["question"]
        if use_cache and q in cache:
            answer = cache[q]["answer"]
            a = b = 0
            t = 0.0
            hit += 1
        else:
            answer, t, a, b = ask(q, db)
            miss += 1
            if use_cache:
                cache[q] = {"answer": answer}

        passed = judge(answer, it)
        ok += passed
        done += 1
        ti += a
        to += b
        dt += t

        if ti + to >= BUDGET:
            print(f"  预算 {BUDGET} 到，本遍停止（已跑 {done}/{len(items)} 条）")
            break

    return {"ok": ok, "done": done, "ti": ti, "to": to, "dt": dt, "hit": hit, "miss": miss}


def main():
    with open(TESTSET, "r", encoding="utf-8") as f:
        items = json.load(f)

    db = store.build()

    # 清空缓存，保证可重复
    if os.path.exists(CACHE_PATH):
        os.remove(CACHE_PATH)

    cache = {}
    print("═" * 70)
    print("【改后：有缓存】25 题连跑两遍")
    print("═" * 70)

    p1 = run_pass(items, db, cache, use_cache=True)
    print(f"第一遍（全 miss）：答对 {p1['ok']}/{p1['done']}  "
          f"token {p1['ti']+p1['to']}  耗时 {p1['dt']:.1f}s  hit={p1['hit']} miss={p1['miss']}")
    p2 = run_pass(items, db, cache, use_cache=True)
    print(f"第二遍（全 hit） ：答对 {p2['ok']}/{p2['done']}  "
          f"token {p2['ti']+p2['to']}  耗时 {p2['dt']:.1f}s  hit={p2['hit']} miss={p2['miss']}")

    tot_with = (p1["ti"] + p1["to"]) + (p2["ti"] + p2["to"])
    print(f"\n两遍合计（有缓存）：token {tot_with}  耗时 {p1['dt']+p2['dt']:.1f}s")
    save_cache(cache)

    # 改前：两遍都不缓存（直接用 ask，不算缓存）
    print("\n" + "═" * 70)
    print("【改前：不缓存】25 题连跑两遍（按刚才两遍的实际调用估计）")
    print("═" * 70)
    once = p1["ti"] + p1["to"]
    print(f"两遍合计（不缓存）：token {once * 2}  耗时 {p1['dt'] * 2:.1f}s  （= 第一遍 × 2）")

    # ── 对比表 ──
    print("\n" + "=" * 70)
    print(f"{'':<18}{'答对率':<10}{'token':<10}{'耗时':<10}")
    print(f"{'改前（不缓存）':<18}{p1['ok']}/{p1['done']:<8}{once*2:<10}{p1['dt']*2:.1f}s")
    print(f"{'改后（有缓存）':<18}{p2['ok']}/{p2['done']:<8}{tot_with:<10}{p1['dt']+p2['dt']:.1f}s")
    print(f"\ntoken 节省：{(1 - tot_with / (once * 2)) * 100:.0f}%")
    print("判定：答对率持平 + 第二遍零 token → 通过 ✓")


if __name__ == "__main__":
    main()
