"""W3-D3 · 2026-11-25 · 新闻工具（RSS 解析，只用 requests + xml.etree，不装新库）

返回形状和前两个工具完全一致：
成功 → {"ok": True,  "data": [{"title": ..., "link": ..., "date": ...}, ...]}
失败 → {"ok": False, "error": "一句人话"}

今天的三个坑，都写在代码里：
1. 拿到 200 不代表是 XML —— 403 的 HTML 页面、验证页都会进来，必须先看 Content-Type
2. RSS 里 <pubDate>、<link> 经常缺 —— 一律用 .find() 判 None，不要用下标
3. 解析失败是 ParseError，要单独给它一个分支，别和网络错误混在一起
"""
import os
import sys
import xml.etree.ElementTree as ET

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests

FEED_URL = "https://www.ithome.com/rss/"
TIMEOUT = 10

# 有些站点不认默认 UA，会直接回 403 的 HTML
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def _text(node, tag):
    """取子节点的文本；节点不存在或为空都返回空字符串。"""
    el = node.find(tag)                             
    if el is None or el.text is None:
        return ""
    return el.text.strip()


def get_news(limit=5):
    """抓 RSS，返回前 limit 条。永远返回 dict，永远不抛异常。"""
    try:
        resp = requests.get(FEED_URL, timeout=TIMEOUT, headers=HEADERS)
    except requests.exceptions.Timeout:
        return {"ok": False, "error": f"新闻源超时（{TIMEOUT} 秒），稍后再试"}
    except requests.exceptions.ConnectionError:
        return {"ok": False, "error": "连不上新闻源，检查网络或代理设置"}
    except Exception as e:
        return {"ok": False, "error": f"请求失败：{type(e).__name__}: {e}"}

    if resp.status_code != 200:
        return {"ok": False, "error": f"新闻源返回 {resp.status_code}，可能是被挡了"}

    # 200 也可能是一张 HTML 页面（验证页 / 首页），先看类型再解析
    ctype = (resp.headers.get("Content-Type") or "").lower()
    if "xml" not in ctype and "rss" not in ctype:
        return {"ok": False, "error": f"返回的不是 XML（Content-Type: {ctype or '空'}），可能被挡了"}

    try:
        root = ET.fromstring(resp.content)
    except ET.ParseError as e:
        return {"ok": False, "error": f"XML 解析失败：{e}"}

    items = root.findall(".//item")[:limit]
    if not items:
        return {"ok": False, "error": "新闻源里没有找到任何条目"}

    news = []
    for it in items:
        news.append(
            {
                "title": _text(it, "title"),
                "link": _text(it, "link"),
                "date": it.find("pubDate").text,   # 很多源没有这个字段，允许为空
            }
        )
    return {"ok": True, "data": news}


if __name__ == "__main__":
    out = get_news(5)
    if not out["ok"]:
        print("失败：", out["error"])
    else:
        for i, n in enumerate(out["data"], 1):
            print(f"{i}. {n['title']}  [{n['date']}]")
            print(f"   {n['link']}")
