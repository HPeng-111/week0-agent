# 第 1 周 D3 · 2026-11-09 · 命令行待办清单（列表 + dict + 下标与序号的坑）
todos = []
while True:
    cmd = input("> ").strip()
    if cmd.startswith("add "):
        todos.append({"text":cmd[4:], "done": False})
        print(todos)
    if cmd =="list":
        if not todos:
            print("还没有待办")
        else:
            i = 1
            for t in todos:
                mark = "[x]" if t["done"] else "[ ]"
                print(i, mark, t["text"])
                i = i + 1
    if cmd.startswith("done "):
        try:
            n = int(cmd[5:])
        except ValueError:
            print("序号要是数字")
            continue
        if not 1 <= n <= len(todos):
            print("还没有第",n, "条")
        else:
            todos[n-1]["done"] = True
            print("第",n,"条已完成")
        
    if cmd.startswith("del "):
        try:
            n = int(cmd[4:])
        except ValueError:
            print("序号要是数字")
            continue
        if not 1 <= n <= len(todos):
            print("还没有第",n, "条")
        else:
            del todos[n-1]
    if cmd == "quit":
        break