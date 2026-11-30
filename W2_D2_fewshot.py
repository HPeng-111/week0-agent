"""W2-D2 · 2026-11-17 · few-shot 实验：同一任务，零样本 vs 三样本
运行：python W2_D2_fewshot.py

任务：把一句话分类成 工作 / 学习 / 生活。
只判 topic，不判 urgency（urgency 主观，没法当标准答案）。

输出：两行准确率对比，这就是简历上能写的第一个真实数字。
"""
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)
MODEL = "deepseek-chat"

# ========== 第 1 组：零样本（只给任务和格式，不给例子）==========
ZERO_SHOT = """你是一个任务分类器。判断用户这句话属于哪类任务。
只输出 JSON，格式：{"topic": "工作|学习|生活"}
不要任何解释，不要 markdown 代码块。"""

# ========== 第 2 组：三样本（在零样本基础上加 3 个例子）==========
THREE_SHOT = ZERO_SHOT + """

示例：
输入：下周要交季度报告
输出：{"topic": "工作"}
输入：想搞懂 list 和 dict 的区别
输出：{"topic": "学习"}
输入：周末约朋友吃饭
输出：{"topic": "生活"}"""

# ========== 20 条测试集（text, 期望 topic）==========
CASES = [
    ("明天要交年度总结，我还没动笔", "工作"),
    ("三个月内我要能独立做一个 RAG 项目", "学习"),
    ("周末想去爬山，看看天气怎么样", "生活"),
    ("周五要给客户做方案汇报", "工作"),
    ("背单词总记不住，有什么方法", "学习"),
    ("房东说明天来收房租", "生活"),
    ("领导让我这周把数据报表搭起来", "工作"),
    ("想系统学一下 Python 的字典和列表", "学习"),
    ("家里的路由器老是断网", "生活"),
    ("投了 30 份简历没有回音", "工作"),
    ("论文查重没过，得重写", "学习"),
    ("想去医院体检，不知道怎么预约", "生活"),
    ("组里要开季度复盘会，我得准备材料", "工作"),
    ("想弄明白 json.loads 和 r.json() 的区别", "学习"),
    ("明天要去看房子，房租有点超预算", "生活"),
    ("客户临时改了需求，交付时间提前一周", "工作"),
    ("想考个证，但不知道考哪个有用", "学习"),
    ("冰箱坏了，得找人修", "生活"),
    ("下周要面试，得准备一下项目介绍", "工作"),
    ("想读点非虚构的书，有推荐吗", "学习"),
]


def ask(system_prompt, text):
    """问一次模型，返回 topic；解析失败返回 None。"""
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ],
    )
    raw = resp.choices[0].message.content.strip()

    # 防御式解析：不假设它一定裸输出，提取第一个 { 到最后一个 }
    left = raw.find("{")
    right = raw.rfind("}")
    if left != -1 and right != -1:
        raw = raw[left:right + 1]

    try:
        return json.loads(raw).get("topic")
    except (json.JSONDecodeError, AttributeError):
        return None


def run(system_prompt, label):
    ok = 0
    for text, expected in CASES:
        got = ask(system_prompt, text)
        mark = "✓" if got == expected else "✗"
        if got == expected:
            ok += 1
        print(f"{mark} 期望={expected:<4} 得到={str(got):<6} | {text}")
    acc = ok / len(CASES)
    print(f"\n{label}：{ok}/{len(CASES)} = {acc:.0%}\n")
    return ok


if __name__ == "__main__":
    print("=" * 60)
    print("第 1 组：零样本")
    print("=" * 60)
    zero_ok = run(ZERO_SHOT, "零样本")

    print("=" * 60)
    print("第 2 组：三样本")
    print("=" * 60)
    three_ok = run(THREE_SHOT, "三样本")

    print("=" * 60)
    print(f"对比：零样本 {zero_ok}/20 = {zero_ok/20:.0%} ｜ 三样本 {three_ok}/20 = {three_ok/20:.0%}")
    print("=" * 60)
