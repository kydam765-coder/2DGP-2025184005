# -*- coding: utf-8 -*-
"""오프닝 영상 v2.

1인칭(0~6초): 동굴 안에서 눈을 깜빡이며 천천히 뜨고 두리번거린다.
3인칭(6~16초): 동굴 밖 숲에서 동굴 안 피코를 바라본다.
  기지개 + 하품 → 꼬르륵 말풍선과 소리 → 동굴 입구에서 숲 쪽으로 걸어 나온다.
"""
import math
import os
import random
import struct
import wave

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from realistic_sfx import BandPass, make_gurgle, make_yawn

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
OUT_DIR = os.path.join(ASSETS, "opening")
FRAMES = OUT_DIR
W, H = 1280, 720
WORLD = 2400
FPS = 24
DUR = 19.6
SR = 22050
FONT = "C:/Windows/Fonts/malgunbd.ttf"
ARCH = (640, 650)  # 동굴 입구 안쪽 바닥 중심 (입구는 잔디 바닥까지 뚫려 있다)
YAWN_SHEET = os.path.join(ASSETS, "yawn_sheet.png")  # 하품 동작 시트 (9프레임, 가로로 나란히)
YAWN_CELL = 64


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def make_cave():
    """1인칭 동굴 안 배경 (가로로 긴 월드)."""
    im = Image.new("RGBA", (WORLD, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    for y in range(H):
        d.line([(0, y), (WORLD, y)], fill=lerp((14, 12, 18), (36, 30, 34), y / H))
    rnd = random.Random(5)
    ceil_pts = [(0, 0)]
    for x in range(0, WORLD + 1, 40):
        y = 110 + 60 * math.sin(x / 230) + 40 * math.sin(x / 97 + 1) + rnd.uniform(-16, 16)
        ceil_pts.append((x, y))
    ceil_pts.append((WORLD, 0))
    d.polygon(ceil_pts, fill=(48, 40, 46))
    for x in range(0, WORLD, 64):
        base = 110 + 60 * math.sin(x / 230) + 40 * math.sin(x / 97 + 1)
        length = rnd.uniform(40, 130)
        half = rnd.uniform(14, 26)
        d.polygon([(x - half, base - 10), (x + half, base - 10), (x, base + length)],
                  fill=(58, 50, 54))
    floor_pts = [(0, H)]
    for x in range(0, WORLD + 1, 40):
        y = 604 + 26 * math.sin(x / 310 + 2) + 14 * math.sin(x / 120) + rnd.uniform(-8, 8)
        floor_pts.append((x, y))
    floor_pts.append((WORLD, H))
    d.polygon(floor_pts, fill=(54, 46, 48))
    for _ in range(900):
        x, y = rnd.uniform(0, WORLD), rnd.uniform(0, H)
        r = rnd.uniform(1, 4)
        col = rnd.choice([(70, 62, 66), (24, 20, 26), (90, 80, 84)])
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (140,))
    glow = Image.new("RGBA", (WORLD, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([2040, 40, 2400, 560], fill=(255, 246, 220, 255))
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    im.alpha_composite(glow)
    return im


def make_rock(im):
    """바위 언덕 — 빛·그림자, 금 간 자국, 이끼, 입구 안쪽의 깊이감."""
    rnd = random.Random(44)
    size = im.size

    def top_y(x):
        u = (x - 640) / 330
        dome = 330 * math.sqrt(max(0.0, 1 - u * u))
        return 690 - dome + 9 * math.sin(x / 23) + 5 * math.sin(x / 9 + 1)

    pts = [(310, 700)] + [(x, top_y(x)) for x in range(310, 971, 4)] + [(970, 700)]
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)

    rock = Image.new("RGBA", size, (98, 92, 90, 255))
    rd = ImageDraw.Draw(rock)
    for _ in range(3000):
        x = rnd.uniform(290, 990)
        y = rnd.uniform(350, 740)
        r = rnd.uniform(1.5, 7)
        col = rnd.choice([(70, 65, 66), (124, 117, 114), (142, 135, 128), (60, 56, 60), (110, 104, 100)])
        rd.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=col + (255,))
    for _ in range(60):
        x = rnd.uniform(320, 960)
        y = rnd.uniform(380, 700)
        line = [(x, y)]
        for _ in range(rnd.randint(2, 4)):
            x += rnd.uniform(-30, 30)
            y += rnd.uniform(4, 22)
            line.append((x, y))
        rd.line(line, fill=(52, 48, 52, 255), width=rnd.choice([1, 2, 3]))

    light = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(light).ellipse([430, 340, 720, 540], fill=(255, 238, 214, 95))
    light = light.filter(ImageFilter.GaussianBlur(45))
    shade = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(shade).ellipse([600, 440, 1010, 770], fill=(8, 6, 10, 150))
    shade = shade.filter(ImageFilter.GaussianBlur(55))
    rock.alpha_composite(light)
    rock.alpha_composite(shade)

    moss = Image.new("RGBA", size, (0, 0, 0, 0))
    md = ImageDraw.Draw(moss)
    for _ in range(260):
        x = rnd.uniform(330, 950)
        y = top_y(x) + rnd.uniform(0, 60)
        r = rnd.uniform(3, 11)
        md.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6],
                   fill=rnd.choice([(58, 104, 58, 170), (76, 130, 70, 170), (44, 86, 50, 170)]))
    rock.alpha_composite(moss.filter(ImageFilter.GaussianBlur(1.2)))
    im.paste(rock, (0, 0), mask)

    arch = Image.new("L", size, 0)
    ad = ImageDraw.Draw(arch)
    ad.ellipse([530, 380, 750, 560], fill=255)
    ad.rectangle([530, 470, 750, 700], fill=255)
    interior = Image.new("RGBA", size, (0, 0, 0, 255))
    idr = ImageDraw.Draw(interior)
    for y in range(370, 700):
        idr.line([(500, y), (780, y)],
                 fill=lerp((5, 4, 7), (30, 26, 32), min(1.0, (y - 370) / 200)) + (255,))
    for x in range(540, 748, 18):
        tip = 380 + rnd.uniform(10, 50)
        idr.polygon([(x - 7, 380), (x + 7, 380), (x, tip)], fill=(20, 16, 20, 255))
    im.paste(interior, (0, 0), arch)
    rim = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(rim).arc([528, 378, 752, 562], 200, 340, fill=(190, 178, 166, 200), width=6)
    im.alpha_composite(rim.filter(ImageFilter.GaussianBlur(1.5)))
    ground = Image.new("RGBA", size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(ground)
    gd.rectangle([280, 696, 1000, 720], fill=(40, 80, 52, 220))
    for x in range(280, 1000, 3):
        y = 698 + rnd.uniform(-4, 6)
        gd.line([(x, y), (x + rnd.uniform(-3, 3), y + rnd.uniform(6, 18))],
                fill=(64, 124, 74, 230), width=2)
    im.alpha_composite(ground)


def add_shadow(im):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([260, 670, 1020, 760], fill=(10, 16, 12, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(25)))


def make_outside():
    """동굴 밖 숲 — 주변을 나무가 둘러싸고, 가운데 바위 언덕에 동굴 입구가 뚫려 있다."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=lerp((70, 110, 90), (30, 60, 40), y / H))
    rnd = random.Random(21)
    for _ in range(40):
        x = rnd.uniform(-40, W + 40)
        top = rnd.uniform(-60, 120)
        ry = rnd.uniform(90, 150)
        rx = rnd.uniform(70, 120)
        col = rnd.choice([(34, 74, 52), (40, 88, 60), (28, 62, 46)])
        d.rectangle([x - 14, top + ry, x + 14, H], fill=(70, 52, 38))
        d.ellipse([x - rx, top - ry * 0.2, x + rx, top + ry * 1.4], fill=col)
    for x in list(range(-30, 200, 90)) + list(range(1080, W + 60, 90)):
        d.rectangle([x - 16, 380, x + 16, H], fill=(64, 46, 34))
        d.ellipse([x - 120, 260, x + 120, 480], fill=(36, 80, 54))
        d.ellipse([x - 90, 220, x + 90, 380], fill=(44, 96, 64))
    grass = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grass)
    for _ in range(500):
        x = rnd.uniform(0, W)
        y = rnd.uniform(560, H)
        gd.line([(x, y), (x + rnd.uniform(-4, 4), y - rnd.uniform(6, 16))],
                fill=(60, 120, 70, 200), width=2)
    im.alpha_composite(grass)
    add_shadow(im)
    make_rock(im)
    return im.filter(ImageFilter.GaussianBlur(0.6))


def load_pico(name, scale):
    im = Image.open(os.path.join(ASSETS, name)).convert("RGBA")
    return im.resize((int(im.width * scale), int(im.height * scale)), Image.NEAREST)


def ape_image(base_name):
    """변장 전 유인원 — 게임 피코 픽셀에서 조끼·모자·고글 색만 털 색으로 바꾼다."""
    im = Image.open(os.path.join(ASSETS, base_name)).convert("RGBA")
    px = im.load()
    eyes = [(25, 24), (39, 24)]
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            if any(abs(x - ex) <= 3 and abs(y - ey) <= 3 for ex, ey in eyes):
                continue
            lum = (0.3 * r + 0.59 * g + 0.11 * b) / 255
            px[x, y] = lerp((78, 50, 30), (196, 146, 100), max(0.0, min(1.0, lum))) + (a,)
    d = ImageDraw.Draw(im)
    for ex, ey in eyes:
        d.ellipse([ex - 3, ey - 3, ex + 3, ey + 3], fill=(250, 246, 236, 255))
        d.ellipse([ex - 1, ey - 1, ex + 1, ey + 1], fill=(30, 22, 18, 255))
    return im


def pico_sprite(im, yawn, stretch, arms, fur=False):
    """게임 스프라이트 픽셀을 그대로 쓰고, 하품 입과 기지개 팔만 덧그린다."""
    im = im.copy()
    d = ImageDraw.Draw(im)
    sleeve = (150, 100, 62, 255) if fur else (60, 140, 110, 255)
    if arms > 0.02:
        body = (140, 96, 60, 255) if fur else (60, 140, 110, 255)
        for hx0 in (16, 48):
            d.ellipse([hx0 - 6, 46, hx0 + 6, 58], fill=body)
        for sx, hx in ((14, 10), (50, 54)):
            top = 46 - 30 * arms
            d.line([(sx, 46), (hx, top + 4)], fill=sleeve, width=7)
            d.ellipse([hx - 4, top - 2, hx + 4, top + 6], fill=(120, 80, 50, 255))
    if yawn > 0.02:
        ow = 3 + 6 * yawn
        oh = 1 + 9 * yawn
        d.ellipse([32 - ow / 2, 43 - oh / 2, 32 + ow / 2, 43 + oh / 2], fill=(60, 22, 20, 255))
        d.arc([21, 17, 27, 27], 200, 340, fill=(40, 30, 30, 255), width=2)
        d.arc([37, 17, 43, 27], 200, 340, fill=(40, 30, 30, 255), width=2)
    scale_y = 1 + 0.12 * stretch
    scale_x = 1 - 0.04 * stretch
    return im.resize((int(64 * scale_x), int(80 * scale_y)), Image.NEAREST)


def bubble(text):
    im = Image.new("RGBA", (220, 90), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, 216, 66], 18, fill=(250, 246, 236, 255),
                        outline=(40, 30, 26, 255), width=3)
    d.polygon([(100, 62), (120, 62), (104, 84)], fill=(250, 246, 236, 255))
    f = ImageFont.truetype(FONT, 34)
    d.text((110, 35), text, font=f, fill=(40, 30, 26, 255), anchor="mm")
    return im


def openness(t):
    """1인칭 눈꺼풀 열림 정도 (0 = 감음, 1 = 완전히 뜸)."""
    if t < 0.9:
        return 0.0
    if t < 1.0:
        return 0.5
    if t < 1.15:
        return 0.1
    if t < 1.3:
        return 0.4
    if t < 1.5:
        return 0.05
    if t < 4.0:
        return 0.05 + 0.95 * smooth((t - 1.5) / 2.5)
    return 1.0


def first_person(t, cave):
    cam = 1000 + 380 * math.sin(2 * math.pi * (t - 4.0) / 2.0) if t >= 4.0 else 1000
    crop = cave.crop((int(cam) - 640, 0, int(cam) + 640, H)).convert("RGB")
    o = openness(t)
    if o >= 1.0:
        return crop
    mask = Image.new("L", (W, H), 0)
    ry = 430 * o
    if ry > 1:
        ImageDraw.Draw(mask).ellipse([640 - 820, 360 - ry, 640 + 820, 360 + ry], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(10))
    return Image.composite(crop, Image.new("RGB", (W, H), (0, 0, 0)), mask)


def load_yawn_frames():
    """하품 시트를 9프레임으로 나눠 64×80 칸에 맞춘다 (모든 프레임에 같은 축척)."""
    sheet = Image.open(YAWN_SHEET).convert("RGBA")
    cells = [sheet.crop((i * YAWN_CELL, 0, (i + 1) * YAWN_CELL, sheet.height))
             for i in range(sheet.width // YAWN_CELL)]
    boxes = [c.getbbox() for c in cells if c.getbbox()]
    x0 = min(b[0] for b in boxes)
    y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes)
    y1 = max(b[3] for b in boxes)
    k = min(64 / (x1 - x0), 80 / (y1 - y0))
    frames = []
    for c in cells:
        part = c.crop((x0, y0, x1, y1))
        part = part.resize((max(1, round(part.width * k)), max(1, round(part.height * k))),
                           Image.NEAREST)
        canvas = Image.new("RGBA", (64, 80), (0, 0, 0, 0))
        canvas.alpha_composite(part, ((64 - part.width) // 2, 80 - part.height))
        frames.append(canvas)
    return frames


def yawn_index(t):
    """하품(7.0~9.2초)과 꼬르륵(10.2~13.2초)에 시트 프레임 번호를 고른다. 아니면 None."""
    if 7.0 <= t < 9.2:
        return min(8, int((t - 7.0) / 2.2 * 9))
    if 10.2 <= t < 13.2:
        return int(((t - 10.2) % 2.2) / 2.2 * 9)
    return None


def third_person(t, outside, cache):
    frame = outside.copy().convert("RGB")
    x, y, scale = ARCH[0], ARCH[1] - 6, 2.0
    yawn = stretch = arms = 0.0
    inside_bright = 0.45
    walking = t >= 15.0
    sheet_i = yawn_index(t)
    if 6.8 <= t < 9.4 and sheet_i is None:
        arms = math.sin(math.pi * min(1.0, (t - 6.8) / 2.4))
        stretch = arms
    if 7.0 <= t < 9.2 and sheet_i is None:
        yawn = math.sin(math.pi * (t - 7.0) / 2.2)
    dress = smooth((t - 13.6) / 1.0)
    if walking:
        k = smooth((t - 15.0) / 4.0)
        y = ARCH[1] - 6 + (900 - (ARCH[1] - 6)) * k
        scale = 2.0 + 5.0 * k
        inside_bright = 0.45 + 0.55 * smooth((t - 15.0) / 1.0)
    bob = 0.0 if walking else 1.5 * math.sin(2 * math.pi * t / 1.8)
    wobble = 2.0 * math.sin(t * 40) if 13.6 <= t < 14.6 else 0.0
    step_frame = int(t / 0.4) % 2
    key = (round(yawn, 2), round(stretch, 2), round(dress, 2), round(scale, 2), walking,
           step_frame if walking else 0, sheet_i)
    sprite = cache.get(key)
    if sprite is None:
        if walking:
            sprite = load_pico("pico_down_%d.png" % step_frame, scale)
        elif sheet_i is not None:
            if "yawn" not in cache:
                cache["yawn"] = load_yawn_frames()
            sprite = cache["yawn"][sheet_i].resize((int(64 * scale), int(80 * scale)), Image.NEAREST)
        else:
            if "ape" not in cache:
                cache["ape"] = ape_image("pico_down_0.png")
                cache["dis"] = Image.open(os.path.join(ASSETS, "pico_down_0.png")).convert("RGBA")
            ape = pico_sprite(cache["ape"], yawn, stretch, arms, fur=True)
            if dress >= 1.0:
                sprite = pico_sprite(cache["dis"], yawn, stretch, arms)
            else:
                dis = pico_sprite(cache["dis"], 0.0, stretch, 0.0)
                sprite = Image.blend(ape, dis, dress) if dress > 0 else ape
            sprite = sprite.resize((int(sprite.width * scale), int(sprite.height * scale)),
                                   Image.NEAREST)
        cache[key] = sprite
    sprite_b = ImageEnhance.Brightness(sprite.convert("RGB")).enhance(inside_bright)
    alpha = sprite.getchannel("A")
    sw, sh = sprite.size
    frame.paste(sprite_b, (int(x - sw / 2 + wobble), int(y - sh + bob)), alpha)

    talk = None
    if 7.0 <= t < 9.4:
        talk = "하~품"
    elif 10.2 <= t < 13.2:
        talk = "꼬르륵..."
    elif 13.6 <= t < 14.6:
        talk = "변장중..."
    if talk:
        sx = int(3 * math.sin(t * 60)) if talk == "꼬르륵..." else 0
        sy = int(2 * math.cos(t * 50)) if talk == "꼬르륵..." else 0
        b = cache.setdefault("bubble_" + talk, bubble(talk))
        frame.paste(b, (int(x - 110 + sx), int(y - sh - 70 + sy)), b)

    if t >= 18.0:
        a = smooth((t - 18.0) / 1.6)
        frame = Image.blend(frame, Image.new("RGB", (W, H), (0, 0, 0)), a)
    return frame


def render_frame(t, cave, outside, cache):
    if t < 6.0:
        return first_person(t, cave)
    return third_person(t, outside, cache)


def synth_yawn(dur, f0, f1, vol, seed):
    rnd = random.Random(seed)
    n = int(dur * SR)
    out = [0.0] * n
    phase, lp = 0.0, 0.0
    for i in range(n):
        t = i / SR
        p = t / dur
        f = f0 + (f1 - f0) * p
        phase += 2 * math.pi * f / SR
        env = math.sin(math.pi * p) ** 0.8
        voiced = 0.0
        for k in range(1, 13):
            amp = (math.exp(-((k * f - 700) / 260) ** 2) + 0.6 * math.exp(-((k * f - 1150) / 330) ** 2) + 0.05)
            voiced += amp * math.sin(k * phase) / k
        lp += 0.12 * (rnd.uniform(-1, 1) - lp)
        out[i] = (voiced * 0.35 + lp * 0.35) * env * vol
    return out


def synth_gurgle(dur, vol, seed):
    rnd = random.Random(seed)
    n = int(dur * SR)
    out = [0.0] * n
    phase = 0.0
    for i in range(n):
        t = i / SR
        p = t / dur
        f = 95 + 25 * math.sin(2 * math.pi * 2 * t)
        phase += 2 * math.pi * f / SR
        wob = 0.5 + 0.5 * math.sin(2 * math.pi * 9 * t)
        tone = math.sin(phase) + 0.4 * math.sin(2 * phase)
        env = min(1.0, t / 0.04) * (1 - p) ** 0.5
        out[i] = tone * wob * env * vol
    for start in (0.15, 0.35, 0.5, 0.7, 0.85, 0.95):
        f = 350 + rnd.uniform(0, 300)
        s = int(start * SR)
        for k in range(int(0.07 * SR)):
            if s + k >= n:
                break
            tt = k / SR
            out[s + k] += math.sin(2 * math.pi * f * tt) * math.exp(-tt / 0.02) * vol * 0.5
    return out


def read_wav(name):
    return read_path(os.path.join(ASSETS, name))


def read_path(path):
    w = wave.open(path, "rb")
    frames = w.readframes(w.getnframes())
    w.close()
    vals = struct.unpack("<%dh" % (len(frames) // 2), frames)
    return [v / 32768 for v in vals]


def synth_cloth(dur, seed):
    """옷을 주섬주섬 입는 천 스치는 소리 — 짧은 마찰 잡음 여러 번."""
    rnd = random.Random(seed)
    n = int(dur * SR)
    out = [0.0] * n
    filt = BandPass()
    filt.set(2200, 1.4)
    for _ in range(14):
        at = rnd.uniform(0, dur - 0.1)
        amp = rnd.uniform(0.3, 0.9)
        length = int(rnd.uniform(0.04, 0.09) * SR)
        s = int(at * SR)
        for k in range(length):
            if s + k >= n:
                break
            env = math.sin(math.pi * k / length) ** 2 * amp
            out[s + k] += filt.run(rnd.uniform(-1, 1)) * env
    return out


def make_audio(path):
    n = int(DUR * SR)
    track = [0.0] * n
    rnd = random.Random(77)

    def mix(samples, at, vol):
        s = int(at * SR)
        for i, v in enumerate(samples):
            if s + i < n:
                track[s + i] += v * vol

    # 동굴 안(0~11초): 물방울 소리와 낮은 울림
    t = 0.0
    while t < 15.0:
        f = rnd.uniform(1500, 2600)
        s = int(t * SR)
        for k in range(int(0.15 * SR)):
            if s + k >= n:
                break
            tt = k / SR
            track[s + k] += math.sin(2 * math.pi * f * tt) * math.exp(-tt / 0.04) * 0.10
        t += rnd.uniform(0.7, 2.2)
    lp = 0.0
    for i in range(n):
        lp += 0.01 * (rnd.uniform(-1, 1) - lp)
        quiet = 9.6 <= i / SR < 13.6
        track[i] += lp * 0.25 * (0.0 if quiet else (1.0 if i < int(15.0 * SR) else 0.3))

    # 숲(15초 이후): 바람 소리와 새 소리
    wind = 0.0
    for i in range(int(15.0 * SR), n):
        wind += 0.004 * (rnd.uniform(-1, 1) - wind)
        track[i] += wind * 0.3
    for at in (15.2, 16.4, 17.6, 18.8):
        f0 = rnd.uniform(2200, 2800)
        s = int(at * SR)
        for k in range(int(0.22 * SR)):
            if s + k >= n:
                break
            tt = k / SR
            f = f0 + 500 * tt / 0.22
            track[s + k] += math.sin(2 * math.pi * f * tt) * math.exp(-tt / 0.1) * 0.08

    mix(make_yawn(), 6.8, 0.9)
    mix(make_gurgle(), 10.0, 0.7)
    mix(synth_cloth(1.0, 6), 13.6, 0.6)
    steps = read_wav("sfx_step_walk.wav")
    st = 15.0
    while st < 19.0:
        mix(steps, st, 0.8)
        st += 0.4

    peak = max(1e-9, max(abs(v) for v in track))
    data = b"".join(struct.pack("<h", int(max(-1, min(1, v / peak * 0.8)) * 32767)) for v in track)
    w = wave.open(path, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(data)
    w.close()


def main():
    """오프닝 프레임(960x540 JPEG)과 소리(WAV)를 assets/opening 에 만든다."""
    os.makedirs(OUT_DIR, exist_ok=True)
    cave = make_cave()
    outside = make_outside()
    cache = {}
    total = int(DUR * FPS)
    for i in range(total):
        t = i / FPS
        frame = render_frame(t, cave, outside, cache).resize((960, 540), Image.LANCZOS)
        frame.save(os.path.join(FRAMES, "f%05d.jpg" % i), quality=85)
    make_audio(os.path.join(OUT_DIR, "opening_audio.wav"))
    print("opening frames:", total)


if __name__ == "__main__":
    main()
