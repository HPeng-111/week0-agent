"""W6-D1 · 多 Agent 最小闭环：检索员 + 写手

【和上周单 Agent 的区别】
上周（W5）的 search → generate 是「一个流程里的两步」：
    同一个 rag.SYSTEM，search 只是 store.search 的一层包装。

今天拆成两个**角色**，各自有独立的职责和提示词：
    检索员 retriever —— 只负责「把问题变成查询词，找出相关的块」
    写手   writer    —— 只负责「根据找到的块写答案」
    中间靠 state 传 hits。

【图】
    START → retriever → writer → END

【怎么跑】
    cd G:/DS-Bot/Workspace/learning/week0/code/week6_agents
    ..\\.venv\\Scripts\\Activate.ps1
    $env:PYTHONIOENCODING="utf-8"
    cd G:/DS-Bot/Workspace/learning/week0/code/week6_agents
"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "..", "week4_rag"))

from typing import TypedDict  # noqa: E402

from langgraph.graph import END, START, StateGraph  # noqa: E402

import rag    # noqa: E402  生成模块（llm / SYSTEM / CHAT_MODEL / build_prompt）
import store  # noqa: E402  建库与检索模块

# 检索员的独立提示词：它的职责是把问题变成「容易搜到」的查询词，不负责回答
RETRIEVER_SYSTEM = """你是检索员。只输出用户问题的原话，不要改。"""


class State(TypedDict):
    """角色之间共享的状态。

    字段：
        question: 用户原始问题
        query:    检索员给出的查询词（可能和 question 一样）
        hits:     检索到的块 [(块号, 分数, 文本), ...]
        answer:   写手给出的回答
    """

    question: str
    query: str
    hits: list
    answer: str


def retriever_node(state: State) -> dict:
    """角色①：检索员。

    做两件事：
    1. 用自己的提示词把问题改写成查询词（角色独立的判断）
    2. 拿查询词去向量库找 top-3

    返回：
        {"query": 查询词, "hits": [(块号, 分数, 文本), ...]}
    """
    resp = rag.llm.chat.completions.create(
        model=rag.CHAT_MODEL,
        messages=[
            {"role": "system", "content": RETRIEVER_SYSTEM},
            {"role": "user", "content": state["question"]},
        ],
        temperature=0,
    )
    query = resp.choices[0].message.content.strip().strip('"')

    db = store.build()
    hits = store.search(db, query, k=3)

    print(f"  [检索员] 问题={state['question']!r}")
    print(f"           查询词={query!r}  命中块={[h[0] for h in hits]}  分数={[round(h[1], 3) for h in hits]}")
    return {"query": query, "hits": hits}


def writer_node(state: State) -> dict:
    """角色②：写手。

    只看检索员给的 hits 和原始问题，写答案。
    它不碰检索、也不关心块是怎么找到的。

    返回：
        {"answer": 回答文本}
    """
    prompt = rag.build_prompt(state["question"], state["hits"])

    resp = rag.llm.chat.completions.create(
        model=rag.CHAT_MODEL,
        messages=[
            {"role": "system", "content": rag.SYSTEM},   # 写手的规矩：只根据资料回答、标出处
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    answer = resp.choices[0].message.content

    print(f"  [写手] 用了 {len(state['hits'])} 个块，写出 {len(answer)} 字")
    return {"answer": answer}


def build_graph():
    """组装多 Agent 图：检索员 → 写手。

    返回：
        graph：用 graph.invoke({"question": "..."}) 调用
    """
    builder = StateGraph(State)

    builder.add_node("retriever", retriever_node)
    builder.add_node("writer", writer_node)

    builder.add_edge(START, "retriever")
    builder.add_edge("retriever", "writer")
    builder.add_edge("writer", END)

    return builder.compile()


if __name__ == "__main__":
    graph = build_graph()
    result = graph.invoke({"question": "第 5 周学什么？"})

    print("-" * 60)
    print(f"问题：{result['question']}")
    print(f"检索员查询词：{result['query']}")
    print(f"用到块：{[h[0] for h in result['hits']]}")
    print(f"写手回答：{result['answer']}")
