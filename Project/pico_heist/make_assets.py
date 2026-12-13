# -*- coding: utf-8 -*-
"""피코의 캠핑장 습격 — 배경·HUD·오버레이 생성기.

도형만으로 3개 맵 배경(낮/해질녘/밤)과 HUD 이미지를 만든다.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import art_sprites as A

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets")
W, H = 1280, 720

FONT_B = "C:/Windows/Fonts/malgunbd.ttf"
FONT_R = "C:/Windows/Fonts/malgun.ttf"

INK = (22, 36, 30)
CREAM = (250, 246, 236)
AMBER = (233, 166, 63)
AMBER_D = (185, 124, 34)
MUTED = (154, 170, 158)


def font(size, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, size)


def text(d, xy, s, size, color, bold=True, anchor="la", stroke=0,
         stroke_fill=(0, 0, 0, 180), letterspace=0):
    f = font(size, bold)
    x, y = xy
    if letterspace:
        cx = x
        for ch in s:
            d.text((cx, y), ch, font=f, fill=color, anchor=anchor,
                   stroke_width=stroke, stroke_fill=stroke_fill)
            cx += f.getlength(ch) + letterspace
        return cx - letterspace
    d.text((x, y), s, font=f, fill=color, anchor=anchor,
           stroke_width=stroke, stroke_fill=stroke_fill)
    return x + f.getlength(s)


def soft_shadow(im, box, alpha=90, blur=8):
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([int(v) for v in box], fill=(8, 14, 10, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    im.alpha_composite(layer)


def radial(w, h, color, a0, a1=0, cx=0.5, cy=0.5, power=1.6):
    """가운데가 밝고 바깥으로 사라지는 원형 그라디언트."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y in range(h):
        for x in range(w):
            dx = (x / w - cx) * 2
            dy = (y / h - cy) * 2
            t = min(1.0, (dx * dx + dy * dy) ** 0.5)
            a = int(a0 + (a1 - a0) * (t ** power))
            if a > 0:
                px[x, y] = (color[0], color[1], color[2], min(255, a))
    return im


# ---------------------------------------------------------------- grounds
def grain(im, color, n, size=(1, 4), alpha=(18, 70), ss=1):
    d = ImageDraw.Draw(im)
    w, h = im.size
    rnd = random.Random(7)
    for _ in range(n):
        x = rnd.uniform(0, w)
        y = rnd.uniform(0, h)
        s = rnd.uniform(*size) * ss
        a = rnd.randint(*alpha)
        d.ellipse([x - s, y - s, x + s, y + s],
                  fill=(color[0], color[1], color[2], a))


def grass_tufts(im, color, n, ss=1, rnd_seed=3):
    d = ImageDraw.Draw(im)
    w, h = im.size
    rnd = random.Random(rnd_seed)
    for _ in range(n):
        x = rnd.uniform(0, w)
        y = rnd.uniform(0, h)
        k = rnd.uniform(0.7, 1.6) * ss
        a = rnd.randint(60, 130)
        for dx in (-2, 0, 2):
            d.line([x + dx * k, y, x + dx * k * 1.8, y - 6 * k],
                   fill=(color[0], color[1], color[2], a),
                   width=max(1, int(1.2 * ss)))


def vignette(im, color=(8, 16, 12), a=120, inn=0.55):
    w, h = im.size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([-w * 0.25, -h * 0.30, w * 1.25, h * 1.30], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(w // 10))
    layer = Image.new("RGBA", (w, h), color + (0,))
    layer.putalpha(mask.point(lambda v: int((255 - v) * a / 255)))
    im.alpha_composite(layer)


def dirt_road(d, pts, ss, shade=1.0, width_scale=1.0):
    """세 맵에서 공유하는 갈색 흙길 — 1번 맵의 팔레트/폭을 그대로 쓴다."""
    pl = [(x * ss, y * ss) for (x, y) in pts]
    for rgb, width in (((176, 150, 108), 88), ((195, 170, 126), 64),
                       ((204, 181, 138), 34)):
        col = tuple(min(255, int(c * shade)) for c in rgb) + (255,)
        d.line(pl, fill=col, width=max(1, int(width * width_scale * ss)),
               joint="curve")


def bg_forest():
    ss = 2
    im = Image.new("RGBA", (W * ss, H * ss), (108, 138, 88, 255))
    d = ImageDraw.Draw(im)
    # 바닥 얼룩
    rnd = random.Random(11)
    for _ in range(90):
        cx, cy = rnd.uniform(0, W) * ss, rnd.uniform(0, H) * ss
        rx, ry = rnd.uniform(60, 200) * ss, rnd.uniform(40, 120) * ss
        col = rnd.choice([(96, 126, 80), (118, 148, 94), (102, 132, 84)])
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col + (110,))
    # 흙길 — 맨처음 곡선을 그대로 되돌리고, 끝만 오른쪽 아래 게이트까지 이어서
    # 2·3번 맵의 같은 흙길로 자연스럽게 넘어가게 한다.
    path = [(90, 610), (300, 560), (520, 590), (700, 520), (900, 470),
            (1080, 400), (1150, 480), (1180, 640)]
    dirt_road(d, path, ss)
    # 텐트로 올라가는 갈림길 — 예전에는 (500,380)에서 끊겼지만,
    # 이제는 텐트 출입구(350,340)까지 정확히 이어진다.
    side = [(520, 588), (470, 500), (420, 420), (370, 370), (350, 340)]
    dirt_road(d, side, ss, width_scale=0.62)
    # 잔디/풀/꽃
    grass_tufts(im, (74, 102, 66), 220, ss)
    grain(im, (60, 88, 56), 500, size=(1, 3), alpha=(20, 60), ss=ss)
    rr = random.Random(5)
    for _ in range(120):
        x, y = rr.uniform(0, W) * ss, rr.uniform(0, H) * ss
        c = rr.choice([(240, 236, 210), (233, 166, 63), (214, 120, 90)])
        d.ellipse([x - 2 * ss, y - 2 * ss, x + 2 * ss, y + 2 * ss], fill=c + (190,))
    # 햇빛 얼룩
    sun = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ds = ImageDraw.Draw(sun)
    for (cx, cy, rx, ry) in [(330, 210, 260, 150), (760, 300, 300, 160),
                             (1090, 560, 220, 130), (180, 520, 180, 110)]:
        ds.ellipse([(cx - rx) * ss, (cy - ry) * ss, (cx + rx) * ss, (cy + ry) * ss],
                   fill=(246, 240, 168, 46))
    sun = sun.filter(ImageFilter.GaussianBlur(26 * ss))
    im.alpha_composite(sun)
    vignette(im, (36, 58, 38), 90)
    return im.resize((W, H), Image.LANCZOS)


def bg_lake():
    ss = 2
    im = Image.new("RGBA", (W * ss, H * ss), (146, 140, 92, 255))
    d = ImageDraw.Draw(im)
    rnd = random.Random(21)
    # 마른 풀밭
    for _ in range(80):
        cx, cy = rnd.uniform(0, W) * ss, rnd.uniform(0, 470) * ss
        rx, ry = rnd.uniform(60, 180) * ss, rnd.uniform(30, 90) * ss
        col = rnd.choice([(134, 128, 84), (156, 148, 100), (122, 118, 80)])
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col + (110,))
    # 1번 맵에서 이어진 갈색 흙길 — 화면을 가로로 곧게 지나고,
    # 중간 부두 입구(880,400)에서 아래 낚시배 쪽으로만 갈라진다 (ㅜ 모양).
    dirt_road(d, [(0, 400), (1280, 400)], ss)
    dirt_road(d, [(880, 400), (880, 470)], ss, width_scale=0.68)
    # 물
    d.rectangle([0, 468 * ss, W * ss, H * ss], fill=(58, 82, 96, 255))
    for i in range(46):
        t = i / 46
        y0 = 468 + t * (H - 468)
        band = Image.new("RGBA", (W * ss, int((H - 468) / 46 * ss) + 2),
                         (0, 0, 0, 0))
        bd = ImageDraw.Draw(band)
        col = (int(224 - 150 * t), int(140 - 60 * t), int(96 - 20 * t), 46)
        bd.rectangle([0, 0, W * ss, band.size[1]], fill=col)
        im.alpha_composite(band, (0, int(y0 * ss)))
    # 잔물결
    for _ in range(150):
        x = rnd.uniform(0, W) * ss
        y = rnd.uniform(476, H) * ss
        ln = rnd.uniform(20, 90) * ss
        a = rnd.randint(30, 80)
        c = (242, 196, 140, a) if rnd.random() < 0.55 else (150, 190, 196, a)
        d.line([x, y, x + ln, y], fill=c, width=max(1, int(1.6 * ss)))
    # 해질녘 반사
    refl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(refl)
    for i in range(16):
        y = (500 + i * 14) * ss
        wgt = 1 - i / 16
        dr.ellipse([(700 - 210 * wgt) * ss, y, (700 + 210 * wgt) * ss, y + 12 * ss],
                   fill=(246, 178, 104, int(60 * wgt)))
    refl = refl.filter(ImageFilter.GaussianBlur(10 * ss))
    im.alpha_composite(refl)
    # 모래 해변
    shore = [(0, 470), (200, 455), (420, 480), (640, 462), (860, 486),
             (1080, 464), (1280, 478)]
    d.line([(x * ss, y * ss) for (x, y) in shore], fill=(201, 178, 128, 255),
           width=34 * ss, joint="curve")
    d.line([(x * ss, y * ss) for (x, y) in shore], fill=(216, 196, 150, 255),
           width=16 * ss, joint="curve")
    # 부두
    dock = (812, 452, 948, 700)
    d.rectangle([dock[0] * ss, dock[1] * ss, dock[2] * ss, dock[3] * ss],
                fill=(122, 92, 62, 255))
    for i in range(10):
        y = dock[1] + 8 + i * 25
        d.line([dock[0] * ss, y * ss, dock[2] * ss, y * ss],
               fill=(96, 70, 46, 255), width=2 * ss)
    d.rectangle([dock[0] * ss, dock[1] * ss, dock[0] * ss + 10 * ss, dock[3] * ss],
                fill=(146, 112, 76, 255))
    d.rectangle([dock[2] * ss - 10 * ss, dock[1] * ss, dock[2] * ss, dock[3] * ss],
                fill=(146, 112, 76, 255))
    for (px, py) in [(766, 520), (986, 580)]:
        d.ellipse([px * ss, py * ss, (px + 40) * ss, (py + 22) * ss],
                  fill=(94, 88, 74, 255))
    # 풀/돌
    grass_tufts(im, (110, 108, 66), 160, ss, rnd_seed=9)
    grain(im, (70, 70, 48), 300, size=(1, 3), alpha=(18, 50), ss=ss)
    # 노을 색조
    warm = Image.new("RGBA", im.size, (240, 150, 80, 0))
    warm.putalpha(26)
    im.alpha_composite(warm)
    vignette(im, (44, 34, 30), 110)
    return im.resize((W, H), Image.LANCZOS)


def bg_festival():
    ss = 2
    im = Image.new("RGBA", (W * ss, H * ss), (34, 46, 42, 255))
    d = ImageDraw.Draw(im)
    rnd = random.Random(33)
    for _ in range(90):
        cx, cy = rnd.uniform(0, W) * ss, rnd.uniform(0, H) * ss
        rx, ry = rnd.uniform(60, 200) * ss, rnd.uniform(40, 120) * ss
        col = rnd.choice([(30, 42, 38), (40, 54, 48), (26, 38, 34)])
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col + (120,))
    # 자갈 광장
    d.rounded_rectangle([60 * ss, 330 * ss, 1220 * ss, 700 * ss], 40 * ss,
                        fill=(58, 58, 50, 255))
    d.rounded_rectangle([100 * ss, 360 * ss, 1180 * ss, 690 * ss], 30 * ss,
                        fill=(66, 65, 56, 255))
    grain(im, (40, 40, 34), 700, size=(1, 3), alpha=(20, 70), ss=ss)
    grain(im, (120, 112, 96), 200, size=(1, 2), alpha=(20, 50), ss=ss)
    # 축제 장식 — 색색 깃발 줄, 풍선, 색종이 조각. 흙길을 그리기 전에 그려서 길 색은 그대로 둔다.
    flag_cols = [(232, 84, 72), (72, 170, 168), (246, 196, 88), (168, 110, 210), (240, 240, 230)]
    rnd_f = random.Random(77)
    for row_y, span in ((118, 1.0),):
        pts = []
        for i in range(41):
            t = i / 40
            x = -20 + 1320 * t
            y = row_y + 18 * math.sin(math.pi * t) * span + 6 * math.sin(t * 9)
            pts.append((x * ss, y * ss))
        d.line(pts, fill=(64, 52, 48, 255), width=2 * ss)
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            col = flag_cols[(i + int(row_y)) % len(flag_cols)] + (255,)
            d.polygon([(x0, y0), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2 + 22 * ss)], fill=col)
    for (bx, by, col) in [(1236, 232, (232, 84, 72)), (1218, 196, (246, 196, 88)),
                          (34, 412, (168, 110, 210))]:
        d.line([(bx * ss, by * ss + 14 * ss), (bx * ss - 4 * ss, by * ss + 50 * ss)],
               fill=(230, 230, 220, 160), width=1 * ss)
        d.ellipse([(bx - 13) * ss, (by - 16) * ss, (bx + 13) * ss, (by + 16) * ss],
                  fill=col + (235,))
        d.ellipse([(bx - 7) * ss, (by - 11) * ss, (bx - 1) * ss, (by - 4) * ss],
                  fill=(255, 255, 255, 110))
    for _ in range(90):
        cx, cy = rnd_f.uniform(0, W), rnd_f.uniform(90, 330)
        r = rnd_f.uniform(1.5, 3.0)
        c = rnd_f.choice(flag_cols)
        d.ellipse([(cx - r) * ss, (cy - r) * ss, (cx + r) * ss, (cy + r) * ss], fill=c + (160,))
    # 2번 맵에서 이어진 같은 갈색 흙길 — 시작점(출구 게이트 110,660)에서 네모 지그재그로 이어진다.
    dirt_road(d, [(110, 660), (330, 660), (330, 430), (1000, 430),
                  (1000, 600), (1290, 600)], ss, shade=0.88)
    # 축제 조명 웅덩이
    for (cx, cy, rx) in [(190, 250, 220), (480, 250, 220), (790, 250, 220),
                         (1090, 250, 200), (330, 600, 190), (980, 620, 190)]:
        glow = radial(int(rx * 2 * ss), int(rx * 1.6 * ss), (246, 190, 96), 64)
        im.alpha_composite(glow, (int((cx - rx) * ss), int((cy - rx * 0.8) * ss)))
    # 가랜드 전구
    def garland(x0, y0, x1, y1, sag, n=14):
        pts = []
        for i in range(n + 1):
            t = i / n
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t + math.sin(math.pi * t) * sag
            pts.append((x * ss, y * ss))
        d.line(pts, fill=(74, 66, 54, 255), width=max(1, int(1.6 * ss)))
        for i in range(1, n):
            x, y = pts[i]
            d.ellipse([x - 5 * ss, y - 2 * ss, x + 5 * ss, y + 8 * ss],
                      fill=(250, 214, 132, 255))
            d.ellipse([x - 9 * ss, y - 6 * ss, x + 9 * ss, y + 12 * ss],
                      fill=(250, 205, 120, 34))
    garland(20, 60, 640, 40, 90)
    garland(640, 40, 1260, 70, 80, 12)
    garland(40, 300, 1240, 300, 40, 20)
    # 바닥 조명 반사
    for (x, y) in [(320, 210), (620, 235), (930, 225)]:
        d.line([x * ss, y * ss, x * ss, (y + 160) * ss],
               fill=(246, 200, 110, 26), width=26 * ss)
    grass_tufts(im, (34, 52, 42), 120, ss, rnd_seed=17)
    vignette(im, (6, 12, 10), 140)
    return im.resize((W, H), Image.LANCZOS)


# ---------------------------------------------------------------- light cone
def cone(color):
    n = 256
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    px = im.load()
    cx, cy = n / 2, n / 2
    half = math.radians(55)
    for y in range(n):
        for x in range(n):
            dx, dy = x - cx, y - cy
            r = math.hypot(dx, dy) / (n / 2)
            if r > 1 or r < 0.02:
                continue
            ang = abs(math.atan2(dy, dx))
            if ang > half:
                continue
            edge = 1 - (ang / half) ** 2.4
            fade = (1 - r) ** 1.5
            a = 96 * edge * fade
            if a > 1:
                px[x, y] = (color[0], color[1], color[2], min(255, int(a)))
    return im


def shadow():
    im = Image.new("RGBA", (128, 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([10, 12, 118, 44], fill=(6, 12, 8, 110))
    return im.filter(ImageFilter.GaussianBlur(6))


def glow(size, color, a=90):
    return radial(size, size, color, a, 0)


def bg_tent():
    """텐트 안 — 캔버스 벽, 깃발·전등·별 스티커, 수납 포켓, 술 달린 패턴 매트."""
    ss = 2
    im = Image.new("RGBA", (W * ss, H * ss), (74, 58, 44, 255))
    d = ImageDraw.Draw(im)
    # 천 패널
    for i in range(9):
        x0 = i * W / 9
        base = 88 if i % 2 else 80
        d.rectangle([x0 * ss, 0, (x0 + W / 9) * ss, H * ss],
                    fill=(base, base - 22, base - 40, 255))
        d.line([x0 * ss, 0, x0 * ss, H * ss], fill=(52, 40, 30, 210), width=3 * ss)
        d.line([(x0 + 3) * ss, 0, (x0 + 3) * ss, H * ss],
               fill=(112, 92, 70, 80), width=1 * ss)
    # 천 이음선
    d.line([0, 104 * ss, W * ss, 104 * ss], fill=(52, 40, 30, 200), width=3 * ss)
    d.line([0, 108 * ss, W * ss, 108 * ss], fill=(116, 96, 74, 90), width=1 * ss)

    def sag(x, top, drop, x0=150, x1=1130):
        """두 지점 사이에 늘어진 줄의 y 좌표."""
        t = (x - x0) / (x1 - x0)
        return top + drop * (1.0 - (2.0 * t - 1.0) ** 2)

    # ---- 깃발 줄 (천장)
    flag_colors = [(196, 88, 72, 235), (232, 176, 86, 235),
                   (90, 132, 104, 235), (116, 104, 152, 235)]
    d.line([(x * ss, sag(x, 44, 26) * ss) for x in range(150, 1131, 18)],
           fill=(46, 36, 28, 255), width=2 * ss, joint="curve")
    for i, x in enumerate(range(166, 1111, 62)):
        y1, y2 = sag(x, 44, 26), sag(x + 44, 44, 26)
        d.polygon([(x * ss, y1 * ss), ((x + 44) * ss, y2 * ss),
                   ((x + 22) * ss, (y1 + y2) / 2 * ss + 26 * ss)],
                  fill=flag_colors[i % len(flag_colors)])
    # ---- 전등 줄 (깃발 아래, 따뜻한 전구)
    d.line([(x * ss, sag(x, 82, 42) * ss) for x in range(150, 1131, 18)],
           fill=(44, 34, 26, 255), width=3 * ss, joint="curve")
    for x in range(178, 1110, 78):
        y = sag(x, 82, 42)
        d.line([(x * ss, y * ss), (x * ss, (y + 11) * ss)],
               fill=(44, 34, 26, 255), width=2 * ss)
        d.ellipse([(x - 11) * ss, (y + 8) * ss, (x + 11) * ss, (y + 30) * ss],
                  fill=(255, 206, 120, 60))
        d.ellipse([(x - 6) * ss, (y + 10) * ss, (x + 6) * ss, (y + 24) * ss],
                  fill=(255, 226, 150, 255))
        d.ellipse([(x - 3) * ss, (y + 12) * ss, (x + 1) * ss, (y + 17) * ss],
                  fill=(255, 250, 224, 255))
    # ---- 천 벽 스티커 (깃발 줄 위 빈 틈)
    for sx, sy, r in ((286, 24, 8), (982, 26, 7)):
        pts = []
        for k in range(10):
            ang = math.pi / 2 + k * math.pi / 5
            rad = r if k % 2 == 0 else r * 0.45
            pts.append(((sx + math.cos(ang) * rad) * ss,
                        (sy - math.sin(ang) * rad) * ss))
        d.polygon(pts, fill=(232, 190, 112, 215))
    # 오른쪽 벽 초승달 스티커
    d.ellipse([(1172 * ss, 14 * ss), (1196 * ss, 38 * ss)],
              fill=(236, 198, 122, 220))
    d.ellipse([(1178 * ss, 11 * ss), (1200 * ss, 33 * ss)],
              fill=(82, 60, 45, 255))
    # 바닥 매트
    d.rectangle([0, 150 * ss, W * ss, H * ss], fill=(104, 86, 64, 255))
    d.line([0, 150 * ss, W * ss, 150 * ss], fill=(132, 110, 82, 235), width=4 * ss)
    # 바닥 첫 줄 지그재그 테두리
    for x in range(0, W, 24):
        d.line([(x * ss, 156 * ss), ((x + 12) * ss, 166 * ss),
                ((x + 24) * ss, 156 * ss)], fill=(154, 126, 94, 110), width=2 * ss)
    d.rounded_rectangle([320 * ss, 320 * ss, 1000 * ss, 656 * ss], 32 * ss,
                        fill=(126, 96, 72, 255))
    d.rounded_rectangle([342 * ss, 338 * ss, 978 * ss, 638 * ss], 26 * ss,
                        fill=(142, 110, 82, 255))
    for y in range(352, 640, 26):
        d.line([352 * ss, y * ss, 968 * ss, y * ss], fill=(128, 98, 72, 110),
               width=2 * ss)
    # 러그 테두리 바느질 + 가운데 별 무늬
    d.rounded_rectangle([356 * ss, 352 * ss, 964 * ss, 624 * ss], 20 * ss,
                        outline=(178, 140, 102, 140), width=2 * ss)
    for x in range(372, 956, 28):
        d.line([(x * ss, 346 * ss), ((x + 10) * ss, 356 * ss)],
               fill=(190, 150, 108, 120), width=2 * ss)
        d.line([(x * ss, 630 * ss), ((x + 10) * ss, 640 * ss)],
               fill=(190, 150, 108, 120), width=2 * ss)
    cx, cy = 640, 492
    d.polygon([(cx * ss, (cy - 40) * ss), ((cx + 10) * ss, (cy - 10) * ss),
               ((cx + 40) * ss, cy * ss), ((cx + 10) * ss, (cy + 10) * ss),
               (cx * ss, (cy + 40) * ss), ((cx - 10) * ss, (cy + 10) * ss),
               ((cx - 40) * ss, cy * ss), ((cx - 10) * ss, (cy - 10) * ss)],
              fill=(166, 130, 94, 95))
    # 러그 끝술 + 옆면 작은 마름모
    for x in (348, 972):
        for y in range(352, 628, 24):
            d.line([(x * ss, y * ss), ((x - 9) * ss, (y + 6) * ss)],
                   fill=(190, 150, 108, 120), width=2 * ss)
            d.line([(x * ss, y * ss), ((x + 9) * ss, (y + 6) * ss)],
                   fill=(190, 150, 108, 120), width=2 * ss)
    for x in (342, 978):
        d.polygon([(x * ss, 474 * ss), ((x + 8) * ss, 486 * ss),
                   (x * ss, 498 * ss), ((x - 8) * ss, 486 * ss)],
                  fill=(176, 138, 100, 150))
    # 문 앞 바닥 스크래치 (오래 캠핑한 흔적)
    for x, y in ((556, 690), (724, 684)):
        d.arc([(x - 18) * ss, (y - 7) * ss, (x + 18) * ss, (y + 7) * ss],
              200, 340, fill=(74, 58, 44, 95), width=2 * ss)
    # 문 → 음식 쪽으로 이어진 희미한 발자국 (바닥 무늬, 충돌 없음)
    for i in range(9):
        t = i / 8
        fx = 640 + 180 * t + (14 if i % 2 else -14)
        fy = 636 - 300 * t
        d.ellipse([(fx - 9) * ss, (fy - 5) * ss, (fx + 9) * ss, (fy + 5) * ss],
                  fill=(96, 74, 54, 72))
    # 왼쪽 곁매트 (쿨러·머그 주변)
    d.rounded_rectangle([172 * ss, 556 * ss, 316 * ss, 636 * ss], 10 * ss,
                        fill=(118, 92, 68, 255))
    d.rounded_rectangle([180 * ss, 564 * ss, 308 * ss, 628 * ss], 8 * ss,
                        fill=(134, 106, 80, 255))
    for y in range(572, 628, 14):
        d.line([188 * ss, y * ss, 300 * ss, y * ss],
               fill=(112, 86, 64, 120), width=2 * ss)
    # 바닥 여기저기 작은 알갱이
    for x, y, r in ((214, 470, 3), (268, 530, 2), (1108, 588, 3),
                    (1042, 620, 2), (196, 312, 2), (1096, 360, 3)):
        d.ellipse([(x - r) * ss, (y - r) * ss, (x + r) * ss, (y + r) * ss],
                  fill=(152, 124, 94, 110))
    # ---- 좌우 벽 수납 포켓 (걷지 못하는 벽면 안쪽에만 걸어 둔다)
    for bx in (96, 1184):
        d.rounded_rectangle([(bx - 42) * ss, 56 * ss, (bx + 42) * ss, 136 * ss],
                            7 * ss, fill=(64, 50, 38, 255),
                            outline=(110, 88, 64, 255), width=2 * ss)
        d.line([(bx - 34) * ss, 92 * ss, (bx + 34) * ss, 92 * ss],
               fill=(96, 76, 56, 255), width=2 * ss)
        for x0, x1 in ((bx - 30, bx - 6), (bx + 6, bx + 30)):
            d.rounded_rectangle([x0 * ss, 100 * ss, x1 * ss, 132 * ss],
                                4 * ss, fill=(92, 72, 54, 255))
        d.rounded_rectangle([(bx - 24) * ss, 78 * ss, (bx - 12) * ss, 106 * ss],
                            2 * ss, fill=(196, 168, 110, 255))
        d.rounded_rectangle([(bx + 8) * ss, 80 * ss, (bx + 22) * ss, 104 * ss],
                            2 * ss, fill=(124, 148, 118, 255))
    # ---- 왼쪽 벽 지도 메모 (포켓 위, 역시 벽면 안쪽)
    d.rounded_rectangle([52 * ss, 8 * ss, 140 * ss, 48 * ss], 3 * ss,
                        fill=(168, 142, 104, 255), outline=(88, 68, 48, 255),
                        width=2 * ss)
    d.line([(62 * ss, 30 * ss), (86 * ss, 20 * ss), (110 * ss, 32 * ss),
            (130 * ss, 24 * ss)], fill=(110, 86, 62, 220), width=2 * ss)
    d.ellipse([(92 * ss, 12 * ss), (100 * ss, 20 * ss)],
              fill=(190, 88, 72, 255))
    # 지퍼 출입구 (아래 가운데)
    d.rectangle([594 * ss, 656 * ss, 686 * ss, H * ss], fill=(44, 35, 26, 255))
    d.polygon([(594 * ss, 656 * ss), (640 * ss, 620 * ss), (686 * ss, 656 * ss)],
              fill=(58, 46, 34, 255))
    for x in range(598, 686, 7):
        d.line([x * ss, 660 * ss, x * ss, H * ss], fill=(92, 76, 58, 190),
               width=2 * ss)
    d.line([0, 104 * ss, 40 * ss, 150 * ss], fill=(60, 46, 34, 200), width=3 * ss)
    d.line([(606 * ss, 712 * ss), (674 * ss, 712 * ss)],
           fill=(150, 124, 92, 170), width=2 * ss)
    # 랜턴 빛
    im.alpha_composite(radial(W * ss, H * ss, (255, 214, 146), 54, 0, 0.30, 0.30))
    grain(im, (40, 30, 22), 700, size=(1, 3), alpha=(14, 46), ss=ss)
    vignette(im, (18, 12, 8), 165)
    return im.resize((W, H), Image.LANCZOS)


def zzz():
    """자는 사람 위로 떠오르는 Z."""
    im = Image.new("RGBA", (104, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for (x, y, s, a) in ((10, 44, 20, 210), (34, 24, 26, 180), (62, 2, 32, 140)):
        text(d, (x, y), "Z", s, (236, 244, 232, a), bold=True,
             stroke=2, stroke_fill=(10, 18, 12, 120))
    return im


def door_marker():
    """텐트 출입구 표시 (지면 발광 + 화살표)."""
    im = Image.new("RGBA", (168, 76), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([12, 24, 156, 72], fill=(233, 166, 63, 40))
    d.ellipse([26, 34, 142, 68], outline=(255, 214, 140, 150), width=3)
    d.polygon([(84, 8), (98, 28), (70, 28)], fill=(255, 226, 164, 220))
    return im


# ---------------------------------------------------------------- HUD
def hud_bar():
    im = Image.new("RGBA", (W, 86), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(86):
        t = y / 85
        a = int(226 - 90 * t ** 1.6)
        d.line([0, y, W, y], fill=(11, 22, 17, a))
    d.line([0, 85, W, 85], fill=(233, 166, 63, 70), width=2)
    return im


def plate(w, h, radius=10, fill=(14, 26, 20, 176), edge=(233, 166, 63, 90)):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, w - 2, h - 2], radius, fill=fill, outline=edge, width=2)
    return im


def map_label(name, sub, accent=AMBER):
    im = plate(352, 64, 10)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, 6, 63], 3, fill=accent + (255,))
    text(d, (20, 10), name, 24, CREAM + (255,))
    text(d, (20, 40), sub, 11, accent + (235,), bold=True, letterspace=1.2)
    return im


def gauge_label():
    im = plate(104, 26, 7, (14, 26, 20, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    text(d, (10, 5), "감지도", 12, (206, 216, 204, 255), bold=True)
    return im


def slot(empty=True):
    im = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if empty:
        d.rounded_rectangle([1, 1, 38, 38], 8, fill=(255, 255, 255, 16),
                            outline=(255, 255, 255, 60), width=2)
    else:
        d.rounded_rectangle([1, 1, 38, 38], 8, fill=(233, 166, 63, 56),
                            outline=(233, 166, 63, 220), width=2)
    return im


def controls():
    items = [("WASD", "이동"), ("SHIFT", "달리기"), ("E", "줍기/낚시"),
             ("Q", "낚싯배"), ("X", "수풀 앉기"), ("R", "다시 시작")]
    fk, fl = font(11, True), font(12, True)
    spans, x = [], 16
    for key, label in items:
        kw = fk.getlength(key) + 14
        spans.append((key, label, kw))
        x += kw + 7 + fl.getlength(label) + 14
    im = plate(int(x), 40, 9, (12, 24, 18, 168), (255, 255, 255, 34))
    d = ImageDraw.Draw(im)
    x = 16
    for key, label, kw in spans:
        d.rounded_rectangle([x, 8, x + kw, 31], 5, fill=(233, 166, 63, 235))
        text(d, (x + kw / 2, 12), key, 11, (24, 34, 26, 255), anchor="ma")
        x += kw + 7
        x += text(d, (x, 12), label, 12, (226, 233, 222, 235))
        x += 14
    return im


def prompt():
    return prompt_label("줍기", 112)


def prompt_label(label, w=112, key="E"):
    im = plate(w, 44, 10, (14, 26, 20, 210), (233, 166, 63, 190))
    d = ImageDraw.Draw(im)
    d.ellipse([9, 7, 39, 37], fill=(233, 166, 63, 255))
    text(d, (24, 14), key, 16, (26, 36, 26, 255), anchor="ma")
    text(d, (47, 14), label, 14, CREAM + (255,))
    return im


def queue_guide():
    """푸드트럭 줄 쪽 안내 — '줄서서 주문하기 / E키 누르기' 상자."""
    im = Image.new("RGBA", (230, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, 227, 61], 12, fill=(8, 18, 16, 235),
                        outline=AMBER + (255,), width=2)
    text(d, (115, 22), "줄서서 주문하기", 20, AMBER + (255,), anchor="mm")
    text(d, (115, 46), "E키 누르기", 15, (255, 236, 200, 255), anchor="mm")
    return im


def queue_arrow():
    """'줄서기' 상자에서 노란 바닥 조명 줄을 가리키는 긴 점선 화살표 (120×120)."""
    w, h = 120, 120
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, y0 = 103, 10
    x1, y1 = 10, 106
    col = AMBER + (255,)
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    body = L - 14
    t, on = 0.0, True
    while t < body:
        seg = 12 if on else 8
        if on:
            ta, tb = t, min(t + seg, body)
            d.line([(x0 + ux * ta, y0 + uy * ta), (x0 + ux * tb, y0 + uy * tb)],
                   fill=col, width=3)
        t += seg
        on = not on
    px, py = -uy, ux
    bx, by = x1 - ux * 14, y1 - uy * 14
    d.polygon([(x1, y1), (bx + px * 7, by + py * 7), (bx - px * 7, by - py * 7)], fill=col)
    return im


def title_bg():
    """메인 화면 배경 — 야간 축제 장면을 살짝 눌러 로고와 버튼이 잘 보이게 한다."""
    im = bg_festival().convert("RGBA")
    shade = Image.new("RGBA", im.size, (8, 12, 30, 90))
    return Image.alpha_composite(im, shade).convert("RGB")


def title_frame(w, h):
    """메인 화면 그림의 버튼 위에 얹는 선택 테두리."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, w - 3, h - 3], 16, outline=(255, 214, 110, 255), width=4)
    return im


def title_dim(w, h):
    """선택되지 않은 버튼을 살짝 눌러 주는 어두운 막."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 16, fill=(20, 16, 18, 120))
    return im


def menu_button(label, on, icon=False):
    im = Image.new("RGBA", (330, 76), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fill = (58, 44, 22, 235) if on else (36, 32, 36, 215)
    d.rounded_rectangle([3, 3, 326, 72], 18, fill=fill,
                        outline=(255, 214, 110, 255) if on else (96, 86, 78, 255),
                        width=4 if on else 2)
    x = 165
    if icon:
        d.polygon([(88, 26), (88, 50), (110, 38)], fill=(255, 214, 110, 255))
        x = 200
    col = (255, 214, 110, 255) if on else (226, 220, 206, 255)
    text(d, (x, 38), label, 30, col, anchor="mm")
    return im


def help_panel():
    im = Image.new("RGBA", (900, 470), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, 897, 467], 20, fill=(8, 16, 14, 225),
                        outline=AMBER + (255,), width=2)
    return im


HELP_TEXT_PAGES = (
    ("help_text_goal.png", "목표",
     ["맵마다 정상 음식 3개를 훔치면 성공!", "",
      "운이 나쁘면 썩은 음식을 훔칠 수도 있어요.", "썩은 음식은 진짜 음식이 아니에요.",
      "정상 음식만 골라 훔치세요."]),
    ("help_text_detect.png", "감지 게이지",
     ["캠퍼에게 가까이 다가가면", "감지 게이지가 올라요.", "",
      "게이지가 가득 차면 캠퍼가 추격을 시작해요.", "추격이 시작되면 도망치세요!", "",
      "수풀에 앉으면(X) 몸을 숨길 수 있어요."]),
    ("help_text_map1.png", "맵 1 · 숲속 캠핑장",
     ["고요한 숲속 캠핑장, 어딘가 수상해요.", "",
      "[서브맵] 텐트 안", "코골이 소리에 놀라지 마세요!",
      "무슨 비밀이 숨어 있을까요?"]),
    ("help_text_map2.png", "맵 2 · 호숫가 캠핑장",
     ["물가에 조용히 자리 잡은 캠핑장이에요.", "",
      "[서브맵] 호숫가 낚시배", "배 위에서는 전혀 다른 일이 벌어져요.",
      "배를 타고 호수로 나가 볼까요?"]),
    ("help_text_map3.png", "맵 3 · 야간 축제 캠핑장",
     ["불빛이 가득한 밤, 축제가 열렸어요.", "사람이 많아서 더 조심해야 해요.", "",
      "[서브맵] 심야 푸드트럭", "트럭 카운터에서는 무슨 일이 벌어질까요?",
      "주문은 생각보다 까다로울지도 몰라요."]),
)


def help_text(title, lines):
    im = Image.new("RGBA", (440, 380), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    text(d, (0, 20), title, 30, AMBER + (255,))
    for i, s in enumerate(lines):
        text(d, (0, 92 + i * 40), s, 21, (240, 234, 222, 255))
    return im


def settings_title():
    im = Image.new("RGBA", (200, 60), (0, 0, 0, 0))
    text(ImageDraw.Draw(im), (100, 30), "설정", 40, AMBER + (255,), anchor="mm")
    return im


def settings_label(s, on):
    im = Image.new("RGBA", (220, 60), (0, 0, 0, 0))
    col = AMBER + (255,) if on else (226, 220, 206, 255)
    text(ImageDraw.Draw(im), (10, 30), s, 30, col, anchor="lm")
    return im


def help_ape():
    """게임 소개용 변장 전 유인원 — 보내 준 유인원 스프라이트의 몸만 64×80 칸에 맞춘다."""
    im = Image.open(os.path.join(OUT, "ape_sprite.png")).convert("RGBA")
    im = im.crop(im.getbbox())
    canvas = Image.new("RGBA", (64, 80), (0, 0, 0, 0))
    canvas.alpha_composite(im, ((64 - im.width) // 2, 80 - im.height))
    return canvas


def help_arrow():
    im = Image.new("RGBA", (60, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 14), (36, 14), (36, 2), (60, 20), (36, 38), (36, 26), (0, 26)],
              fill=AMBER + (255,))
    return im


def help_profile():
    im = Image.new("RGBA", (480, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rows = ((("종", "유인원"), ("이름", "피코")), (("특징", "뻔뻔함"), ("기술", "변장하기")))
    for r, pair in enumerate(rows):
        for c, (label, value) in enumerate(pair):
            x = c * 240
            y = 4 + r * 42
            text(d, (x, y), label, 24, AMBER + (255,))
            text(d, (x + 62, y), value, 24, (240, 234, 222, 255))
    lines = ["말은 잘 못해서 '으어어..' 하고 웅얼거립니다.",
             "배가 고파서 캠핑장 음식을 훔치러 왔습니다.",
             "수풀에 숨어 캠퍼들의 눈을 피하는 데 능합니다."]
    for i, s in enumerate(lines):
        text(d, (0, 110 + i * 30), s, 19, (240, 234, 222, 255))
    return im


def help_footer():
    im = Image.new("RGBA", (520, 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    text(d, (260, 22), "Enter 다음 · A 이전 · ESC 메뉴로", 20, (220, 214, 200, 255), anchor="mm")
    return im


def title_prompt():
    im = Image.new("RGBA", (360, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, 357, 61], 14, fill=(8, 18, 16, 225),
                        outline=AMBER + (255,), width=2)
    text(d, (180, 32), "W / S 선택 · Enter 확인", 24, AMBER + (255,), anchor="mm")
    return im


def toast(s="음식 +1"):
    im = Image.new("RGBA", (150, 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, 147, 41], 9, fill=(233, 166, 63, 232))
    text(d, (75, 10), s, 18 if len(s) <= 6 else 15, (28, 34, 26, 255), anchor="ma")
    return im


def toast_big(s="음식 획득 성공!"):
    """주문 성공 후 맵으로 나올 때 크게 띄우는 획득 토스트."""
    im = Image.new("RGBA", (340, 98), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, 336, 94], 18, fill=AMBER + (240,),
                        outline=(255, 226, 164, 255), width=3)
    text(d, (170, 49), s, 32, (28, 34, 26, 255), anchor="mm")
    return im


def toast_big_bad(s="음식 획득 실패!", sub="도망치자!"):
    """주문 실패 후 맵으로 나올 때 크게 띄우는 빨간 실패 토스트."""
    im = Image.new("RGBA", (340, 98), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, 336, 94], 18, fill=(178, 52, 38, 240),
                        outline=(255, 178, 140, 255), width=3)
    text(d, (170, 33), s, 24, (255, 240, 226, 255), anchor="mm")
    text(d, (170, 68), sub, 38, (255, 236, 214, 255), anchor="mm")
    return im


def toast_bad(s="썩은 음식!"):
    im = Image.new("RGBA", (150, 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, 147, 41], 9, fill=(178, 52, 38, 238),
                        outline=(255, 178, 140, 255), width=2)
    text(d, (75, 10), s, 16 if len(s) <= 6 else 14, (255, 240, 226, 255), anchor="ma")
    return im


def slot_rotten():
    im = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, 38, 38], 8, fill=(150, 44, 32, 170),
                        outline=(220, 96, 72, 230), width=2)
    d.line([(13, 13), (27, 27)], fill=(255, 206, 180, 255), width=3)
    d.line([(27, 13), (13, 27)], fill=(255, 206, 180, 255), width=3)
    return im


def sit_badge():
    im = Image.new("RGBA", (124, 34), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, 122, 32], 8, fill=(16, 38, 24, 220),
                        outline=(122, 190, 118, 220), width=2)
    d.ellipse([10, 10, 26, 26], fill=(116, 178, 108, 250))
    d.ellipse([14, 14, 22, 22], fill=(38, 74, 42, 255))
    text(d, (34, 8), "수풀 앉기", 13, (224, 244, 214, 255))
    return im


def hidden_badge():
    im = Image.new("RGBA", (104, 34), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, 102, 32], 8, fill=(16, 38, 24, 216),
                        outline=(122, 190, 118, 200), width=2)
    d.ellipse([11, 11, 27, 27], fill=(116, 178, 108, 250))
    d.ellipse([15, 15, 23, 23], fill=(38, 74, 42, 255))
    text(d, (34, 8), "은신 중", 14, (224, 244, 214, 255))
    return im


def counter_plate(label, value, color=AMBER, w=158):
    """HUD 상단 카운터 — '남은 음식: 5개', '진짜 음식: 2/3'."""
    im = Image.new("RGBA", (w, 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, w - 2, 28], 8, fill=(10, 20, 15, 214),
                        outline=color + (200,), width=2)
    text(d, (11, 5), label, 14, CREAM + (255,))
    text(d, (w - 11, 5), value, 14, color + (255,), anchor="ra")
    return im


def real_mark():
    """진짜 음식 칸에 붙는 작은 별."""
    im = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        r = 9 if k % 2 == 0 else 4
        pts.append((10 + math.cos(a) * r, 9 - math.sin(a) * r))
    d.polygon(pts, fill=AMBER + (255,), outline=(90, 54, 12, 255))
    return im


def chase_banner():
    im = Image.new("RGBA", (372, 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, 370, 58], 12, fill=(140, 34, 24, 226),
                        outline=(255, 132, 96, 232), width=2)
    d.polygon([(38, 30), (50, 12), (62, 30)], fill=(255, 176, 132, 245))
    d.rectangle([47, 21, 53, 27], fill=(140, 34, 24, 255))
    d.rectangle([47, 29, 53, 33], fill=(140, 34, 24, 255))
    text(d, (78, 8), "추격 중", 21, (255, 238, 226, 255))
    text(d, (78, 36), "SHIFT 로 달려서 따돌려라", 11, (255, 196, 168, 240),
         letterspace=0.6)
    return im


def noise_ring():
    """발소리 반경 표시용 지면 링."""
    im = Image.new("RGBA", (320, 180), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, a in ((0, 130), (1, 100), (2, 72), (3, 46)):
        pad = 6 + i * 5
        d.ellipse([pad, pad * 0.56, 319 - pad, 179 - pad * 0.56],
                  outline=(255, 241, 206, a), width=3)
    return im


def alert_mark():
    im = Image.new("RGBA", (34, 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([3, 12, 31, 40], fill=(220, 83, 48, 245))
    text(d, (17, 17), "!", 20, (255, 246, 232, 255), anchor="ma")
    d.polygon([(13, 16), (17, 4), (21, 16)], fill=(220, 83, 48, 245))
    return im


# ---------------------------------------------------------------- overlays
def intro(i, name, time_label, foods, tip):
    im = Image.new("RGBA", (W, H), (6, 12, 9, 168))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 8], fill=AMBER + (230,))
    d.rectangle([0, H - 8, W, H], fill=AMBER + (230,))
    # 왼쪽 텍스트 블록
    d.rectangle([96, 250, 102, 470], fill=AMBER + (255,))
    text(d, (126, 246), f"MAP 0{i + 1} / 03", 15, AMBER + (255,), letterspace=3.0)
    text(d, (126, 272), name, 56, CREAM + (255,))
    text(d, (126, 350), time_label, 24, AMBER + (255,))
    d.line([126, 400, 620, 400], fill=(255, 255, 255, 46), width=2)
    text(d, (126, 416), tip, 19, (206, 218, 204, 255))
    text(d, (126, 448), "수풀에서 X로 앉으면 완전 은신  ·  WASD 이동, E 줍기", 15,
         (146, 164, 152, 255), bold=False)
    # 오른쪽 음식 5개
    for k, f in enumerate(foods):
        cx = 780 + k * 110
        d.ellipse([cx - 46, 330, cx + 46, 422], fill=(255, 255, 255, 20),
                  outline=(233, 166, 63, 90), width=2)
        im.alpha_composite(f, (int(cx - f.width / 2), int(376 - f.height / 2)))
        text(d, (cx, 434), f"{i * 5 + k + 1}", 12, (170, 184, 168, 255), anchor="ma")
    text(d, (780, 300), "THIS MAP", 11, AMBER + (255,), bold=True, letterspace=2.4)
    text(d, (W - 96, H - 44), "PICO'S CAMP HEIST", 11, (120, 138, 126, 220),
         bold=True, letterspace=2.6, anchor="ra")
    return im


def overlay_end(kind="caught"):
    im = Image.new("RGBA", (W, H), (6, 10, 8, 190))
    d = ImageDraw.Draw(im)
    col = (220, 83, 48) if kind == "caught" else (233, 166, 63)
    title = "들켰다!" if kind == "caught" else "클리어!"
    sub = ("감지 게이지 100%  —  캠핑장 사람들에게 들켰다"
           if kind == "caught" else "진짜 음식 3개, 세 캠핑장을 모두 털었다")
    hint = "R  다시 시작"
    d.rounded_rectangle([300, 232, 980, 500], 22, fill=(13, 24, 18, 236),
                        outline=col + (230,), width=3)
    d.rectangle([300, 232, 980, 240], fill=col + (255,))
    text(d, (640, 268), title, 66, CREAM + (255,), anchor="ma")
    text(d, (640, 356), sub, 21, (206, 218, 204, 255), anchor="ma", bold=False)
    d.line([420, 404, 860, 404], fill=(255, 255, 255, 34), width=2)
    kw = 210
    d.rounded_rectangle([640 - kw / 2, 424, 640 + kw / 2, 468], 9,
                        fill=col + (235,))
    text(d, (640, 433), hint, 18, (28, 34, 26, 255), anchor="ma")
    text(d, (640, 518), "PICO'S CAMP HEIST", 11, (120, 138, 126, 200),
         bold=True, letterspace=2.8, anchor="ma")
    return im


def overlay_win():
    """엔딩 영상이 끝난 뒤의 게임 성공 화면 — 패널과 제목만 그린다. 버튼은 게임에서 선택 상태에 맞춰 그린다."""
    im = Image.new("RGBA", (W, H), (6, 10, 8, 170))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([300, 160, 980, 560], 22, fill=(13, 24, 18, 236),
                        outline=AMBER + (230,), width=3)
    d.rectangle([300, 160, 980, 168], fill=AMBER + (255,))
    text(d, (640, 220), "게임 성공!", 66, CREAM + (255,), anchor="ma")
    text(d, (640, 310), "진짜 음식 3개, 세 캠핑장을 모두 털고 숲속 동굴로 사라졌다",
         19, (206, 218, 204, 255), anchor="ma", bold=False)
    d.line([420, 352, 860, 352], fill=(255, 255, 255, 34), width=2)
    text(d, (640, 528), "PICO'S CAMP HEIST", 11, (120, 138, 126, 200),
         bold=True, letterspace=2.8, anchor="ma")
    return im


def dark_vignette():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([-W * 0.15, -H * 0.2, W * 1.15, H * 1.2], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(90))
    im.putalpha(mask.point(lambda v: int((255 - v) * 0.55)))
    out = Image.new("RGBA", (W, H), (4, 8, 6, 255))
    out.putalpha(im.getchannel("A"))
    return out


def red_vignette():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    mask = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(mask)
    d.ellipse([W * 0.06, H * 0.08, W * 0.94, H * 0.92], fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(80))
    out = Image.new("RGBA", (W, H), (198, 50, 34, 255))
    out.putalpha(mask.point(lambda v: int(v * 0.9)))
    return out


def gauge_bg():
    im = Image.new("RGBA", (244, 26), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, 242, 24], 8, fill=(8, 16, 12, 210),
                        outline=(255, 255, 255, 44), width=2)
    for i in range(1, 5):
        x = 2 + i * 48
        d.line([x, 6, x, 20], fill=(255, 255, 255, 26), width=1)
    return im


def map_clear():
    im = Image.new("RGBA", (W, H), (6, 12, 9, 120))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([370, 288, 910, 432], 18, fill=(13, 24, 18, 232),
                        outline=AMBER + (220,), width=3)
    text(d, (640, 310), "MAP CLEAR", 15, AMBER + (255,), anchor="ma", letterspace=4.0)
    text(d, (640, 338), "진짜 음식 1개 확보!", 34, CREAM + (255,), anchor="ma")
    text(d, (640, 390), "다음 캠핑장으로 이동합니다", 16, (196, 210, 196, 255),
         anchor="ma", bold=False)
    return im


# ---------------------------------------------------------------- 낚싯배 / 낚시
def bg_lake_open():
    """호수 한가운데 — 낚시배에 탄 뒤 보이는 넓은 수면."""
    ss = 2
    im = Image.new("RGBA", (W * ss, H * ss), (52, 82, 100, 255))
    d = ImageDraw.Draw(im)
    rnd = random.Random(77)
    # 하늘 / 먼 언덕
    d.rectangle([0, 0, W * ss, 206 * ss], fill=(214, 158, 110, 255))
    d.rectangle([0, 0, W * ss, 84 * ss], fill=(176, 126, 104, 255))
    for x in range(0, W, 96):
        h = rnd.uniform(120, 190) * ss
        d.ellipse([(x - 92) * ss, 206 * ss - h, (x + 92) * ss, 206 * ss + 20 * ss],
                  fill=(74, 84, 70, 255))
    d.rectangle([0, 202 * ss, W * ss, 226 * ss], fill=(96, 106, 74, 255))
    # 수면 띠
    for i in range(58):
        t = i / 58
        y = 226 + t * (H - 226)
        band = Image.new("RGBA", (W * ss, int((H - 226) / 58 * ss) + 2), (0, 0, 0, 0))
        bd = ImageDraw.Draw(band)
        col = (int(112 - 62 * t), int(146 - 84 * t), int(156 - 96 * t), 40)
        bd.rectangle([0, 0, W * ss, band.size[1]], fill=col)
        im.alpha_composite(band, (0, int(y * ss)))
    # 노을 반사
    refl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(refl)
    for i in range(20):
        y = (232 + i * 22) * ss
        wgt = 1 - i / 20
        dr.ellipse([(640 - 170 * wgt) * ss, y, (640 + 170 * wgt) * ss, y + 12 * ss],
                   fill=(252, 196, 126, int(56 * wgt)))
    refl = refl.filter(ImageFilter.GaussianBlur(12 * ss))
    im.alpha_composite(refl)
    # 잔물결
    for _ in range(220):
        x, y = rnd.uniform(0, W) * ss, rnd.uniform(230, H) * ss
        ln = rnd.uniform(16, 78) * ss
        c = (236, 204, 160, rnd.randint(24, 78)) if rnd.random() < 0.5 else \
            (168, 206, 212, rnd.randint(24, 70))
        d.line([x, y, x + ln, y], fill=c, width=max(1, int(1.6 * ss)))
    return im.resize((W, H), Image.LANCZOS)


def boat():
    """나무 낚싯배 — 가로로 긴 작은 보트."""
    im = Image.new("RGBA", (196, 84), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(8, 34), (188, 34), (166, 72), (30, 72)],
              fill=(132, 90, 56, 255), outline=(72, 46, 28, 255))
    d.polygon([(8, 34), (188, 34), (176, 46), (20, 46)],
              fill=(166, 118, 72, 255), outline=(82, 52, 30, 255))
    d.rectangle([34, 48, 162, 54], fill=(96, 62, 38, 255))
    d.line([(64, 22), (64, 34)], fill=(70, 48, 30, 255), width=5)
    d.line([(132, 22), (132, 34)], fill=(70, 48, 30, 255), width=5)
    d.ellipse([146, 8, 170, 32], fill=(206, 176, 120, 255))
    d.polygon([(158, 12), (186, 26), (158, 30)], fill=(232, 196, 138, 255))
    return im


def fish_jump():
    d = Image.new("RGBA", (76, 64), (0, 0, 0, 0))
    dr = ImageDraw.Draw(d)
    dr.ellipse([12, 14, 62, 54], fill=(122, 182, 194, 255),
               outline=(44, 88, 102, 255), width=3)
    dr.polygon([(58, 34), (76, 12), (72, 52)], fill=(96, 152, 166, 255))
    dr.ellipse([20, 25, 28, 33], fill=(20, 38, 44, 255))
    dr.line([(32, 20), (38, 12), (46, 20)], fill=(60, 112, 126, 255), width=3)
    return d


def fish_gauge_bg():
    """화면 아래쪽 타이밍 낚시 게이지."""
    im = Image.new("RGBA", (340, 72), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, 338, 70], 10, fill=(8, 18, 16, 220),
                        outline=(233, 166, 63, 210), width=2)
    text(d, (14, 5), "타이밍 낚시  ·  초록 구간에서 E 떼기", 15, CREAM + (255,))
    d.rounded_rectangle([14, 34, 326, 60], 6, fill=(4, 10, 8, 240))
    return im


def order_hud(word, n):
    """심야 푸드트럭 주문 패널 — 고른 메뉴의 입력 글자만 호박색으로 바뀐다."""
    im = Image.new("RGBA", (540, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, 538, 118], 10, fill=(8, 18, 16, 235),
                        outline=AMBER + (230,), width=2)
    text(d, (16, 8), "심야 푸드트럭  ·  메뉴 글자 오타 없이 입력", 15, CREAM + (255,))
    x0 = 270 - (len(word) - 1) * 22
    for i, ch in enumerate(word):
        col = AMBER + (255,) if i < n else MUTED + (255,)
        text(d, (x0 + i * 44, 38), ch, 30, col, anchor="ma")
    text(d, (16, 74), f"{n}/{len(word)}  ·  2.5초 제한", 13, CREAM + (255,))
    d.rounded_rectangle([20, 86, 520, 102], 6, fill=(4, 10, 8, 240),
                        outline=AMBER + (120,), width=1)
    return im


ORDER_MENU = (
    ("CHOWDER", "조개 수프"),
    ("GAZPACHO", "스페인 차가운 수프"),
    ("BISQUE", "비스크 수프"),
)


def menu_board(word, meaning, index):
    """선택 후 왼쪽에 작게 남는 메뉴판 — 영어 단어 아래에 한글 뜻을 적는다."""
    im = Image.new("RGBA", (164, 136), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, 161, 133], 8, fill=(34, 44, 38, 255),
                        outline=AMBER + (255,), width=3)
    text(d, (82, 9), f"오늘의 메뉴 {index}/{len(ORDER_MENU)}", 12,
         CREAM + (255,), anchor="ma")
    size = 22 if len(word) <= 7 else 19
    text(d, (82, 36), word, size, AMBER + (255,), anchor="ma", stroke=1)
    d.line([18, 70, 146, 70], fill=AMBER + (120,), width=1)
    text(d, (82, 84), meaning, 13, CREAM + (255,), anchor="ma")
    text(d, (82, 112), "A/D 로 선택", 11, MUTED + (255,), anchor="ma")
    return im


def menu_board_big(selected=0):
    """사장님과 마주쳤을 때 화면 가운데 크게 뜨는 메뉴판 — 세 메뉴를 한눈에."""
    w, h = 560, 440
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, w - 4, h - 4], 18, fill=(22, 30, 26, 250),
                        outline=AMBER + (255,), width=5)
    d.rounded_rectangle([18, 16, w - 19, 62], 10, fill=(44, 58, 48, 255))
    text(d, (w // 2, 22), "오늘의 메뉴", 26, AMBER + (255,), anchor="ma")
    text(d, (w // 2, 68), "A/D 또는 ←/→ 로 선택", 15,
         MUTED + (255,), anchor="ma", bold=False)
    rows = [92, 192, 292]
    for i, (word, meaning) in enumerate(ORDER_MENU):
        y = rows[i]
        on = i == selected
        d.rounded_rectangle([28, y, w - 28, y + 86], 12,
                            fill=(58, 74, 58, 255) if on else (30, 40, 34, 255),
                            outline=AMBER + (255,) if on else (76, 92, 76, 255),
                            width=3 if on else 2)
        if on:
            d.rounded_rectangle([40, y + 14, 52, y + 72], 6, fill=AMBER + (255,))
        text(d, (66, y + 8), word, 34 if len(word) <= 7 else 30,
             AMBER + (255,) if on else CREAM + (255,), bold=True)
        text(d, (66, y + 52), meaning, 18,
             CREAM + (255,) if on else MUTED + (255,), bold=False)
        text(d, (w - 52, y + 30), str(i + 1), 30,
             AMBER + (255,) if on else MUTED + (255,), anchor="ma")
    text(d, (w // 2, h - 26), "E 로 이 메뉴 주문하기", 14,
         MUTED + (255,), anchor="ma", bold=False)
    return im


def order_button():
    """먼저 화면에 뜨는 주문하기 버튼 — E로 누른다."""
    im = Image.new("RGBA", (280, 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, 276, 66], 12, fill=AMBER + (245,),
                        outline=(255, 226, 164, 255), width=3)
    text(d, (140, 14), "주문하기", 26, (26, 36, 26, 255), anchor="ma")
    text(d, (140, 48), "E", 15, (26, 36, 26, 255), anchor="ma")
    return im


def pause_overlay():
    """일시정지 때 게임 화면 위에 까는 어두운 막."""
    return Image.new("RGBA", (1280, 720), (6, 12, 10, 160))


def pause_panel():
    """일시정지 메뉴 판."""
    im = Image.new("RGBA", (460, 500), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, 457, 497], 18, fill=(8, 18, 16, 240),
                        outline=AMBER + (255,), width=3)
    text(d, (230, 26), "일시 정지", 30, AMBER + (255,), anchor="ma")
    d.line([60, 78, 400, 78], fill=AMBER + (120,), width=1)
    return im


def pause_button(key, label, selected=False):
    """일시정지 메뉴 버튼 — 선택된 버튼은 호박색으로 채운다."""
    im = Image.new("RGBA", (340, 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if selected:
        d.rounded_rectangle([3, 3, 336, 56], 12, fill=AMBER + (245,),
                            outline=(255, 226, 164, 255), width=3)
        color = (26, 36, 26, 255)
    else:
        d.rounded_rectangle([3, 3, 336, 56], 12, fill=(34, 44, 38, 255),
                            outline=MUTED + (200,), width=2)
        color = CREAM + (255,)
    text(d, (170, 30), label, 24, color, anchor="mm")
    return im


def pause_hint():
    im = Image.new("RGBA", (460, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    text(d, (230, 20), "W/S 선택 · Enter 확인 · A/D 음량 조절", 16, MUTED + (255,),
         anchor="mm", bold=False)
    return im


def opening_skip_hint():
    """오프닝 오른쪽 아래의 건너뛰기 안내 — Enter 키 표시."""
    im = Image.new("RGBA", (220, 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, 217, 41], 12, fill=(8, 18, 16, 210),
                        outline=AMBER + (220,), width=2)
    d.rounded_rectangle([10, 10, 74, 34], 6, fill=AMBER + (245,))
    text(d, (42, 22), "Enter", 14, (26, 36, 26, 255), anchor="mm")
    text(d, (84, 22), "건너뛰기", 17, CREAM + (255,), anchor="lm")
    return im


def talk_bubble_pico():
    """피코의 말풍선 — 말은 잘 못하고 '으어어..'만 낸다."""
    im = Image.new("RGBA", (440, 100), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, 436, 76], 18, fill=(250, 246, 236, 255),
                        outline=(40, 30, 26, 255), width=3)
    d.polygon([(200, 74), (226, 74), (206, 96)], fill=(250, 246, 236, 255))
    text(d, (220, 16), "으어어...으어어..", 28, (40, 30, 26, 255), anchor="ma")
    return im


def talk_bubble_cook():
    """요리사의 속마음 말풍선 — 구름 모양 생각 풍선."""
    im = Image.new("RGBA", (440, 110), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, 436, 80], 30, fill=(236, 232, 222, 255),
                        outline=(120, 110, 100, 255), width=3)
    d.ellipse([34, 82, 52, 100], fill=(236, 232, 222, 255), outline=(120, 110, 100, 255), width=2)
    d.ellipse([18, 99, 30, 111], fill=(236, 232, 222, 255), outline=(120, 110, 100, 255), width=2)
    text(d, (220, 22), "이상한 손님이네..", 28, (40, 30, 26, 255), anchor="ma")
    return im


def order_count(n):
    """메뉴 확정 후 3→2→1 카운트 — 화면 가운데 크게, 입력 준비를 알린다."""
    im = Image.new("RGBA", (440, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, 436, 296], 20, fill=(8, 18, 16, 238),
                        outline=AMBER + (255,), width=4)
    text(d, (220, 14), "메뉴 확정!", 24, CREAM + (255,), anchor="ma")
    text(d, (220, 48), str(n), 118, AMBER + (255,), anchor="ma", stroke=3)
    d.line([60, 194, 380, 194], fill=AMBER + (120,), width=2)
    text(d, (220, 206), "글자 입력 준비", 30, CREAM + (255,), anchor="ma",
         stroke=1)
    text(d, (220, 254), "곧 입력이 시작됩니다", 17, MUTED + (255,),
         anchor="ma", bold=False)
    return im


def _plate_base(d):
    """모든 접시가 공유하는 흰 접시 바닥."""
    d.ellipse([10, 58, 160, 124], fill=(244, 240, 228, 255),
              outline=(186, 178, 160, 255), width=3)
    d.ellipse([28, 72, 142, 112], fill=(232, 226, 210, 255))
    d.arc([22, 64, 148, 120], 195, 260, fill=(255, 252, 242, 190), width=3)


def order_cook(frame=0):
    """조리 → 가운데 접시에 수프 담기 → 접시 덮기 안내 배너."""
    im = Image.new("RGBA", (640, 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, 638, 58], 12, fill=(8, 18, 16, 232),
                        outline=AMBER + (235,), width=3)
    if frame == 0:
        text(d, (320, 6), "사장님이 수프를 담고 있어요...", 22,
             CREAM + (255,), anchor="ma")
        text(d, (320, 34), "곧 진짜 음식이 담긴 접시가 보입니다", 13,
             MUTED + (255,), anchor="ma")
    elif frame == 1:
        text(d, (320, 4), "진짜 음식은 가운데 접시!", 25,
             AMBER + (255,), anchor="ma", stroke=1)
        d.polygon([(306, 38), (334, 38), (320, 56)], fill=AMBER + (255,))
    else:
        text(d, (320, 6), "접시를 덮습니다...", 22,
             CREAM + (255,), anchor="ma")
        text(d, (320, 34), "이제부터 접시를 잘 따라가세요!", 13,
             MUTED + (255,), anchor="ma")
    return im


def order_plate_empty():
    """아직 음식이 담기지 않은 빈 접시."""
    im = Image.new("RGBA", (170, 132), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    _plate_base(d)
    d.arc([38, 76, 132, 110], 205, 295, fill=(255, 252, 244, 210), width=3)
    return im


def order_plate_food():
    """진짜 수프가 담긴 접시 — 셔플 전에 피코에게 확실히 보여준다."""
    im = Image.new("RGBA", (170, 132), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 46, 170, 130], fill=(233, 166, 63, 60))
    _plate_base(d)
    d.ellipse([36, 70, 134, 108], fill=(164, 82, 40, 255))
    d.ellipse([40, 74, 130, 104], fill=(214, 124, 58, 255))
    d.ellipse([46, 78, 124, 100], fill=(234, 152, 76, 255))
    d.arc([54, 78, 118, 102], 200, 340, fill=(248, 198, 124, 230), width=4)
    for x, y in ((70, 88), (94, 94), (110, 84)):
        d.ellipse([x - 4, y - 3, x + 4, y + 3], fill=(112, 158, 80, 255))
    for sx in (68, 85, 102):
        d.arc([sx - 8, 32, sx + 8, 58], 200, 340,
              fill=(236, 238, 226, 170), width=3)
    return im


def order_ladle():
    """가운데 접시 위로 수프를 붓는 사장님의 팔·국자."""
    im = Image.new("RGBA", (160, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([44, 0, 116, 54], 14, fill=(238, 232, 216, 255),
                        outline=(190, 180, 160, 255), width=3)
    d.ellipse([58, 40, 102, 80], fill=(232, 180, 138, 255),
              outline=(196, 144, 108, 255), width=2)
    d.line([80, 58, 80, 156], fill=(168, 166, 160, 255), width=9)
    d.line([80, 60, 80, 154], fill=(212, 210, 202, 255), width=4)
    d.ellipse([50, 138, 110, 184], fill=(190, 188, 180, 255),
              outline=(140, 138, 132, 255), width=3)
    d.ellipse([60, 148, 100, 174], fill=(150, 148, 142, 255))
    d.polygon([(74, 180), (86, 180), (82, 220), (78, 220)],
              fill=(224, 132, 64, 255))
    for x, y, r in ((70, 198, 3), (90, 206, 2), (80, 214, 2)):
        d.ellipse([x - r, y - r, x + r, y + r], fill=(236, 160, 86, 255))
    return im


def order_plate(selected=False):
    """셔플 게임용 접시 — 티가 나지 않게 같은 모습."""
    w, h = 170, 132
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if selected:
        d.rounded_rectangle([2, 2, w - 3, h - 3], 16,
                            outline=AMBER + (255,), width=4)
    _plate_base(d)
    # cloche / lid
    d.ellipse([30, 18, 140, 104], fill=(226, 224, 214, 255),
              outline=(168, 164, 154, 255), width=3)
    d.arc([44, 30, 126, 92], 200, 320, fill=(248, 246, 238, 190), width=3)
    d.rounded_rectangle([26, 88, 144, 106], 9, fill=(192, 190, 184, 255),
                        outline=(168, 164, 154, 255), width=2)
    d.ellipse([74, 4, 96, 22], fill=(210, 206, 196, 255),
              outline=(160, 156, 148, 255), width=2)
    return im


def order_plate_sel():
    """선택된 접시 강조 테두리."""
    im = Image.new("RGBA", (190, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, 187, 147], 18, outline=AMBER + (255,), width=5)
    d.rounded_rectangle([8, 8, 181, 141], 14, outline=(255, 236, 180, 120), width=2)
    return im


def hud_pick_prompt():
    im = Image.new("RGBA", (460, 58), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, 458, 56], 10, fill=(8, 18, 16, 230),
                        outline=AMBER + (220,), width=2)
    text(d, (230, 8), "진짜 음식 접시를 골라라!", 22, CREAM + (255,), anchor="ma")
    text(d, (230, 38), "A/D 또는 ←/→ 선택  ·  E 확인", 13, MUTED + (255,), anchor="ma")
    return im


def hud_shuffle_prompt():
    im = Image.new("RGBA", (420, 54), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, 418, 52], 10, fill=(8, 18, 16, 230),
                        outline=AMBER + (220,), width=2)
    text(d, (210, 14), "접시를 잘 보고 따라가라...", 22, CREAM + (255,), anchor="ma")
    return im


def order_view():
    """1인칭 주문 화면 — 카운터 너머 사장님 얼굴과 피코의 손."""
    ss = 2
    im = Image.new("RGBA", (W * ss, H * ss), (14, 12, 16, 255))
    d = ImageDraw.Draw(im)

    def B(x0, y0, x1, y1):
        return [int(v * ss) for v in (x0, y0, x1, y1)]

    def P(pts):
        return [(int(x * ss), int(y * ss)) for x, y in pts]

    # 트럭 안쪽 벽과 천막
    d.rectangle(B(0, 0, W, H), fill=(28, 24, 26, 255))
    d.rectangle(B(0, 0, W, 76), fill=(44, 34, 30, 255))
    d.rectangle(B(0, 68, W, 86), fill=(104, 66, 38, 255))
    for i, x in enumerate(range(0, W, 160)):
        d.polygon(P([(x, 0), (x + 80, 0), (x + 54, 68), (x - 26, 68)]),
                  fill=(172, 104, 48, 255) if i % 2 == 0
                  else (226, 202, 168, 255))

    # 서빙 창과 따뜻한 조명
    d.rounded_rectangle(B(170, 92, 1110, 500), 22 * ss,
                        fill=(16, 12, 14, 255), outline=(132, 90, 48, 255),
                        width=7 * ss)
    d.rounded_rectangle(B(200, 112, 1080, 474), 16 * ss, fill=(72, 50, 42, 255))
    im.alpha_composite(radial(W * ss, H * ss, (255, 198, 116), 82, 0,
                              0.5, 0.40, 1.5))
    for x in range(230, 1051, 100):
        d.line(B(x, 86, x, 104), fill=(92, 70, 50, 255), width=2 * ss)
        d.ellipse(B(x - 10, 100, x + 10, 120), fill=(255, 224, 154, 255))

    # 사장님 — 앞치마, 얼굴, 하얀 조리사 모자
    d.polygon(P([(470, 474), (520, 332), (760, 332), (810, 474)]),
              fill=(198, 146, 74, 255))
    d.polygon(P([(556, 474), (582, 350), (698, 350), (724, 474)]),
              fill=(234, 226, 206, 255))
    d.rectangle(B(612, 300, 668, 358), fill=(212, 158, 118, 255))
    d.ellipse(B(508, 246, 542, 292), fill=(220, 166, 126, 255))
    d.ellipse(B(738, 246, 772, 292), fill=(220, 166, 126, 255))
    d.ellipse(B(520, 166, 760, 382), fill=(232, 180, 138, 255))
    d.rounded_rectangle(B(548, 128, 732, 208), 16 * ss,
                        fill=(250, 246, 234, 255))
    d.ellipse(B(536, 96, 744, 188), fill=(252, 250, 242, 255))
    d.ellipse(B(570, 76, 704, 150), fill=(252, 250, 242, 255))
    d.rectangle(B(548, 186, 732, 206), fill=(214, 208, 196, 255))
    d.arc(B(576, 214, 620, 246), 200, 340, fill=(88, 54, 40, 255), width=5 * ss)
    d.arc(B(660, 214, 704, 246), 200, 340, fill=(88, 54, 40, 255), width=5 * ss)
    d.ellipse(B(588, 238, 608, 258), fill=(28, 34, 28, 255))
    d.ellipse(B(672, 238, 692, 258), fill=(28, 34, 28, 255))
    d.ellipse(B(594, 240, 600, 246), fill=(252, 248, 238, 255))
    d.ellipse(B(678, 240, 684, 246), fill=(252, 248, 238, 255))
    d.ellipse(B(630, 258, 650, 288), fill=(214, 158, 118, 255))
    d.ellipse(B(598, 292, 642, 312), fill=(92, 58, 42, 255))
    d.ellipse(B(638, 292, 682, 312), fill=(92, 58, 42, 255))
    d.arc(B(604, 300, 676, 340), 18, 162, fill=(124, 64, 48, 255), width=5 * ss)

    # 왼쪽 메뉴 보드 — 실제 메뉴 글자는 menu_board_*.png 로 갈아 끼운다.
    d.rounded_rectangle(B(224, 212, 388, 348), 8 * ss,
                        fill=(34, 44, 38, 255), outline=(140, 96, 52, 255),
                        width=5 * ss)
    d.ellipse(B(872, 388, 1016, 420), fill=(46, 42, 46, 255))
    d.rounded_rectangle(B(880, 404, 1008, 470), 10 * ss, fill=(78, 66, 62, 255))
    d.ellipse(B(880, 396, 1008, 424), fill=(214, 132, 64, 255))
    for x, y in ((910, 360), (952, 344), (990, 366)):
        d.ellipse(B(x - 13, y - 26, x + 13, y), fill=(236, 238, 226, 48))

    # 카운터와 주문을 쥔 피코의 손 (1인칭 전경)
    d.rectangle(B(0, 470, W, 720), fill=(92, 62, 44, 255))
    d.rectangle(B(0, 470, W, 506), fill=(140, 98, 64, 255))
    d.line(B(0, 506, W, 506), fill=(48, 32, 24, 255), width=4 * ss)
    for hx in (272, 1008):
        d.rounded_rectangle(B(hx - 70, 636, hx + 70, 720), 20 * ss,
                            fill=(206, 106, 48, 255))
        d.rounded_rectangle(B(hx - 58, 578, hx + 58, 662), 24 * ss,
                            fill=(248, 226, 182, 255),
                            outline=(178, 126, 84, 255), width=4 * ss)
        for dx in (-32, -12, 8, 28):
            d.rounded_rectangle(B(hx + dx - 9, 592, hx + dx + 9, 648), 9 * ss,
                                fill=(254, 238, 204, 255))

    grain(im, (255, 214, 140), 260, size=(1, 3), alpha=(8, 28), ss=ss)
    vignette(im, (10, 6, 10), 150)
    text(d, (40 * ss, 22 * ss), "심야 푸드트럭  ·  카운터 주문", 18 * ss,
         CREAM + (255,), stroke=2)
    text(d, ((W - 40) * ss, 24 * ss),
         "A/D 메뉴 선택  ·  E 주문하기  ·  3초 후 글자 입력  ·  ESC 종료",
         15 * ss, CREAM + (230,), anchor="ra", stroke=1)
    return im.resize((W, H), Image.LANCZOS)


def sign_post(label, w=300, accent=AMBER):
    """물가 끝 안내 표지 — 나무 기둥 + 판자 + 아래쪽 화살표."""
    im = Image.new("RGBA", (w, 88), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([w // 2 - 7, 34, w // 2 + 7, 88], 3,
                        fill=(96, 62, 34, 255))
    d.rounded_rectangle([2, 2, w - 3, 52], 8, fill=(52, 38, 26, 245),
                        outline=accent + (255,), width=3)
    text(d, (w / 2, 11), label, 21, CREAM + (255,), anchor="ma")
    d.polygon([(w // 2 - 10, 57), (w // 2 + 10, 57), (w // 2, 76)],
              fill=accent + (255,))
    return im


def pier():
    """호숫가 맵 아래쪽 낚시터 부두."""
    im = Image.new("RGBA", (224, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 14, 221, 68], 6, fill=(112, 78, 44, 255),
                        outline=(64, 42, 24, 255), width=2)
    for x in range(12, 216, 26):
        d.line([(x, 17), (x, 65)], fill=(76, 50, 28, 190), width=2)
    for px in (28, 194):
        d.rounded_rectangle([px, 66, px + 10, 96], 2, fill=(78, 52, 30, 255))
    return im


def exit_gate(label, accent=(122, 190, 118)):
    """진짜 음식을 다 먹으면 열리는 출구 게이트."""
    im = Image.new("RGBA", (150, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 34, 26, 128], 4, fill=(96, 62, 34, 255))
    d.rounded_rectangle([124, 34, 140, 128], 4, fill=(96, 62, 34, 255))
    d.rounded_rectangle([2, 10, 148, 48], 8, fill=(52, 38, 26, 245),
                        outline=accent + (255,), width=3)
    text(d, (75, 18), label, 20, CREAM + (255,), anchor="ma")
    d.polygon([(60, 64), (90, 64), (75, 88)], fill=accent + (225,))
    d.polygon([(60, 90), (90, 90), (75, 114)], fill=accent + (150,))
    return im


def exit_trail():
    """출구까지 이어지는 발자국/화살표 표지."""
    im = Image.new("RGBA", (28, 22), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([2, 4, 26, 20], fill=(122, 190, 118, 150))
    d.polygon([(10, 7), (20, 12), (10, 17)], fill=(250, 246, 236, 240))
    return im


# ---------------------------------------------------------------- build
def build_all():
    os.makedirs(OUT, exist_ok=True)

    def save(im, name):
        im.save(os.path.join(OUT, name))

    bg_forest().convert("RGB").save(os.path.join(OUT, "bg_forest.png"))
    bg_lake().convert("RGB").save(os.path.join(OUT, "bg_lake.png"))
    bg_festival().convert("RGB").save(os.path.join(OUT, "bg_festival.png"))
    title_bg().save(os.path.join(OUT, "title_bg.png"))
    save(title_frame(272, 74), "title_frame_start.png")
    save(title_frame(252, 62), "title_frame_help.png")
    save(title_dim(264, 65), "title_dim_start.png")
    save(title_prompt(), "title_prompt.png")
    save(menu_button("게임 소개", False), "menu_help.png")
    save(menu_button("게임 소개", True), "menu_help_on.png")
    save(menu_button("게임 시작", False, True), "menu_start.png")
    save(menu_button("게임 시작", True, True), "menu_start_on.png")
    save(help_panel(), "help_panel.png")
    for name, title, lines in HELP_TEXT_PAGES:
        save(help_text(title, lines), name)
    save(help_footer(), "help_footer.png")
    save(help_ape(), "help_ape.png")
    save(help_arrow(), "help_arrow.png")
    save(help_profile(), "help_profile.png")
    save(settings_title(), "settings_title.png")
    save(settings_label("배경음", False), "settings_bgm.png")
    save(settings_label("배경음", True), "settings_bgm_on.png")
    save(settings_label("효과음", False), "settings_sfx.png")
    save(settings_label("효과음", True), "settings_sfx_on.png")
    save(menu_button("뒤로", False), "menu_back.png")
    save(menu_button("뒤로", True), "menu_back_on.png")
    bg_tent().convert("RGB").save(os.path.join(OUT, "bg_tent.png"))
    bg_lake_open().convert("RGB").save(os.path.join(OUT, "bg_lake_open.png"))

    for name, col in (("day", (255, 246, 214)), ("sunset", (255, 190, 120)),
                      ("night", (255, 214, 140))):
        save(cone(col), f"cone_{name}.png")

    save(shadow(), "shadow.png")
    save(glow(160, (233, 166, 63), 70), "glow_food.png")
    save(glow(420, (246, 200, 110), 44), "glow_lamp.png")
    save(dark_vignette(), "vignette_dark.png")
    save(red_vignette(), "vignette_red.png")

    save(hud_bar(), "hud_bar.png")
    save(gauge_label(), "hud_gauge.png")
    save(gauge_bg(), "hud_gauge_bg.png")
    save(slot(True), "slot_empty.png")
    save(slot(False), "slot_full.png")
    save(slot_rotten(), "slot_rotten.png")
    save(controls(), "hud_controls.png")
    save(prompt(), "hud_prompt.png")
    save(prompt_label("수풀에 앉기", 168, "X"), "hud_prompt_sit.png")
    save(prompt_label("일어나기", 132, "X"), "hud_prompt_stand.png")
    save(toast(), "hud_toast.png")
    save(toast_bad(), "hud_toast_bad.png")
    save(hidden_badge(), "hud_hidden.png")
    save(sit_badge(), "hud_sit.png")
    for n in range(16):
        save(counter_plate("남은 음식:", f"{n}개"), f"hud_remain_{n}.png")
        save(counter_plate("정상 음식:", f"{n}개"), f"hud_normal_{n}.png")
    save(real_mark(), "hud_real_mark.png")
    save(chase_banner(), "hud_chase.png")
    save(noise_ring(), "fx_ring.png")
    save(zzz(), "fx_zzz.png")
    save(door_marker(), "fx_door.png")
    save(prompt_label("텐트 안으로", 168), "hud_prompt_door.png")
    save(prompt_label("심야 푸드트럭 주문", 240, "E"), "hud_prompt_order.png")
    save(prompt_label("밖으로 나가기", 176), "hud_prompt_out.png")
    save(alert_mark(), "mark_alert.png")

    # 낚싯배 / 낚시
    save(boat(), "boat.png")
    save(fish_jump(), "fx_fish_jump.png")
    save(fish_gauge_bg(), "hud_fish_bg.png")
    save(prompt_label("낚싯배 타기", 176, "Q"), "hud_prompt_boat.png")
    save(prompt_label("내리기", 132, "Q"), "hud_prompt_leave.png")
    save(prompt_label("낚시하기", 152, "E"), "hud_prompt_fish.png")
    save(prompt_label("지금 떼기!", 160, "E"), "hud_prompt_release.png")
    save(prompt_label("배에서 내리기", 200, "Q"), "hud_prompt_land.png")
    save(prompt_label("부두로 돌아가기", 200, "Q"), "hud_prompt_return.png")
    save(prompt_label("부두로 이동", 200, "↓"), "hud_prompt_to_spot.png")
    save(toast("낚싯배 탑승!"), "hud_toast_boat.png")
    save(toast("물고기 도망!"), "hud_toast_miss.png")
    save(toast("대물 낚시!"), "hud_toast_big.png")
    save(toast("부두 도착!"), "hud_toast_spot.png")
    save(sign_post("호숫가 이동"), "sign_to_lake.png")
    save(sign_post("부두로 이동"), "sign_to_spot.png")
    save(pier(), "prop_pier.png")

    # 심야 푸드트럭 — 1인칭 주문 화면, 메뉴판, 버튼, 카운트, 조리, 셔플, 실패/성공
    order_view().convert("RGB").save(os.path.join(OUT, "order_view.png"))
    for i, (word, meaning) in enumerate(ORDER_MENU, 1):
        save(menu_board(word, meaning, i), f"menu_board_{word.lower()}.png")
        save(menu_board_big(i - 1), f"menu_board_big_{word.lower()}.png")
        for n in range(len(word) + 1):
            save(order_hud(word, n), f"hud_order_{word.lower()}_{n}.png")
    save(order_button(), "order_button.png")
    for n in (1, 2, 3):
        save(order_count(n), f"order_count_{n}.png")
    save(talk_bubble_pico(), "bubble_talk_pico.png")
    save(opening_skip_hint(), "hud_opening_skip.png")
    save(pause_overlay(), "pause_overlay.png")
    save(pause_panel(), "pause_panel.png")
    for key, label in (("resume", "계속 실행"), ("restart", "다시 실행"), ("menu", "메인 화면으로"),
                       ("quit", "게임 종료"), ("sound", "사운드 조절")):
        save(pause_button(key, label, False), f"pause_btn_{key}.png")
        save(pause_button(key, label, True), f"pause_btn_{key}_sel.png")
    save(pause_hint(), "pause_hint.png")
    save(talk_bubble_cook(), "bubble_talk_cook.png")
    for n in (0, 1, 2):
        save(order_cook(n), f"order_cook_{n}.png")
    save(order_plate_empty(), "order_plate_empty.png")
    save(order_plate_food(), "order_plate_food.png")
    save(order_ladle(), "order_ladle.png")
    save(order_plate(False), "order_plate.png")
    save(order_plate_sel(), "order_plate_sel.png")
    save(hud_shuffle_prompt(), "hud_shuffle_prompt.png")
    save(hud_pick_prompt(), "hud_pick_prompt.png")
    save(queue_guide(), "hud_queue_guide.png")
    save(queue_arrow(), "hud_queue_arrow.png")
    save(toast("음식 획득 성공!"), "hud_toast_order_ok.png")
    save(toast_big("음식 획득 성공!"), "hud_toast_order_big.png")
    save(toast_big_bad("음식 획득 실패!"), "hud_toast_fail_big.png")
    save(toast_bad("음식 획득 실패!"), "hud_toast_typo.png")
    save(toast_bad("음식 획득 실패!"), "hud_toast_timeout.png")
    save(toast_bad("음식 획득 실패!"), "hud_toast_cut.png")
    save(toast_bad("음식 획득 실패!"), "hud_toast_wrong.png")

    # 걸어서 다음 맵으로 — 출구 게이트와 길 표지
    save(exit_gate("다음 맵"), "fx_exit_next.png")
    save(exit_gate("완료"), "fx_exit_win.png")
    save(exit_trail(), "fx_exit_trail.png")
    save(prompt_label("다음 맵으로", 168, "E"), "hud_prompt_next.png")
    save(prompt_label("게임 완료", 160, "E"), "hud_prompt_win.png")
    save(toast("출구가 열렸다!"), "hud_toast_exit.png")

    names = [("숲속 캠핑장", "한낮  ·  MAP 01", AMBER),
             ("호숫가 캠핑장", "해 질 녘  ·  MAP 02", (233, 141, 79)),
             ("야간 축제 캠핑장", "밤  ·  MAP 03", (238, 200, 120)),
             ("텐트 안", "숲속  ·  자는 사람이 있다", (206, 178, 120)),
             ("텐트 안", "호숫가  ·  자는 사람이 있다", (206, 178, 120)),
             ("호숫가 낚시배", "호수  ·  E 홀드로 낚시", (150, 200, 206)),
             ("심야 푸드트럭", "축제  ·  카운터에서 글자 주문", (238, 200, 120))]
    for i, (nm, sub, accent) in enumerate(names):
        fn = (f"label_map{i}.png" if i < 3 else
              "label_lake.png" if i == 5 else
              "label_truck.png" if i == 6 else f"label_tent{i - 3}.png")
        save(map_label(nm, sub, accent), fn)

    sets = [("숲속 캠핑장", "한낮  —  햇빛 아래, 사람은 두 명"),
            ("호숫가 캠핑장", "해 질 녘  —  낚시꾼과 산책하는 사람"),
            ("야간 축제 캠핑장", "밤  —  불빛과 인파, 다섯 명")]
    food_set = [["stew", "sausage", "mallow", "apple", "cheese"],
                ["corn", "sandwich", "bread", "egg", "fish"],
                ["chicken", "cake", "soda", "berry", "soup"]]
    tips = ["야외 정상 2개 + 텐트 음식 1개를 모아 다음 캠핑장으로",
            "야외 정상 2개 + Q로 낚싯배를 타고 생선을 낚아야 한다",
            "야외 정상 1개 + 심야 푸드트럭에서 CHOWDER를 오타 없이 주문해 수프 획득"]
    for i, (nm, tm) in enumerate(sets):
        ims = [Image.open(os.path.join(OUT, f"food_{k}.png")).convert("RGBA")
               for k in food_set[i]]
        save(intro(i, nm, tm, ims, tips[i]), f"intro_{i}.png")

    save(overlay_end("caught"), "over_caught.png")
    save(overlay_win(), "over_win.png")
    save(pause_button("restart", "다시 실행하기", False), "win_btn_restart.png")
    save(pause_button("restart", "다시 실행하기", True), "win_btn_restart_sel.png")
    save(pause_button("quit", "끝내기", False), "win_btn_quit.png")
    save(pause_button("quit", "끝내기", True), "win_btn_quit_sel.png")
    save(map_clear(), "over_mapclear.png")
    print("scenes/hud saved ->", OUT)


def write_sfx():
    """발소리 WAV 2종 (걷기/달리기). 외부 파일 없이 합성한다."""
    import struct
    import wave

    sr = 22050

    def step(heavy):
        dur = 0.12
        n = int(sr * dur)
        rnd = random.Random(21 if heavy else 7)
        lp, out = 0.0, []
        for i in range(n):
            t = i / sr
            env = math.exp(-t * (34 if heavy else 46))
            f = (72 if heavy else 96) - 18 * (t / dur)
            body = math.sin(2 * math.pi * f * t) * env
            nz = rnd.uniform(-1.0, 1.0)
            lp += 0.22 * (nz - lp)
            burst = lp * math.exp(-t * (88 if heavy else 118))
            v = (body * 0.55 + burst * (0.50 if heavy else 0.32))
            v *= 0.60 if heavy else 0.34
            out.append(max(-1.0, min(1.0, v)))
        data = b"".join(struct.pack("<h", int(v * 32767)) for v in out)
        w = wave.open(os.path.join(OUT, "sfx_step_run.wav" if heavy
                                   else "sfx_step_walk.wav"), "wb")
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data)
        w.close()

    def snore():
        """텐트 안 코골이 — 3초마다 들이마실 때 '커어어'(올라가는 음), 내쉴 때 '푸우'(내려가는 음)."""
        dur = 6.0
        n = int(sr * dur)
        rnd = random.Random(5)
        lp, phi_in, phi_out, raw = 0.0, 0.0, 0.0, []
        for i in range(n):
            t = i / sr
            c = t % 3.0
            v = 0.0
            nz = rnd.uniform(-1.0, 1.0)
            lp += 0.05 * (nz - lp)
            hiss = nz - lp
            if c < 1.3:
                p = c / 1.3
                env = math.sin(math.pi * p) ** 0.6
                f = 120 + 75 * p
                phi_in += 2 * math.pi * f / sr
                tone = math.sin(phi_in) + 0.5 * math.sin(2 * phi_in) + 0.3 * math.sin(3 * phi_in)
                v = (tone * 0.75 + lp * 0.5 + hiss * 0.45) * env
            elif c < 2.6:
                p = (c - 1.3) / 1.3
                env = math.sin(math.pi * p) ** 2
                f = 150 - 60 * p
                phi_out += 2 * math.pi * f / sr
                tone = math.sin(phi_out) + 0.25 * math.sin(2 * phi_out)
                v = (tone * 0.8 + lp * 0.2) * env * 0.9
            raw.append(v)
        peak = max(1e-9, max(abs(v) for v in raw))
        out = [v / peak * 0.92 for v in raw]
        data = b"".join(struct.pack("<h", int(v * 32767)) for v in out)
        w = wave.open(os.path.join(OUT, "sfx_snore.wav"), "wb")
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data)
        w.close()

    step(False)
    step(True)
    snore()
    print("sfx saved ->", OUT)


def write_rustle():
    """수풀에 숨을 때 잎이 스치는 소리 — 0.7초짜리 잡음과 잔잔한 잎 부딪힘."""
    import struct
    import wave

    sr = 22050
    dur = 0.7
    n = int(sr * dur)
    rnd = random.Random(11)
    lp, prev, out = 0.0, 0.0, []
    for i in range(n):
        t = i / sr
        env = math.sin(math.pi * min(1.0, t / dur)) ** 1.6
        flutter = 0.6 + 0.4 * (0.5 + 0.5 * math.sin(2 * math.pi * 6 * t + 1.5 * math.sin(2 * math.pi * 1.5 * t)))
        nz = rnd.uniform(-1.0, 1.0)
        lp += 0.35 * (nz - lp)
        hi = nz - lp
        crackle = 1.0 if rnd.random() < 0.03 else 0.0
        v = (hi * 0.55 + lp * 0.3 + crackle * rnd.uniform(-0.6, 0.6)) * env * flutter * 0.6
        out.append(max(-1.0, min(1.0, v)))
    data = b"".join(struct.pack("<h", int(v * 32767)) for v in out)
    w = wave.open(os.path.join(OUT, "sfx_rustle.wav"), "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes(data)
    w.close()
    print("sfx saved -> sfx_rustle.wav")


def write_tiptoe():
    """살금살금 걷는 소리 — 풀이나 천이 살짝 스치는 '사삭' 소리에 발끝·뒤꿈치의 작은 닿음."""
    import struct
    import wave

    sr = 22050
    dur = 0.2
    n = int(sr * dur)
    rnd = random.Random(3)
    lp, out = 0.0, []
    for i in range(n):
        t = i / sr
        nz = rnd.uniform(-1.0, 1.0)
        lp += 0.25 * (nz - lp)
        hi = nz - lp
        e1 = math.exp(-((t - 0.0) / 0.012) ** 2) * 0.25
        e2 = math.exp(-((t - 0.09) / 0.014) ** 2) * 0.12
        swish = math.sin(math.pi * min(1.0, t / dur)) ** 2 * 0.5
        v = (hi * swish * 0.5 + hi * (e1 + e2) * 0.6) * 0.35
        out.append(max(-1.0, min(1.0, v)))
    data = b"".join(struct.pack("<h", int(v * 32767)) for v in out)
    w = wave.open(os.path.join(OUT, "sfx_tiptoe.wav"), "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes(data)
    w.close()
    print("sfx saved -> sfx_tiptoe.wav")


def write_pickup():
    """음식 줍기 — 진짜 음식은 맑은 두 음 종소리, 썩은 음식은 낮고 탁한 음 + 퍽 소리."""
    import struct
    import wave

    sr = 22050

    def save(name, out):
        peak = max(1e-9, max(abs(v) for v in out))
        data = b"".join(struct.pack("<h", int(v / peak * 0.8 * 32767)) for v in out)
        w = wave.open(os.path.join(OUT, name), "wb")
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data)
        w.close()
        print("sfx saved ->", name)

    n = int(sr * 0.7)
    good = [0.0] * n
    for start, f, vol in ((0.0, 659.25, 1.0), (0.11, 880.0, 0.85)):
        s = int(start * sr)
        for k in range(n - s):
            t = k / sr
            env = math.exp(-t / 0.18) * min(1.0, t / 0.005)
            tone = (math.sin(2 * math.pi * f * t) + 0.3 * math.sin(2 * math.pi * 2 * f * t)
                    + 0.1 * math.sin(2 * math.pi * 3 * f * t))
            good[s + k] += tone * env * vol * 0.5
    save("sfx_pickup_good.wav", good)

    dur = 0.6
    n = int(sr * dur)
    rnd = random.Random(8)
    bad = [0.0] * n
    phase = 0.0
    for i in range(n):
        t = i / sr
        f = 110 - 25 * (t / dur)
        phase += 2 * math.pi * f / sr
        wob = 1 + 0.08 * math.sin(2 * math.pi * 7 * t)
        tone = math.sin(phase * wob) + 0.5 * math.sin(2 * phase * wob)
        env = math.exp(-t / 0.25) * min(1.0, t / 0.02)
        thud = rnd.uniform(-1, 1) * math.exp(-t / 0.03) * 0.5
        bad[i] = (tone * 0.6 + thud) * env * 0.7
    save("sfx_pickup_bad.wav", bad)


def write_mumble():
    """피코가 메뉴를 웅얼거릴 때 — 목소리 합성 (realistic_sfx.make_mumble)."""
    import struct
    import wave

    from realistic_sfx import make_mumble

    sr = 22050
    data = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, v)) * 32767)) for v in make_mumble())
    w = wave.open(os.path.join(OUT, "sfx_mumble.wav"), "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes(data)
    w.close()
    print("sfx saved -> sfx_mumble.wav")


def write_fish_jump():
    """물고기를 낚아 올릴 때 — 첨벙 물소리, 위로 튀는 '뿅' 음, 떨어지는 물방울."""
    import struct
    import wave

    sr = 22050
    dur = 1.1
    n = int(sr * dur)
    rnd = random.Random(19)
    out = [0.0] * n
    lp, phase, swoosh_lp = 0.0, 0.0, 0.0
    for i in range(n):
        t = i / sr
        nz = rnd.uniform(-1.0, 1.0)
        if t < 0.16:
            lp += 0.5 * (nz - lp)
            out[i] += lp * math.exp(-t / 0.06) * 0.9
        if 0.04 <= t < 0.42:
            p = (t - 0.04) / 0.38
            swoosh_lp += (0.12 + 0.3 * p) * (nz - swoosh_lp)
            hi = nz - swoosh_lp
            out[i] += hi * math.sin(math.pi * p) * 0.35
            f = 260 + 620 * p
            phase += 2 * math.pi * f / sr
            out[i] += math.sin(phase) * math.sin(math.pi * p) ** 2 * 0.2
        if 0.5 <= t < 0.72:
            q = t - 0.5
            lp += 0.3 * (nz - lp)
            out[i] += lp * math.exp(-q / 0.07) * 0.6
    peak = max(1e-9, max(abs(v) for v in out))
    data = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, v / peak * 0.8)) * 32767)) for v in out)
    w = wave.open(os.path.join(OUT, "sfx_fish_jump.wav"), "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes(data)
    w.close()
    print("sfx saved -> sfx_fish_jump.wav")


def _osc(kind, f, t):
    x = 2 * math.pi * f * t
    if kind == "sine":
        return math.sin(x)
    if kind == "tri":
        return 2 / math.pi * math.asin(math.sin(x))
    if kind == "square":
        return sum(math.sin(k * x) / k for k in (1, 3, 5, 7)) * 4 / math.pi
    if kind == "saw":
        return sum((-1) ** (k + 1) * math.sin(k * x) / k for k in range(1, 7)) * 2 / math.pi
    if kind == "string":
        xv = x - f * 0.006 / 5.5 * math.cos(2 * math.pi * 5.5 * t)
        return sum(math.sin(k * xv) / k ** 1.6 for k in range(1, 9)) * 0.6
    return 0.0


def _midi(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def write_bgm():
    """맵별 BGM 3곡 — 외부 파일 없이 합성한 30초~1분 루프. 끝과 시작이 이어지도록 원형 버퍼에 쓴다."""
    import struct
    import wave

    sr = 22050

    def render(bars, bar_len, add_parts):
        total = bars * bar_len
        N = int(total * sr)
        buf = [0.0] * N

        def note(t0, length, f, kind, vol, attack=0.01, decay=0.25):
            start = int(t0 * sr)
            for k in range(int(length * sr)):
                tt = k / sr
                val = _osc(kind, f, tt) * vol * min(1.0, tt / attack) * math.exp(-tt / decay)
                buf[(start + k) % N] += val

        def noise_hit(t0, length, vol, decay, seed):
            rnd = random.Random(seed)
            start = int(t0 * sr)
            for k in range(int(length * sr)):
                tt = k / sr
                buf[(start + k) % N] += rnd.uniform(-1, 1) * vol * math.exp(-tt / decay)

        def kick(t0, vol):
            start = int(t0 * sr)
            for k in range(int(0.18 * sr)):
                tt = k / sr
                f = 120 * math.exp(-tt * 18) + 40
                buf[(start + k) % N] += math.sin(2 * math.pi * f * tt) * vol * math.exp(-tt / 0.07)

        add_parts(bars, bar_len, note, noise_hit, kick, buf, N)
        peak = max(1e-9, max(abs(v) for v in buf))
        scale = 0.72 / peak
        return [max(-1.0, min(1.0, v * scale)) for v in buf]

    def save(name, samples):
        data = b"".join(struct.pack("<h", int(v * 32767)) for v in samples)
        w = wave.open(os.path.join(OUT, name), "wb")
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data)
        w.close()
        print("bgm saved ->", name)

    # 코드 (주 음 MIDI, 3화음)
    TRIADS = {"C": (60, 64, 67), "Am": (57, 60, 64), "F": (53, 57, 60), "G": (55, 59, 62),
              "Dm": (50, 53, 57), "E": (52, 56, 59)}
    ROOTS = {"C": 36, "Am": 33, "F": 41, "G": 43, "Dm": 38, "E": 40}

    def map1(bars, B, note, noise_hit, kick, buf, N):
        """숲속 — 잔잔하고 설레는 느낌. 따뜻한 패드, 부드러운 벨 멜로디, 가벼운 심장 박동."""
        prog = ["C", "Am", "F", "G"] * (bars // 4)
        rnd = random.Random(61)
        for b, ch in enumerate(prog):
            t = b * B
            tri = TRIADS[ch]
            for m in tri:
                f = _midi(m - 12)
                note(t, B + 0.6, f, "sine", 0.06, 0.6, 1.0)
                note(t, B + 0.6, f * 1.003, "sine", 0.04, 0.6, 1.0)
            for j in range(4):
                if j % 2 == 0:
                    note(t + j * B / 4, 0.5, _midi(ROOTS[ch] + 12), "tri", 0.12, 0.02, 0.35)
            melody = (tri[2] + 12, tri[1] + 12, tri[0] + 12, tri[1] + 12) if ch != "C" else (71, 67, 64, 67)
            for j, m in enumerate(melody):
                note(t + j * B / 4, 1.1, _midi(m - 12), "string", 0.10, 0.14, 1.0)
            for j in range(8):
                if rnd.random() < 0.5:
                    note(t + j * B / 8, 0.25, _midi(tri[j % 3] + 24), "sine", 0.03, 0.01, 0.12)
            kick(t, 0.22)

    def map2(bars, B, note, noise_hit, kick, buf, N):
        """호숫가 — 잔잔한 패드와 느린 음, 물결 소리와 물방울."""
        prog = ["C", "Am", "F", "G"] * (bars // 4)
        rnd = random.Random(44)
        for b, ch in enumerate(prog):
            t = b * B
            for m in TRIADS[ch]:
                f = _midi(m - 12)
                note(t, B + 0.8, f, "sine", 0.07, 0.5, 1.2)
                note(t, B + 0.8, f * 1.004, "sine", 0.05, 0.5, 1.2)
            for j in range(4):
                note(t + j * B / 4, 1.0, _midi(TRIADS[ch][j % 3] + 12), "sine", 0.09, 0.02, 0.8)
        t = 0.0
        while t < bars * B:
            note(t, 0.09, 1200 + rnd.uniform(0, 800), "sine", 0.05, 0.005, 0.03)
            t += 0.5 + rnd.uniform(0.0, 0.9)
        lp = 0.0
        rnd2 = random.Random(45)
        for i in range(N):
            lp += 0.10 * (rnd2.uniform(-1, 1) - lp)
            swell = 0.5 + 0.5 * math.sin(2 * math.pi * i / sr / 7.5)
            buf[i] += lp * swell * 0.22

    def map3(bars, B, note, noise_hit, kick, buf, N):
        """야간 축제 — 밤 분위기의 어두운 파티. 단조 화음, 낮은 브라스, 느린 박수와 탬버린."""
        prog = ["Am", "F", "Dm", "E"] * (bars // 4)
        e = B / 8
        pattern = (0, 2, 1, 2, 0, 1, 2, 1)
        for b, ch in enumerate(prog):
            t = b * B
            tri = TRIADS[ch]
            root = ROOTS[ch]
            note(t, 0.3, _midi(root), "square", 0.16, 0.005, 0.14)
            note(t + 4 * e, 0.3, _midi(root), "square", 0.16, 0.005, 0.14)
            note(t + 2 * e, 0.2, _midi(root + 7), "saw", 0.09, 0.005, 0.10)
            note(t + 6 * e, 0.2, _midi(root + 7), "saw", 0.09, 0.005, 0.10)
            for i in range(8):
                note(t + i * e, e * 1.2, _midi(tri[pattern[i]] - 12), "saw", 0.08, 0.02, 0.22)
                noise_hit(t + i * e, 0.02, 0.03, 0.008, b * 8 + i + 100)
            for beat in (2, 6):
                noise_hit(t + beat * e, 0.05, 0.10, 0.02, b * 8 + beat + 200)
            kick(t, 0.35)

    bars = 16
    save("bgm_map1.wav", render(bars, 60 / 96 * 4, map1))
    save("bgm_map2.wav", render(bars, 60 / 84 * 4, map2))
    save("bgm_map3.wav", render(bars, 60 / 116 * 4, map3))
    mix_laugh_into_bgm3()


def mix_laugh_into_bgm3(every=4.0, gain=0.6):
    """3번 맵 BGM 한 바퀴를 처음(0초)부터 4초 간격으로 웃음 효과음을 섞는다.

    웃음 효과음은 '웃음소리 효과음 1탄.mp3'의 1분 38초~1분 41초 구간을 잘라 만든 sfx_laugh.wav이다.
    """
    import array
    import wave

    def read(path):
        w = wave.open(path, "rb")
        data = array.array("h", w.readframes(w.getnframes()))
        w.close()
        return data

    bgm_path = os.path.join(OUT, "bgm_map3.wav")
    bgm = read(bgm_path)
    laugh = read(os.path.join(OUT, "sfx_laugh.wav"))
    for k in range(int(len(bgm) / 22050 / every)):
        s = int(k * every * 22050)
        for i, v in enumerate(laugh):
            if s + i < len(bgm):
                bgm[s + i] = max(-32768, min(32767, int(bgm[s + i] + v * gain)))
    w = wave.open(bgm_path, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(22050)
    w.writeframes(bgm.tobytes())
    w.close()
    print("bgm_map3 + laugh mixed every", every, "s")


if __name__ == "__main__":
    A.build_all()
    build_all()
    write_sfx()
    write_rustle()
    write_fish_jump()
    write_mumble()
    write_pickup()
    write_tiptoe()
    write_bgm()
