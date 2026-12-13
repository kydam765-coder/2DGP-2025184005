# -*- coding: utf-8 -*-
"""엔딩 영상.

    1) 피코의 뒷모습 — 3번 맵(축제)을 등지고 서 있다. 맵은 양옆(푸드트럭, 사람들)만 살짝 보인다.
    2) 피코가 고개를 들면 시선을 따라 화면이 올라가고, 축제 장면은 아래로 내려가 사라진다.
    3) 이후에는 밤하늘과 폭죽만 보인다.
    4) 숲속 동굴 쪽으로 피코가 걸어 들어간다.

    python make_ending.py

프레임(960x540 JPEG)과 소리(WAV)를 assets/ending 에 만든다.
"""
import math
import os
import random
import struct
import wave

from PIL import Image, ImageChops, ImageDraw

from make_opening import (ARCH, ASSETS, WALK_SHEET, W, H, load_sheet_frames, make_outside,
                          smooth)

FPS = 24
DUR = 18.0
SR = 22050
OUT_DIR = os.path.join(ASSETS, "ending")
CAVE = (ARCH[0], ARCH[1] - 40)
PALETTE = [(255, 214, 96), (255, 124, 112), (120, 200, 255), (170, 255, 170),
           (232, 160, 255), (255, 250, 230)]
BURSTS = [3.0, 3.8, 4.7, 5.6, 6.5, 7.4, 8.3, 9.2, 10.1, 11.0]
TILT_START, TILT_END = 1.5, 4.5     # 고개를 들어 시선이 하늘로 올라가는 시간
PICO_X = 460                       # 피코는 화면 가운데가 아니라 왼쪽 앞에 서 있다
WALK_START = 13.0                  # 숲 장면으로 바뀐 뒤 동굴 쪽으로 걷기 시작
SKY_FADE_END = 13.0
LAUNCH = 0.7
LIFE = 1.8
GRAVITY = 90.0


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def make_burst_list():
    rnd = random.Random(31)
    return [{"t": t0, "x": rnd.uniform(150, W - 150), "y": rnd.uniform(90, 260),
             "color": PALETTE[i % len(PALETTE)], "seed": 100 + i}
            for i, t0 in enumerate(BURSTS)]


def make_particles(bursts):
    out = []
    for b in bursts:
        rnd = random.Random(b["seed"])
        pts = []
        for _ in range(90):
            ang = rnd.uniform(0, 2 * math.pi)
            sp = rnd.uniform(120, 260)
            pts.append((math.cos(ang) * sp, math.sin(ang) * sp))
        out.append(pts)
    return out


def make_sky():
    """밤하늘 — 위쪽은 짙은 남색, 아래쪽은 옅은 청록."""
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=(
            int(lerp(10, 26, y / H)), int(lerp(14, 42, y / H)), int(lerp(36, 62, y / H))))
    return im


def make_festival_layer():
    """3번 맵 장면 — 피코 뒤에 펼쳐진 축제 (푸드트럭, 사람들). 윗부분만 부드럽게 사라진다."""
    fest = Image.open(os.path.join(ASSETS, "bg_festival.png")).convert("RGBA")
    side = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(side)
    for x in range(W):
        sd.line([(x, 0), (x, H)], fill=int(255 * clamp((abs(x - W / 2) - 320) / 100.0)))
    top = Image.new("L", (W, H), 0)
    td = ImageDraw.Draw(top)
    for y in range(H):
        td.line([(0, y), (W, y)], fill=int(255 * clamp(y / 300.0)))
    fest.putalpha(ImageChops.multiply(fest.getchannel("A"), ImageChops.multiply(side, top)))
    return fest


def draw_stars(d, t, stars):
    for x, y, ph in stars:
        tw = 0.6 + 0.4 * math.sin(t * 2.0 + ph)
        r = 1.6 * tw
        c = int(200 * tw)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(c, c, int(c * 0.9), 255))


def draw_moon(layer):
    cx, cy, r = 1120, 110, 46
    d = ImageDraw.Draw(layer)
    for k in range(4, 0, -1):
        g = r + k * 16
        d.ellipse([cx - g, cy - g, cx + g, cy + g], fill=(255, 240, 200, 10 + 8 * (5 - k)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(246, 236, 208, 255))
    d.ellipse([cx - 22, cy - 18, cx - 8, cy - 4], fill=(224, 212, 184, 255))
    d.ellipse([cx + 6, cy + 6, cx + 24, cy + 22], fill=(224, 212, 184, 255))


def draw_fireworks(layer, t, bursts, particles):
    d = ImageDraw.Draw(layer)
    for b, pts in zip(bursts, particles):
        tl = t - b["t"]
        if tl < 0:
            continue
        r, g, bl = b["color"]
        if tl < LAUNCH:
            p = tl / LAUNCH
            x = b["x"]
            for k in range(6):
                q = max(0.0, p - k * 0.05)
                yy = H - (H - b["y"]) * q
                d.ellipse([x - 2, yy - 2, x + 2, yy + 2], fill=(255, 240, 200, 200 - 30 * k))
            continue
        tb = tl - LAUNCH
        if tb < 0.3:
            glow = int(110 * (1 - tb / 0.3))
            gr = 70 * (1 - tb / 0.3) + 10
            d.ellipse([b["x"] - gr, b["y"] - gr, b["x"] + gr, b["y"] + gr], fill=(r, g, bl, glow))
        for vx, vy in pts:
            if tb > LIFE:
                break
            px = b["x"] + vx * tb
            py = b["y"] + vy * tb + 0.5 * GRAVITY * tb * tb
            a = int(255 * (1 - tb / LIFE) ** 1.5)
            rad = 4.6 * (1 - 0.4 * tb / LIFE) + 1.6
            d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(r, g, bl, a))


def paste_sprite(frame, sprite, cx, feet_y, scale=1.0):
    w, h = int(sprite.width * scale), int(sprite.height * scale)
    im = sprite.resize((w, h), Image.NEAREST)
    frame.alpha_composite(im, (int(cx - w / 2), int(feet_y - h)))


FUR = (110, 78, 56)
FUR_D = (87, 60, 43)
FUR_L = (138, 100, 72)
JACKET = (47, 93, 70)
JACKET_L = (62, 114, 86)
JACKET_D = (35, 70, 54)
HAT = (233, 166, 63)
HAT_D = (185, 124, 34)
SHOE = (35, 48, 40)
BUCKLE = (214, 150, 60)


def pico_back(scale, lift):
    """피코 뒷모습을 도형으로 그린다. lift(0~1) 만큼 고개를 뒤로 젖혀 하늘을 본다.

    게임 스프라이트(pico_up) 색과 proportions 를 그대로 쓴다.
    """
    im = Image.new("RGBA", (int(64 * scale), int(80 * scale)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = scale

    def R(box, rad, fill, outline=None, width=0):
        d.rounded_rectangle([c * s for c in box], rad * s, fill=fill, outline=outline,
                            width=width * s if width else 0)

    def E(box, fill, outline=None, width=0):
        d.ellipse([c * s for c in box], fill=fill, outline=outline, width=width * s if width else 0)

    lift = clamp(lift)
    head_dy = -6 * lift            # 고개를 들면 머리가 살짝 올라간다
    tilt = 3.5 * lift              # 모자 앞부분이 뒤로 젖혀지는 정도

    # ---- 다리·발
    R((24, 62, 32, 76), 3, FUR)
    R((36, 62, 44, 76), 3, FUR)
    R((21, 73, 33, 80), 3.5, SHOE)
    R((35, 73, 47, 80), 3.5, SHOE)
    # ---- 몸통 (재킷)
    R((17, 38, 47, 66), 11, JACKET)
    R((21, 42, 43, 64), 9, JACKET_L)
    d.line([(32 * s, 42 * s), (32 * s, 64 * s)], fill=JACKET_D, width=int(1.6 * s))
    # ---- 팔·손
    E((10, 42, 24, 57), JACKET)
    E((40, 42, 54, 57), JACKET)
    E((11, 51, 21, 59), FUR)
    E((43, 51, 53, 59), FUR)
    # ---- 배낭
    R((22, 44, 42, 62), 5, JACKET_D)
    R((25, 48, 39, 58), 3.5, JACKET)
    R((29, 52, 35, 57), 2, BUCKLE)

    # ---- 머리 (귀 → 얼굴 → 모자 순으로 그린다)
    hy = head_dy
    E((9, 20 + hy, 25, 38 + hy), FUR)
    E((39, 20 + hy, 55, 38 + hy), FUR)
    E((12, 24 + hy, 21, 33 + hy), FUR_D)
    E((43, 24 + hy, 52, 33 + hy), FUR_D)
    E((14, 10 + hy, 50, 46 + hy), FUR)
    E((20, 30 + hy + tilt, 44, 44 + hy + tilt), FUR_L)   # 뒷목이 드러난다
    # ---- 비니 (고개를 들수록 정수리가 더 보인다)
    d.pieslice([14 * s, (4 + hy - tilt) * s, 50 * s, (40 + hy) * s], 180, 360, fill=HAT)
    R((13, 22 + hy - tilt, 51, 30 + hy - tilt), 3.2, HAT_D)
    E((28, 2 + hy - tilt * 1.6, 38, 12 + hy - tilt * 1.6), (250, 246, 236))   # 방울
    E((30, 4 + hy - tilt * 1.6, 34, 8 + hy - tilt * 1.6), (214, 208, 190))
    return im


def render_frame(t, sky, festival, forest, stars, bursts, particles, walk):
    if t < SKY_FADE_END:
        frame = sky.copy().convert("RGBA")
        d = ImageDraw.Draw(frame)
        draw_stars(d, t, stars)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_moon(layer)
        draw_fireworks(layer, t, bursts, particles)
        frame.alpha_composite(layer)
        if t < TILT_END:
            p = smooth((t - TILT_START) / (TILT_END - TILT_START))
            # 시선이 위로 올라가면 축제 장면은 아래로 내려간다.
            fy = int(p * 760)
            if p < 1.0:
                frame.alpha_composite(festival, (0, fy))
            if p < 0.85:
                lift = smooth((t - 1.0) / 2.6)
                paste_sprite(frame, pico_back(3.5, lift), PICO_X, H - 58)
        rgb = frame.convert("RGB")
    else:
        a = smooth((t - SKY_FADE_END) / 1.0)
        forest_frame = forest.copy().convert("RGBA")
        if t >= WALK_START:
            k = smooth((t - WALK_START) / 4.0)
            cx = lerp(330, CAVE[0], k)
            feet = lerp(H - 90, CAVE[1] + 40, k)
            sc = lerp(3.0, 1.7, k)
            paste_sprite(forest_frame, walk[int(t / 0.1) % len(walk)], cx, feet, sc)
        rgb = forest_frame.convert("RGB")
        if a < 1.0:
            sky_frame = sky.copy().convert("RGBA")
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw_fireworks(layer, t, bursts, particles)
            sky_frame.alpha_composite(layer)
            rgb = Image.blend(sky_frame.convert("RGB"), rgb, a)
        if t >= DUR - 1.6:
            f = smooth((t - (DUR - 1.6)) / 1.6)
            rgb = Image.blend(rgb, Image.new("RGB", (W, H), (0, 0, 0)), f)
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
            f = 800 + 1200 * (tt / LAUNCH)
            env = 0.12 * (1 - tt / LAUNCH)
            track[ls + i] += math.sin(2 * math.pi * f * tt) * env
        bs = int((b["t"] + LAUNCH) * SR)
        lp = 0.0
        for i in range(int(1.6 * SR)):
            if bs + i >= n:
                break
            tt = i / SR
            lp += 0.05 * (rnd.uniform(-1, 1) - lp)
            track[bs + i] += lp * math.exp(-tt / 0.4) * 0.9
        for _ in range(24):
            at = bs + rnd.randint(int(0.05 * SR), int(1.2 * SR))
            if at < n:
                track[at] += rnd.uniform(-0.25, 0.25)
    peak = max(1e-9, max(abs(v) for v in track))
    data = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, v / peak * 0.8)) * 32767))
                    for v in track)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    w = wave.open(path, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(data)
    w.close()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    sky = make_sky()
    festival = make_festival_layer()
    forest = Image.blend(make_outside().convert("RGB"), Image.new("RGB", (W, H), (12, 18, 46)), 0.55)
    rnd = random.Random(5)
    stars = [(rnd.uniform(0, W), rnd.uniform(0, 330), rnd.uniform(0, 6.28)) for _ in range(90)]
    bursts = make_burst_list()
    particles = make_particles(bursts)
    walk = load_sheet_frames(WALK_SHEET)
    total = int(DUR * FPS)
    for i in range(total):
        t = i / FPS
        frame = render_frame(t, sky, festival, forest, stars, bursts, particles, walk)
        frame.resize((960, 540), Image.LANCZOS).save(os.path.join(OUT_DIR, "f%05d.jpg" % i),
                                                     quality=85)
    make_audio(os.path.join(OUT_DIR, "ending_audio.wav"), bursts)
    print("ending frames:", total)


if __name__ == "__main__":
    main()
