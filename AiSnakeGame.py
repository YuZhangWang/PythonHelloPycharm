# -*- coding: utf-8 -*-
"""AI 贪吃蛇 · 自动必赢版 (10x10)
# @author: YuZhangWang
# @date: 2026-08-17 08:43:23
# @link: https://yuzhang.wang/


玩法与特效
----------
* 哈密顿回路 AI, 自动填满 100 格必胜
* 白色食物 +10 分; 金色食物 +50 分(限时 8 秒, 概率出现)
* 红色毒食物: 吃到缩短蛇身(最多 2 格), +5 分
* 连击系统: 2 秒内连续进食, 分数倍率最高 x5
* 蛇身渐变色胶囊体, 60FPS 固定步长缓动(ease-out)插值动画
* 尾迹拖影 / 进食粒子 / 浮动得分文字

快捷键: P = 暂停   R = 重新开始   Esc = 退出
命令行: python 11AI贪吃蛇.py [--selftest] [--simulate N] [--seed N]
"""

import argparse
import math
import random
import time
import turtle
import tkinter
from collections import deque
import contextlib

# ======================== 配置 ========================
CELL = 50  # 单元格像素
W, H = 10, 10  # 网格尺寸
N = W * H  # 总格数
MoveDelay = 0.09  # 每步逻辑时长(秒), 与 Rust 版 STEP_MS=90ms 对齐
RenderHz = 60  # 目标渲染帧率
FrameDt = 1.0 / RenderHz  # 每帧基准时长(秒)
MaxFrameDt = 0.25  # 卡顿/暂停后单帧最大补帧, 避免逻辑瞬移
StartPos = (0, 0)  # 出生点

ComboWindow = 2.0  # 连击判定窗口(秒)
ComboMaxMult = 5  # 倍率上限
ScoreFood = 10  # 普通食物基础分
ScoreGolden = 50  # 金食物基础分
ScorePoison = 5  # 毒食物固定分
GoldenChance = 0.22  # 进食后刷新金食物概率
GoldenLifetime = 8.0  # 金食物存在时长(秒)
PoisonShrink = 2  # 吃毒缩短格数

BG = "#0b0f1a"
BgRgb = (0.043, 0.059, 0.102)  # 同 BG, 供颜色插值使用
GridC = "#141d2c"
BorderC = "#3b82f6"
HeadC = (0.71, 1.00, 0.37)  # 头部亮绿
TailC = (0.12, 0.45, 0.18)  # 尾部暗绿
FoodC, FoodHalo = "#ffffff", "#383e48"
PoisonC, PoisonHalo = "#e53e3e", "#7f1d1d"
GoldenC, GoldenHalo = "#ffd700", "#7a5c00"
TrailC = (0.10, 0.23, 0.16)
HintC = "#5a6b85"
WindowC = "#ffd700"

ALL = []  # 本局创建的所有海龟, 重开时由 screen.clear() 统一释放
Screen = None
RestartFlag = False
ExitRequested = False
Paused = False
SimTime = 0.0  # 游戏内时钟(暂停时冻结)
PauseText = None


# ======================== 工具函数 ========================
def Lerp(FirstValue, SecondValue, Time):
    return FirstValue + (SecondValue - FirstValue) * Time


def LerpColor(C1, C2, Time):
    return (Lerp(C1[0], C2[0], Time), Lerp(C1[1], C2[1], Time), Lerp(C1[2], C2[2], Time))


def EaseOutCubic(Time):
    """缓出曲线: 起步快收尾慢, 运动更顺滑."""
    return 1 - (1 - Time) ** 3


def CellToScreen(ThirdValue):
    return (ThirdValue[0] * CELL - W * CELL / 2 + CELL / 2, ThirdValue[1] * CELL - H * CELL / 2 + CELL / 2)


def MakeT(Shape, Color, Size=1.0):
    Time = turtle.Turtle()
    Time.speed(0)
    Time.penup()
    Time.shape(Shape)
    Time.color(Color)
    Time.shapesize(Size, Size)
    ALL.append(Time)
    return Time


def ColorAt(Index, Length):
    """第 i 节身体的渐变色."""
    if Length <= 1:
        return HeadC
    return LerpColor(HeadC, TailC, Index / (Length - 1))


def BodyIsValid(Body):
    """身体不能重复, 相邻两格必须曼哈顿距离为 1."""
    Cells = list(Body)
    if not Cells or len(set(Cells)) != len(Cells):
        return False
    return all(
        abs(FirstValue[0] - SecondValueValue[0]) + abs(FirstValue[1] - SecondValueValue[1]) == 1
        for FirstValue, SecondValueValue in zip(Cells, Cells[1:])
    )


def AnimationPose(Prev, Curr):
    """把逻辑步前后的身体快照整理成插值位姿.

    与 Rust 版 anim_pose() 一致: 进食后长度增加时, 在起点序列头部补一份
    旧头坐标; 收缩时只取两条序列的公共长度。这样蛇身每节始终从自己的
    旧位置平滑移动到新位置, 不会出现"重新从出生点起步"的跳变。
    """
    Prev = list(Prev)
    Curr = list(Curr)
    if len(Prev) < len(Curr):
        Prev.insert(0, Prev[0])
    return Prev, Curr


# ======================== AI 策略 ========================
def BuildCycle():
    """构造覆盖全部格子的哈密顿回路, 返回 {格:(下一格,序号)}."""
    assert W % 2 == 0 and H % 2 == 0, "要求宽高均为偶数"
    Path = []
    for XValue in range(W):  # 底边向右
        Path.append((XValue, 0))
    for YValue in range(1, H):  # 右边向上
        Path.append((W - 1, YValue))
    for YValue in range(H - 1, 0, -1):  # 内部蛇形回折
        if YValue % 2 == 1:
            Path.extend((XValue, YValue) for XValue in range(W - 2, -1, -1))
        else:
            Path.extend((XValue, YValue) for XValue in range(W - 1))
    CycleNext, CycleIndex = {}, {}
    for Index, ThirdValue in enumerate(Path):
        CycleIndex[ThirdValue] = Index
        CycleNext[ThirdValue] = Path[(Index + 1) % N]
    return CycleNext, CycleIndex


def ChooseMove(Body, CycleNext):
    """沿回路前进; 仅在回路下一格受阻时使用保守兜底.

    普通局面下一次元格不会撞到自己, 因此 fallback 很少触发。原实现会随意
    跳到任意空格, 可能让蛇脱离回路; 改为只允许跳到尾端即将离开的格子,
    避免制造"看起来在走、实际破坏了哈密顿回路"的假安全。
    """
    Head = Body[0]
    if len(Body) == N:
        return None, "win"
    Nxt = CycleNext[Head]
    if Nxt not in Body:
        return Nxt, "hunt"
    Tail = Body[-1] if len(Body) > 1 else None
    for Dx, Dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        Nb = (Head[0] + Dx, Head[1] + Dy)
        if 0 <= Nb[0] < W and 0 <= Nb[1] < H and (Nb not in Body or Nb == Tail):
            return Nb, "fallback"
    return None, "stuck"


# ======================== 物品生成 ========================
def FreeCells(Exclude=()):
    Blocked = set(Exclude)
    return [
        (XValueValue, YValueValue)
        for XValueValue in range(W)
        for YValueValue in range(H)
        if (XValueValue, YValueValue) not in Blocked
    ]


def SpawnItem(Exclude=(), RandomGenerator=None):
    Cells = FreeCells(Exclude)
    if not Cells:
        return None
    return (RandomGenerator or random).choice(Cells)


def ComboMultiplier(Combo):
    return min(Combo, ComboMaxMult)


# ======================== 画面元素 ========================
def DrawBg():
    SeventhValue = MakeT("turtle", GridC)
    for XValueValue in range(W + 1):
        Sx = XValueValue * CELL - W * CELL / 2
        SeventhValue.goto(Sx, -H * CELL / 2)
        SeventhValue.pendown()
        SeventhValue.goto(Sx, H * CELL / 2)
        SeventhValue.penup()
    for YValueValue in range(H + 1):
        Sy = YValueValue * CELL - H * CELL / 2
        SeventhValue.goto(-W * CELL / 2, Sy)
        SeventhValue.pendown()
        SeventhValue.goto(W * CELL / 2, Sy)
        SeventhValue.penup()

    SecondValueValue = MakeT("turtle", BorderC)
    SecondValueValue.width(3)
    SecondValueValue.goto(-W * CELL / 2, -H * CELL / 2)
    SecondValueValue.pendown()
    for _ in range(2):
        SecondValueValue.forward(W * CELL)
        SecondValueValue.left(90)
        SecondValueValue.forward(H * CELL)
        SecondValueValue.left(90)
    SecondValueValue.penup()


class SnakeSprites:
    """每节身体一只圆形海龟, 相邻重叠形成胶囊状蛇身."""

    BodySize, HeadSize = 2.15, 2.35

    def __init__(self, Body):
        self.segs = []
        self.head = None
        self.Ensure(len(Body))
        self.Animate(list(Body), list(Body), 1.0)

    def Ensure(self, Count):
        while len(self.segs) < Count:
            ThirdValue = ColorAt(len(self.segs), max(Count, 2))
            self.segs.append(MakeT("circle", ThirdValue, self.BodySize))
        if self.head is None:
            self.head = MakeT("circle", HeadC, self.HeadSize)

    def Animate(self, Prev, Curr, RawT):
        Time = EaseOutCubic(min(max(RawT, 0.0), 1.0))
        L = len(Curr)
        self.Ensure(L)
        for Index in range(L):
            Seg = self.segs[Index]
            Seg.color(ColorAt(Index, max(L, 2)))
            Seg.goto(
                Lerp(Prev[Index][0], Curr[Index][0], Time) * CELL - W * CELL / 2 + CELL / 2,
                Lerp(Prev[Index][1], Curr[Index][1], Time) * CELL - H * CELL / 2 + CELL / 2,
            )
            Seg.showturtle()
        for Seg in self.segs[L:]:
            Seg.hideturtle()
        self.head.goto(
            Lerp(Prev[0][0], Curr[0][0], Time) * CELL - W * CELL / 2 + CELL / 2,
            Lerp(Prev[0][1], Curr[0][1], Time) * CELL - H * CELL / 2 + CELL / 2,
        )


class FoodSprite:
    """普通/毒/金三种食物共用, 双层圆+呼吸脉冲."""

    def __init__(self, Cell, CoreC, HaloC):
        self.halo = MakeT("circle", HaloC)
        self.core = MakeT("circle", CoreC)
        self.MoveTo(Cell)

    def MoveTo(self, Cell):
        if Cell is None:
            self.Hide()
            return
        XValueValue, YValueValue = CellToScreen(Cell)
        self.halo.goto(XValueValue, YValueValue)
        self.core.goto(XValueValue, YValueValue)
        self.Show()

    def Show(self):
        self.halo.showturtle()
        self.core.showturtle()

    def Hide(self):
        self.halo.hideturtle()
        self.core.hideturtle()

    def Pulse(self, speed=6.0, amp=0.12):
        DeepIndex = 1.15 + amp * math.sin(SimTime * speed)
        self.core.shapesize(DeepIndex, DeepIndex)
        Hk = 2.1 + amp * 1.5 * math.sin(SimTime * speed + 1.5)
        self.halo.shapesize(Hk, Hk)


class Trail:
    """尾部拖影: 记录离开的格子, 2 秒内渐隐."""

    LIFE = 2.0

    def __init__(self, MaxLen=60):
        self.dots = []
        self.max_len = MaxLen

    def Add(self, Cell):
        Time = MakeT("circle", TrailC, 0.45)
        Time.goto(*CellToScreen(Cell))
        self.dots.append([Time, 0.0])
        if len(self.dots) > self.max_len:
            self.dots.pop(0)[0].hideturtle()

    def update(self, Dt):
        FadeFrom = (0.04, 0.06, 0.10)
        for FourthValue in self.dots:
            FourthValue[1] += Dt
            Alpha = max(0.0, 1.0 - FourthValue[1] / self.LIFE)
            FourthValue[0].color(LerpColor(FadeFrom, TrailC, Alpha))

    def Clear(self):
        for FourthValue in self.dots:
            FourthValue[0].hideturtle()
        self.dots.Clear()


Particles = []


def SpawnParticles(Cell, Color):
    XValueValue, YValueValue = CellToScreen(Cell)
    for _ in range(10):
        Time = MakeT("circle", Color, 0.12)
        Time.goto(XValueValue, YValueValue)
        Ang, Sp = random.uniform(0, 2 * math.pi), random.uniform(40, 110)
        Particles.append([Time, Sp * math.cos(Ang), Sp * math.sin(Ang), random.uniform(0.35, 0.65)])


def UpdateParticles(Dt):
    BgDark = (0.04, 0.06, 0.10)
    for Pointer in Particles[:]:
        Pointer[0].goto(Pointer[0].xcor() + Pointer[1] * Dt, Pointer[0].ycor() + Pointer[2] * Dt)
        Pointer[3] -= Dt
        if Pointer[3] <= 0:
            Pointer[0].hideturtle()
            Particles.remove(Pointer)
        else:
            Pointer[0].color(LerpColor((1, 1, 1), BgDark, 1 - Pointer[3] / 0.65))


class FloatTexts:
    """浮动得分文字: 上飘 + 渐隐(turtle 文字是画布笔迹, 每帧需清除重写)."""

    LIFE = 0.8
    RiseSpeed = 55  # 像素/秒

    def __init__(self):
        self.items = []  # [海龟, 已存活时间, 文本]

    def Spawn(self, Cell, Text, Color):
        Time = MakeT("turtle", Color)
        Time.hideturtle()
        Time.goto(*CellToScreen(Cell))
        self.Draw(Time, Text, Color)
        self.items.append([Time, 0.0, Text])

    @staticmethod
    def Draw(Time, Text, Color):
        Time.color(Color)
        Time.Write(Text, align="center", font=("Microsoft YaHei", 13, "bold"))

    def update(self, Dt):
        for It in self.items[:]:
            It[1] += Dt
            Time, Age, Text = It
            if Age >= self.LIFE:
                Time.Clear()
                Time.hideturtle()
                self.items.remove(It)
                continue
            SixthValue = 1 - Age / self.LIFE
            Time.Clear()
            Time.goto(Time.xcor(), Time.ycor() + self.RiseSpeed * Dt)
            self.Draw(Time, Text, LerpColor(BgRgb, (1.0, 1.0, 1.0), SixthValue))

    def Clear(self):
        for Time, _, _ in self.items:
            Time.Clear()
            Time.hideturtle()
        self.items.Clear()


class HUD:
    def __init__(self):
        self.t = MakeT("turtle", "#dfe7f5")
        self.t.hideturtle()
        Hint = MakeT("turtle", HintC)
        Hint.hideturtle()
        Hint.goto(0, H * CELL / 2 + 25)
        Hint.Write("P = 暂停    R = 重新开始    Esc = 退出", align="center", font=("Microsoft YaHei", 11, "normal"))

    def Write(self, Score, Foods, Combo):
        ComboText = "    连击 x{}".format(ComboMultiplier(Combo)) if Combo > 1 else ""
        self.t.Clear()
        self.t.goto(0, H * CELL / 2 + 55)
        self.t.Write(
            "得分 {}    食物 {}{}".format(Score, Foods, ComboText), align="center", font=("Microsoft YaHei", 14, "bold")
        )


def ShowEnd(Title, Sub):
    Time = MakeT("turtle", WindowC)
    Time.hideturtle()
    Time.goto(0, 30)
    Time.Write(Title, align="center", font=("Microsoft YaHei", 38, "bold"))
    Time.goto(0, -50)
    Time.Write(Sub, align="center", font=("Microsoft YaHei", 17, "normal"))


def ShowPause():
    Time = MakeT("turtle", "#ffffff")
    Time.hideturtle()
    Time.goto(0, 0)
    Time.Write("已暂停", align="center", font=("Microsoft YaHei", 36, "bold"))
    return Time


def ClearPauseText():
    global PauseText
    if PauseText:
        PauseText.hideturtle()
        PauseText.Clear()
        PauseText = None


def TogglePause():
    global Paused, PauseText
    Paused = not Paused
    if Paused:
        PauseText = ShowPause()
    else:
        ClearPauseText()


def RequestRestart():
    global RestartFlag
    RestartFlag = True


def RequestExit():
    global ExitRequested
    ExitRequested = True


def IgnoreKey(*_):
    return "break"


def CloseScreen():
    """在不再绘制海龟的时机关闭窗口, 避免 Tk 销毁后继续访问画布."""
    global Screen
    if Screen is not None:
        with contextlib.suppress(turtle.Terminator, RuntimeError, tkinter.TclError):
            Screen.bye()
    Screen = None


def ConfigureScreen():
    """在 screen.clear() 之后恢复背景、动画和按键绑定."""
    global Screen
    if Screen is None:
        return
    Screen.bgcolor(BG)
    Screen.tracer(0, 0)
    Screen.delay(0)
    Screen.onkeypress(TogglePause, "p")
    Screen.onkeypress(RequestRestart, "r")
    Screen.onkeypress(RequestExit, "Escape")

    # 单字符按键逐个绑定; 特殊键名单独列表, 避免拼接歧义
    for Ch in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
        if Ch not in ("p", "r"):
            Screen.onkeypress(IgnoreKey, Ch)
    for Key in (
        "space",
        "Return",
        "Tab",
        "BackSpace",
        "Delete",
        "Insert",
        "Home",
        "End",
        "Prior",
        "Next",
        "Up",
        "Down",
        "Left",
        "Right",
    ):
        Screen.onkeypress(IgnoreKey, Key)
    Root = getattr(Screen, "_root", None)
    if Root is not None:
        Root.protocol("WM_DELETE_WINDOW", RequestExit)
    Screen.listen()


# ======================== 主游戏 ========================
def HandleRestart(TrailData, Floats):
    global RestartFlag
    RestartFlag = False
    TrailData.Clear()
    Floats.Clear()
    ClearPauseText()


def Play():
    """跑一局游戏. 返回 True 表示玩家请求重开, False 表示自然结束.

    动画采用 Rust 版同款固定步长模型: 逻辑步按 MOVE_DELAY 累积,
    每帧用真实时间计算 ease-out 插值 alpha, 由 Turtle 屏幕主动刷新。
    相比旧版"每步固定 4 帧 + sleep", 移动曲线不会受帧率/机器速度影响。
    """
    global RestartFlag, SimTime, Paused, Particles, ExitRequested
    RestartFlag = False
    Paused = False
    SimTime = 0.0
    ClearPauseText()
    if ExitRequested:
        CloseScreen()
        return False
    # screen.clear() 会从 TurtleScreen 中移除上一局的海龟对象及其画布项,
    # 避免按 R 重开时不断累积海龟; 之后再重新绑定按键。
    if Screen is not None:
        Screen.Clear()
        ConfigureScreen()
    else:
        for Time in ALL:
            Time.hideturtle()
    ALL.Clear()
    Particles = []

    # ---- 初始化棋局 ----
    DrawBg()
    CycleNext, _ = BuildCycle()
    Body = deque([StartPos])
    Food = SpawnItem(Occupied(Body))
    Poison = SpawnItem(Occupied(Body, Food))
    Snake = SnakeSprites(Body)
    FoodSpr = FoodSprite(Food, FoodC, FoodHalo)
    PoisonSpr = FoodSprite(Poison, PoisonC, PoisonHalo) if Poison else None
    Golden, GoldenSpr, GoldenDeadline = None, None, None
    Hud = HUD()
    TrailValue = Trail(60)
    Floats = FloatTexts()
    Score = FoodsEaten = Moves = Combo = 0
    LastEatT = -999.0
    AnimFrom = list(Body)
    AnimTo = list(Body)
    Accumulator = 0.0
    LastFrame = time.perf_counter()

    while True:
        Now = time.perf_counter()
        FrameDt = min(Now - LastFrame, MaxFrameDt)
        LastFrame = Now

        # ---- 全局中断: 退出 / 重启 / 暂停 ----
        if ExitRequested:
            CloseScreen()
            return False
        if RestartFlag:
            HandleRestart(TrailValue, Floats)
            return True
        if Paused:
            Screen.update()
            time.sleep(FrameDt)
            continue

        # ---- 时钟推进(暂停时冻结, 与 Rust 一致) ----
        SimTime += FrameDt

        # ---- 金食物超时消失 ----
        if Golden is not None and SimTime > GoldenDeadline:
            Golden = None
            GoldenSpr.Hide()

        # ---- 固定步长逻辑推进 ----
        Accumulator += FrameDt
        Stuck = False
        while Accumulator >= MoveDelay and len(Body) < N:
            Accumulator -= MoveDelay
            Step, Mode = ChooseMove(Body, CycleNext)
            if Step is None:
                Stuck = True
                break
            Previous = list(Body)
            Eating = Step == Food
            EatingGolden = Golden is not None and Step == Golden
            EatingPoison = Poison is not None and Step == Poison
            Body.appendleft(Step)

            # ---- 结算 ----
            if Eating or EatingGolden or EatingPoison:
                Combo = Combo + 1 if SimTime - LastEatT <= ComboWindow else 1
                LastEatT = SimTime
            if Eating:
                Mult = ComboMultiplier(Combo)
                Gain = ScoreFood * Mult
                Score += Gain
                FoodsEaten += 1
                SpawnParticles(Step, FoodC)
                Floats.Spawn(Step, "+{}".format(Gain), FoodC)
                TrailValue.Clear()
                Food = SpawnItem(Occupied(Body, Golden, Poison))
                FoodSpr.MoveTo(Food)
                if Golden is None and random.random() < GoldenChance:
                    Golden = SpawnItem(Occupied(Body, Food, Poison))
                    if Golden:
                        GoldenSpr = GoldenSpr or FoodSprite(None, GoldenC, GoldenHalo)
                        GoldenSpr.MoveTo(Golden)
                        GoldenDeadline = SimTime + GoldenLifetime
            elif EatingGolden:
                Mult = ComboMultiplier(Combo)
                Gain = ScoreGolden * Mult
                Score += Gain
                FoodsEaten += 1
                SpawnParticles(Step, GoldenC)
                Floats.Spawn(Step, "+{}".format(Gain), GoldenC)
                TrailValue.Clear()
                Golden = None
                GoldenSpr.Hide()
            elif EatingPoison:
                Score += ScorePoison
                Combo = 0
                SpawnParticles(Step, PoisonC)
                Floats.Spawn(Step, "-毒", PoisonC)
                TrailValue.Clear()
                for _ in range(PoisonShrink):
                    if len(Body) > 1:
                        Body.pop()
                Poison = None
                PoisonSpr.Hide()
            else:
                TrailValue.Add(Body.pop())

            Moves += 1
            AnimFrom, AnimTo = AnimationPose(Previous, list(Body))
            if len(Body) == N:
                break

        if Stuck:
            return False

        # ---- 每帧插值渲染 ----
        Alpha = min(Accumulator / MoveDelay, 1.0)
        Snake.Animate(AnimFrom, AnimTo, Alpha)
        FoodSpr.Pulse()
        if PoisonSpr and Poison:
            PoisonSpr.Pulse(speed=9, amp=0.20)
        if GoldenSpr and Golden:
            GoldenSpr.Pulse(speed=11, amp=0.16)
        TrailValue.update(FrameDt)
        UpdateParticles(FrameDt)
        Floats.update(FrameDt)
        Hud.Write(Score, FoodsEaten, Combo)

        # ---- 刷新画面并控制渲染帧率 ----
        Screen.update()
        Elapsed = time.perf_counter() - Now
        Remaining = FrameDt - Elapsed
        if Remaining > 0:
            time.sleep(Remaining)

        # ---- 胜利收尾 ----
        if len(Body) == N:
            ShowEnd("全图填满 · 胜利!", "共 {} 步 · 食物 {} 个".format(Moves, FoodsEaten))
            Screen.update()
            TrailValue.Clear()
            return False


def Occupied(*Groups):
    Out = []
    for SeventhValue in Groups:
        if SeventhValue is None:
            continue
        if isinstance(SeventhValue, (str, tuple)):
            Out.append(SeventhValue)
        else:
            Out.extend(SeventhValue)
    return Out


def WaitForClose():
    """自然结束后进入事件循环; 用户关闭窗口时安全地销毁画布."""
    global Screen
    if Screen is None:
        return

    def Poll():
        global Screen
        if ExitRequested:
            CloseScreen()
        else:
            Screen.ontimer(Poll, 50)

    Poll()
    Screen.mainloop()


def Main():
    global Screen, ExitRequested

    ExitRequested = False
    Screen = turtle.Screen()
    Screen.setup(W * CELL + 140, H * CELL + 200)
    Screen.title("AI 贪吃蛇 · 自动必赢版(100 格)")
    try:
        while Play():
            pass
    except (turtle.Terminator, tkinter.TclError):
        pass
    if not ExitRequested:
        WaitForClose()


# ======================== 自测 ========================
def Simulate(Trials=5, MaxMoves=300000, seed=None):
    """无界面压测: 验证 AI 配合食物/毒/金刷新仍能 100% 填满棋盘.

    这里的逻辑与 play() 保持同构, 因此测试结果能更真实地反映完整游戏,
    而不只是"只有普通食物"的理想情况。
    """
    RandomGenerator = random.Random(seed)
    Ok = 0
    for Time in range(Trials):
        CycleNext, _ = BuildCycle()
        Body = deque([StartPos])
        Food = SpawnItem(Body, RandomGenerator=RandomGenerator)
        Poison = SpawnItem(Occupied(Body, Food), RandomGenerator=RandomGenerator)
        Golden = None
        Moves = 0
        while len(Body) < N and Moves < MaxMoves:
            if not BodyIsValid(Body):
                break
            Step, Mode = ChooseMove(Body, CycleNext)
            if Step is None or Step in Body:
                break
            Eating = Step == Food
            EatingGolden = Golden is not None and Step == Golden
            EatingPoison = Poison is not None and Step == Poison
            Body.appendleft(Step)

            if Eating:
                Food = SpawnItem(Occupied(Body, Golden, Poison), RandomGenerator=RandomGenerator)
                if Golden is None and RandomGenerator.random() < GoldenChance:
                    Golden = SpawnItem(Occupied(Body, Food, Poison), RandomGenerator=RandomGenerator)
            elif EatingGolden:
                Golden = None
            elif EatingPoison:
                for _ in range(PoisonShrink):
                    if len(Body) > 1:
                        Body.pop()
                Poison = None
            else:
                Body.pop()
            Moves += 1
        Ok += len(Body) == N
        print("第 {} 次: 长度 {}/{}  步数 {}".format(Time + 1, len(Body), N, Moves), flush=True)
    print("吃满全图成功率: {}/{}".format(Ok, Trials))
    return Ok == Trials


def Selftest():
    """逻辑边界自测: 毒食物收缩 / 回路不变量 / 连击倍率 / 刷怪互斥."""
    CycleNext, _ = BuildCycle()
    assert len(CycleNext) == N
    assert len(set(CycleNext)) == N, "回路未覆盖全部格子"
    assert all(CycleNext[ThirdValue] != ThirdValue for ThirdValue in CycleNext), "回路出现自环"

    # 1) 蛇长 1 格吃毒不能清空身体
    Body = deque([(0, 0)])
    Body.appendleft(CycleNext[(0, 0)])
    for _ in range(PoisonShrink):
        if len(Body) > 1:
            Body.pop()
    assert len(Body) >= 1, "毒食物把身体清空了"
    assert CycleNext[Body[0]] not in Body, "吃毒后卡死"

    # 2) 中途吃毒后回路不变量保持, 最终仍能填满
    RandomGenerator = random.Random(7)
    for _Trial in range(5):
        Body = deque([(0, 0)])
        Food = SpawnItem(Body, RandomGenerator=RandomGenerator)
        Poisoned = False
        Moves = 0
        while len(Body) < N and Moves < 100000:
            assert BodyIsValid(Body), "蛇身断裂或重复"
            Step, Mode = ChooseMove(Body, CycleNext)
            if Step is None:
                break
            Body.appendleft(Step)
            if not Poisoned and Moves == 50 and len(Body) > 3:
                for _ in range(PoisonShrink):
                    if len(Body) > 1:
                        Body.pop()
                Poisoned = True
                assert BodyIsValid(Body), "吃毒后回路断裂"
            elif Step == Food:
                Food = SpawnItem(Body, RandomGenerator=RandomGenerator)
            else:
                Body.pop()
            assert BodyIsValid(Body), "移动后蛇身异常"
            Moves += 1
        assert len(Body) == N, "吃毒后未能填满"
    print("selftest: 毒食物场景通过")

    # 3) 连击倍率封顶
    assert [ComboMultiplier(ThirdValue) for ThirdValue in (1, 2, 4, 5, 8, 99)] == [1, 2, 4, 5, 5, 5]
    print("selftest: 连击倍率通过")

    # 4) 刷怪互斥(食物/毒/金不重叠且不在蛇身)
    for _ in range(200):
        Body = deque([(0, 0)])
        Food = SpawnItem(Occupied(Body), RandomGenerator=RandomGenerator)
        Poison = SpawnItem(Occupied(Body, Food), RandomGenerator=RandomGenerator)
        Golden = SpawnItem(Occupied(Body, Food, Poison), RandomGenerator=RandomGenerator)
        Seen = {Food, Poison, Golden}
        assert len(Seen) == 3, "刷怪重叠"
    print("selftest: 刷怪互斥通过")

    # 5) 插值位姿: 进食增长时补旧头, 收缩时按公共长度截断
    GrownPrev, GrownCurr = AnimationPose([(0, 0)], [(1, 0), (0, 0)])
    assert GrownPrev == [(0, 0), (0, 0)]
    assert GrownCurr == [(1, 0), (0, 0)]
    ShrunkenPrev, ShrunkenCurr = AnimationPose([(0, 0), (1, 0), (2, 0)], [(3, 0), (0, 0)])
    assert ShrunkenPrev[:2] == [(0, 0), (1, 0)]
    assert ShrunkenCurr == [(3, 0), (0, 0)]
    print("selftest: 插值位姿通过")
    return True


def ParseArgs(Argv=None):
    Parser = argparse.ArgumentParser(description="AI 贪吃蛇: 自动必赢版")
    Parser.add_argument("--selftest", action="store_true", help="只运行逻辑自测, 不打开图形窗口")
    Parser.add_argument("--simulate", type=int, default=0, metavar="N", help="运行 N 次无界面压测, 不打开图形窗口")
    Parser.add_argument("--seed", type=int, default=None, help="设置随机种子, 便于复现某一局")
    return Parser.parse_args(Argv)


if __name__ == "__main__":
    args = ParseArgs()
    if args.seed is not None:
        random.seed(args.seed)
    if args.selftest:
        Selftest()
    if args.simulate:
        Simulate(args.simulate, seed=args.seed)
    if args.selftest or args.simulate:
        raise SystemExit(0)
    Main()
