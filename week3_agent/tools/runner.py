"""W3-D4 · 2026-11-26 · 统一校验层（dispatching + 兜底）

三个工具现在的返回已经有两种样子：
- schedule / weather / news 自己就返回 {"ok": ...}  —— 直接放行
- 万一是旧式返回（字符串）—— 统一包一层，并识别「做不到」的措辞

所以这里只做三件事：
1. 按名字找函数（找不到就告诉模型有哪些）
2. 执行时兜住参数错和任何异常
3. 保证出口永远是 {"ok": bool, ...}
"""
from . import FUNCS

BAD_TOKENS = ("算不了", "不支持", "没有找到", "查不到", "失败", "暂无")


def run_tool(name, args):
    """永远返回 dict，永远不抛异常。"""
    fn = FUNCS.get(name)
    if fn is None:
        return {
            "ok": False,
            "error": f"没有名为 {name} 的工具，可用工具：{', '.join(FUNCS)}",
        }

    try:
        out = fn(**args)
    except TypeError as e:
        return {"ok": False, "error": f"参数不匹配：{e}。请严格按工具的 parameters 传参。"}
    except Exception as e:
        return {"ok": False, "error": f"执行出错：{type(e).__name__}: {e}"}

    # 新式工具自己已经给了形状，原样放行
    if isinstance(out, dict) and "ok" in out:
        return out

    # 旧式返回（字符串/列表）：包一层
    if isinstance(out, str) and any(t in out for t in BAD_TOKENS):
        return {"ok": False, "error": out}
    return {"ok": True, "data": out}
