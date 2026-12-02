"""
@author: YuZhangWang
@date: 2024/5/10 15:15:42
@link: https://yuzhang.wang/
"""

import random

Count = 8

FirstValue = [7, 11, 13, 17, 19, 23, 29, 31]

Key = random.randint(13, 24)

Index, InnerIndex, ThirdValue = 0, Count - 1, 0

while Index <= InnerIndex:
    MiddleValue = (Index + InnerIndex) // 2

    if FirstValue[MiddleValue] == Key:
        break

    elif FirstValue[MiddleValue] > Key:
        InnerIndex = MiddleValue - 1
        ThirdValue -= 1

    else:
        Index = MiddleValue + 1
        ThirdValue += 1

print(ThirdValue)  # 求运行完代码，c可能的数字
