"""W4-D2 · 真 embedding：同一批句子，比较词频与语义

依赖：阿里百炼（DASHSCOPE_API_KEY）或智谱（ZHIPU_API_KEY），key 写在 week0/code/.env
"""
import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mini_vector import SENTENCES, cosine, to_vector, tokens

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))

ZHIPU = os.getenv("ZHIPU_API_KEY")
DASHSCOPE = os.getenv("DASHSCOPE_API_KEY")


def embed(texts):
    """把一批句子转成向量，按环境变量里有的 key 选平台。"""
    if DASHSCOPE:
        client = OpenAI(
            api_key=DASHSCOPE,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
        model = "text-embedding-v3"
    elif ZHIPU:
        client = OpenAI(api_key=ZHIPU, base_url="https://open.bigmodel.cn/api/paas/v4/")
        model = "embedding-3"
    else:
        raise SystemExit("没找到 key：请在 .env 里写 DASHSCOPE_API_KEY 或 ZHIPU_API_KEY")

    resp = client.embeddings.create(model=model, input=texts)
    return [d.embedding for d in resp.data]


def cosine_vec(v1, v2):
    dot = sum(x * y for x, y in zip(v1, v2))
    n1 = sum(x * x for x in v1) ** 0.5
    n2 = sum(x * x for x in v2) ** 0.5
    if n1 * n2 == 0:
        return 0.0
    return dot / (n1 * n2)


def main():
    rich = embed(SENTENCES)
    print(f"句子数 {len(SENTENCES)}，向量维度 {len(rich[0])}")

    # 词频向量（对照组）
    vocab = {}
    for s in SENTENCES:
        for t in tokens(s):
            vocab.setdefault(t, len(vocab))
    sparse = [to_vector(s, vocab) for s in SENTENCES]

    pairs = [(5, 3), (1, 0), (3, 2), (4, 0)]
    print("\n对照表（词频向量 vs 真 embedding）：")
    print(f"{'句子对':<10}{'词频':>8}{'embedding':>12}")
    for i, j in pairs:
        a = round(cosine(sparse[i], sparse[j]), 3)
        b = round(cosine_vec(rich[i], rich[j]), 3)
        print(f"{i}-{j:<8}{a:>8}{b:>12}")


if __name__ == "__main__":
    main()
