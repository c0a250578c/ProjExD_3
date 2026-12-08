import math
import os
import random
import sys
import time
import pygame as pg


WIDTH = 1100  # ゲームウィンドウの幅
HEIGHT = 650  # ゲームウィンドウの高さ
NUM_OF_BOMBS = 5
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内or画面外を判定し，真理値タプルを返す関数
    引数：こうかとんや爆弾，ビームなどのRect
    戻り値：横方向，縦方向のはみ出し判定結果（画面内：True／画面外：False）
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


class Bird:
    """
    ゲームキャラクター（こうかとん）に関するクラス
    """
    delta = {  # 押下キーと移動量の辞書
        pg.K_UP: (0, -5),
        pg.K_DOWN: (0, +5),
        pg.K_LEFT: (-5, 0),
        pg.K_RIGHT: (+5, 0),
    }
    img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    img = pg.transform.flip(img0, True, False)  # デフォルトのこうかとん（右向き）
    imgs = {  # 0度から反時計回りに定義
        (+5, 0): img,  # 右
        (+5, -5): pg.transform.rotozoom(img, 45, 0.9),  # 右上
        (0, -5): pg.transform.rotozoom(img, 90, 0.9),  # 上
        (-5, -5): pg.transform.rotozoom(img0, -45, 0.9),  # 左上
        (-5, 0): img0,  # 左
        (-5, +5): pg.transform.rotozoom(img0, 45, 0.9),  # 左下
        (0, +5): pg.transform.rotozoom(img, -90, 0.9),  # 下
        (+5, +5): pg.transform.rotozoom(img, -45, 0.9),  # 右下
    }

    def __init__(self, xy: tuple[int, int]):
        """
        こうかとん画像Surfaceを生成する
        引数 xy：こうかとん画像の初期位置座標タプル
        """
        self.img = __class__.imgs[(+5, 0)]
        self.rct: pg.Rect = self.img.get_rect()
        self.rct.center = xy
        self.dire = (5, 0)  # 操作していない間も最後に向いた方向を覚える

    def change_img(self, num: int, screen: pg.Surface):
        """
        こうかとん画像を切り替え，画面に転送する
        引数1 num：こうかとん画像ファイル名の番号
        引数2 screen：画面Surface
        """
        self.img = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        screen.blit(self.img, self.rct)

    def update(self, key_lst: list[bool], screen: pg.Surface):
        """
        押下キーに応じてこうかとんを移動させる
        引数1 key_lst：押下キーの真理値リスト
        引数2 screen：画面Surface
        """
        sum_mv = [0, 0]
        for k, mv in __class__.delta.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        self.rct.move_ip(sum_mv)
        if check_bound(self.rct) != (True, True):
            self.rct.move_ip(-sum_mv[0], -sum_mv[1])
        if not (sum_mv[0] == 0 and sum_mv[1] == 0):
            self.dire = tuple(sum_mv)  # キー入力の合計から新しい向きを覚える
            self.img = __class__.imgs[self.dire]
        screen.blit(self.img, self.rct)


class Beam:
    """こうかとんが向いている方向へ飛ぶビーム。"""

    def __init__(self, bird: Bird):
        self.vx, self.vy = bird.dire  # 鳥の向きをビームの横・縦の速度に使う
        image = pg.image.load("fig/beam.png").convert_alpha()
        # 画面のY軸は下向きなので、角度を求めるときに符号を反転する。
        angle = math.degrees(math.atan2(-self.vy, self.vx))
        self.img = pg.transform.rotozoom(image, angle, 1)  # 大きさを変えず、進行方向へ画像を回転する
        center_x = bird.rct.centerx + bird.rct.width * self.vx // 5  # 鳥の進行方向へ横の発射位置をずらす
        center_y = bird.rct.centery + bird.rct.height * self.vy // 5  # 鳥の進行方向へ縦の発射位置をずらす
        self.rct = self.img.get_rect(center=(center_x, center_y))

    def update(self, screen: pg.Surface):
        self.rct.move_ip(self.vx, self.vy)
        screen.blit(self.img, self.rct)


class Bomb:
    """
    爆弾に関するクラス
    """
    def __init__(self, color: tuple[int, int, int], rad: int):
        """
        引数に基づき爆弾円Surfaceを生成する
        引数1 color：爆弾円の色タプル
        引数2 rad：爆弾円の半径
        """
        self.img = pg.Surface((2*rad, 2*rad))
        pg.draw.circle(self.img, color, (rad, rad), rad)
        self.img.set_colorkey((0, 0, 0))
        self.rct = self.img.get_rect()
        self.rct.center = random.randint(0, WIDTH), random.randint(0, HEIGHT)
        self.vx, self.vy = +5, +5

    def update(self, screen: pg.Surface):
        """
        爆弾を速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        yoko, tate = check_bound(self.rct)
        if not yoko:
            self.vx *= -1
        if not tate:
            self.vy *= -1
        self.rct.move_ip(self.vx, self.vy)
        screen.blit(self.img, self.rct)


class Explosion:
    """撃ち落とされた爆弾の位置に短いアニメーションを表示する。"""

    def __init__(self, center: tuple[int, int]):
        image = pg.image.load("fig/explosion.gif").convert_alpha()
        self.images = [image, pg.transform.flip(image, True, True)]  # 元画像と上下左右を反転した画像を用意する
        self.rct = image.get_rect(center=center)  # 爆発の中心を命中した爆弾の中心に合わせる
        self.life = 20  # 表示する残りフレーム数

    def update(self, screen: pg.Surface):
        self.life -= 1  # 1フレーム描くたびに残り時間を減らす
        if self.life > 0:
            frame = (self.life // 4) % 2  # 4フレームごとに画像を切り替える
            screen.blit(self.images[frame], self.rct)


class Score:
    """撃ち落とした爆弾の数と、スコアの表示位置を持つ。"""

    def __init__(self):
        self.fonto = pg.font.Font(None, 50)
        self.score = 0  # 撃ち落とした爆弾の数を0から数える
        self.img = self.fonto.render(f"Score: {self.score}", 0, (0, 0, 255))  # 現在の点数を青い文字画像にする
        self.rct = self.img.get_rect()
        self.rct.center = (100, HEIGHT - 50)  # 左から100、画面下から50ピクセル

    def update(self, screen: pg.Surface):
        self.img = self.fonto.render(f"Score: {self.score}", 0, (0, 0, 255))  # 現在の点数を青い文字画像にする
        screen.blit(self.img, self.rct)


def main():
    pg.display.set_caption("たたかえ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))    
    bg_img = pg.image.load("fig/pg_bg.jpg")
    bird = Bird((300, 200))
    score = Score()  # ゲーム開始時にスコアを一度だけ作る
    bombs = [Bomb((255, 0, 0), 10) for _ in range(NUM_OF_BOMBS)]
    beams: list[Beam | None] = []  # 発射済みのビームをまとめて管理する
    screen_rct = screen.get_rect()
    explosions: list[Explosion] = []  # 表示中の爆発をまとめて管理する
    clock = pg.time.Clock()
    tmr = 0
    happy_until = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            if event.type == pg.KEYDOWN and event.key == pg.K_SPACE:
                beams.append(Beam(bird))  # 先に撃ったビームも残したまま1発追加する
        screen.blit(bg_img, [0, 0])
        
        for i, bomb in enumerate(bombs):
            for j, beam in enumerate(beams):  # 各ビームの番号と本体を取り出して命中を調べる
                if beam is not None and beam.rct.colliderect(bomb.rct):
                    bombs[i] = None  # 命中した爆弾とビームを後でまとめて取り除く
                    beams[j] = None  # 命中済みのビームに取り除く印を付ける
                    score.score += 1  # 撃ち落とした爆弾1個につき1点を加える
                    explosions.append(Explosion(bomb.rct.center))  # 命中した爆弾の中心に爆発を作る
                    happy_until = tmr + 25
                    break  # 同じ爆弾を複数回カウントしない
            if bombs[i] is not None and bird.rct.colliderect(bomb.rct):
                bird.change_img(8, screen)
                font = pg.font.Font(None, 80)
                text = font.render("Game Over", True, (255, 0, 0))
                screen.blit(text, (WIDTH // 2 - 150, HEIGHT // 2))
                pg.display.update()
                time.sleep(1)
                return

        bombs = [bomb for bomb in bombs if bomb is not None] #ビームが当たった爆弾はNoneにしているから、残った爆弾だけでリストを作り直す

        key_lst = pg.key.get_pressed()
        bird.update(key_lst, screen)
        if tmr < happy_until:
            normal_img = bird.img
            bird.change_img(6, screen)
            bird.img = normal_img  # 次のフレームに通常の向きを引き継ぐ
        beams = [
            beam for beam in beams
            if beam is not None and screen_rct.colliderect(beam.rct)  # 未命中で画面と重なるビームだけ残す
        ]
        for beam in beams:
            beam.update(screen)  # 残ったビームを1発ずつ動かして描く
        for bomb in bombs:
            bomb.update(screen)
        for explosion in explosions:
            explosion.update(screen)  # 爆発ごとに残り時間を更新して描く
        explosions = [explosion for explosion in explosions if explosion.life > 0]  # 表示時間が終わった爆発を除く
        score.update(screen)  # 画面更新の直前に現在の点数を描く
        pg.display.update()
        tmr += 1
        clock.tick(50)

if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
