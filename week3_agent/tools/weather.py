"""W3-D2 · 2026-11-24 · 天气工具（真实接口 wttr.in，不需要 API key）

返回形状跟 W2-D4 的校验层完全一致：
成功 → {"ok": True,  "data": "北京 晴 12℃"}
失败 → {"ok": False, "error": "一句人话"}

今天的重点不是「能查到天气」，是**失败要分成三个分支，各给人话**：
1. 超时      —— 等太久
2. 连不上    —— 网络/代理问题
3. 非 200    —— 接口活着但拒绝了这次请求
另外两个隐藏坑：返回的不是 JSON、城市名不存在导致结构对不上。
"""
import json
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests

BASE_URL = "https://wttr.in/{}?format=j1"
TIMEOUT = 10


def get_weather(city):
    """查某个城市当前天气。永远返回 dict，永远不抛异常。"""
    city = (city or "").strip()
    if not city:
        return {"ok": False, "error": "缺少城市名"}

    url = BASE_URL.format(city)

    # ---- 分支 1：请求本身就失败 ----
    try:
        resp = requests.get(url, timeout=TIMEOUT)
    except requests.exceptions.Timeout:
        return {"ok": False, "error": f"查天气超时（超过 {TIMEOUT} 秒），稍后再试"}
    except requests.exceptions.ConnectionError:
        return {"ok": False, "error": "连不上天气服务，检查网络或代理设置"}
    except Exception as e:
        return {"ok": False, "error": f"请求失败：{type(e).__name__}: {e}"}

    # ---- 分支 2：接口活着，但不是 200 ----
    if resp.status_code != 200:
        return {"ok": False, "error": f"天气服务返回 {resp.status_code}，查不到 {city}"}

    # ---- 分支 3：解析 ----
    try:
        data = resp.json()
    except json.JSONDecodeError:
        return {"ok": False, "error": "天气服务返回的不是 JSON"}

    try:
        cur = data["current_condition"][0]
        desc = cur["weatherDesc"][0]["value"]
        temp = cur["temp_C"]
    except (KeyError, IndexError, TypeError):
        return {"ok": False, "error": f"返回结构不认识，城市名可能写错了：{city}"}

    return {"ok": True, "data": f"{city} {desc} {temp}℃"}


if __name__ == "__main__":
    for c in ("北京", "上海", "火星城"):
        print(c, "→", get_weather(c))
