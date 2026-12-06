# -*- coding: utf-8 -*-
"""엔딩 영상 — 밤하늘에 불꽃놀이가 터지는 동안 피코가 올려다보다가, 숲속 동굴로 유유히 걸어 들어간다.

    python make_ending.py

프레임(960x540 JPEG)과 소리(WAV)를 assets/ending 에 만든다.
배경과 걷는 피코는 오프닝(make_opening)과 같은 그림을 쓴다.
"""
import math
import os
import random
import struct
import wave

from PIL import Image, ImageDraw, ImageFilter

from make_opening import (ARCH, ASSETS, WALK_SHEET, W, H, load_sheet_frames, make_outside,
                          smooth)


def lerp(a, b, t):
    return a + (b - a) * t

FPS = 24
DUR = 16.0
SR = 22050
OUT_DIR = os.path.join(ASSETS, "ending")
WALK_START = 6.8          # 이 시점부터 동굴 쪽으로 걷는다
CAVE = (ARCH[0], ARCH[1] - 40)
PALETTE = [(255, 214, 96), (255, 124, 112), (120, 200, 255), (170, 255, 170),
           (232, 160, 255), (255, 250, 230)]
BURSTS = [1.2, 2.2, 3.2, 4.1, 5.0, 5.9, 6.8, 7.7, 8.6, 9.5]
LAUNCH = 0.7              # 불꽃이 올라가는 시간
LIFE = 1.8                # 불꽃 입자가 사라지는 시간
GRAVITY = 90.0


def make_burst_list():
    rnd = random.Random(31)
    bursts = []
    for i, t0 in enumerate(BURSTS):
        bursts.append({
            "t": t0,
            "x": rnd.uniform(150, W - 150),
            "y": rnd.uniform(90, 260),
            "color": PALETTE[i % len(PALETTE)],
            "seed": 100 + i,
        })
    return bursts


def night_base(outside):
    tint = Image.new("RGB", (W, H), (12, 18, 46))
    return Image.blend(outside.convert("RGB"), tint, 0.55)


def draw_stars(d, t, rnd):
    for x, y, ph in rnd:
        tw = 0.6 + 0.4 * math.sin(t * 2.0 + ph)
        r = 1.6 * tw
        c = int(200 * tw)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(c, c, int(c * 0.9), 255))


def draw_moon(layer, t):
    cx, cy, r = 1120, 110, 46
    for k in range(4, 0, -1):
        g = r + k * 16
        d = ImageDraw.Draw(layer)
        d.ellipse([cx - g, cy - g, cx + g, cy + g], fill=(255, 240, 200, 10 + 8 * (5 - k)))
    d = ImageDraw.Draw(layer)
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
            y = H - (H - b["y"]) * p
            for k in range(6):
                q = max(0.0, p - k * 0.05)
                yy = H - (H - b["y"]) * q
                d.ellipse([x - 2, yy - 2, x + 2, yy + 2], fill=(255, 240, 200, 200 - 30 * k))
            continue
        tb = tl - LAUNCH
        if tb < 0.3:
            glow = int(110 * (1 - tb / 0.3))
            gr = 70 * (1 - tb / 0.3) + 10
            d.ellipse([b["x"] - gr, b["y"] - gr, b["x"] + gr, b["y"] + gr],
                      fill=(r, g, bl, glow))
        for vx, vy in pts:
            if tb > LIFE:
                break
            px = b["x"] + vx * tb
            py = b["y"] + vy * tb + 0.5 * GRAVITY * tb * tb
            a = int(255 * (1 - tb / LIFE) ** 1.5)
            rad = 4.6 * (1 - 0.4 * tb / LIFE) + 1.6
            d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(r, g, bl, a))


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


def paste_sprite(frame, sprite, cx, feet_y, scale):
    w, h = int(sprite.width * scale), int(sprite.height * scale)
    im = sprite.resize((w, h), Image.NEAREST)
    frame.alpha_composite(im, (int(cx - w / 2), int(feet_y - h)))


def render_frame(t, base, stars, bursts, particles, up, walk):
    frame = base.copy().convert("RGBA")
    d = ImageDraw.Draw(frame)
    draw_stars(d, t, stars)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_moon(layer, t)
    draw_fireworks(layer, t, bursts, particles)
    frame.alpha_composite(layer)
    if t < WALK_START:
        paste_sprite(frame, up, 330, 640, 3.0)
    else:
        k = smooth((t - WALK_START) / 7.0)
        cx = lerp(330, CAVE[0], k)
        feet = lerp(640, CAVE[1] + 40, k)
        scale = lerp(3.0, 1.7, k)
        paste_sprite(frame, walk[int(t / 0.1) % len(walk)], cx, feet, scale)
    rgb = frame.convert("RGB")
    if t >= 14.0:
        a = smooth((t - 14.0) / 1.6)
        rgb = Image.blend(rgb, Image.new("RGB", (W, H), (0, 0, 0)), a)
    return rgb


def make_audio(path, bursts):
    n = int(DUR * SR)
    track = [0.0] * n
    rnd = random.Random(77)
    for b in bursts:
        ls = int((b["t"]) * SR)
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
    base = night_base(make_outside())
    rnd = random.Random(5)
    stars = [(rnd.uniform(0, W), rnd.uniform(0, 330), rnd.uniform(0, 6.28)) for _ in range(90)]
    bursts = make_burst_list()
    particles = make_particles(bursts)
    up = Image.open(os.path.join(ASSETS, "pico_up_0.png")).convert("RGBA")
    walk = load_sheet_frames(WALK_SHEET)
    total = int(DUR * FPS)
    for i in range(total):
        t = i / FPS
        frame = render_frame(t, base, stars, bursts, particles, up, walk)
        frame.resize((960, 540), Image.LANCZOS).save(os.path.join(OUT_DIR, "f%05d.jpg" % i),
                                                     quality=85)
    make_audio(os.path.join(OUT_DIR, "ending_audio.wav"), bursts)
    print("ending frames:", total)


if __name__ == "__main__":
    main()
