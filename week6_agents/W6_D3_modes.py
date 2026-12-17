"""W6-D3 · 协作模式三选：顺序 / 并行 / 路由

同一个问题（第 5 周学什么？），三种结构各跑一遍，比**调用次数 + 延迟**。

【顺序】retriever → writer → checker
    多一个「校对员」角色：检查答案有没有资料依据。多一次模型调用。

【并行】vector_retriever ┐
       keyword_retriever ┴→ merge → writer
    两个检索员查不同来源（向量检索 / 字面关键词），结果合并去重。

【路由】router ─┬→ doc_agent（检索+写）
                └→ general_agent（直接答）
    先判问题该交给谁；判错有兜底（非法路由值 → doc_agent）。

【怎么跑】
    cd G:/DS-Bot/Workspace/learning/week0/code/week6_agents
    ..\\.venv\\Scripts\\Activate.ps1
    $env:PYTHONIOENCODING="utf-8"
    python W6_D3_modes.py
"""
import os
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "..", "week4_rag"))

from typing import TypedDict  # noqa: E402

from langgraph.graph import END, START, StateGraph  # noqa: E402

import rag    # noqa: E402
import store  # noqa: E402

# ── 全局计数器：记录模型调用次数 ──
CALLS = 0


def llm_call(messages, model=None):
    """包一层，用来数调用次数。"""
    global CALLS
    CALLS += 1
    return rag.llm.chat.completions.create(
        model=model or rag.CHAT_MODEL,
        messages=messages,
        temperature=0,
    )


def answer_from_hits(question, hits):
    """公共的「基于资料回答」函数：检索类的角色共用。"""
    prompt = rag.build_prompt(question, hits)
    resp = llm_call([
        {"role": "system", "content": rag.SYSTEM},
        {"role": "user", "content": prompt},
    ])
    return resp.choices[0].message.content


# ══════════════════════════════════════════════════════════════
# 一、顺序：retriever → writer → checker
# ══════════════════════════════════════════════════════════════

class SeqState(TypedDict):
    """顺序模式的状态。

    字段：
        question: 问题
        hits:     检索结果
        answer:   写手的回答
        verdict:  校对员的结论（"通过" / "有编造"）
    """
    question: str
    hits: list
    answer: str
    verdict: str


def seq_retriever(state: SeqState) -> dict:
    """角色①：检索员（直搜，不调模型）。"""
    db = store.build()
    hits = store.search(db, state["question"], k=3)
    return {"hits": hits}


def seq_writer(state: SeqState) -> dict:
    """角色②：写手。根据 hits 回答。"""
    ans = answer_from_hits(state["question"], state["hits"])
    return {"answer": ans}


def seq_checker(state: SeqState) -> dict:
    """角色③：校对员（**新增**）。

    读：question, answer, hits
    写：{"verdict": "通过" | "有编造：..."}
    只检查答案是否都有资料支撑，不写新答案。
    """
    prompt = f"""下面是一个问答的【资料】和【回答】。
请检查回答是否忠实于资料。

- 回答的每条信息都有资料支撑 → 通过
- 回答是「资料里没提到」：
    · 资料里确实没有相关内容 → 通过
    · 资料里其实有相关内容，回答却说没提到 → 输出「漏答：资料里有…」
- 回答有资料里没有的具体内容 → 输出「有编造：…」

【资料】
{chr(10).join(h[2][:400] for h in state["hits"])}

【回答】
{state["answer"]}"""

    resp = llm_call([{"role": "user", "content": prompt}])
    verdict = resp.choices[0].message.content.strip()
    return {"verdict": verdict[:120]}


def run_sequential(question):
    """顺序模式：检索 → 写 → 校对。"""
    global CALLS
    CALLS = 0
    t0 = time.time()

    builder = StateGraph(SeqState)
    builder.add_node("retriever", seq_retriever)
    builder.add_node("writer", seq_writer)
    builder.add_node("checker", seq_checker)
    builder.add_edge(START, "retriever")
    builder.add_edge("retriever", "writer")
    builder.add_edge("writer", "checker")
    builder.add_edge("checker", END)
    graph = builder.compile()

    result = graph.invoke({"question": question})
    dt = time.time() - t0

    print(f"  校对员结论：{result['verdict']}")
    print(f"  调用 {CALLS} 次 | 耗时 {dt:.1f}s")
    return result, CALLS, dt


# ══════════════════════════════════════════════════════════════
# 二、并行：vector_retriever + keyword_retriever → merge → writer
# ══════════════════════════════════════════════════════════════

class ParState(TypedDict):
    """并行模式的状态。

    字段：
        question:    问题
        hits_vec:    向量检索的结果
        hits_kw:     关键词检索的结果
        hits_merged: 合并去重后的结果
        answer:      写手的回答
    """
    question: str
    hits_vec: list
    hits_kw: list
    hits_merged: list
    answer: str


def par_vec_retriever(state: ParState) -> dict:
    """检索员 A：向量检索（语义）。"""
    db = store.build()
    return {"hits_vec": store.search(db, state["question"], k=3)}


def par_kw_retriever(state: ParState) -> dict:
    """检索员 B：关键词检索（字面）。

    做法：把问题按非中文/空格切成词，统计每块命中的词数，取前 3。
    比向量检索更「死板」但能抓住精确实体（第 N 周、LangGraph）。
    """
    db = store.build()
    words = [w for w in state["question"].replace("？", " ").replace("?", " ").split() if w]
    scored = []
    for item in db:
        hits = sum(1 for w in words if w in item["text"])
        if hits:
            scored.append((hits, item["id"]))
    scored.sort(reverse=True)
    top = scored[:3]
    return {"hits_kw": [(sid, float(n), db[sid]["text"]) for n, sid in top]}


def par_merge(state: ParState) -> dict:
    """合并员：按名次融合（RRF），不比较原始分数。"""
    scores = {}
    for hits in (state["hits_vec"], state["hits_kw"]):
        for rank, (sid, score, text) in enumerate(hits, 1):
            scores[sid] = scores.get(sid, 0) + 1.0 / (60 + rank)

    top = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:3]
    db = store.build()
    hits = [(sid, sc, db[sid]["text"]) for sid, sc in top]
    print(f"  [合并] → {[h[0] for h in hits]}")
    return {"hits_merged": hits}


def par_writer(state: ParState) -> dict:
    """写手：基于合并结果回答。"""
    ans = answer_from_hits(state["question"], state["hits_merged"])
    return {"answer": ans}


def run_parallel(question):
    """并行模式：两个检索员同时跑，合并后写。"""
    global CALLS
    CALLS = 0
    t0 = time.time()

    builder = StateGraph(ParState)
    builder.add_node("vec", par_vec_retriever)
    builder.add_node("kw", par_kw_retriever)
    builder.add_node("merge", par_merge)
    builder.add_node("writer", par_writer)

    # 并行：START 同时连到两个检索员；两个检索员都连到 merge
    builder.add_edge(START, "vec")
    builder.add_edge(START, "kw")
    builder.add_edge("vec", "merge")
    builder.add_edge("kw", "merge")
    builder.add_edge("merge", "writer")
    builder.add_edge("writer", END)
    graph = builder.compile()

    result = graph.invoke({"question": question})
    dt = time.time() - t0

    print(f"  向量命中：{[h[0] for h in result['hits_vec']]}")
    print(f"  关键词命中：{[h[0] for h in result['hits_kw']]}")
    print(f"  合并后：{[h[0] for h in result['hits_merged']]}")
    print(f"  调用 {CALLS} 次 | 耗时 {dt:.1f}s")
    return result, CALLS, dt


# ══════════════════════════════════════════════════════════════
# 三、路由：router → doc_agent / general_agent
# ══════════════════════════════════════════════════════════════

class RouteState(TypedDict):
    """路由模式的状态。

    字段：
        question: 问题
        route:    路由结果 "doc" / "general"
        hits:     文档检索结果
        answer:   最终回答
    """
    question: str
    route: str
    hits: list
    answer: str


ROUTER_PROMPT = """你是一个路由器。判断用户的问题属于哪一类：
- 如果问题是在问一份「8 周 AI 学习计划」文档里的内容（周次、主题、时间安排等）→ 只输出 doc
- 其他（闲聊、通用知识、问你自己）→ 只输出 general
只输出 doc 或 general，不要解释。"""


def router_node(state: RouteState) -> dict:
    """路由员：判断问题该交给谁。

    返回：
        {"route": "doc" | "general"} —— 兜底：任何非法输出都归到 doc
    """
    resp = llm_call([
        {"role": "system", "content": ROUTER_PROMPT},
        {"role": "user", "content": state["question"]},
    ])
    raw = resp.choices[0].message.content.strip().lower()
    route = "general" if "general" in raw else "doc"     # 兜底：不认得的归 doc
    print(f"  [路由] 判断={route!r}（原始输出={raw!r}）")
    return {"route": route}


def doc_agent(state: RouteState) -> dict:
    """文档 Agent：检索 + 写（复用检索与生成）。"""
    db = store.build()
    hits = store.search(db, state["question"], k=3)
    ans = answer_from_hits(state["question"], hits)
    return {"answer": ans, "hits": hits}


def general_agent(state: RouteState) -> dict:
    """通用 Agent：不检索，直接答。"""
    resp = llm_call([
        {"role": "system", "content": "你是一个简洁的中文助手。直接回答问题。"},
        {"role": "user", "content": state["question"]},
    ])
    return {"answer": resp.choices[0].message.content}


def run_routed(question):
    """路由模式：先判交给谁，再走分支。"""
    global CALLS
    CALLS = 0
    t0 = time.time()

    builder = StateGraph(RouteState)
    builder.add_node("router", router_node)
    builder.add_node("doc", doc_agent)
    builder.add_node("general", general_agent)

    builder.add_edge(START, "router")
    builder.add_conditional_edges(
        "router",
        lambda s: s["route"],
        {"doc": "doc", "general": "general"},
    )
    builder.add_edge("doc", END)
    builder.add_edge("general", END)
    graph = builder.compile()

    result = graph.invoke({"question": question})
    dt = time.time() - t0

    print(f"  实际走的分支：{result['route']}")
    print(f"  调用 {CALLS} 次 | 耗时 {dt:.1f}s")
    return result, CALLS, dt


if __name__ == "__main__":
    q = "第 5 周学什么？"

    print("=" * 70)
    print(f"【顺序】检索 → 写 → 校对    问题：{q}")
    print("=" * 70)
    r, c, d = run_sequential(q)
    print(f"  回答：{r['answer'][:60]}…\n")

    print("=" * 70)
    print(f"【并行】向量 + 关键词 → 合并 → 写    问题：{q}")
    print("=" * 70)
    r, c, d = run_parallel(q)
    print(f"  回答：{r['answer'][:60]}…\n")

    print("=" * 70)
    print(f"【路由】router → doc / general    问题：{q}")
    print("=" * 70)
    r, c, d = run_routed(q)
    print(f"  回答：{r['answer'][:60]}…\n")

    # 路由的第二个例子：让路由真的走另一支
    q2 = "你好，你能做什么？"
    print("=" * 70)
    print(f"【路由】问题：{q2}")
    print("=" * 70)
    r, c, d = run_routed(q2)
    print(f"  回答：{r['answer'][:60]}…\n")
