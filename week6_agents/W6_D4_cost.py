"""W6-D4 · 成本与调试：四种结构的调用次数 / 耗时对照

同一组 2 个问题，分别跑：
  单 Agent（W6-D2 直搜版，低分才改写）
  顺序（检索 → 写 → 校对）
  并行（向量 + 关键词 → RRF 合并 → 写）
  路由（判定 → doc / general）

输出一张表，回答「多 Agent 到底贵在哪、什么时候值得」。

【怎么跑】
    cd G:/DS-Bot/Workspace/learning/week0/code/week6_agents
    ..\\.venv\\Scripts\\Activate.ps1
    $env:PYTHONIOENCODING="utf-8"
    python W6_D4_cost.py
"""
import os
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "..", "week4_rag"))
sys.path.insert(0, BASE_DIR)

import rag    # noqa: E402

import W6_D2_bounds as m2   # noqa: E402 单 Agent（直搜 + 条件边）
import W6_D3_modes as m3    # noqa: E402 顺序 / 并行 / 路由

QUESTIONS = [
    "第 5 周学什么？",
    "Transformer 的注意力机制公式是什么？",
]


def run_single(question):
    """单 Agent：直搜（低分才改写）→ 写手。复用 W6-D2 的图。"""
    graph = m2.build_graph()
    t0 = time.time()
    result = graph.invoke({"question": question, "tries": 0})
    dt = time.time() - t0
    # 调用次数 = 改写次数 + 写手 1 次
    calls = result["tries"] + 1
    return result, calls, dt


def main():
    # 先预热一次（建库/连接），避免第一条包含冷启动
    print("预热中 ...")
    run_single(QUESTIONS[0])
    print("预热完成\n")

    rows = []   # (结构, 问题, 调用次数, 耗时)
    names = [
        ("单 Agent（直搜+条件边）", run_single),
        ("顺序（+校对）", m3.run_sequential),
        ("并行（向量+关键词 RRF）", m3.run_parallel),
        ("路由（doc/general）", m3.run_routed),
    ]

    for q in QUESTIONS:
        print("=" * 70)
        print(f"问题：{q}")
        print("=" * 70)
        for label, fn in names:
            res, calls, dt = fn(q)
            rows.append((label, q, calls, dt))
            print(f"  >> {label}: {calls} 次调用, {dt:.1f}s\n")

    # ── 合计表 ──
    print("=" * 70)
    print(f"{'结构':<26}{'问题':<30}{'调用':<6}{'耗时':<8}")
    for label, q, calls, dt in rows:
        print(f"{label:<26}{q[:24]:<30}{calls:<6}{dt:.1f}s")

    print("\n按结构合计：")
    for label, _ in names:
        rs = [r for r in rows if r[0] == label]
        print(f"{label:<26} 总调用 {sum(r[2] for r in rs):<3} 总耗时 {sum(r[3] for r in rs):.1f}s")


if __name__ == "__main__":
    main()
