"""W5-D1 · 用 LangGraph 重搭第 4 周手写的 RAG 链路

【手写版是什么样】
第 4 周 rag.py 是四个函数从上往下调用，顺序藏在代码位置里：
    build() -> search() -> build_prompt() -> llm()

【LangGraph 版是什么样】
把「检索」「生成」做成节点，用边声明先后，中间结果放在共享的 state 里。
图的样子：
    START --(question)--> search --(hits)--> generate --(answer)--> END

【怎么跑】
    cd G:/DS-Bot/Workspace/learning/week0/code/week5_langgraph
    ..\.venv\Scripts\Activate.ps1
    $env:PYTHONIOENCODING="utf-8"
    python W5_D1_graph_rag.py

【依赖】
第 4 周的 week4_rag（复用 chunk / store / rag 三个模块），所以下面要把它加进 sys.path。
"""
import os
import sys

# 让 Python 能找到上一级目录 week4_rag 里的模块（否则 import rag 会失败）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "..", "week4_rag"))

from typing import TypedDict          # noqa: E402

from langgraph.graph import START, END, StateGraph   # noqa: E402

import rag      # noqa: E402  第 4 周的生成模块（llm / SYSTEM / CHAT_MODEL / build_prompt）
import store    # noqa: E402  第 4 周的建库与检索模块（build / search）


class State(TypedDict):
    """整条链路共享的状态（本质是一个字典）。

    用法：每个节点只返回它「更新」的那几个字段，LangGraph 自动合并进总 state。
    这样每个节点都不用关心别人干了什么，只关心自己读什么、写什么。

    字段：
        question: 输入。用户的问题
        hits:     中间结果。检索到的块，形状 [(块号, 分数, 块文本), ...]
        answer:   输出。模型生成的回答
    """

    question: str
    hits: list
    answer: str


def search_node(state: State) -> dict:
    """节点①：检索。

    作用：拿 state 里的问题去向量库检索，返回最相关的 3 块。

    参数：
        state: 必须包含 "question"（字符串）
    返回：
        {"hits": [(块号, 分数, 块文本), ...]}
        注意：只返回要更新的字段，不需要把整个 state 传回来
    """
    db = store.build()                                   # 读指纹缓存，第二次秒回
    hits = store.search(db, state["question"], k=3)      # 混合检索：向量分 + 关键词分
    return {"hits": hits}


def generate_node(state: State) -> dict:
    """节点②：生成。

    作用：把问题和检索到的块拼成三段式 prompt，调 DeepSeek 生成回答。

    参数：
        state: 必须包含 "question" 和 "hits"
    返回：
        {"answer": str}   模型的回答文本
    """
    # 拼【资料】+【问题】（第 4 周 rag.py 里的函数）
    prompt = rag.build_prompt(state["question"], state["hits"])

    resp = rag.llm.chat.completions.create(
        model=rag.CHAT_MODEL,
        messages=[
            {"role": "system", "content": rag.SYSTEM},   # 规则：只根据资料回答、标出处
            {"role": "user", "content": prompt},         # 资料 + 问题
        ],
        temperature=0,                                   # 0 = 尽量稳定，别发挥
    )
    return {"answer": resp.choices[0].message.content}

def check_node(state: State) -> dict:
    if state["hits"][0][1] < 0.5:
        Answer = state["answer"] + "（提醒：检索分数偏低，资料里可能没有答案）"
        return {"answer": Answer}
    else:
        return {}
    
def build_graph():
    """把节点和边拼成一张可执行的图。

    返回：
        graph: 编译好的图对象，用 graph.invoke({"question": "..."}) 调用
    """
    builder = StateGraph(State)

    # add_node(名字, 函数)
    #   名字是字符串，随便起，但后面 add_edge 要用同一个字符串
    builder.add_node("search", search_node)
    builder.add_node("generate", generate_node)
    builder.add_node("check", check_node)

    # add_edge(从, 到)：只声明先后顺序，不执行任何东西
    #   真正的执行发生在 graph.invoke() 那一刻
    builder.add_edge(START, "search")        # 入口 -> 检索
    builder.add_edge("search", "generate")   # 检索完 -> 生成
    builder.add_edge("generate", "check")
    builder.add_edge("check", END)        # 生成完 -> 结束

    return builder.compile()


if __name__ == "__main__":
    graph = build_graph()

    # invoke(初始 state)：这里的字段会合并进 State，作为图运行的起点
    result = graph.invoke({"question": "第 5 周学什么？"})

    print("问题：", result["question"])
    print("用到块：", [h[0] for h in result["hits"]], "分数：", [round(h[1], 3) for h in result["hits"]])
    print("回答：", result["answer"])
