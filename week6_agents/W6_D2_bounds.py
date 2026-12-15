"""W6-D2 · 角色边界与失败隔离：直搜版检索员 + 条件边

【昨天 vs 今天】

昨天（D1）：
    retriever（调模型改写查询词）→ writer
    → 每题固定 2 次模型调用；实测改写的分数反而更低（0.72 → 0.699）

今天（D2）：
    retriever（直接 store.search，不调模型）→ 分数够 → writer
                                          → 分数低 → rewrite → retriever（W5 的条件边）
    → 高分题 1 次模型调用；低分题才多一次改写

【三个角色的输入输出契约】

| 角色       | 读 state 里的                  | 写 state 里的                 |
|-----------|-------------------------------|------------------------------|
| retriever | question                      | hits                          |
| rewrite   | question, tries               | question（新）, tries + 1     |
| writer    | question, hits                | answer                        |

边界：retriever 不管回答、writer 不管检索；谁坏了，另一个还在。

【怎么跑】
    cd G:/DS-Bot/Workspace/learning/week0/code/week6_agents
    ..\\.venv\\Scripts\\Activate.ps1
    $env:PYTHONIOENCODING="utf-8"
    python W6_D2_bounds.py
"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "..", "week4_rag"))

from typing import TypedDict  # noqa: E402

from langgraph.graph import END, START, StateGraph  # noqa: E402

import rag    # noqa: E402
import store  # noqa: E402

THRESHOLD = 0.55   # 低于它才改写（与 W5 一致）
MAX_TRIES = 2


class State(TypedDict):
    """角色之间共享的状态（就是接口）。

    字段：
        question: 用户问题；rewrite 会改它
        hits:     检索结果 [(块号, 分数, 文本), ...]
        answer:   最终回答
        tries:    改写了几次（上限控制）
    """

    question: str
    hits: list
    answer: str
    tries: int


def retriever_node(state: State) -> dict:
    """角色①：检索员（直搜版，不调模型）。

    读：state["question"]
    写：{"hits": ...}
    它不关心谁会在后面用 hits，也不负责写答案。
    """
    db = store.build()
    hits = store.search(db, state["question"], k=3)
    top = hits[0][1] if hits else 0.0
    print(f"  [检索员] 问题={state['question']!r}  最高分={top:.3f}")
    return {"hits": hits}


def route_after_search(state: State) -> str:
    """条件边：分数够就交差，分数低就改写（只有低分才花改写的钱）。

    返回路标字符串（必须是 add_conditional_edges 映射表里的 key）。
    """
    top = state["hits"][0][1] if state["hits"] else 0.0
    if top >= THRESHOLD or state["tries"] >= MAX_TRIES:
        return "writer"
    return "rewrite"


def rewrite_node(state: State) -> dict:
    """角色②：改写员（只在低分时被调用）。

    读：state["question"], state["tries"]
    写：{"question": 新问题, "tries": state["tries"] + 1}
    """
    prompt = f"""下面这个问题在一份技术文档里没有检索到相关内容。
请把它改写成一个更容易在文档中被搜到的问法：换成文档里可能用的术语，或说得更具体。
只输出改写后的问题本身，不要解释，不要引号，不要换行。

原问题：{state["question"]}"""

    resp = rag.llm.chat.completions.create(
        model=rag.CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    new_q = resp.choices[0].message.content.strip().strip('"').strip()
    print(f"  [改写员] {state['question']!r} → {new_q!r}")
    return {"question": new_q, "tries": state["tries"] + 1}


def writer_node(state: State) -> dict:
    """角色③：写手。

    读：state["question"], state["hits"]
    写：{"answer": ...}
    它只写，不管检索、也不管 hits 是怎么来的。
    """
    prompt = rag.build_prompt(state["question"], state["hits"])
    resp = rag.llm.chat.completions.create(
        model=rag.CHAT_MODEL,
        messages=[
            {"role": "system", "content": rag.SYSTEM},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    answer = resp.choices[0].message.content
    print(f"  [写手] 用了 {len(state['hits'])} 个块，写出 {len(answer)} 字")
    return {"answer": answer}


def build_graph():
    """组装图：retriever → 条件边 → writer / rewrite → retriever。"""
    builder = StateGraph(State)

    builder.add_node("retriever", retriever_node)
    builder.add_node("rewrite", rewrite_node)
    builder.add_node("writer", writer_node)

    builder.add_edge(START, "retriever")
    builder.add_conditional_edges(
        "retriever",
        route_after_search,
        {
            "writer": "writer",
            "rewrite": "rewrite",
        },
    )
    builder.add_edge("rewrite", "retriever")
    builder.add_edge("writer", END)

    return builder.compile()


def run(question: str):
    print("=" * 60)
    print(f"问题：{question}")
    print("=" * 60)
    graph = build_graph()
    result = graph.invoke({"question": question, "tries": 0})
    print("-" * 60)
    print(f"改写次数：{result['tries']}")
    print(f"最终问题：{result['question']}")
    print(f"最终分数：{[round(h[1], 3) for h in result['hits']]}")
    print(f"回答：{result['answer']}")
    print()


if __name__ == "__main__":
    run("第 5 周学什么？")
    run("Transformer 的注意力机制公式是什么？")
