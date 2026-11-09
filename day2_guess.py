from itertools import count
import random


count = 0
"""while True:
    guess = input("猜一个1-10的数字：")
    count = count + 1
    if int(guess) ==  answer:
        print(f"猜对了,你用了{count}次")
        break
    elif int(guess) > answer:
        print("大了")
    else:
        print("小了")"""

while True:
    answer = random.randint(1,3)
    guess = input("猜一个1-3的数字：")
    if int(guess) ==  answer:
        cont = input("猜对了,再玩一局吗？y/n ：")
        if str(cont) != "y":
            break
    elif int(guess) > answer:
        print("大了")
        break
    else:
        print("小了")
        break