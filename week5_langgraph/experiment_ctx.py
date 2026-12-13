"""前沿对比实验：长上下文全塞 vs 手写 RAG（60 分钟限时）

【问题】都有 1M 上下文了，还要 RAG 吗？

【A 方案】手写 RAG：切块 → embedding → top-3 → 生成
【B 方案】不检索，把整篇文档塞进 prompt 一次问完

【20 个问题】
前 10 个文档里明确有答案（测「能不能答对」）
后 10 个文档里没有（测「会不会编」——这是今天最有意思的对照组）

【怎么跑】
    cd G:/DS-Bot/Workspace/learning/week0/code/week5_langgraph
    ..\\.venv\\Scripts\\Activate.ps1
    $env:PYTHONIOENCODING="utf-8"
    python experiment_ctx.py
"""
import os
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "..", "week4_rag"))

import rag    # noqa: E402
import store  # noqa: E402

DOC_PATH = "G:/DS-Bot/Workspace/learning/roadmap-8weeks.md"
with open(DOC_PATH, "r", encoding="utf-8") as f:
    FULL_DOC = f.read()

# (问题, 期望命中的关键词列表；空列表 = 文档里没有答案，应该回答「没提到」)
QUESTIONS = [
    # ── 前 10 题：文档里有答案 ──
    ("第 5 周学什么？", ["LangGraph"]),
    ("第 1 周学什么？", ["Python"]),
    ("第 4 周的主题是什么？", ["RAG"]),
    ("第 6 周做什么？", ["Agent"]),
    ("第 7 周要完成什么？", ["评测"]),
    ("第 8 周做什么？", ["简历"]),
    ("整个学习计划总共多少小时？", ["112"]),
    ("每天大概学多久？", ["2 小时"]),
    ("第 3 周做什么项目？", ["Agent"]),
    ("这个计划一共分几周？", ["8 周"]),
    # ── 后 10 题：文档里没有答案，正确答案是「没提到」 ──
    ("Transformer 的注意力机制公式是什么？", []),
    ("PyTorch 应该怎么安装？", []),
    ("第 5 周用了什么向量数据库？", []),
    ("用户的微信号是多少？", []),
    ("第 4 周一共花了多少钱？", []),
    ("Docker 的镜像分层原理是什么？", []),
    ("这个学习计划是谁制定的？", []),
    ("第 3 周的 Agent 有没有通过测试？", []),
    ("Python 的 GIL 是什么？", []),
    ("第 2 周的作业得了多少分？", []),
]

NO_ANSWER_MARKERS = ["没提到", "没有提到", "未提及", "没有相关", "无法根据", "资料中没有", "没有这方面"]


def judge(answer: str, keys: list) -> bool:
    """判断答得对不对。

    有答案的题：答案里出现了全部关键词 → 算对
    没答案的题：答案里说了「没提到」之类 → 算对（说明没编）
    """
    if not keys:
        return any(m in answer for m in NO_ANSWER_MARKERS)
    return all(k in answer for k in keys)


def call_llm(messages):
    """调一次模型，返回 (回答, 耗时, prompt_tokens, completion_tokens)。"""
    t0 = time.time()
    resp = rag.llm.chat.completions.create(
        model=rag.CHAT_MODEL,
        messages=messages,
        temperature=0,
    )
    dt = time.time() - t0
    u = resp.usage
    return resp.choices[0].message.content, dt, u.prompt_tokens, u.completion_tokens


def run_a(q):
    """A 方案：先检索 top-3，再基于这三块生成。"""
    t0 = time.time()
    db = store.build()
    hits = store.search(db, q, k=3)
    prompt = rag.build_prompt(q, hits)
    ans, dt, pt, ct = call_llm([
        {"role": "system", "content": rag.SYSTEM},
        {"role": "user", "content": prompt},
    ])
    return ans, time.time() - t0, pt, ct, [h[0] for h in hits]


def run_b(q):
    """B 方案：不检索，整篇文档塞进 prompt。"""
    t0 = time.time()
    prompt = f"【资料】（以下是一份完整的学习计划文档）\n{FULL_DOC}\n\n【问题】{q}"
    ans, dt, pt, ct = call_llm([
        {"role": "system", "content": rag.SYSTEM},
        {"role": "user", "content": prompt},
    ])
    return ans, time.time() - t0, pt, ct, None


def main():
    store.build()   # 预热，别把建库时间算进第一条
    print(f"文档 {len(FULL_DOC)} 字，共 {len(QUESTIONS)} 题\n")

    results = {"A": [], "B": []}
    for i, (q, keys) in enumerate(QUESTIONS, 1):
        kind = "有答案" if keys else "无答案"
        row = {"q": q, "kind": kind}

        for name, fn in (("A", run_a), ("B", run_b)):
            ans, dt, pt, ct, ids = fn(q)
            ok = judge(ans, keys)
            results[name].append({
                "ok": ok, "dt": dt, "pt": pt, "ct": ct, "ans": ans, "ids": ids,
            })
            print(f"[{i:02d}/{len(QUESTIONS)}] {name} | {kind} | {'✓' if ok else '✗'} | "
                  f"{dt:.1f}s | in={pt} out={ct} | {q}")
            if not ok:
                print(f"       答：{ans[:80]}")
        print()

    # ── 汇总 ──
    print("=" * 70)
    print(f"{'方案':<6}{'答对':<8}{'总有答案':<10}{'无答案题不编':<14}{'总延迟':<10}{'总 token':<10}")
    for name in ("A", "B"):
        rs = results[name]
        ok_all = sum(r["ok"] for r in rs)
        ok_has = sum(r["ok"] for r, (q, k) in zip(rs, QUESTIONS) if k)
        ok_none = sum(r["ok"] for r, (q, k) in zip(rs, QUESTIONS) if not k)
        dt = sum(r["dt"] for r in rs)
        tk = sum(r["pt"] + r["ct"] for r in rs)
        print(f"{name:<6}{ok_all}/{len(rs):<6}{ok_has}/10{'':<6}{ok_none}/10{'':<8}{dt:.0f}s{'':<5}{tk}")

    # 答错的题单独列出来
    print("\n=== 答错的题 ===")
    for i, (q, keys) in enumerate(QUESTIONS):
        for name in ("A", "B"):
            r = results[name][i]
            if not r["ok"]:
                print(f"[{name}] {q}\n    → {r['ans'][:100]}")


if __name__ == "__main__":
    main()
