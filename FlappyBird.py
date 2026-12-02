"""
@author: YuZhangWang
@date: 2021/6/25 08:08:08
@link: https://yuzhang.wang/
"""

import random
import sys

import pygame

# FPS
FPS = 30
# 屏幕宽高
ScreenWidth = 288
ScreenHeight = 512
# 管道宽高
PipeWidth = 50
PipeHeight = 300
# 管道之间空隙
PipeGapSize = 100
# 小鸟
BirdWidth = 20
BirdHeight = 20
# 地面高度
FloorHeight = 80
# 游戏有效高度
BaseHeight = ScreenHeight - FloorHeight


class Bird(pygame.sprite.Sprite):
    def __init__(self, position):
        pygame.sprite.Sprite.__init__(self)
        self.rect = pygame.Rect(*position, BirdWidth, BirdHeight)
        # 定义飞行变量
        self.is_flapped = False
        self.up_speed = 10
        self.down_speed = 0

        self.time_pass = FPS / 1000

    # 更新小鸟的位置
    def update(self):
        # 判断小鸟是上升还是下降
        if self.is_flapped:
            # 上升速度越来越小
            self.up_speed -= 60 * self.time_pass
            self.rect.top -= self.up_speed
            # 上升速度小于等于0, 改为下降状态
            if self.up_speed <= 0:
                self.Down()
                self.up_speed = 10
                self.down_speed = 0
        else:
            # 下降速度越来越大
            self.down_speed += 30 * self.time_pass
            self.rect.bottom += self.down_speed

        # 判断小鸟是否撞到了边界死亡
        IsDead = False
        if self.rect.top <= 0:  # 上边界
            self.up_speed = 0
            self.rect.top = 0
            IsDead = True

        if self.rect.bottom >= BaseHeight:  # 下边界
            self.up_speed = 0
            self.down_speed = 0
            self.rect.bottom = BaseHeight
            IsDead = True

        return IsDead

    # 下落状态
    def Down(self):
        self.is_flapped = False

    # 上升状态
    def Up(self):
        if self.is_flapped:
            self.up_speed = max(12, self.up_speed + 1)
        else:
            self.is_flapped = True

    def draw(self, Screen):
        pygame.draw.rect(Screen, (255, 255, 255), self.rect, 1)


class Pipe(pygame.sprite.Sprite):
    def __init__(self, position):
        pygame.sprite.Sprite.__init__(self)
        Left, Top = position
        # 如果是下边的管道, 通过定义管道高度, 删除地面以下的管道
        PipeHeight = PipeHeight
        if Top > 0:
            PipeHeight = BaseHeight - Top + 1
        self.rect = pygame.Rect(Left, Top, PipeWidth, PipeHeight)
        # 用于计算分数
        self.used_for_score = False

    def draw(self, Screen):
        pygame.draw.rect(Screen, (255, 255, 255), self.rect, 1)

    @staticmethod
    def GeneratePipePosition():
        # 生成上下两个管道的坐标
        Top = int(BaseHeight * 0.2) + random.randrange(0, int(BaseHeight * 0.6 - PipeGapSize))
        return {"top": (ScreenWidth + 25, Top - PipeHeight), "bottom": (ScreenWidth + 25, Top + PipeGapSize)}


# 初始化游戏
def InitGame():
    pygame.init()
    Screen = pygame.display.set_mode((ScreenWidth, ScreenHeight))
    pygame.display.set_caption("Flappy Bird")
    return Screen


# 初始化精灵
def InitSprite():
    # 小鸟类
    BirdPosition = [ScreenWidth * 0.2, (ScreenHeight - BirdHeight) / 3]
    BirdValue = Bird(BirdPosition)
    # 管道类
    PipeSprites = pygame.sprite.Group()
    for Index in range(2):
        PipePos = Pipe.GeneratePipePosition()
        # 添加上方的管道
        PipeSprites.Add(Pipe((ScreenWidth + Index * ScreenWidth / 2, PipePos.get("top")[-1])))
        # 添加下方的管道
        PipeSprites.Add(Pipe((ScreenWidth + Index * ScreenWidth / 2, PipePos.get("bottom")[-1])))
    return BirdValue, PipeSprites


# 精灵类碰撞检测和小鸟更新位置
def Collision(BirdData, PipeSprites):
    # 检测碰撞
    IsCollision = False
    for PipeValue in PipeSprites:
        if pygame.sprite.collide_rect(BirdData, PipeValue):
            IsCollision = True

    # 更新小鸟
    IsDead = BirdData.update()
    if IsDead:
        IsCollision = True

    return IsCollision


# 移动pipe实现小鸟往前飞的效果
def MovePipe(BirdData, PipeSprites, IsAddPipe, Score):
    Flag = False  # 下一次是否要增加新的pipe的标志位
    for PipeValue in PipeSprites:
        PipeValue.rect.left -= 4
        # 小鸟飞过pipe 加分
        if PipeValue.rect.centerx < BirdData.rect.centerx and not PipeValue.used_for_score:
            PipeValue.used_for_score = True
            Score += 0.5
        # 增加新的pipe
        if PipeValue.rect.left < 10 and PipeValue.rect.left > 0 and IsAddPipe:
            PipePos = Pipe.GeneratePipePosition()
            PipeSprites.Add(Pipe(position=PipePos.get("top")))
            PipeSprites.Add(Pipe(position=PipePos.get("bottom")))
            IsAddPipe = False
        # 删除已不在屏幕的pipe, 更新标志位
        elif PipeValue.rect.right < 0:
            PipeSprites.remove(PipeValue)
            Flag = True
    if Flag:
        IsAddPipe = True
    return IsAddPipe, Score


# 画分数
def DrawScore(Screen, Score):
    FontSize = 32
    Digits = len(str(int(Score)))
    Offset = (ScreenWidth - Digits * FontSize) / 2
    Font = pygame.font.Font(None, FontSize)
    Font.set_bold(True)
    Screen.blit(Font.render(str(int(Score)), True, (255, 255, 255)), (Offset, ScreenHeight * 0.1))


# 画Game Over
def DrawGameOver(Screen, Text):
    FontSize = 24
    Font = pygame.font.Font(None, FontSize)
    Screen.blit(Font.render(Text, True, (255, 255, 255), (0, 0, 0)), (60, ScreenHeight * 0.4))


# 按键
def Press(IsGameRunning, BirdData):
    for Event in pygame.event.get():
        if Event.type == pygame.QUIT:  # 点击关闭按钮退出
            pygame.quit()
            sys.exit()
        elif Event.type == pygame.KEYDOWN:
            if Event.key == pygame.K_SPACE or Event.key == pygame.K_UP:  # 空格键或者up键小鸟上升
                if IsGameRunning:
                    BirdData.Up()
            elif Event.key == 13 and not IsGameRunning:  # 游戏结束时回车键继续
                return True


def Main():
    Screen = InitGame()  # 初始化游戏
    BirdValue, PipeSprites = InitSprite()  # 初始化精灵
    Clock = pygame.time.Clock()
    IsAddPipe = True  # 是否需要增加管道
    IsGameRunning = True  # 是否在游戏中
    Score = 0  # 初始分数
    while True:
        Restart = Press(IsGameRunning, BirdValue)  # 按键
        if Restart:
            return
        Screen.fill((0, 0, 0))  # 填充背景
        IsCollision = Collision(BirdValue, PipeSprites)  # 碰撞检测
        if IsCollision:
            IsGameRunning = False  # 如果碰撞 游戏结束
        if IsGameRunning:
            IsAddPipe, Score = MovePipe(BirdValue, PipeSprites, IsAddPipe, Score)  # 不碰撞 移动管道
        else:
            DrawGameOver(Screen, "Press Enter To Start!")  # 游戏结束
        BirdValue.draw(Screen)  # 画鸟
        DrawScore(Screen, Score)  # 画分数
        # 画地面
        pygame.draw.line(Screen, (255, 255, 255), (0, BaseHeight), (ScreenWidth, BaseHeight))
        # 画管道
        for PipeValue in PipeSprites:
            PipeValue.draw(Screen)

        # 更新画布
        pygame.display.update()
        Clock.tick(FPS)


if __name__ == "__main__":
    while True:
        Main()
