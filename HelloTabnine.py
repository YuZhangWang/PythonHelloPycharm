"""
@author: YuZhangWang
@date: 2022/6/23 14:04:16
@link: https://yuzhang.wang/
"""

Text = "491053"
for _Index in range(2):
    Count = len(Text)
    DeepIndex = 0
    for InnerIndex in range(1, Count - 1):
        if Text[DeepIndex] >= Text[InnerIndex]:
            DeepIndex = InnerIndex
        else:
            break
    Text = Text[0:DeepIndex] + Text[DeepIndex + 1 :]

print(Text)
