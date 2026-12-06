"""W4-D7 · RAG 闭环演示：一条命令跑完 建库 -> 检索 -> 生成

两条验收：
1. 关窗重开后 `python rag_demo.py` 能跑完（建库有指纹缓存，第二次直接读）
2. 同一个问题，带检索答得对；去掉检索答不出或答错（对照成立）
   注意：对照必须用「只有文档里才有」的问题，不能用模型本来就知道的
"""
import rag
import store

# 两个用例性质不同，别混
CASES = [
    ("对照：只有文档里才有", "第 5 周学什么？"),
    ("不编：文档里根本没有", "Transformer 的注意力机制公式是什么？"),
]

SEP = "=" * 62


def ask(question, use_rag=True, k=3):
    """use_rag=False 就是对照组：不给【资料】，直接问模型。"""
    if use_rag:
        db = store.build()
        hits = store.search(db, question, k=k)
        prompt = rag.build_prompt(question, hits)
    else:
        hits = []
        prompt = f"【问题】{question}"          # 关键差别：没有【资料】

    resp = rag.llm.chat.completions.create(
        model=rag.CHAT_MODEL,
        messages=[
            {"role": "system", "content": rag.SYSTEM},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    return resp.choices[0].message.content, hits


def main():
    db = store.build()
    print(SEP)
    print(f"RAG 验收演示 | 库内 {len(db)} 块")
    print(SEP)

    for tag, q in CASES:
        print(f"\n### [{tag}] {q}")
        for use_rag in (True, False):
            ans, hits = ask(q, use_rag=use_rag)
            label = "带检索" if use_rag else "不带检索"
            ids = [h[0] for h in hits] if hits else "无"
            print(f"--- {label}（用到块：{ids}）")
            print(ans.strip())
            print()


if __name__ == "__main__":
    main()
