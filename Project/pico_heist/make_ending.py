# -*- coding: utf-8 -*-
"""엔딩 영상.

    python make_ending.py

구성 (자연스럽게 이어지는 4단계):
    1) 밤하늘을 배경으로 피코가 옆으로 서 있다 (축제는 나오지 않는다).
    2) 피코가 하늘을 올려다보며 카메라가 피코에게 줌인 → 옆모습이 크게 보인다.
    3) 고개를 더 들어 시선이 하늘로 올라가면, 화면도 함께 올라가 피코는 아래로 빠지고
       밤하늘의 불꽃놀이만 터진다.
    4) 숲속 동굴 장면으로 넘어가, 발이 땅에 닿은 채 피코가 동굴로 걸어 들어간다.

프레임(960x540 JPEG)과 소리(WAV)를 assets/ending 에 만든다.
"""
import math
import os
import random
import struct
import wave

from PIL import Image, ImageDraw, ImageFilter

from make_opening import (ASSETS, W, H, load_sheet_frames, make_outside, smooth)


def lerp(a, b, t):
    return a + (b - a) * t

FPS = 24
DUR = 18.0
SR = 22050
OUT_DIR = os.path.join(ASSETS, "ending")

# --- 밤하늘 스탠드 구간 타임라인
ZOOM_START, ZOOM_END = 2.6, 5.2       # 피코에게 줌인 (옆모습 크게)
PAN_START, PAN_END = 5.2, 8.2         # 시선을 따라 하늘로 (피코·땅이 아래로 빠짐)
SKY_TO_FOREST = 13.0                  # 숲 동굴 장면으로 넘어가는 시점
WALK_START = 13.6                     # 동굴 향해 걷기 시작

# --- 숲 동굴의 땅·입구 좌표 (make_rock 의 지면 y≈696~720, 아치 중심 x≈640)
GROUND_Y = 704                        # 피코 발이 닿는 앞쪽 땅
CAVE_FLOOR_Y = 690                    # 동굴 안쪽으로 들어갈수록 살짝 높아지는 바닥
CAVE_X = 640

PALETTE = [(255, 214, 96), (255, 124, 112), (120, 200, 255), (170, 255, 170),
           (232, 160, 255), (255, 250, 230)]
BURSTS = [5.4, 6.1, 6.9, 7.7, 8.6, 9.5, 10.4, 11.2, 12.0]
LAUNCH = 0.7
LIFE = 1.9
GRAVITY = 90.0

FUR = (110, 78, 56)
FUR_D = (87, 60, 43)
FUR_L = (138, 100, 72)
JACKET = (47, 93, 70)
JACKET_L = (62, 114, 86)
JACKET_D = (35, 70, 54)
HAT = (233, 166, 63)
HAT_D = (185, 124, 34)
SHOE = (33, 46, 38)
BUCKLE = (214, 150, 60)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def make_bursts():
    rnd = random.Random(31)
    out, parts = [], []
    for i, t0 in enumerate(BURSTS):
        b = {"t": t0, "x": rnd.uniform(220, W - 200), "y": rnd.uniform(80, 250),
             "color": PALETTE[i % len(PALETTE)], "seed": 100 + i}
        pr = random.Random(b["seed"])
        pts = []
        for _ in range(95):
            ang = pr.uniform(0, 2 * math.pi)
            sp = pr.uniform(110, 250)
            pts.append((math.cos(ang) * sp, math.sin(ang) * sp - 40))
        out.append(b)
        parts.append(pts)
    return out, parts


def make_night_sky():
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=(int(lerp(11, 30, y / H)),
                                       int(lerp(16, 44, y / H)), int(lerp(40, 66, y / H))))
    return im


def make_forest():
    return Image.blend(make_outside().convert("RGB"), Image.new("RGB", (W, H), (12, 18, 46)), 0.55)


def draw_stars(d, t, stars):
    for x, y, ph in stars:
        tw = 0.55 + 0.45 * math.sin(t * 1.6 + ph)
        r = 1.5 * tw
        c = int(210 * tw)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(c, c, int(c * 0.92), 255))


def draw_moon(d):
    cx, cy, r = 1080, 120, 46
    for k in range(4, 0, -1):
        g = r + k * 15
        d.ellipse([cx - g, cy - g, cx + g, cy + g], fill=(255, 240, 200, 8 + 7 * (5 - k)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(246, 236, 208, 255))
    d.ellipse([cx - 22, cy - 16, cx - 8, cy - 3], fill=(224, 212, 184, 255))
    d.ellipse([cx + 8, cy + 8, cx + 24, cy + 22], fill=(224, 212, 184, 255))


def draw_fireworks(d, t, bursts, parts):
    for b, pts in zip(bursts, parts):
        tl = t - b["t"]
        if tl < 0:
            continue
        col = b["color"]
        if tl < LAUNCH:
            p = tl / LAUNCH
            for k in range(7):
                q = max(0.0, p - k * 0.05)
                yy = H - (H - b["y"]) * q
                d.ellipse([b["x"] - 2, yy - 2, b["x"] + 2, yy + 2], fill=(255, 240, 200, 210 - 28 * k))
            continue
        tb = tl - LAUNCH
        if tb < 0.28:
            g = int(120 * (1 - tb / 0.28))
            gr = 74 * (1 - tb / 0.28) + 12
            d.ellipse([b["x"] - gr, b["y"] - gr, b["x"] + gr, b["y"] + gr], fill=col + (g,))
        if tb > LIFE:
            continue
        fade = (1 - tb / LIFE)
        for vx, vy in pts:
            px = b["x"] + vx * tb
            py = b["y"] + vy * tb + 0.5 * GRAVITY * tb * tb
            a = int(255 * fade ** 1.6)
            rad = 5.0 * fade + 1.4
            d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=col + (a,))


def ground_and_hills(d, off):
    """피코가 서 있는 낮은 언덕/땅. off(px) 만큼 아래로 밀려 카메라가 위로 올라간 효과를 낸다."""
    y0 = H - 150 + off
    d.rectangle([0, y0 + 40, W, y0 + 520], fill=(22, 40, 34))
    d.ellipse([-200, y0 - 30, 700, y0 + 160], fill=(26, 48, 38))
    d.ellipse([620, y0 - 10, 1500, y0 + 150], fill=(20, 40, 32))
    d.rectangle([0, y0 + 40, W, y0 + 46], fill=(38, 66, 46))


def pico_side(scale, lift):
    """옆모습 피코(오른쪽 방향). lift(0~1) 만큼 고개를 뒤로 젖혀 하늘을 본다."""
    im = Image.new("RGBA", (int(72 * scale), int(88 * scale)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = scale
    lift = clamp(lift)

    def R(box, rad, fill):
        d.rounded_rectangle([c * s for c in box], rad * s, fill=fill)

    def E(box, fill):
        d.ellipse([c * s for c in box], fill=fill)

    # 다리·발
    R((26, 60, 34, 78), 3, FUR)
    R((38, 60, 46, 76), 3, FUR)
    R((22, 74, 36, 84), 3.5, SHOE)
    R((36, 72, 50, 82), 3.5, SHOE)
    # 몸통
    R((18, 34, 52, 64), 12, JACKET)
    R((22, 38, 48, 60), 9, JACKET_L)
    # 배낭 (등 = 왼쪽)
    R((10, 36, 24, 60), 6, JACKET_D)
    R((13, 42, 21, 54), 3, JACKET)
    R((15, 46, 19, 50), 1.5, BUCKLE)
    # 팔·손
    E((40, 44, 54, 58), JACKET)
    E((42, 52, 52, 62), FUR)

    # 머리 그룹 — 고개를 들수록 위로, 뒤로 젖혀진다
    hx = 44
    hy = 28 - 5 * lift
    snout_up = 9 * lift
    # 목
    R((hx - 12, hy + 6, hx + 4, 40), 5, FUR)
    # 얼굴 (뒤통수-코)
    E((hx - 15, hy - 12, hx + 13, hy + 15), FUR)
    E((hx + 4, hy - snout_up - 3, hx + 20, hy + 9 - snout_up), FUR_L)   # 코주둥이 (위로)
    E((hx + 15, hy - snout_up + 1, hx + 20, hy - snout_up + 5), FUR_D)  # 코끝
    E((hx + 6, hy - 4 - snout_up * 0.6, hx + 10, hy - 1 - snout_up * 0.6), (30, 22, 18))  # 눈
    # 귀
    E((hx - 10, hy - 15, hx, hy - 5), FUR)
    E((hx - 7, hy - 13, hx - 2, hy - 8), FUR_D)
    # 비니 — 젖혀질수록 정수리(뒤)가 드러난다
    d.pieslice([(hx - 15) * s, (hy - 17 - snout_up * 0.5) * s, (hx + 13) * s, (hy + 13) * s],
               120, 340, fill=HAT)
    R((hx - 14, hy - 6 - snout_up * 0.4, hx + 8, hy - 1 - snout_up * 0.4), 2.5, HAT_D)
    px_, py_ = hx - 11, hy - 16 - snout_up * 0.5
    E((px_, py_, px_ + 9, py_ + 9), (250, 246, 236))

    im = im.filter(ImageFilter.SMOOTH)
    return im


def paste(frame, im, cx, feet_y):
    frame.alpha_composite(im, (int(cx - im.width / 2), int(feet_y - im.height)))


def render_stand(t, sky, stars, bursts, parts):
    frame = sky.copy().convert("RGBA")
    d = ImageDraw.Draw(frame)
    draw_stars(d, t, stars)
    draw_moon(d)

    zoom = 2.6 + 2.4 * smooth((t - ZOOM_START) / (ZOOM_END - ZOOM_START)) if t > ZOOM_START else 2.6
    lift = smooth((t - 1.4) / 3.0)
    # 줌인 + 상 pan: 줌이 끝나면 시선을 따라 배경과 피코를 아래로 밀어낸다.
    pan = smooth((t - PAN_START) / (PAN_END - PAN_START))
    off = int(pan * 780)

    ground_and_hills(d, off)
    fx = W * 0.40 - pan * (W * 0.14)
    fy = (H - 150 + off) + 92
    sprite = pico_side(zoom, lift)
    paste(frame, sprite, fx, fy)

    fw = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_fireworks(ImageDraw.Draw(fw), t, bursts, parts)
    frame.alpha_composite(fw)
    return frame.convert("RGB")


def render_forest(t, forest, walk, bursts, parts, sky):
    a = smooth((t - SKY_TO_FOREST) / 0.9)
    base = forest.copy().convert("RGBA")
    if t >= WALK_START:
        k = smooth((t - WALK_START) / (DUR - WALK_START - 1.0))
        cx = lerp(300, CAVE_X, k)
        feet = lerp(GROUND_Y, CAVE_FLOOR_Y, k)
        scale = lerp(3.1, 1.8, k)
        im = walk[int((t - WALK_START) / 0.12) % len(walk)].resize(
            (int(64 * scale), int(80 * scale)), Image.NEAREST)
        paste(base, im, cx, feet)
    rgb = base.convert("RGB")
    if a < 1.0:
        rgb = Image.blend(sky, rgb, a)
    if t >= DUR - 1.6:
        rgb = Image.blend(rgb, Image.new("RGB", (W, H), (0, 0, 0)),
                          smooth((t - (DUR - 1.6)) / 1.6))
    return rgb


def make_audio(path, bursts):
    n = int(DUR * SR)
    track = [0.0] * n
    rnd = random.Random(77)
    for b in bursts:
        ls = int(b["t"] * SR)
        for i in range(int(LAUNCH * SR)):
            if ls + i >= n:
                break
            tt = i / SR
            f = 780 + 1300 * (tt / LAUNCH)
            track[ls + i] += math.sin(2 * math.pi * f * tt) * 0.12 * (1 - tt / LAUNCH)
        bs = int((b["t"] + LAUNCH) * SR)
        lp = 0.0
        for i in range(int(1.7 * SR)):
            if bs + i >= n:
                break
            lp += 0.05 * (rnd.uniform(-1, 1) - lp)
            track[bs + i] += lp * math.exp(-(i / SR) / 0.45) * 0.95
        for _ in range(26):
            at = bs + rnd.randint(int(0.05 * SR), int(1.3 * SR))
            if at < n:
                track[at] += rnd.uniform(-0.22, 0.22)
    peak = max(1e-9, max(abs(v) for v in track))
    data = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, v / peak * 0.8)) * 32767)) for v in track)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    w = wave.open(path, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(data)
    w.close()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    sky = make_night_sky()
    forest = make_forest()
    rnd = random.Random(5)
    stars = [(rnd.uniform(0, W), rnd.uniform(0, 340), rnd.uniform(0, 6.28)) for _ in range(95)]
    bursts, parts = make_bursts()
    walk = load_sheet_frames(os.path.join(ASSETS, "walk_sheet.png"))
    total = int(DUR * FPS)
    for i in range(total):
        t = i / FPS
        if t < SKY_TO_FOREST:
            frame = render_stand(t, sky, stars, bursts, parts)
        else:
            frame = render_forest(t, forest, walk, bursts, parts, render_stand(SKY_TO_FOREST, sky, stars, bursts, parts))
        frame.resize((960, 540), Image.LANCZOS).save(os.path.join(OUT_DIR, "f%05d.jpg" % i), quality=85)
    make_audio(os.path.join(OUT_DIR, "ending_audio.wav"), bursts)
    print("ending frames:", total)


if __name__ == "__main__":
    main()
