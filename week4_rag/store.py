"""W4-D4 · 向量库 + 检索：把切好的块变成能查的东西

三步：
1. 建库：切块 -> 每块调一次 embedding -> 存成 [{"id","text","vec"}]
2. 存盘：存成 store.json，下次直接读，不用重算（块只算一次，问题才每次算）
3. 检索：问题 -> embedding -> 跟每个块的 vec 算余弦 -> 排序取前 k
"""
import os
import json
import math
import hashlib
import re

from dotenv import load_dotenv
from openai import OpenAI

import chunk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOC_PATH = "G:/DS-Bot/Workspace/learning/roadmap-8weeks.md"
CACHE = os.path.join(BASE_DIR, "store.json")

# 第 2 周的教训：不给路径，.env 会静默不加载，key 变 None，等到调用才炸
load_dotenv(os.path.join(BASE_DIR, "..", ".env"))

client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)
EMBED_MODEL = "text-embedding-v3"


def embed(texts):
    """一批文本 -> 一批向量。百炼单次最多 10 条，所以分批。"""
    out = []
    for i in range(0, len(texts), 10):
        batch = texts[i:i + 10]
        resp = client.embeddings.create(model=EMBED_MODEL, input=batch, dimensions=1024)
        out.extend([d.embedding for d in resp.data])
    return out

def fingerprint(text):
    """文档内容 + 切分参数 -> 一个短指纹。任何一样变了指纹就变。"""
    h = hashlib.sha256()
    h.update(text.encode("utf-8"))
    h.update(f"{chunk.MAX_CHARS}|{chunk.OVERLAP}".encode("utf-8"))
    return h.hexdigest()[:16]

def build(force=False):
    with open(DOC_PATH, "r", encoding="utf-8") as f:
        text = f.read()
    fp = fingerprint(text)

    if os.path.exists(CACHE) and not force:
        with open(CACHE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data.get("fp") == fp:
            print("指纹一致，直接用旧库")
            return data["chunks"]
        print(f"指纹变了：{data.get('fp')} -> {fp}，重建库")

    pieces = chunk.chunk(text)
    print(f"建库：{len(pieces)} 块，开始算向量 ...")
    vecs = embed(pieces)

    assert len(vecs) == len(pieces), f"块数和向量数对不上：{len(pieces)} vs {len(vecs)}"

    store = [{"id": i, "text": p, "vec": v} for i, p, v in zip(range(len(pieces)), pieces, vecs)]

    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump({"fp": fp, "chunks": store}, f, ensure_ascii=False)
    print(f"建库完成，已存 {CACHE}")
    return store


def cosine(a, b):
    """余弦相似度 = a·b / (|a| * |b|)"""
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na * nb == 0:
        return 0.0
    return dot / (na * nb)

def kw_bonus(question, text, w=0.08):
    """精确短语加分：问题里的「第 N 周」在块里出现，就加分。"""
    keys = re.findall(r"第\s*\d+\s*周", question)
    flat = text.replace(" ", "")
    return w * sum(1 for k in keys if k.replace(" ", "") in flat)

def search(store, question, k=3):
    """返回 [(块号, 分数, 块内容), ...]，按分数从高到低。"""
    qv = embed([question])[0]
    scored = [(cosine(qv, item["vec"])+ kw_bonus(question, item["text"]), item["id"]) for item in store]
    # ==== 这里你自己写 ====
    # 目标：按分数从高到低排序，取前 k 个
    # 提示：sorted(..., reverse=True)[:k]
    #top = sorted(scored, reverse=True)[:k]
    scored_sorted = sorted(scored, reverse=True)

    cutoff_idx = k
    base_score = scored_sorted[cutoff_idx - 1][0]
    while cutoff_idx < len(scored_sorted):
        if scored_sorted[cutoff_idx][0] == base_score:
            cutoff_idx += 1
        else:
            break

    top = scored_sorted[:cutoff_idx]
    # =====================

    return [(sid, score, store[sid]["text"]) for score, sid in top]


def main():
    store = build()
    print(f"库里有 {len(store)} 块\n")

    questions = [
        "第 5 周学什么？",
        "向量相似度怎么算？",
        "评测和部署要花多少小时？",
    ]
    for q in questions:
        print(f"=== 问题：{q}")
        for sid, score, text in search(store, q, k=3):
            head = text[:30].replace("\n", " / ")
            print(f"  [{sid:02d}] {score:.3f}  {len(text):>4}字  {head}")
        print()


if __name__ == "__main__":
    main()
