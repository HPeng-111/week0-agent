"""W5-D2 · 简历问答助手（免登录版）

【架构】
    浏览器（免登录） --HTTP--> 本机/服务器 FastAPI --HTTPS--> 百炼 qwen-plus（key 只在后端）

【为什么这么做】
百炼、Coze 的应用分享页都要求登录，招聘方点开会先撞上登录页。
自己写页面 + 后端调 API，访问者只碰到你的网页，key 永远不出服务器。
这就是「免登录」的本质：登录是我们自己控制的，不是平台的。

【怎么跑】
    cd G:/DS-Bot/Workspace/learning/week0/code/week5_deploy
    ..\\.venv\\Scripts\\Activate.ps1
    $env:PYTHONIOENCODING="utf-8"
    uvicorn app:app --host 0.0.0.0 --port 8000

    然后浏览器打开 http://127.0.0.1:8000

【两个路由】
    GET  /        返回聊天页面（一个 HTML）
    POST /chat    收 {"message": "..."}，返回 {"answer": "..."}

【知识库】
直接用 coze/resume-kb.md 全文塞进 system prompt。简历只有 2500 字左右，
不需要向量检索——这是今天最重要的一次「杀鸡不用牛刀」。
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from openai import OpenAI
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent

# week0/code/.env（必须给路径，否则静默不加载 —— 第 4 周踩过）
load_dotenv(BASE_DIR.parent / ".env")

# 简历资料：直接用 markdown 全文当知识库
# 必须用「脚本所在目录」拼路径，不能用本机绝对路径——否则部署到云端找不到文件
KB_PATH = BASE_DIR / "resume-kb.md"

client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)
MODEL = "qwen-plus"

# 系统提示词：规则在前，资料在后（第 4 周 rag.py 的三段式）
SYSTEM = """你是黄鹏的简历问答助手，只根据下面提供的简历资料回答访客的问题。

规则：
1. 只使用【简历资料】里的内容回答，不要用你自己的知识补充。
2. 资料里没有的，直接说「简历里没有这方面的信息」，不要猜、不要编。
3. 回答简洁，2–4 句，不要大段罗列。
4. 不要透露手机号等隐私；邮箱和 GitHub 可以给。

【简历资料】
""" + KB_PATH.read_text(encoding="utf-8")


class ChatIn(BaseModel):
    """POST /chat 的请求体。

    字段：
        message: 访客的问题，最长 500 字（防止有人贴一整篇文章烧 token）
    """

    message: str = Field(..., min_length=1, max_length=500)


app = FastAPI(title="简历问答助手")

# CORS：允许任意来源调用 /chat
# 为什么需要：阿里云 FC 默认域名会给响应强制加 content-disposition: attachment，
# 浏览器地址栏直接打开会被当成附件下载。所以页面放到别处（GitHub Pages），
# 由那边的 JS 跨域调这里的 /chat —— 跨域就必须显式声明允许来源。
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"],
)


PAGE = """<!doctype html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>黄鹏 · 简历问答助手</title>
<style>
  body { font-family: system-ui, "Microsoft YaHei", sans-serif; margin: 0; padding: 16px; background: #f7f7f8; }
  .wrap { max-width: 680px; margin: 0 auto; }
  h1 { font-size: 18px; margin: 8px 0 4px; }
  .hint { color: #888; font-size: 13px; margin-bottom: 14px; }
  #log { background: #fff; border-radius: 12px; padding: 16px; min-height: 240px;
         line-height: 1.7; font-size: 15px; white-space: pre-wrap; }
  .row { display: flex; gap: 8px; margin-top: 12px; }
  input { flex: 1; padding: 12px; border: 1px solid #ddd; border-radius: 8px; font-size: 15px; }
  button { padding: 12px 20px; border: 0; border-radius: 8px; background: #2563eb;
           color: #fff; font-size: 15px; cursor: pointer; }
  button:disabled { background: #9aa; cursor: default; }
</style>
</head>
<body>
<div class="wrap">
  <h1>黄鹏 · 智能体作品演示</h1>
  <div class="hint">试试问：简单介绍下自己 / 做过哪些项目 / 你会 RAG 吗</div>
  <div id="log"></div>
  <div class="row">
    <input id="q" placeholder="输入你的问题…" maxlength="500" autofocus>
    <button id="send">发送</button>
  </div>
</div>
<script>
const log = document.getElementById('log');
const q = document.getElementById('q');
const btn = document.getElementById('send');

function add(who, text) {
  log.textContent += '【' + who + '】' + text + '\\n\\n';
  log.scrollTop = log.scrollHeight;
}

async function send() {
  const text = q.value.trim();
  if (!text) return;
  q.value = '';
  add('访客', text);
  btn.disabled = true;
  try {
    const r = await fetch('/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({message: text}),
    });
    const data = await r.json();
    add('助手', data.answer || ('出错：' + JSON.stringify(data)));
  } catch (e) {
    add('助手', '网络出错：' + e.message);
  } finally {
    btn.disabled = false;
    q.focus();
  }
}

btn.onclick = send;
q.addEventListener('keydown', function (e) { if (e.key === 'Enter') send(); });
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def index():
    """返回聊天页面。

    必须显式写 Content-Disposition: inline。
    否则阿里云 FC 的代理层会给响应加上 `attachment`，浏览器就把页面当文件下载，
    而不是直接显示 —— 这是「打开链接却弹出下载框」的真正原因。

    返回：
        HTML 响应（text/html + inline）
    """
    return HTMLResponse(
        content=PAGE,
        headers={"Content-Disposition": "inline"},
    )


@app.post("/chat")
def chat(body: ChatIn):
    """回答访客的问题。

    参数：
        body: {"message": "访客输入的问题"}
    返回：
        {"answer": "助手的回答"}
    """
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": body.message},
        ],
        temperature=0.3,
    )
    return {"answer": resp.choices[0].message.content}


if __name__ == "__main__":
    # 阿里云函数计算用「自定义运行时 + Web 函数」：
    #   启动命令 `python3 main.py`，监听 0.0.0.0:9000
    #   FC 可能通过 FC_SERVER_PORT 注入端口，有就用它，没有就用 9000
    # 本机直接跑也可以：python app.py
    import uvicorn

    port = int(os.getenv("FC_SERVER_PORT", "9000"))
    uvicorn.run(app, host="0.0.0.0", port=port, workers=1)
