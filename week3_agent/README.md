# week3_agent · 三合一生活助手

一个能干活的 Agent：**日程管理 + 实时天气 + 科技新闻**，既能命令行对话，也能作为 HTTP 接口供别的程序调用。

技术栈：Python · DeepSeek（OpenAI SDK）· Function Calling · FastAPI · requests · xml.etree

## 它能做什么

| 工具 | 作用 | 数据来源 |
|---|---|---|
| `add_task(text, date)` | 添加日程 | 本地 `data/schedule.json` |
| `list_tasks(date)` | 查看日程 | 同上 |
| `finish_task(task_id)` | 标记完成 | 同上 |
| `del_task(task_id)` | 删除任务 | 同上 |
| `get_weather(city)` | 当前天气 | 真实接口 `wttr.in` |
| `get_news(limit)` | 科技新闻标题 | 真实 RSS `ithome.com/rss/` |

日程数据落在本地 JSON 文件里，**关掉重开还在**。

## 文件结构

```
week3_agent/
├── config.py          # 路径与模型配置（BASE_DIR 统一拼路径）
├── agent.py           # 命令行 Agent：工具循环 + 校验 + 记忆 + 日志
├── main.py            # FastAPI 包装：POST /chat、GET /health
├── tools/
│   ├── __init__.py    # 一张 FUNCS 注册表 + TOOLS schema（加工具只改这里）
│   ├── runner.py      # 统一校验层 run_tool()：出口永远 {"ok": bool, ...}
│   ├── schedule.py    # 日程（JSON 持久化）
│   ├── weather.py     # 天气（真实接口 + 三分支失败处理）
│   └── news.py        # 新闻（RSS 解析 + 非 XML 拦截）
├── data/schedule.json # 运行数据（不进仓库）
├── logs/agent.log     # 运行日志（不进仓库）
└── screenshots/       # README 截图
```

## 怎么跑

**命令行**

```powershell
cd week3_agent
..\.venv\Scripts\Activate.ps1          # 复用 upper 目录的虚拟环境
python agent.py
```

命令：`/help` 帮助 · `/clear` 清空对话历史（日程不受影响）· `/exit` 退出

**HTTP 接口**

```powershell
pip install fastapi uvicorn
uvicorn main:app --reload
```

浏览器打开 `http://127.0.0.1:8000/docs`，在 `POST /chat` 里点 Try it out：

```json
{"message": "北京天气怎么样", "session_id": "default"}
```

返回：

```json
{"answer": "北京今天晴，12℃", "session_id": "default", "history": 5}
```

## 三个设计要点

**1. 一张注册表代替 if 分支**

`tools/__init__.py` 里 `FUNCS` 是「工具名 → 函数」，`TOOLS` 是给模型看的 schema。模型返回工具名，代码按名字取函数；加第七个工具只改这一个文件。注意：**schema 无论如何都得写**，表省掉的是代码侧的分派。

**2. 校验层只有一个出口**

```python
{"ok": True,  "data": ...}      # 成功
{"ok": False, "error": "..."}   # 失败，一句人话
```

工具自己返回 `ok` 形状的直接放行；旧式字符串才包装。失败时模型能读懂 `error` 并决定重试还是如实告知，而不是把错误当结果交给用户。

**3. 入参校验交给框架**

`main.py` 里 `message: str = Field(..., min_length=1, max_length=500)`：缺字段、类型错、超长，FastAPI 在进函数之前就挡成 **422**，不会崩成 500。

## 已知限制

- `session_id` 的对话历史存在内存 dict 里，服务重启即清空
- `/chat` 是同步阻塞调用，模型慢时整个请求会等；生产环境应改成异步或加超时
- 天气接口对无效城市返回 500 而不是 404，本地未做城市白名单
- 新闻只取标题和链接，没有正文抓取与摘要

## 截图

![命令行对话](screenshots/01-cli.png)

![接口文档](screenshots/02-docs.png)

![调用返回](screenshots/03-chat-200.png)
