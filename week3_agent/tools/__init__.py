"""W3 工具包｜2026-11-23 建立，11-26 重构成统一 dispatch：一张注册表，名字 → 函数 + schema

这就是 D4 的重点：**统一 dispatch**。
以前是三个 if 分支（如果问天气就...如果问新闻就...），
现在只有一个 dict：模型给出工具名，代码按名字去取函数。
加第四个工具时，只改这一个文件。
"""
from .news import get_news
from .schedule import add_task, del_task, finish_task, list_tasks
from .weather import get_weather

# 名字 → 函数。模型返回的 tool_calls 里带的就是这个 name
FUNCS = {
    "add_task": add_task,
    "list_tasks": list_tasks,
    "finish_task": finish_task,
    "del_task": del_task,
    "get_weather": get_weather,
    "get_news": get_news,
}

# 给模型看的说明书。每条都要写清：什么时候该用、什么时候不该用、参数是什么
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_task",
            "description": (
                "往日程里添加一条任务。用户说『提醒我』『记一下』『加个待办』时使用。"
                "text 是任务内容，date 可选（格式 2026-11-26，没提到日期就留空）。"
                "不要用它查询任务。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "任务内容"},
                    "date": {"type": "string", "description": "日期，如 2026-11-26；不知道就留空"},
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_tasks",
            "description": (
                "列出日程里已有的任务。用户问『我有哪些任务』『今天要做什么』时使用。"
                "给了 date 就只列那天的任务；不给就列全部。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "只看这天，格式 2026-11-26；可选"}
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "finish_task",
            "description": (
                "把某条任务标记为已完成。用户说『完成了』『做完了』并给了编号时使用。"
                "参数是任务的数字编号，不是任务内容。"
            ),
            "parameters": {
                "type": "object",
                "properties": {"task_id": {"type": "integer", "description": "任务编号，如 3"}},
                "required": ["task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "del_task",
            "description": (
                "删除某条任务。用户明确说『删掉』『不要这条了』并给了编号时使用。"
                "参数是任务的数字编号；只是完成不要用这个，用 finish_task。"
            ),
            "parameters": {
                "type": "object",
                "properties": {"task_id": {"type": "integer", "description": "任务编号，如 3"}},
                "required": ["task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": (
                "查询某个城市当前天气（真实接口）。用户问天气、冷热、要不要带伞时使用。"
                "只支持中文城市名，如 北京、上海。查不到未来天气，问未来就直说查不到。"
            ),
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string", "description": "城市名，中文"}},
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_news",
            "description": (
                "抓取科技新闻的前几条标题。用户说『看看新闻』『最近有什么』时使用。"
                "limit 是条数，默认 5，最多 10。"
            ),
            "parameters": {
                "type": "object",
                "properties": {"limit": {"type": "integer", "description": "条数，默认 5"}},
                "required": [],
            },
        },
    },
]
