# -*- coding: utf-8 -*-
"""하품·꼬르륵 소리 (사실적인 합성). 성대 울림(톱니파) + 입 모양 공명(밴드패스) + 숨소리."""
import math
import random
import struct
import wave

SR = 22050
OUT = r"C:\Users\kydam\AppData\Local\Temp\opencode\preview"


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class BandPass:
    def __init__(self):
        self.x1 = self.x2 = self.y1 = self.y2 = 0.0
        self.b0 = self.b2 = self.a1 = self.a2 = 0.0

    def set(self, f, q):
        f = max(40.0, min(SR * 0.45, f))
        w0 = 2 * math.pi * f / SR
        alpha = math.sin(w0) / (2 * q)
        a0 = 1 + alpha
        self.b0 = alpha / a0
        self.b2 = -alpha / a0
        self.a1 = -2 * math.cos(w0) / a0
        self.a2 = (1 - alpha) / a0

    def run(self, x):
        y = self.b0 * x + self.b2 * self.x2 - self.a1 * self.y1 - self.a2 * self.y2
        self.x2, self.x1 = self.x1, x
        self.y2, self.y1 = self.y1, y
        return y


def voice(n, pitch, formants, env, seed):
    """사람 목소리 흉내: 톱니파 성대음을 세 개의 입 모양 공명(F1~F3)에 통과시킨다."""
    rnd = random.Random(seed)
    filters = [BandPass() for _ in range(3)]
    gains = (1.0, 0.55, 0.25)
    qs = (6.0, 9.0, 12.0)
    phase = 0.0
    jit = 0.0
    out = [0.0] * n
    for i in range(n):
        t = i / SR
        p = i / n
        if i % 64 == 0:
            fs = formants(p, t)
            for j, filt in enumerate(filters):
                filt.set(fs[j], qs[j])
        jit += 0.02 * (rnd.uniform(-1, 1) - jit)
        f0 = pitch(p) * (1 + 0.015 * math.sin(2 * math.pi * 5.2 * t) + 0.01 * jit)
        phase += 2 * math.pi * f0 / SR
        src = 0.0
        for k in range(1, 22):
            src += math.sin(k * phase) / k
        src *= 0.3
        y = 0.0
        for j, filt in enumerate(filters):
            y += gains[j] * filt.run(src)
        out[i] = y * env(p, t)
    return out


def breath(n, env, center, q, seed):
    """숨소리(잡음) — 입 안 공기가 지나가는 소리."""
    rnd = random.Random(seed)
    filt = BandPass()
    out = [0.0] * n
    for i in range(n):
        t = i / SR
        p = i / n
        if i % 64 == 0:
            filt.set(center(p, t), q)
        out[i] = filt.run(rnd.uniform(-1, 1)) * env(p, t)
    return out


def mix_into(track, samples, at, vol):
    s = int(at * SR)
    for i, v in enumerate(samples):
        if s + i < len(track):
            track[s + i] += v * vol


def normalize(samples, peak=0.85):
    m = max(1e-9, max(abs(v) for v in samples))
    return [v / m * peak for v in samples]


def save(name, samples):
    data = b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 32767)) for v in samples)
    w = wave.open(OUT + "\\" + name, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(data)
    w.close()


def make_yawn():
    dur = 2.8
    n = int(dur * SR)

    def v_env(p, t):
        # 숨을 들이마시는 소리 없이, 바로 목소리로 "하아~" 하고 길게 내쉰다
        a = smooth(t / 0.12)
        a *= 1.0 - smooth((t - 1.7) / 1.1)
        return a * (0.92 + 0.08 * math.sin(2 * math.pi * 4.5 * t))

    def pitch(p):
        return 170 - 70 * p

    def formants(p, t):
        open_ = smooth(t / 0.9)
        return (430 + 330 * open_, 980 + 280 * open_, 2550 + 120 * open_)

    def b_env(p, t):
        # 끝에서 숨이 빠져나가는 소리만 약하게 섞는다
        return 0.35 * smooth((t - 1.4) / 0.4) * (1 - smooth((t - 1.9) / 0.9))

    def b_center(p, t):
        return 1400

    v = voice(n, pitch, formants, v_env, 3)
    return normalize([x * 0.85 for x in v], 0.8)


def make_mumble():
    """피코의 "으어어..으어어.." — 말을 잘 못하는 유인원의 웅얼거림 (모음 두 개가 번갈아 나온다)."""
    dur = 1.9
    n = int(dur * SR)
    segments = [(0.0, 0.42, (330, 1500, 2600)), (0.46, 0.86, (600, 1100, 2500)),
                (0.98, 1.36, (600, 1100, 2500)), (1.46, 1.9, (330, 1500, 2600))]

    def seg_at(t):
        for s, e, f in segments:
            if s <= t < e:
                return (t - s) / (e - s), f
        return None, None

    def env(p, t):
        x, _ = seg_at(t)
        if x is None:
            return 0.0
        return math.sin(math.pi * x) ** 0.9

    def formants(p, t):
        _, f = seg_at(t)
        return f or (400, 1200, 2500)

    def pitch(p):
        return 150 - 28 * p

    return normalize(voice(n, pitch, formants, env, 21), 0.7)


def make_gurgle():
    """꼬르르르르르륵 — 끊기지 않고 길게 굴러가는 배 울림. 혀가 떨리는 듯한 잔떨림 + 기포."""
    dur = 3.2
    n = int(dur * SR)
    rnd = random.Random(9)

    def env(t):
        a = smooth(t / 0.1) * (1 - smooth((t - 2.7) / 0.5))
        trill = 0.85 + 0.15 * math.sin(2 * math.pi * 19 * t)
        return a * trill

    out = [0.0] * n
    phase = 0.0
    filt = BandPass()
    filt.set(260, 2.2)
    amp = 0.0
    for i in range(n):
        t = i / SR
        if i % 64 == 0:
            filt.set(250 + 40 * math.sin(2 * math.pi * 0.7 * t), 2.2)
        if i % 441 == 0:
            amp = rnd.uniform(0.55, 1.0)
        f = 190 - 100 * (t / dur) ** 0.8
        phase += 2 * math.pi * f / SR
        e = env(t)
        g = filt.run(rnd.uniform(-1, 1)) * e * amp * 1.3
        tone = (math.sin(phase) + 0.4 * math.sin(2 * phase)) * e
        out[i] = g + tone * 0.3
    for _ in range(40):
        at = rnd.uniform(0.05, dur - 0.3)
        f0 = rnd.uniform(300, 560)
        start = int(at * SR)
        bl = int(0.04 * SR)
        ph = 0.0
        for k in range(bl):
            if start + k >= n:
                break
            tt = k / SR
            f = f0 * (1 - 0.4 * tt / 0.04)
            ph += 2 * math.pi * f / SR
            out[start + k] += math.sin(ph) * math.exp(-tt / 0.012) * 0.25
    return normalize(out, 0.8)


def make_crowd():
    """3번 맵 축제 — 멀리서 여러 사람이 웅성이고 가끔 웃는 소리 (8초, 루프로 재생한다).

    목소리를 직접 합성하지 않고, 대역이 좁은 잡음을 음절 박자로 끊어 웅성거림을 만든다.
    웃음은 짧은 숨소리 펄스 세 번으로 만든다.
    """
    dur = 8.0
    n = int(dur * SR)
    track = [0.0] * n
    rnd = random.Random(41)
    for _ in range(5):
        filt = BandPass()
        center = rnd.uniform(380, 700)
        gain = rnd.uniform(0.5, 1.0)
        rate = rnd.uniform(3.2, 5.0)
        ph = rnd.uniform(0, 6.28)
        phrases = []
        t = rnd.uniform(0.0, 0.8)
        while t < dur:
            length = rnd.uniform(0.6, 1.5)
            phrases.append((t, t + length))
            t += length + rnd.uniform(0.3, 1.0)
        pi = 0
        for i in range(n):
            t = i / SR
            if i % 64 == 0:
                filt.set(center * (1 + 0.15 * math.sin(2 * math.pi * 0.4 * t + ph)), 1.6)
            while pi < len(phrases) and t > phrases[pi][1]:
                pi += 1
            if pi >= len(phrases):
                break
            s, e = phrases[pi]
            if t < s:
                continue
            x = (t - s) / (e - s)
            syl = 0.55 + 0.45 * max(0.0, math.sin(2 * math.pi * rate * t + ph))
            a = math.sin(math.pi * x) ** 0.7 * syl * syl
            track[i] += filt.run(rnd.uniform(-1, 1)) * a * gain * 2.2

    bouts = [(1.9, 290, 6, 11), (2.6, 175, 5, 12), (5.4, 320, 7, 13), (5.9, 205, 4, 14)]
    for at, pitch0, count, seed in bouts:
        r = random.Random(seed)
        forms = (700 + r.uniform(-60, 60), 1200 + r.uniform(-80, 80), 2600)
        t = at
        for s in range(count):
            ln = int(r.uniform(0.13, 0.17) * SR)
            base = pitch0 * (1 - 0.04 * s) * r.uniform(0.97, 1.03)

            def lpitch(p, b=base):
                return b * (1.1 - 0.2 * p)

            def lenv(p, _t):
                return math.sin(math.pi * min(1.0, p)) ** 0.5 * (1 - 0.35 * p)

            def lform(p, _t, f=forms):
                return f

            v = voice(ln, lpitch, lform, lenv, seed * 31 + s)
            b = breath(ln, lambda p, _t: 0.35 * math.sin(math.pi * p) ** 2, lambda p, _t: 1500, 2.5, seed * 17 + s)
            mix_into(track, v, t, 0.5)
            mix_into(track, b, t, 0.25)
            t += r.uniform(0.17, 0.22)

    fade = int(0.15 * SR)
    for i in range(fade):
        track[i] *= i / fade
        track[n - 1 - i] *= i / fade
    return normalize(track, 0.6)


if __name__ == "__main__":
    save("yawn_real.wav", make_yawn())
    save("gurgle_real.wav", make_gurgle())
    print("saved yawn_real.wav, gurgle_real.wav")
