"""阿里云函数计算（FC）的启动入口

FC 配置里的「启动命令」填：python3 main.py
监听的端口填：9000

为什么单独一个 main.py 而不是直接用 app.py：
FC 的启动命令、端口这些是平台侧配置，单独一个入口文件对齐它的约定，
以后换平台（比如腾讯云、Render）只要改这一个文件，业务代码 app.py 不动。

为什么要把 lib 目录塞进 sys.path：
FC 的自定义运行时不会自动安装 requirements.txt，
依赖是本地按 Linux 平台（manylinux2014_x86_64 / cp310）下载好、跟代码一起上传的，
放在 lib/ 目录里，所以运行时必须手动把它加进模块搜索路径。
"""
import os
import sys

# 让 Python 能在 lib/ 里找到 fastapi / uvicorn / openai 等依赖
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "lib"))

import uvicorn  # noqa: E402

from app import app  # noqa: E402

if __name__ == "__main__":
    # FC 可能通过 FC_SERVER_PORT 注入端口；没有就用默认 9000
    port = int(os.getenv("FC_SERVER_PORT", "9000"))
    # host 必须是 0.0.0.0，绑 127.0.0.1 会导致平台健康检查超时
    uvicorn.run(app, host="0.0.0.0", port=port, workers=1)
