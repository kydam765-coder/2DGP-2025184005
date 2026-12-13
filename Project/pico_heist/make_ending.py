# -*- coding: utf-8 -*-
"""엔딩 영상.

    python make_ending.py

구성 (18초):
    1) 어두운 밤 축제(푸드트럭·사람들 실루엣, 전구 줄)를 배경으로 피코가 뒷모습으로 가만히 서 있다.
    2) 피코가 하늘을 올려다보면 시선을 따라 화면이 위로 올라가고, 축제 장면은 아래로 빠진다.
    3) 밤하늘에 폭죽만 5초 동안 터진다.
    4) 장면이 어두워졌다가 숲속 동굴 장면으로 바뀐다. 피코(뒷모습)가 땅을 밟고 동굴로 들어간다.

배경 축제 장면은 이 파일에서 직접 그린다(외부 그림 사용 안 함).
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
PICO_X = W * 0.40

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
LAUGH_END = CUT_END                  # 웃음소리는 폭죽이 끝나는 장면 전환까지 (작은 소리로 반복)
LAUGH_GAIN = 0.16
WHISTLE_START, WHISTLE_END = 11.2, 16.0   # 동굴 장면의 신나는 휘파람
WHISTLE_GAIN = 0.12
FOOT_STEP = 0.36                     # 발걸음 간격(초)
FOOT_GAIN = 0.22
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


def make_festival_scene():
    """어두운 밤 축제 장면을 직접 그린다: 전구 줄, 양옆 푸드트럭, 사람들 실루엣, 가운데는 비움."""
    im = make_night_sky()
    d = ImageDraw.Draw(im)
    rnd = random.Random(9)

    # 위쪽 깃발 줄 + 전구
    for k, (y0, amp) in enumerate([(120, 30), (200, 18)]):
        pts = [(x, y0 + amp * math.sin(x / 150.0 + k)) for x in range(0, W + 1, 8)]
        d.line(pts, fill=(60, 56, 64), width=2)
        for i, (x, y) in enumerate(pts[::4]):
            c = PALETTE[(i + k) % len(PALETTE)]
            dim = tuple(int(v * 0.5) for v in c)
            d.polygon([(x - 12, y), (x + 12, y), (x, y + 22)], fill=dim)
    for x in range(20, W, 70):
        y = 150 + 10 * math.sin(x / 90.0)
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(170, 130, 60))

    # 양옆 푸드트럭 (왼쪽·오른쪽)
    trucks = [(-20, 300, (52, 50, 66), (200, 150, 70)), (980, 1300, (48, 64, 66), (190, 140, 80))]
    for x0, x1, body, lamp in trucks:
        d.rectangle([x0, 330, x1, 600], fill=body)
        d.rectangle([x0, 330, x1, 350], fill=(84, 60, 58))
        d.rectangle([x0 + 40, 390, x1 - 40, 480], fill=lamp)
        for k in range(5):
            xs = x0 + 40 + k * (x1 - x0 - 80) / 5
            d.rectangle([xs, 390, xs + 12, 480], fill=(70, 56, 40))
        d.rectangle([x0 + 40, 490, x1 - 40, 500], fill=(40, 36, 44))
        for wx in (x0 + 90, x1 - 90):
            d.ellipse([wx - 26, 570, wx + 26, 622], fill=(18, 18, 24))
    # 사람들 실루엣 (양옆에만)
    for x in [330, 375, 420, 880, 930, 975]:
        h = rnd.uniform(120, 150)
        top = 640 - h
        d.ellipse([x - 16, top, x + 16, top + 32], fill=(20, 22, 32))
        d.rounded_rectangle([x - 22, top + 34, x + 22, 640], 12, fill=(24, 26, 38))
    # 바닥 — 위에서 아래로 천천히 어두워진다
    for y in range(600, H):
        k = clamp((y - 600) / 120.0)
        d.line([(0, y), (W, y)], fill=(int(lerp(34, 20, k)), int(lerp(40, 24, k)), int(lerp(54, 30, k))))
    scene = im.filter(ImageFilter.GaussianBlur(1.6)).convert("RGBA")
    # 위쪽은 투명하게 두어 밤하늘이 그대로 보이게 하고, 아래로 갈수록 축제가 진해진다
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    for y in range(H):
        md.line([(0, y), (W, y)], fill=int(255 * ease((y - 90) / 230.0)))
    scene.putalpha(mask)
    return scene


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


def pico_back(scale):
    """뒷모습 피코 — 게임의 피코 색과 비율을 따라 도형으로 그린다. 발 밑창이 캔버스 맨 아래(y=80)에 닿는다."""
    im = Image.new("RGBA", (int(64 * scale), int(80 * scale)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = scale

    def R(box, rad, fill):
        d.rounded_rectangle([c * s for c in box], rad * s, fill=fill)

    def E(box, fill):
        d.ellipse([c * s for c in box], fill=fill)

    R((24, 62, 32, 76), 3, FUR)
    R((36, 62, 44, 76), 3, FUR)
    R((21, 73, 33, 80), 3.5, SHOE)
    R((35, 73, 47, 80), 3.5, SHOE)
    R((17, 38, 47, 66), 11, JACKET)
    R((21, 42, 43, 64), 9, JACKET_L)
    d.line([(32 * s, 42 * s), (32 * s, 64 * s)], fill=JACKET_D, width=max(1, int(1.6 * s)))
    E((10, 42, 24, 57), JACKET)
    E((40, 42, 54, 57), JACKET)
    E((11, 51, 21, 59), FUR)
    E((43, 51, 53, 59), FUR)
    R((22, 44, 42, 62), 5, JACKET_D)
    R((25, 48, 39, 58), 3.5, JACKET)
    R((29, 52, 35, 57), 2, BUCKLE)
    E((9, 20, 25, 38), FUR)
    E((39, 20, 55, 38), FUR)
    E((12, 24, 21, 33), FUR_D)
    E((43, 24, 52, 33), FUR_D)
    E((14, 10, 50, 46), FUR)
    E((20, 30, 44, 44), FUR_L)
    d.pieslice([14 * s, 4 * s, 50 * s, 40 * s], 180, 360, fill=HAT)
    R((13, 22, 51, 30), 3.2, HAT_D)
    E((28, 2, 38, 12), (250, 246, 236))
    E((30, 4, 34, 8), (214, 208, 190))
    return im


def paste(frame, im, cx, feet_y, alpha=1.0):
    if alpha < 1.0:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    frame.alpha_composite(im, (int(cx - im.width / 2), int(feet_y - im.height)))


def render_stand(t, sky, stars, festival, bursts, parts, glits, back):
    """축제 장면(어둡게) → 줌인 → 시선 따라 틸트 → 폭죽만."""
    tk = 0.0 if t <= TILT_START else ease((t - TILT_START) / (TILT_END - TILT_START))
    dy = TILT_DY * tk
    zf1 = 1.0

    frame = sky.copy().convert("RGBA")
    d = ImageDraw.Draw(frame)
    draw_stars(d, t, stars, dy * SKY_PARALLAX, zf1)

    fest = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fest.paste(festival, (0, int(dy)))
    frame.alpha_composite(fest)
    draw_moon(ImageDraw.Draw(frame), dy * SKY_PARALLAX, zf1)

    ground_top = STAND_GROUND + dy
    draw_ground(ImageDraw.Draw(frame), ground_top)

    alpha = 1.0 - ease((dy - 360) / 200.0)
    if alpha > 0.01:
        paste(frame, back(2.6), PICO_X, ground_top, alpha)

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


def load_sfx(path):
    """16bit WAV 를 -1~1 실수 목록으로 읽는다(모노, SR 로 근사 리샘플)."""
    w = wave.open(path, "rb")
    ch, sr, raw = w.getnchannels(), w.getframerate(), w.readframes(w.getnframes())
    w.close()
    vals = struct.unpack("<%dh" % (len(raw) // 2), raw)
    if ch == 2:
        vals = [(vals[i] + vals[i + 1]) / 2 for i in range(0, len(vals), 2)]
    n_out = int(len(vals) * SR / sr)
    return [vals[min(len(vals) - 1, int(i * sr / SR))] / 32768.0 for i in range(n_out)]


def add_laugh(track, n):
    """사람들 웃음(3초 클립)을 끊기지 않게 반복한다. 폭죽이 끝날 무렵 페이드아웃."""
    clip = load_sfx(os.path.join(ASSETS, "sfx_laugh.wav"))
    edge = int(0.05 * SR)
    end = int(LAUGH_END * SR)
    pos = 0
    while pos < end:
        for i, v in enumerate(clip):
            idx = pos + i
            if idx >= end or idx >= n:
                break
            e = min(1.0, i / edge, (len(clip) - i) / edge)
            f = clamp((LAUGH_END - idx / SR) / 0.8)
            track[idx] += v * e * f * LAUGH_GAIN
        pos += len(clip)


def add_whistle(track, n):
    """신나는 휘파람 선율. 비브라토를 넣은 사인파를 짧은 음으로 이어 붙인다."""
    notes = [659, 784, 988, 1175, 988, 784, 1319, 1175]
    dur = 0.24
    t0 = WHISTLE_START
    phase = 0.0
    for k in range(int((WHISTLE_END - WHISTLE_START) / dur)):
        f0 = notes[k % len(notes)]
        start = int((t0 + k * dur) * SR)
        for i in range(int(dur * SR)):
            idx = start + i
            if idx >= n:
                return
            tt = i / SR
            vib = 1.0 + 0.012 * math.sin(2 * math.pi * 6.0 * tt)
            phase += 2 * math.pi * f0 * vib / SR
            env = min(1.0, tt / 0.03) * min(1.0, (dur - tt) / 0.05)
            f = clamp((WHISTLE_END - idx / SR) / 0.6)
            track[idx] += math.sin(phase) * env * f * WHISTLE_GAIN


def add_footsteps(track, n):
    """피코의 발걸음 — 짧게 깎인 노이즈 + 낮은 쿵 소리를 걸음 간격마다 찍는다."""
    rnd = random.Random(12)
    t = WALK_START + 0.2
    while t < STEP_IN + 0.4:
        start = int(t * SR)
        lp = 0.0
        for i in range(int(0.11 * SR)):
            idx = start + i
            if idx >= n:
                break
            tt = i / SR
            lp += 0.22 * (rnd.uniform(-1, 1) - lp)
            thump = math.sin(2 * math.pi * 90 * tt) * math.exp(-tt / 0.03)
            track[idx] += (lp * 0.7 + thump * 0.6) * math.exp(-tt / 0.035) * FOOT_GAIN
        t += FOOT_STEP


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
    track = [v / peak * 0.8 for v in track]
    add_laugh(track, n)
    add_whistle(track, n)
    add_footsteps(track, n)
    data = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, v)) * 32767)) for v in track)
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
    festival = make_festival_scene()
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
            frame = render_stand(t, sky, stars, festival, bursts, parts, glits, pico_back)
        elif t < CUT_END:
            stand = render_stand(t, sky, stars, festival, bursts, parts, glits, pico_back)
            frame = Image.blend(stand, black, ease((t - CUT_START) / (CUT_END - CUT_START)))
        else:
            frame = render_forest(t, forest, back_frames, back_bbox)
        frame.resize((960, 540), Image.LANCZOS).save(
            os.path.join(OUT_DIR, "f%05d.jpg" % i), quality=85)
    make_audio(os.path.join(OUT_DIR, "ending_audio.wav"), bursts)
    print("ending frames:", total)


if __name__ == "__main__":
    main()
