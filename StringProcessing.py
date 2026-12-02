"""
@author: YuZhangWang
@date: 2024/5/5 22:56:46
@link: https://yuzhang.wang/
"""

Pointer = "Lucky-789"

ThirdValue = ""

for Ch in Pointer:
    if Ch >= "A" and Ch <= "Z":
        ThirdValue += chr(ord(Ch) - ord("A") + ord("a"))

    if Ch >= "a" and Ch <= "z":
        ThirdValue += chr((ord(Ch) - ord("a") - 1) % 26 + ord("a"))

    else:
        ThirdValue = Ch + ThirdValue

print(ThirdValue)
