# week0-agent · 从调 API 到能调用工具的 Agent

> 一个零基础 4 天写出来的练手仓库：先跑通大模型 API，再让模型自己决定「要不要调用工具」，最后让程序上网取真实数据。
> 技术栈：Python + DeepSeek `deepseek-chat` + OpenAI SDK（工具调用 / Function Calling）+ requests。

## 项目索引（8 周作品集）

| 项目 | 一句话 | 技术栈 | 怎么跑 | 入口 |
|---|---|---|---|---|
| **week0-agent**（W1–W2） | 从第一个 API 调用到能调工具的 Agent：5 个工具 + 统一校验层 + 错误回填重试 + 记忆窗口 | Python · DeepSeek · Function Calling | `python agent_v2.py` | [本 README](#目录) |
| **三合一 Agent**（W3） | 日程 / 天气 / 新闻三工具 + 统一 dispatch（FUNCS 表）+ FastAPI `/chat` | FastAPI · DeepSeek · HTTP/XML | `python week3_agent/agent.py` | [week3_agent/README.md](week3_agent/README.md) |
| **RAG + 评测**（W4 / W7） | 手写 RAG 链路（切块→embedding→检索→生成）+ 25 条评测集 + 成本上限 | 百炼 embedding · DeepSeek · LangGraph | `python week7_eval/eval.py` | [week4_rag/README.md](week4_rag/README.md) · [week7_eval/README.md](week7_eval/README.md) |
| **简历问答助手**（线上） | 手机打开就能问的简历问答页（免登录） | FastAPI · 通义千问 · 腾讯云 SCF · GitHub Pages | 点开链接就能用 | https://hpeng-111.github.io/resume-qa/ |

**怎么证明它有效（W7 评测数字）**

- 25 条测试集：14 条有答案 + 11 条无答案（测编不编）
- 基线 20/20 → 加 5 条难题 **24/25** → 检索 k=3→5 → **25/25（100%）**
- 平均 **0.7s** / **1295 token** / 单次约 **0.0029 元**
- 缓存重复问题**省 50%**；改写开关被「验证门槛」判**负优化**（不使用）

## 目录

| 文件 | 作用 |
|---|---|
| `hello_llm.py` | 最小的一次大模型 API 调用（25 行，看懂它再往下） |
| `mini_agent.py` | 会调用工具的 Agent 主程序（交互式，输入 `quit` 退出） |
| `day2_guess.py` | 猜数字小游戏：`while` 循环、`random`、输入校验 |
| `day3_todo.py` | 命令行待办清单：列表 + 字典、增删改查、越界保护 |
| `day4_http.py` | 调 GitHub 公开接口，带状态码判断、超时和异常兜底 |
| `day7_chat_v1.py` | **命令行 AI 问答工具 v1**：流式输出 + 多轮记忆 + 历史存档 |
| `tools_v2.py` | 5 个工具的 schema 与函数体（`get_time` / `calc` / `flip_coin` / `get_weather` / `read_note`） |
| `agent_v2.py` | **第 2 周成品**：5 工具 + 统一校验层 + 错误回填重试 + 记忆窗口的命令行 Agent |
| `W2_D4_validate.py` | 参数校验的单独实验：四类错误各自返回什么 |
| `ca_bundle.pem` | 证书包（正常根证书 + 本机加速工具根证书），给 `day4_http.py` 用 |
| `requirements.txt` | 依赖清单 |
| `.env.example` | key 模板，复制成 `.env` 使用（`.env` 已被 `.gitignore` 挡住，不会提交） |

## 快速开始（3 步）

```powershell
# 1. 拉代码 + 建虚拟环境 + 装依赖
git clone https://github.com/HPeng-111/week0-agent.git
cd week0-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. 配 key：把 .env.example 复制成 .env，填入自己的 DeepSeek API key
Copy-Item .env.example .env
notepad .env          # 写入 DEEPSEEK_API_KEY=sk-你的key

# 3. 运行
python mini_agent.py
```

其中 `day2_guess.py`、`day3_todo.py`、`day4_http.py` 不需要 key，可以直接跑。

## 运行示例（真实终端输出）

**命令行问答工具 v1** `python day7_chat_v1.py`

```text
已读回1条历史
已启动。输入 /clear 清空记忆，quit 退出。
--------------------------------------------------

你：用一句话解释什么是 RAG
AI：RAG（检索增强生成）是让大模型先检索外部知识库、再基于检索结果生成回答的技术。

你：quit

再见。
对话已存3条
```

**大模型 Agent** `python mini_agent.py`

```text
你：现在几点？顺便算一下 123*45 等于多少
Agent 思考中……
  [工具] get_time({'city': '北京'}) -> 北京 当前时间：2026-11-07 19:04:44
  [工具] calc({'expression': '123*45'}) -> 5535
Agent：当前时间（北京）：2026-11-07 19:04:44，123 × 45 = 5535
```

**调公开接口** `python day4_http.py`

```text
HPeng-111 有 0 个粉丝 5 个仓库
```

**猜数字** `python day2_guess.py`

```text
猜一个1-10的数字：小了
猜一个1-10的数字：小了
猜一个1-10的数字：猜对了,你猜了3次。
再玩一局吗？(y/n)
```

**命令行待办** `python day3_todo.py`

```text
> add 买牛奶
[{'text': '买牛奶', 'done': False}]
> add 写代码
[{'text': '买牛奶', 'done': False}, {'text': '写代码', 'done': False}]
> list
1 [ ] 买牛奶
2 [ ] 写代码
> done 1
第 1 条已完成
> list
1 [x] 买牛奶
2 [ ] 写代码
> del 2
> list
1 [x] 买牛奶
```

## Agent 是怎么工作的（6 行）

```
用户提问
  → 模型返回 tool_calls（我要调用哪个工具、什么参数）
  → 我的代码执行对应的 Python 函数
  → 结果拼成 {"role": "tool"} 消息回填到历史
  → 把更新后的历史再发给模型
  → 模型给出最终文字回答（或继续调下一个工具）
```

模型自己没有手：它只负责**决定**调哪个工具、传什么参数；真正**执行**的永远是代码。这就是 Agent 与聊天机器人的区别。

任何 Agent 框架（LangChain / LangGraph / CrewAI）底层跑的都是这个循环，只是外面包了状态管理、分支和重试。

## 五个工具

| 工具 | 作用 |
|---|---|
| `get_time(city)` | 按城市返回真实时区时间（北京、上海、纽约、伦敦、东京；其他城市明确告知不支持） |
| `calc(expression)` | 计算四则运算表达式 |
| `flip_coin()` | 抛硬币 |
| `get_weather(city, date)` | 查天气（**假数据**，只支持北京/上海/深圳的「今天」；问未来会直说查不到） |
| `read_note(name)` | 读本地 `notes_demo/` 下的笔记文件（**本地假数据**，不访问云端） |

工具描述（`description`）里写死三件事：**什么时候该用、什么时候不该用、参数是什么**。只写「只支持 X」不够，必须同时写「不是 X 时怎么办」，否则模型会强行凑成 X 去调用。

## Agent v2：校验层、重试、记忆

`agent_v2.py` 是第 2 周的成品，相比第 1 周多了三项能力。

**1. 统一校验层**：所有工具调用都走 `run_tool()`，出口只有两种形状，永不抛异常：

```python
{"ok": True,  "data": ...}
{"ok": False, "error": "..."}
```

四类错误各有出口：未知工具、缺参数（`TypeError`）、类型/能力错、执行异常。模型拿到 `ok:false` 后会读 `error`，能改参数就改，改不了就如实说明。

**2. 工具循环 + 兜底作答**：一条消息最多 2 轮工具调用，轮数用完后用 `tool_choice="none"` 强制模型基于已有结果作答。循环只负责「调工具」，答案永远由另一次模型调用产生——少这一次，函数就会漏 `return`，界面只显示 `AI：None`。

**3. 记忆窗口**：保留 `system` + 最近 12 条，超出自动裁剪。切点必须落在 `user` 消息上，否则会把 assistant 的 `tool_calls` 和对应的 `tool` 消息切开，接口报 400。

## 简历问答智能体（Coze 平台版）

在扣子编程上用自然语言搭出来、已部署上线的问答智能体：简历文档进知识库，招聘方可以直接追问项目细节。

- **解决什么问题**：简历只有几行字，招聘方想问「工具调用出错怎么处理」「为什么从通信转 AI」，没人当场答；这个智能体照着知识库回答，控制在 5 行内，答不了的直接说「文档里没有记录」，不编。
- **怎么搭的**：把简历文档替换进 `assets/` → 重新导入知识库 → 平台里调提示词与检索 → 部署拿到分享链接。
- **在哪用**：`https://code.coze.cn/web-sdk/7710253445579604031`，手机浏览器可直接打开（首次访问需登录扣子账号）。

![部署页](coze/01-deploy.png)

![电脑端对话](coze/02-desktop-chat.png)

![手机打开](coze/03-mobile.jpg)

## 已知限制（诚实说明）

- 第 1 周的 `mini_agent.py` 最多 5 轮工具调用，到上限直接返回「工具调用轮数超限」，没有降级策略；第 2 周的 `agent_v2.py` 已改成 2 轮 + `tool_choice="none"` 兜底作答。
- `calc` 用 `eval` 求值（已禁用内置函数），只适合练手，不适合暴露给不可信输入。
- `day3_todo.py` 的 `add` 之后会顺手打印一次原始列表，是练习期留下的调试输出。
- `day4_http.py` 只演示了状态码、超时和异常兜底，没有做重试。
- 没有自动测试，也没有评测集；通过率、耗时等数字暂缺。
- 本机若开着 GitHub 加速工具（如 Watt Toolkit / Steam++），它会用自签证书接管 `api.github.com`；`day4_http.py` 通过 `ca_bundle.pem`（正常根证书 + 本机加速工具的根证书）完成校验。没开加速工具时同一份文件也能用。

## 本地开发

```powershell
.\.venv\Scripts\Activate.ps1
python agent_v2.py       # 第 2 周成品：工具 + 校验 + 重试 + 记忆
python mini_agent.py     # 第 1 周版本；输入 quit 退出
```

改代码后必须**退出重跑**，Python 不会热更新。
