"""
@author: YuZhangWang
@date: 2023-08-08 00:49:26
@link: https://yuzhang.wang/
"""

import random

# 初始化游戏棋盘
Board = [" "] * 16

# 定义玩家和电脑的棋子
Player = "X"
Computer = "O"

# 定义井字棋的获胜组合
WinningCombinations = [
    [0, 1, 2, 3],
    [4, 5, 6, 7],
    [8, 9, 10, 11],
    [12, 13, 14, 15],  # 横线
    [0, 4, 8, 12],
    [1, 5, 9, 13],
    [2, 6, 10, 14],
    [3, 7, 11, 15],  # 竖线
    [0, 5, 10, 15],
    [3, 6, 9, 12],  # 对角线
]


# 打印当前的棋盘状态
def PrintBoard(Board):
    print("-----------------")
    for Index in range(0, 16, 4):
        print("|", Board[Index], "|", Board[Index + 1], "|", Board[Index + 2], "|", Board[Index + 3], "|")
        print("-----------------")


# 检查是否游戏结束（某一方获胜或平局）
def IsGameOver(Board):
    # 检查是否有任意一方获胜
    for Combo in WinningCombinations:
        if Board[Combo[0]] == Board[Combo[1]] == Board[Combo[2]] == Board[Combo[3]] != " ":
            return True

    # 检查是否平局（棋盘已满）
    return " " not in Board


# 玩家下棋
def PlayerMove(Board, Move):
    Move = int(Move) - 1
    if Board[Move] == " ":
        Board[Move] = Player
        return True
    else:
        return False


# 电脑下棋（随机选择空闲位置）
def ComputerMove(Board):
    AvailableMoves = [Index for Index in range(16) if Board[Index] == " "]
    Move = random.choice(AvailableMoves)
    Board[Move] = Computer


# 游戏主循环
def PlayGame():
    Board = [" "] * 16
    print("欢迎来到井字棋游戏！")
    PrintBoard(Board)

    while not IsGameOver(Board):
        Move = input("请输入你的下棋位置（1-16）:")
        if Move.isdigit() and int(Move) in range(1, 17):
            if PlayerMove(Board, Move):
                PrintBoard(Board)
                if IsGameOver(Board):
                    break
                ComputerMove(Board)
                PrintBoard(Board)
            else:
                print("该位置已被占用，请重新输入！")
        else:
            print("输入无效，请重新输入！")

    # 添加判断条件，当玩家获胜时结束游戏
    if " " not in Board:
        print("平局！")
    elif any(
        Board[Combo[0]] == Board[Combo[1]] == Board[Combo[2]] == Board[Combo[3]] == Player
        for Combo in WinningCombinations
    ):
        print("恭喜你，你赢了！")
        print("游戏结束")
    else:
        print("很遗憾，你输了！")
        print("游戏结束")


# 运行游戏
if __name__ == "__main__":
    PlayGame()
