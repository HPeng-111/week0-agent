"""W3-D1 · 2026-11-23 · 全局配置

所有路径都从 BASE_DIR 拼出来，换目录、换电脑都不会崩。
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))   # week3_agent/
DATA_DIR = os.path.join(BASE_DIR, "data")
LOG_DIR = os.path.join(BASE_DIR, "logs")
SCHEDULE_FILE = os.path.join(DATA_DIR, "schedule.json")

MODEL = "deepseek-chat"

# 第一次运行自动建目录
for _d in (DATA_DIR, LOG_DIR):
    os.makedirs(_d, exist_ok=True)
