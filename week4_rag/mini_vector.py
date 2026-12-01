"""W4-D1 · 手写玩具向量：把句子变成数字，再算相似度"""

from json import tool
import math
import re

SENTENCES = [
    "北京今天天气怎么样",
    "北京今天下雨吗",
    "明天上海要带伞吗",
    "我有哪些日程",
    "删掉 3 号任务",
    "帮我记一下明天下午三点开会",
]

def tokens(text):
    """切词：中文按单字切，英文/数字按整词。"""
    return re.findall(r"[a-zA-Z0-9]+|[\u4e00-\u9fff]", text)

def to_vector(text, vocab):
    """把句子变成词频向量"""
    vec = [0] * len(vocab)
    for t in tokens(text):
        if t in vocab:
            vec[vocab[t]] += 1
    return vec

def cosine(a,b):
    """余弦相似度 = a·b / (|a| * |b|)"""
    dot = sum(x*y for x,y in zip(a,b))
    norm_a = math.sqrt(sum(x*x for x in a))
    norm_b = math.sqrt(sum(y*y for y in b))
    if norm_a*norm_b == 0:
        return 0.0
    cos_sim = dot/(norm_a*norm_b)
    return cos_sim

def main():
    vocab = {}
    for s in SENTENCES:
        for t in tokens(s):
            if t not in vocab:
                vocab[t] = len(vocab)

    vecs = [to_vector(s, vocab) for s in SENTENCES]

    print(f"句子数 {len(SENTENCES)}，词表大小 {len(vocab)}")
    for i, s in enumerate(SENTENCES):
        print(f"{i}.{s}")
    print("\n相似度矩阵（只打下三角）：")
    for i in range(len(SENTENCES)):
        for j in range(i):
            print(f"  {i}-{j}: {cosine(vecs[i], vecs[j]):.3f}")

if __name__ == "__main__":
    main()