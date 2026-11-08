# week0-agent · 第一个能调用工具的 Agent

> 一个 120 行的迷你 Agent：让大模型自己决定「要不要调用工具、调用哪个、传什么参数」，再根据工具返回的结果作答。
> 支持多轮对话，最多 5 轮工具调用。技术栈：Python + DeepSeek `deepseek-chat` + OpenAI SDK（工具调用 / Function Calling）。

## 它能做什么

```
你：现在几点？顺便算一下 123*45 等于多少
Agent 思考中……
  [工具] get_time({'city': '北京'}) -> 北京 当前时间：2026-11-07 19:04:44
  [工具] calc({'expression': '123*45'}) -> 5535
Agent：当前时间（北京）：2026-11-07 19:04:44，123 × 45 = 5535
```

三个工具：

| 工具 | 作用 |
|---|---|
| `get_time(city)` | 按城市返回真实时区时间（北京、上海、纽约、伦敦、东京；其他城市会明确告知不支持） |
| `calc(expression)` | 计算四则运算表达式 |
| `flip_coin()` | 抛硬币 |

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

没有 key 也可以先跑 `python hello_llm.py` 之外的代码看看结构（运行本身需要 key）。

## 它是怎么工作的（6 行）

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

## 文件

| 文件 | 作用 |
|---|---|
| `hello_llm.py` | 最小的一次 API 调用（25 行，看懂它再往下） |
| `mini_agent.py` | 会调用工具的 Agent 主程序（交互式，输入 `quit` 退出） |
| `requirements.txt` | 依赖清单 |
| `.env.example` | key 模板，复制成 `.env` 使用（`.env` 已被 `.gitignore` 挡住，不会提交） |

## 已知限制（诚实说明）

- 最多 5 轮工具调用，到上限直接返回「工具调用轮数超限」，没有降级策略。
- `calc` 用 `eval` 求值（已禁用内置函数），只适合练手，不适合暴露给不可信输入。
- 工具出错时统一返回错误字符串，模型可能不会自动重试。
- 没有自动测试，也没有评测集；通过率、耗时等数字暂缺。
- 演示视频待补（计划在后续项目完成后统一录制）。

## 本地开发

```powershell
.\.venv\Scripts\Activate.ps1
python mini_agent.py     # 交互式；输入 quit 退出
```

改代码后必须**退出重跑**，Python 不会热更新。
