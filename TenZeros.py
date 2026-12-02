"""
@author: YuZhangWang
@date: 2024/5/10 15:28:28
@link: https://yuzhang.wang/
"""

Li = [2, 3, 1] + [0] * 10
Head, Tail = 0, 3

for _Index in range(2):
    Time = Li[Head]
    Head += 1

    for _InnerIndex in range(2):
        if Time < Li[Head]:
            Li[Tail] = Time
            Time = Li[Head]

        else:
            Li[Tail] = Li[Head]
        Head += 1
        Tail += 1

    Li[Tail] = Time
    Tail += 1

print(Li[Head:Tail])  # 求运行完程序的结果
