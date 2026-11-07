# week0 · 第一个 Agent

第 0 周的练手项目：调用大模型 API，并让它自己决定调用工具。

## 文件

| 文件 | 作用 |
|---|---|
| `hello_llm.py` | 最小的一次 API 调用 |
| `mini_agent.py` | 会调用工具的 mini Agent（交互式） |
| `.env` | 存 API key（自己创建，不提交） |

## 怎么跑

```powershell
cd "G:\DS-Bot\Workspace\learning\week0\code"
.\.venv\Scripts\Activate.ps1
python hello_llm.py
python mini_agent.py
```

## 配置 key

把 `.env.example` 复制成 `.env`，填入自己的 key：

```
DEEPSEEK_API_KEY=sk-你的key
```

## 练习

给 `mini_agent.py` 加第 3 个工具（如 `flip_coin` 抛硬币、`get_weather` 假天气），
需要改 4 处：写函数、加 schema、登记到 `FUNCS`、改提问。
