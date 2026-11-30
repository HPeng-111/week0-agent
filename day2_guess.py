# 第 1 周 D2 · 2026-11-08 · 猜数字游戏（while 循环 + 输入校验 + randint）
import random

while True:
    answer = random.randint(1,10)
    count = 0

    while True:
        guess = input("猜一个1-10的数字：")
        count = count + 1
        if int(guess) ==  answer:
            print(f"猜对了,你猜了{count}次。")
            break
        elif int(guess) > answer:
            print("大了")
        else:
            print("小了")
    cont = input("再玩一局吗？(y/n)")
    if cont != "y":
        break