"""W5-D5 · LangGraph 条件边 + 循环：检索分数低就改写问题重试

【这张图和 D1 的直线图差在哪】
D1 是：START → search → generate → check → END，一条直线，走完就结束。
今天是：

    START → search ──┬── 分数够 ─────────────→ generate → END
                     └── 分数不够 → rewrite ──┘
                                      ↑ 回到 search（这是循环）

【两个必须有的东西】
1. 条件边：add_conditional_edges，用函数返回值决定往哪走
2. 上限：State 里记 tries，到 MAX_TRIES 就强制走 generate（降级出口）
   没有上限，图会无限转，每次转一圈都真金白银调 API

【怎么跑】
    cd G:/DS-Bot/Workspace/learning/week0/code/week5_langgraph
    ..\\.venv\\Scripts\\Activate.ps1
    $env:PYTHONIOENCODING="utf-8"
    python W5_D5_conditional.py
"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "..", "week4_rag"))

from typing import TypedDict  # noqa: E402

from langgraph.graph import END, START, StateGraph  # noqa: E402

import rag    # noqa: E402  生成模块（llm / SYSTEM / CHAT_MODEL / build_prompt）
import store  # noqa: E402  建库与检索模块（build / search）

# 分数低于它就认为「没检索到相关内容」，触发改写
# 0.55 是拿 W4 的实测数据定的：第 5 周那题 0.72（够），Transformer 那题 0.46（不够）
THRESHOLD = 0.55

# 最多改写几次。到上限还没检索到，就认输，直接让模型回答
MAX_TRIES = 2


class State(TypedDict):
    """整条链路共享的状态。

    字段：
        original: 用户最初的问题（保留，方便最后对照改写成什么样了）
        question: 当前用于检索的问题（rewrite 会改它）
        hits:     最近一次检索结果 [(块号, 分数, 文本), ...]
        answer:   最终回答
        tries:    已经改写了几次（上限控制的依据）
    """

    original: str
    question: str
    hits: list
    answer: str
    tries: int


def search_node(state: State) -> dict:
    """节点①：检索。用当前 question 去向量库找 top-3。

    返回：
        {"hits": [(块号, 分数, 文本), ...]}
    """
    db = store.build()
    hits = store.search(db, state["question"], k=3)

    top = hits[0][1] if hits else 0.0
    print(f"  [检索] 问题={state['question']!r}  最高分={top:.3f}")
    return {"hits": hits}


def route_after_search(state: State) -> str:
    """条件边的判断函数：决定检索完往哪走。

    返回的路标必须是 add_conditional_edges 里字典的 key。

    两个出口：
        "generate" —— 分数够高，或者已经改写到上限（降级，认输）
        "rewrite"  —— 分数太低且还有改写额度，回去改写问题
    """
    top = state["hits"][0][1] if state["hits"] else 0.0

    if top >= THRESHOLD:
        print(f"  [判断] {top:.3f} >= {THRESHOLD} → 生成")
        return "generate"

    if state["tries"] >= MAX_TRIES:
        print(f"  [判断] 分数低且已改写 {state['tries']} 次（上限 {MAX_TRIES}）→ 降级生成")
        return "generate"

    print(f"  [判断] {top:.3f} < {THRESHOLD}，还有额度 → 改写")
    return "rewrite"


def rewrite_node(state: State) -> dict:
    """节点②：改写问题。让模型换个更具体的问法。

    为什么用模型改写而不是固定加几个字：
        机械加字（比如「请详细说明」）对检索帮助很小，因为 embedding 看的是语义。
        让模型理解「这个问题没检索到，可能是因为太抽象或说法跟文档不一致」，改出来的问法更有用。

    返回：
        {"question": 新问题, "tries": 次数+1}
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

    print(f"  [改写] {state['question']!r} → {new_q!r}")
    return {"question": new_q, "tries": state["tries"] + 1}


def generate_node(state: State) -> dict:
    """节点③：生成回答。

    注意：这里既是「分数够高」的正常出口，也是「到达上限」的降级出口。
    降级时 hits 里可能全是无关内容，但 rag.SYSTEM 里已经有「资料里没提到就说没提」，
    所以模型会如实说没找到，不会硬编。
    """
    print(f"  [生成] 用 {len(state['hits'])} 个块回答")
    prompt = rag.build_prompt(state["question"], state["hits"])

    resp = rag.llm.chat.completions.create(
        model=rag.CHAT_MODEL,
        messages=[
            {"role": "system", "content": rag.SYSTEM},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    return {"answer": resp.choices[0].message.content}


def build_graph():
    """组装图：三个节点 + 一条条件边 + 一条回路。

    返回：
        graph：用 graph.invoke({"original": ..., "question": ..., "tries": 0}) 调用
    """
    builder = StateGraph(State)

    builder.add_node("search", search_node)
    builder.add_node("rewrite", rewrite_node)
    builder.add_node("generate", generate_node)

    builder.add_edge(START, "search")

    # 条件边：从 search 出发，由 route_after_search 的返回值决定去哪个节点
    builder.add_conditional_edges(
        "search",
        route_after_search,
        {
            "generate": "generate",
            "rewrite": "rewrite",
        },
    )

    # 这一行就是「循环」：改写完回到检索，重新算分数
    builder.add_edge("rewrite", "search")

    builder.add_edge("generate", END)

    return builder.compile()


def run(question: str):
    """跑一个问题，把每一轮的痕迹打出来。"""
    print("=" * 60)
    print(f"问题：{question}")
    print("=" * 60)

    graph = build_graph()
    result = graph.invoke({"original": question, "question": question, "tries": 0})

    print("-" * 60)
    print(f"改写次数：{result['tries']}")
    print(f"最终问题：{result['question']}")
    print(f"最终分数：{[round(h[1], 3) for h in result['hits']]}")
    print(f"回答：{result['answer']}")
    print()


if __name__ == "__main__":
    # 第一个是「分数够高」的直接路径（0.72 左右，应该一次就过）
    # 第二个是「分数太低」的循环路径（0.46 左右，应该改写两次然后降级）
    run("第 5 周学什么？")
    run("Transformer 的注意力机制公式是什么？")
