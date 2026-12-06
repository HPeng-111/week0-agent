"""W4-D3 · 文档切分：把长文档切成能检索的块

三条规则：
1. 先按空行切「段」，表格（连续的 | 行）保持整块，绝不拦腰切
2. 段落太小就合并，单块不超过 MAX_CHARS
3. 相邻块之间带 OVERLAP 字重叠，避免答案正好跨在切口上
"""
import re

MAX_CHARS = 400
OVERLAP = 50


def split_blocks(text):
    """按空行切段；段内再按「连续 | 行」与普通文本拆开，避免表格后面紧跟的标题被卷进来。"""
    paragraphs, cur = [], []
    for line in text.splitlines():
        if line.strip() == "":
            if cur:
                paragraphs.append(cur)
                cur = []
        else:
            cur.append(line)
    if cur:
        paragraphs.append(cur)

    blocks = []
    for para in paragraphs:
        run, mode = [], para[0].lstrip().startswith("|")
        for line in para:
            is_row = line.lstrip().startswith("|")
            if is_row != mode and run:
                blocks.append("\n".join(run))
                run = []
            mode = is_row
            run.append(line)
        if run:
            blocks.append("\n".join(run))
    return blocks


def is_table(block):
    return block.lstrip().startswith("|")


def tail_by_lines(prev, n):
    """从 prev 末尾按整行往前取，累计约 n 字。"""
    out, total = [], 0
    for line in reversed(prev.splitlines()):
        out.append(line)
        total += len(line)
        if total >= n:
            break
    return "\n".join(reversed(out))


def split_long(block, limit):
    """超长段落按句号/换行切开，再按 limit 合并。"""
    parts = re.split(r"(?<=[。！？])", block)
    out, buf = [], ""
    for p in parts:
        if not p:
            continue
        if len(buf) + len(p) <= limit:
            buf += p
        else:
            if buf:
                out.append(buf)
            buf = p if len(p) <= limit else p[:limit]
    if buf:
        out.append(buf)
    return out

def split_table(block, limit):
    """超长表格按行拆成多个子表，每块都重复表头（前两行）。"""
    block = compact_table(block)
    lines = block.splitlines()
    if len(lines) < 4:
        return [block]
    header, body = lines[:2], lines[2:]      # 表头行 + |---|---| 分隔行
    head_len = len("\n".join(header)) + 1

    out, cur, size = [], [], head_len
    for line in body:
        if size + len(line) + 1 > limit and cur:
            out.append("\n".join(header + cur))
            cur, size = [], head_len
        cur.append(line)
        size += len(line) + 1
    if cur:
        out.append("\n".join(header + cur))
    return out

def compact_table(block):
    """压短表格：每格去掉对齐用的空格（对检索没用，只是给人看的）。"""
    out = []
    for line in block.splitlines():
        if not line.strip().startswith("|"):
            out.append(line)
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        # 分隔行（每格只有 - 和 :）压成 ---，保留结构但去掉长度
        if all(c and set(c) <= set("-:") for c in cells):
            cells = ["---"] * len(cells)

        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)

def chunk(text, limit=MAX_CHARS, overlap=OVERLAP):
    """主函数：返回块列表。"""
    blocks = split_blocks(text)
    chunks = []
    buf = ""

    for b in blocks:
        # 超长的非表格段，先切开
        if not is_table(b) and len(b) > limit:
            for piece in split_long(b, limit):
                chunks.append(piece)
            continue

        # 表格整块：单独成块，不和其他内容合并
        if is_table(b):
            if buf:
                chunks.append(buf)
                buf = ""
            if len(b) > limit:
                chunks.extend(split_table(b, limit))
            else:
                chunks.append(b)
            continue

        # 普通段落：能塞就塞，塞不下就封块
        if len(buf) + len(b) + 2 <= limit:
            buf = f"{buf}\n\n{b}" if buf else b
        else:
            if buf:
                chunks.append(buf)
            buf = b

    if buf:
        chunks.append(buf)

    # 加重叠：下一块开头补上一块的尾部（按整行截取，避免把半行粘到下一块）
    if overlap > 0:
        result = [chunks[0]]
        for i in range(1, len(chunks)):
            prev, cur = chunks[i - 1], chunks[i]
            if is_table(cur):          # 表格不加前缀，否则会破坏表格
                result.append(cur)
            else:
                tail = tail_by_lines(prev, overlap)
                result.append(f"{tail}\n{cur}" if tail else cur)
        chunks = result

    return chunks


if __name__ == "__main__":
    path = "G:/DS-Bot/Workspace/learning/roadmap-8weeks.md"
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    pieces = chunk(text)
    print(f"原文 {len(text)} 字，切出 {len(pieces)} 块\n")
    for i, p in enumerate(pieces):
        head = p[:20].replace("\n", "⏎")
        print(f"[{i:02d}] {len(p):>4} 字 | {head}")

    print("\n=== 静默失败自检 ===")
    print("空块数：", sum(1 for p in pieces if not p.strip()))
    print("重复块数：", len(pieces) - len(set(pieces)))
    print("表格块数：", sum(1 for p in pieces if is_table(p)))
    print("被劈开的表格行：", sum(1 for p in pieces for ln in p.splitlines()
                                if ln.startswith("|") and not ln.rstrip().endswith("|")))
