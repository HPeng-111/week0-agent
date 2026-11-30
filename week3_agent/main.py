"""W3-D6 · 2026-11-29 · 把命令行 Agent 包成一个 HTTP 服务

启动：
    uvicorn main:app --reload

然后浏览器打开：
    http://127.0.0.1:8000/docs

三个概念，跑通就能讲清：
- POST /chat 接受 JSON body，返回 JSON
- 缺字段或类型不对，FastAPI 自动回 422（不是 500）
- 每个 session_id 各自一份对话历史
"""
from fastapi import FastAPI
from pydantic import BaseModel, Field

from fastapi.openapi.docs import get_swagger_ui_html

from agent import SYSTEM, chat_once

app = FastAPI(title="三合一生活助手 API", version="0.1.0", docs_url=None)

# session_id → messages，演示用，重启就清空
SESSIONS = {}


class ChatIn(BaseModel):
    """请求体：缺 message 会被 Pydantic 挡成 422。"""

    message: str = Field(..., min_length=1, max_length=500)
    session_id: str = "default"


class ChatOut(BaseModel):
    answer: str
    session_id: str
    history: int


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatOut)
def chat(body: ChatIn):
    messages = SESSIONS.setdefault(
        body.session_id, [{"role": "system", "content": SYSTEM}]
    )
    answer = chat_once(body.message, messages)
    return ChatOut(answer=answer, session_id=body.session_id, history=len(messages))

@app.get("/docs", include_in_schema=False)
def custom_docs():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - API 文档",
        swagger_js_url="https://registry.npmmirror.com/swagger-ui-dist/5.17.14/files/swagger-ui-bundle.js",
        swagger_css_url="https://registry.npmmirror.com/swagger-ui-dist/5.17.14/files/swagger-ui.css",
    )