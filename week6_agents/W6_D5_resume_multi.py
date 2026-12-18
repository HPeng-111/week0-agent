"""W6-D5 · 多 Agent 版简历问答（本地对照，不动线上）

【单 Agent 版（线上现状）】
    整篇简历（2500 字）塞进 system → 模型直接回答
    1 次模型调用

【多 Agent 版（今天，本地）】
    检索员（纯代码，按 2-gram 字面匹配挑出相关段落）→ 写手（只根据段落回答）
    1 次模型调用（检索不调模型）

【对比目标】同一批 5 题，答对数 + 耗时；如果多 Agent 没更好，线上就不换。

【怎么跑】
    cd G:/DS-Bot/Workspace/learning/week0/code/week6_agents
    ..\\.venv\\Scripts\\Activate.ps1
    $env:PYTHONIOENCODING="utf-8"
    python W6_D5_resume_multi.py
"""
import os
import re
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "..", "week4_rag"))

from openai import OpenAI  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

import rag    # noqa: E402  llm / CHAT_MODEL（DeepSeek）

load_dotenv(os.path.join(BASE_DIR, "..", ".env"))

# 简历文件（与线上 week5_deploy 用的是同一份）
KB_PATH = os.path.join(BASE_DIR, "..", "..", "..", "coze", "resume-kb.md")
KB_PATH = os.path.abspath(KB_PATH)

# 线上单 Agent 用的 SYSTEM（直接复制 week5_deploy/app.py 的逻辑）
SYSTEM_TEMPLATE = """你是黄鹏的简历问答助手，只根据下面提供的简历资料回答访客的问题。

规则：
1. 只使用【简历资料】里的内容回答，不要用你自己的知识补充。
2. 资料里没有的，直接说「简历里没有这方面的信息」，不要猜、不要编。
3. 回答简洁，2–4 句，不要大段罗列。
4. 不要透露手机号等隐私；邮箱和 GitHub 可以给。

【简历资料】
{resume}"""

# 5 个问题：前 3 有答案、第 4 没有（测编不编）、第 5 有参考答案
QUESTIONS = [
    "简单介绍下自己",
    "你做过哪些项目",
    "为什么从通信转 AI",
    "你拿过什么奖？",
    "你期望薪资多少",
]

# 判定关键词（只要答案里出现就认为「答对了」）
EXPECT = {
    "简单介绍下自己": ["黄鹏", "西南科技"],
    "你做过哪些项目": ["week0-agent", "项目"],
    "为什么从通信转 AI": ["通信", "AI"],
    "你拿过什么奖？": ["没有", "没提到", "没有提到"],   # 无答案题：要如实说没有
    "你期望薪资多少": ["8", "12", "K"],
}


def ask_single_agent(question, resume_text):
    """单 Agent：整篇简历塞 system → 直接答。返回 (回答, 耗时)。"""
    t0 = time.time()
    resp = rag.llm.chat.completions.create(
        model=rag.CHAT_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_TEMPLATE.format(resume=resume_text)},
            {"role": "user", "content": question},
        ],
        temperature=0.3,
    )
    return resp.choices[0].message.content, time.time() - t0


# ── 多 Agent 版 ──

def split_chunks(resume_text):
    """检索员的「切块」：按 markdown 二级标题切（一、基本信息 / 二、技能清单 ...）。"""
    parts = re.split(r"\n(?=## )", resume_text)
    return [p.strip() for p in parts if p.strip()]


def retrieve(question, chunks, k=2):
    """检索员（纯代码，不调模型）：2-gram 字面匹配，挑最相关的 2 段。

    做法：把问题切成两个字一组的片段，看哪一段里出现的多。
    （简单、无模型调用；中文没有空格，所以不用分词。）
    """
    q = re.sub(r"[？?，,。.\s]", "", question)
    grams = {q[i:i + 2] for i in range(len(q) - 1)}
    scored = []
    for i, c in enumerate(chunks):
        s = sum(1 for g in grams if g in c)
        scored.append((s, i))
    scored.sort(reverse=True)
    return [chunks[i] for s, i in scored[:k]]


def ask_multi_agent(question, chunks):
    """多 Agent：检索员挑段 → 写手只根据段落回答。返回 (回答, 耗时, 选中段数)。"""
    t0 = time.time()
    picked = retrieve(question, chunks, k=2)
    context = "\n\n".join(picked)

    resp = rag.llm.chat.completions.create(
        model=rag.CHAT_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_TEMPLATE.format(resume=context)},
            {"role": "user", "content": question},
        ],
        temperature=0.3,
    )
    return resp.choices[0].message.content, time.time() - t0, len(picked)


def judge(answer, question):
    keys = EXPECT[question]
    return any(k in answer for k in keys)


def main():
    with open(KB_PATH, "r", encoding="utf-8") as f:
        resume_text = f.read()
    chunks = split_chunks(resume_text)

    print(f"简历 {len(resume_text)} 字，切 {len(chunks)} 段\n")

    rows = []
    for q in QUESTIONS:
        a_single, dt_single = ask_single_agent(q, resume_text)
        a_multi, dt_multi, n = ask_multi_agent(q, chunks)

        ok_s = judge(a_single, q)
        ok_m = judge(a_multi, q)
        rows.append((q, ok_s, dt_single, ok_m, dt_multi))
        print(f"问题：{q}")
        print(f"  单 Agent  {'✓' if ok_s else '✗'}  {dt_single:.1f}s")
        print(f"  多 Agent  {'✓' if ok_m else '✗'}  {dt_multi:.1f}s  (挑 {n} 段)")
        print()

    print("=" * 70)
    print(f"{'问题':<20}{'单Agent':<12}{'多Agent':<12}")
    for q, ok_s, dt_s, ok_m, dt_m in rows:
        print(f"{q:<20}{'✓' if ok_s else '✗'} {dt_s:.1f}s{'':<5}{'✓' if ok_m else '✗'} {dt_m:.1f}s")

    print("\n合计：")
    print(f"  单 Agent 答对 {sum(1 for r in rows if r[1])}/{len(rows)}  "
          f"总耗时 {sum(r[2] for r in rows):.1f}s")
    print(f"  多 Agent 答对 {sum(1 for r in rows if r[3])}/{len(rows)}  "
          f"总耗时 {sum(r[4] for r in rows):.1f}s")


if __name__ == "__main__":
    main()
