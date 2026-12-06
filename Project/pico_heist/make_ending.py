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


def paste_sprite(frame, sprite, cx, feet_y, scale):
    w, h = int(sprite.width * scale), int(sprite.height * scale)
    im = sprite.resize((w, h), Image.NEAREST)
    frame.alpha_composite(im, (int(cx - w / 2), int(feet_y - h)))


def paste_pico_back(frame, sprite, cx, feet_y, scale, lift):
    """뒷모습 피코 — 머리(위쪽 40px)만 따로 들어 올려서 고개 드는 동작을 만든다. lift: 0~1."""
    head = sprite.crop((0, 0, sprite.width, 40))
    body = sprite.crop((0, 40, sprite.width, sprite.height))
    w = int(sprite.width * scale)
    hh = int(40 * scale)
    bh = int(body.height * scale)
    bx = int(cx - w / 2)
    body_top = int(feet_y - bh)
    head_top = int(body_top - hh - lift * 12 * scale)
    gap = body_top - (head_top + hh)
    if gap > 0:
        neck = sprite.crop((0, 36, sprite.width, 40)).resize((w, int(gap) + 1), Image.NEAREST)
        frame.alpha_composite(neck, (bx, head_top + hh))
    frame.alpha_composite(body.resize((w, bh), Image.NEAREST), (bx, body_top))
    frame.alpha_composite(head.resize((w, hh), Image.NEAREST), (bx, head_top))


def render_frame(t, sky, festival, forest, stars, bursts, particles, back, walk):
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
            # 시선이 위로 올라가면 축제 장면은 아래로 내려가고, 피코는 고개를 든다.
            fy = int(p * 760)
            if p < 1.0:
                frame.alpha_composite(festival, (0, fy))
            if p < 0.75:
                lift = smooth((t - 1.0) / 2.5)
                paste_pico_back(frame, back, PICO_X, H - 60, 3.5, lift)
        rgb = frame.convert("RGB")
    else:
        a = smooth((t - SKY_FADE_END) / 1.0)
        forest_frame = forest.copy().convert("RGBA")
        if t >= WALK_START:
            k = smooth((t - WALK_START) / 4.0)
            cx = lerp(330, CAVE[0], k)
            feet = lerp(H - 90, CAVE[1] + 40, k)
            scale = lerp(3.0, 1.7, k)
            paste_sprite(forest_frame, walk[int(t / 0.1) % len(walk)], cx, feet, scale)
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
    back = Image.open(os.path.join(ASSETS, "pico_up_0.png")).convert("RGBA")
    walk = load_sheet_frames(WALK_SHEET)
    total = int(DUR * FPS)
    for i in range(total):
        t = i / FPS
        frame = render_frame(t, sky, festival, forest, stars, bursts, particles, back, walk)
        frame.resize((960, 540), Image.LANCZOS).save(os.path.join(OUT_DIR, "f%05d.jpg" % i),
                                                     quality=85)
    make_audio(os.path.join(OUT_DIR, "ending_audio.wav"), bursts)
    print("ending frames:", total)


if __name__ == "__main__":
    main()
