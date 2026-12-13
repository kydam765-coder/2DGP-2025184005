# -*- coding: utf-8 -*-
"""엔딩 영상.

    python make_ending.py

구성 (18초):
    1) 어두운 3번 맵(푸드트럭·사람들)을 배경으로 피코가 옆모습으로 서 있다. 피코에게 줌인.
    2) 피코가 고개를 들면 시선을 따라 화면이 위로 올라가고, 축제 장면은 아래로 빠진다.
    3) 밤하늘에 폭죽만 5초 동안 터진다.
    4) 장면이 어두워졌다가 숲속 동굴 장면으로 바뀐다. 피코(뒷모습)가 땅을 밟고 동굴로 들어간다.

프레임(960x540 JPEG)과 소리(WAV)를 assets/ending 에 만든다.
"""
import math
import os
import random
import struct
import wave

from PIL import Image, ImageDraw, ImageFilter

from make_opening import ASSETS, W, H, make_outside

FPS = 24
DUR = 18.0
SR = 22050
OUT_DIR = os.path.join(ASSETS, "ending")

# --- 타임라인 (초)
ZOOM_START, ZOOM_END = 0.8, 3.0      # 피코에게 줌인 (옆모습 크게)
TILT_START, TILT_END = 3.0, 4.8      # 시선을 따라 하늘로 (축제 장면이 아래로 빠진다)
BURST_START = 4.8                    # 이후 폭죽만 보인다 (약 5초)
CUT_START, CUT_END = 10.0, 10.8      # 어둠으로 넘어가는 장면 전환
WALK_START = 11.4                    # 동굴 쪽으로 걷기 시작
STEP_IN = 15.4                       # 동굴 문턱에 닿는 시점
FADE_START = 16.2                    # 마지막 암전

# --- 땅·동굴 좌표
STAND_GROUND = 640                   # 축제 장면에서 피코가 서 있는 땅의 윗선 (y)
GROUND_Y = 704                       # 숲 장면 앞쪽 잔디 (피코 발이 닿는 곳)
CAVE_FLOOR_Y = 690                   # 동굴 입구 문턱 (make_outside 의 어둠 아래끝 y≈694)
CAVE_INNER_Y = 662                   # 동굴 안쪽 (어둠 속으로 사라지는 지점)
CAVE_X = 640

TILT_DY = 720                        # 틸트로 축제 장면이 화면 밖으로 빠지는 거리(px)
SKY_PARALLAX = 0.4                   # 달·별은 하늘에 있어 더 느리게 움직인다

PALETTE = [(255, 214, 96), (255, 124, 112), (120, 200, 255), (170, 255, 170),
           (232, 160, 255), (255, 250, 230)]
BURSTS = [5.0, 5.6, 6.2, 6.9, 7.6, 8.3, 9.0, 9.7]   # 발사 시각 (5초 안에 몰아서 터진다)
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
GROUND_C = (23, 43, 35)
GROUND_EDGE = (44, 74, 58)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def make_bursts():
    rnd = random.Random(31)
    bursts, parts, glits = [], [], []
    for i, t0 in enumerate(BURSTS):
        b = {"t": t0, "x": rnd.uniform(200, W - 180), "y": rnd.uniform(90, 260),
             "color": PALETTE[i % len(PALETTE)], "seed": 100 + i}
        pr = random.Random(b["seed"])
        pts = []
        for i2 in range(95):
            ang = pr.uniform(0, 2 * math.pi)
            # 바깥으로 뻗는 빠른 파티클 + 안쪽에 남는 느린 파티클 → 꽉 찬 폭죽
            sp = pr.uniform(100, 190) if i2 % 10 < 6 else pr.uniform(35, 95)
            pts.append((math.cos(ang) * sp, math.sin(ang) * sp - 30, pr.uniform(0.65, 1.0)))
        gr = random.Random(b["seed"] + 500)
        gl = []
        for _ in range(16):
            ang = gr.uniform(0, 2 * math.pi)
            sp = gr.uniform(40, 120)
            gl.append((math.cos(ang) * sp, math.sin(ang) * sp - 20, gr.uniform(0, 6.28)))
        bursts.append(b)
        parts.append(pts)
        glits.append(gl)
    return bursts, parts, glits


def make_night_sky():
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=(int(lerp(11, 30, y / H)),
                                       int(lerp(16, 44, y / H)), int(lerp(40, 66, y / H))))
    return im


def make_dark_festival():
    """3번 맵 장면을 밤 톤으로 어둡게 눌러서 배경으로 쓴다."""
    img = Image.open(os.path.join(ASSETS, "bg_festival.png")).convert("RGB")
    return Image.blend(img, Image.new("RGB", (W, H), (10, 14, 36)), 0.62)


def make_forest():
    return Image.blend(make_outside().convert("RGB"), Image.new("RGB", (W, H), (12, 18, 46)), 0.55)


def draw_stars(d, t, stars, dy, zf1):
    cx, cy = W / 2, H / 2
    for x, y, ph in stars:
        sx = cx + (x - cx) * zf1
        base_y = cy + (y - cy) * zf1 + dy
        tw = 0.55 + 0.45 * math.sin(t * 1.6 + ph)
        r = 1.5 * tw
        c = int(210 * tw)
        for yy in (base_y, base_y - H, base_y + H):
            if yy < -8 or yy > H + 8:
                continue
            d.ellipse([sx - r, yy - r, sx + r, yy + r], fill=(c, c, int(c * 0.92), 255))


def draw_moon(d, dy, zf1):
    cx, cy = W / 2, H / 2
    mx = cx + (1080 - cx) * zf1
    my = cy + (120 - cy) * zf1 + dy
    r = 46 * zf1
    for k in range(4, 0, -1):
        g = r + k * 15 * zf1
        d.ellipse([mx - g, my - g, mx + g, my + g], fill=(255, 240, 200, 8 + 7 * (5 - k)))
    d.ellipse([mx - r, my - r, mx + r, my + r], fill=(246, 236, 208, 255))
    d.ellipse([mx - r * 0.48, my - r * 0.35, mx - r * 0.17, my - r * 0.07],
              fill=(224, 212, 184, 255))
    d.ellipse([mx + r * 0.17, my + r * 0.17, mx + r * 0.52, my + r * 0.48],
              fill=(224, 212, 184, 255))


def draw_fireworks(d, t, bursts, parts, glits):
    """발사 → 백열 폭발 → 색 파티클 → 흰 반짝임 잔광."""
    for b, pts, gl in zip(bursts, parts, glits):
        tl = t - b["t"]
        if tl < 0:
            continue
        col = b["color"]
        if tl < LAUNCH:
            p = tl / LAUNCH
            for k in range(8):
                q = max(0.0, p - k * 0.045)
                yy = H - (H - b["y"]) * q
                r = 4.2 - k * 0.45
                if r <= 0:
                    continue
                c = tuple(int(lerp(col[j], 255, max(0.0, 0.8 - k * 0.11))) for j in range(3))
                d.ellipse([b["x"] - r, yy - r, b["x"] + r, yy + r], fill=c + (250 - 34 * k,))
            continue
        tb = tl - LAUNCH
        if tb < 0.35:
            u = tb / 0.35
            gr = 80 * (1 - u) + 16
            c = tuple(int(lerp(255, col[j], u)) for j in range(3))
            d.ellipse([b["x"] - gr, b["y"] - gr, b["x"] + gr, b["y"] + gr],
                      fill=c + (int(245 * (1 - u) ** 1.15),))
        gtl = tb - 0.15
        if 0 <= gtl <= LIFE + 0.3:
            fall = 0.5 * GRAVITY * 1.3 * gtl * gtl
            ga = max(0.0, 1 - gtl / (LIFE + 0.3)) ** 1.6
            for vx, vy, ph in gl:
                px = b["x"] + vx * gtl
                py = b["y"] + vy * gtl + fall
                tw = 0.5 + 0.5 * math.sin(t * 9 + ph)
                a = int(235 * tw * ga)
                if a <= 18:
                    continue
                r = 1.6 + 1.4 * tw
                d.ellipse([px - r, py - r, px + r, py + r], fill=(255, 252, 235, a))
        if tb > LIFE:
            continue
        fade = 1 - tb / LIFE
        hot = max(0.0, 1 - tb / 0.5)
        c = tuple(int(lerp(col[j], 255, hot * 0.95)) for j in range(3))
        base_a = 255 * fade ** 2.0
        if base_a < 32:
            continue
        rad = 4.2 * fade + 1.5 + 2.2 * hot
        for vx, vy, af in pts:
            px = b["x"] + vx * tb
            py = b["y"] + vy * tb + 0.5 * GRAVITY * tb * tb
            a = int(base_a * af)
            if a < 32:
                continue
            d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=c + (a,))


def draw_ground(d, top):
    """피코가 서 있는 땅. top 은 땅의 윗선 — 피코의 발은 이 선에 맞춰진다."""
    if top >= H:
        return
    d.rectangle([0, top, W, H], fill=GROUND_C)
    d.rectangle([0, top, W, top + 3], fill=GROUND_EDGE)


def pico_side(scale, lift, blink=False):
    """옆모습 피코(오른쪽 방향). lift(0~1) 만큼 고개를 뒤로 젖혀 하늘을 본다."""
    im = Image.new("RGBA", (int(72 * scale), int(88 * scale)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = scale
    lift = clamp(lift)

    def R(box, rad, fill):
        d.rounded_rectangle([c * s for c in box], rad * s, fill=fill)

    def E(box, fill):
        d.ellipse([c * s for c in box], fill=fill)

    R((26, 60, 34, 78), 3, FUR)
    R((38, 60, 46, 76), 3, FUR)
    R((22, 74, 36, 84), 3.5, SHOE)
    R((36, 72, 50, 82), 3.5, SHOE)
    R((18, 34, 52, 64), 12, JACKET)
    R((22, 38, 48, 60), 9, JACKET_L)
    R((10, 36, 24, 60), 6, JACKET_D)
    R((13, 42, 21, 54), 3, JACKET)
    R((15, 46, 19, 50), 1.5, BUCKLE)
    E((40, 44, 54, 58), JACKET)
    E((42, 52, 52, 62), FUR)

    hx = 44
    hy = 28 - 5 * lift
    snout_up = 9 * lift
    R((hx - 12, hy + 6, hx + 4, 40), 5, FUR)
    E((hx - 15, hy - 12, hx + 13, hy + 15), FUR)
    E((hx + 4, hy - snout_up - 3, hx + 20, hy + 9 - snout_up), FUR_L)
    E((hx + 15, hy - snout_up + 1, hx + 20, hy - snout_up + 5), FUR_D)
    ey = hy - 4 - snout_up * 0.6
    if blink:
        R((hx + 6, ey + 1, hx + 10, ey + 2), 0.5, (30, 22, 18))
    else:
        E((hx + 6, ey, hx + 10, ey + 3), (30, 22, 18))
    E((hx - 10, hy - 15, hx, hy - 5), FUR)
    E((hx - 7, hy - 13, hx - 2, hy - 8), FUR_D)
    d.pieslice([(hx - 15) * s, (hy - 17 - snout_up * 0.5) * s, (hx + 13) * s, (hy + 13) * s],
               120, 340, fill=HAT)
    R((hx - 14, hy - 6 - snout_up * 0.4, hx + 8, hy - 1 - snout_up * 0.4), 2.5, HAT_D)
    px_, py_ = hx - 11, hy - 16 - snout_up * 0.5
    E((px_, py_, px_ + 9, py_ + 9), (250, 246, 236))

    return im.filter(ImageFilter.SMOOTH)


def paste(frame, im, cx, feet_y, alpha=1.0):
    if alpha < 1.0:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    frame.alpha_composite(im, (int(cx - im.width / 2), int(feet_y - im.height)))


def render_stand(t, sky, stars, festival, bursts, parts, glits):
    """축제 장면(어둡게) → 줌인 → 고개 들기 → 시선 따라 틸트 → 폭죽만."""
    zf = 0.0 if t <= ZOOM_START else ease((t - ZOOM_START) / (ZOOM_END - ZOOM_START))
    if t <= TILT_START:
        tk = 0.0
    else:
        tk = ease((t - TILT_START) / (TILT_END - TILT_START))
    dy = TILT_DY * tk
    zf1 = 1 + 0.07 * zf

    frame = sky.copy().convert("RGBA")
    d = ImageDraw.Draw(frame)
    draw_stars(d, t, stars, dy * SKY_PARALLAX, zf1)
    draw_moon(d, dy * SKY_PARALLAX, zf1)

    fest = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fest.paste(festival, (0, int(dy)))
    frame.alpha_composite(fest)

    ground_top = STAND_GROUND + dy
    draw_ground(ImageDraw.Draw(frame), ground_top)

    alpha = 1.0 - ease((dy - 360) / 200.0)
    if alpha > 0.01:
        zoom = 2.6 + 2.0 * zf
        lift = ease((t - 1.2) / 3.0)
        blink = ((t + 1.1) % 2.9) < 0.13
        sprite = pico_side(zoom, lift, blink)
        # 스프라이트의 신발 아래쪽 여백(4px·배율)을 빼서 신발 밑창이 땅 윗선에 닿게 한다
        feet_y = ground_top + 4 * zoom
        paste(frame, sprite, W * 0.40, feet_y, alpha)

    fw = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t >= BURST_START:
        draw_fireworks(ImageDraw.Draw(fw), t, bursts, parts, glits)
    frame.alpha_composite(fw)
    return frame.convert("RGB")


def render_forest(t, forest, back_frames, back_bbox):
    """숲 동굴 — 피코(뒷모습)가 잔디를 밟고 동굴로 걸어 들어간다."""
    base = forest.copy().convert("RGBA")
    if t < WALK_START:
        cx, feet, sc, alpha, fi = 300.0, float(GROUND_Y), 3.0, 1.0, 0
    elif t < STEP_IN:
        k = ease((t - WALK_START) / (STEP_IN - WALK_START))
        cx = lerp(300, CAVE_X, k)
        feet = lerp(GROUND_Y, CAVE_FLOOR_Y, k)
        sc = lerp(3.0, 2.0, k)
        alpha = 1.0
        fi = int((t - WALK_START) / 0.12) % 2
    else:
        q = ease((t - STEP_IN) / 0.8)
        cx = float(CAVE_X)
        feet = lerp(CAVE_FLOOR_Y, CAVE_INNER_Y, q)
        sc = lerp(2.0, 1.85, q)
        alpha = 1.0 - q
        fi = int((t - WALK_START) / 0.12) % 2
    sp = back_frames[fi]
    w, h = int(sp.width * sc), int(sp.height * sc)
    r = sp.resize((w, h), Image.NEAREST)
    if alpha < 1.0:
        r.putalpha(r.getchannel("A").point(lambda v: int(v * alpha)))
    top = int(feet - back_bbox[3] * sc)
    base.alpha_composite(r, (int(cx - w / 2), top))
    rgb = base.convert("RGB")
    fade_in = ease((t - CUT_END) / 0.8)
    rgb = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), rgb, fade_in)
    if t >= FADE_START:
        rgb = Image.blend(rgb, Image.new("RGB", (W, H), (0, 0, 0)),
                          ease((t - FADE_START) / (DUR - FADE_START)))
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
    festival = make_dark_festival()
    forest = make_forest()
    rnd = random.Random(5)
    stars = [(rnd.uniform(0, W), rnd.uniform(-40, 660), rnd.uniform(0, 6.28))
             for _ in range(110)]
    bursts, parts, glits = make_bursts()
    back_frames = [Image.open(os.path.join(ASSETS, name)).convert("RGBA")
                   for name in ("pico_up_0.png", "pico_up_1.png")]
    bbs = [f.getbbox() for f in back_frames]
    back_bbox = (min(b[0] for b in bbs), min(b[1] for b in bbs),
                 max(b[2] for b in bbs), max(b[3] for b in bbs))
    black = Image.new("RGB", (W, H), (0, 0, 0))
    total = int(DUR * FPS)
    for i in range(total):
        t = i / FPS
        if t < CUT_START:
            frame = render_stand(t, sky, stars, festival, bursts, parts, glits)
        elif t < CUT_END:
            stand = render_stand(t, sky, stars, festival, bursts, parts, glits)
            frame = Image.blend(stand, black, ease((t - CUT_START) / (CUT_END - CUT_START)))
        else:
            frame = render_forest(t, forest, back_frames, back_bbox)
        frame.resize((960, 540), Image.LANCZOS).save(
            os.path.join(OUT_DIR, "f%05d.jpg" % i), quality=85)
    make_audio(os.path.join(OUT_DIR, "ending_audio.wav"), bursts)
    print("ending frames:", total)


if __name__ == "__main__":
    main()
