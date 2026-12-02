"""
@author: YuZhangWang
@date: 2023-12-22 14:58:54
@link: https://yuzhang.wang/
"""

import random

StaffList = []
for Index in range(0, 300):
    StaffList.append(f"员工{Index}")

LotteryLevels = [30, 6, 3]
Count = 0
while Count < 3:
    Choice = input(f"开始抽{3 - Count}奖...:")
    Winners = random.sample(StaffList, LotteryLevels[Count])
    print(Winners)
    for Pointer in Winners:
        StaffList.remove(Pointer)  # 删除已中奖者
    Count += 1
