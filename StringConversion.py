"""
@author: YuZhangWang
@date: 2024/6/22 19:51:05
@link: https://yuzhang.wang/
"""

FourthValue = [["c", 1], [1, 2], ["o", 3], [15, 4], ["d", 5], [9, 6], ["e", 7], [6, -1]]

Time = 0
Outs = ""

while Time != -1:
    Text = FourthValue[Time][1]

    Outs = chr((ord(FourthValue[Time][0]) - 97 + FourthValue[Text][0]) % 26 + 97) + Outs

    Time = FourthValue[Text][1]

print(Outs)
