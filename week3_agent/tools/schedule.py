"""W3-D1 · 2026-11-23 · 日程工具（本地 JSON 持久化）

数据结构：data/schedule.json
[
  {"id": 1, "text": "开会", "date": "2026-11-23", "done": false}
]

三条规矩：
1. 读不到文件 → 当空列表，不崩
2. 文件坏了（JSONDecodeError）→ 也当空列表，不崩
3. 每次改动都立刻写回文件，关掉重开还在
"""
from asyncio import tasks
import json
import os
import sys

# 让 python tools/schedule.py 也能找到上层的 config.py
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import SCHEDULE_FILE


def _load():
    """读全部任务；没有文件或文件坏了都返回 []。"""
    try:
        with open(SCHEDULE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def _save(tasks):
    """整体写回，一次性覆盖。"""
    with open(SCHEDULE_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)


def _next_id(tasks):
    return max((t.get("id", 0) for t in tasks), default=0) + 1


def add_task(text, date=""):
    """添加一条任务，返回一句人话。"""
    text = (text or "").strip()
    if not text:
        return "任务内容不能为空"

    tasks = _load()
    task = {"id": _next_id(tasks), "text": text, "date": (date or "").strip(), "done": False}
    tasks.append(task)
    _save(tasks)
    return f"已添加 #{task['id']}：{task['text']}"


def list_tasks(date=None):
    """列出任务；给了 date 就只列那天的。"""
    tasks = _load()
    if date:
        tasks = [t for t in tasks if t.get("date") == date]

    if not tasks:
        return "没有任务"

    lines = []
    for t in tasks:
        mark = "x" if t.get("done") else " "
        tail = f"  {t['date']}" if t.get("date") else ""
        lines.append(f"{t['id']} [{mark}] {t['text']}{tail}")
    return "\n".join(lines)

def del_task(task_id):
    tasks = _load()
    i = 0
    for t in tasks:
        i += 1
        if t.get("id") == task_id:
            del(tasks[i-1])
            _save(tasks)
            return f"#{task_id} 已删除"

    return f"没有 #{task_id} 这个任务"

def finish_task(task_id):
    """把某条任务标记为完成。"""
    tasks = _load()
    for t in tasks:
        if t.get("id") == task_id:
            t["done"] = True
            _save(tasks)
            return f"#{task_id} 已完成"
    return f"没有 #{task_id} 这个任务"


if __name__ == "__main__":
    # 自测：加一条、列出来
    print(add_task("D1 自测任务", "2026-11-23"))
    print(del_task(2))
    print(list_tasks())
