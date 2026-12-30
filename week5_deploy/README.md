---
title: 简历问答助手
emoji: 🤖
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# 简历问答助手

> **操作手册**：[SKILL.md](../../../skills/resume-qa/SKILL.md)（适用场景 / 输入 / 步骤 / 验收 / 常见问题）
> **线上地址**：https://hpeng-111.github.io/resume-qa/ （页面 GitHub Pages，接口腾讯云 SCF）

![线上页面：手机/无痕打开就能问](screenshots/01-online.png)

## 我的简历问答为什么云函数够用

**背景**：简历问答已上线（页面 GitHub Pages + 接口腾讯云 SCF）。面试会问：为什么用云函数，不用常驻容器？

1. **一问一答、不存跨请求状态 → serverless 不丢东西。**
   每次请求自带完整上下文：`/chat` 都重新组装一份 `messages`——system（含简历全文）+ 这次的问题。
   没有任何跨请求的存储（没有 session_id，没有历史列表）。函数实例被回收也不影响下一次请求。

2. **将来加跨会话记忆和定时任务，就必须换常驻容器 + 外部存储。**
   具体说：换容器承载常驻进程，用 Postgres 存 `threads` / `runs`（LangGraph 的检查点表）。
   因为云函数实例随时会被回收（scale-to-zero），内存里的对话历史留不住。
   取回历史是按 `thread_id` 的精确查询（不是语义检索），取出来同样拼进 `messages`。

3. **官方原话：「scale-to-zero 会丢任务」。**
   scale-to-zero = 没有请求时实例数缩到 0；实例被销毁，内存状态清空，正在跑的长任务可能被中断。
   这是官方划出的能力边界，不是我们的实现问题。

> 一句话：serverless 用「随时回收实例」换省钱，代价是不能存状态。所以一问一答的问答够用；要记忆、要定时任务就不够。

一个可以直接对话的简历：访客不用登录、不用装任何东西，打开链接就能提问。

## 它是什么

FastAPI 提供页面与接口，后端调用通义千问（`qwen-plus`）回答关于简历的问题。
知识库是一份 2500 字的 Markdown 简历，全文放进 system prompt——**刻意不做 RAG**：
全文只占模型上下文约 2%，切分与检索只会引入新的错误来源。

## 为什么不用平台（Coze / 百炼）的分享链接

两家平台的应用分享页都要求访客登录，招聘方点开先撞登录页。
自己写页面 + 后端调 API，访问者只碰到网页，密钥永远不出服务端。
**免登录的本质不是技术突破，而是「谁控制入口」**。

## 技术栈

- FastAPI + Uvicorn：页面与 `/chat` 接口
- 通义千问 `qwen-plus`：通过 OpenAI SDK 兼容接口调用
- Docker：HF Spaces 部署形态

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 返回聊天页面（手写 HTML + CSS + JS） |
| POST | `/chat` | 入参 `{"message": "问题"}`，返回 `{"answer": "回答"}` |

## 密钥

`DASHSCOPE_API_KEY` 通过 HF Spaces 的 **Repository secrets** 注入，
不会出现在代码或仓库里的任何文件中。

## 局限

- 单轮问答，不保留上下文
- 简历更新需要重新部署
- 限流只有按钮禁用，没有服务端频控
