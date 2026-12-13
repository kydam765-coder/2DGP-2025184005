# -*- coding: utf-8 -*-
"""피코의 캠핑장 습격 — 게임 로직.

main.py 가 pico2d 입력을 hold/press 로 바꿔 Game.update() 에 넘긴다.
헤드리스 테스트/스크린샷 도구도 같은 Game 객체를 직접 돌릴 수 있다.
"""
import math
import os
import random

from pico2d import (Mix_HaltChannel, Mix_HaltMusic, Mix_Pause, Mix_PauseMusic, Mix_PlayChannel,
                    Mix_Resume, Mix_ResumeMusic, clear_canvas, draw_line,
                    draw_rectangle, load_image, load_music, load_wav)

from maps import MAPS

W, H = 1280, 720

# ---- 이동 / 발소리
WALK_SPEED = 205.0      # 기본 걷기
RUN_SPEED = 320.0       # Shift 달리기 (걷기의 1.56배)
NOISE_WALK = 110.0      # 걷기 발소리가 들리는 반경
NOISE_RUN = 270.0       # 달리기 발소리 반경
NOISE_BUSH = 0.55       # 수풀 안에서는 발소리가 줄어든다
STRIDE_WALK = 58.0      # 발소리 한 번 = 이만큼 이동
STRIDE_RUN = 96.0

# ---- 감지 튜닝 값
NEAR = 180.0            # 이 안쪽은 무조건 들킨다 (기존 150 → 180)
FAR = 370.0             # 시야 + 엄폐물 판정이 적용되는 최대 거리 (기존 320 → 370)
HALF_FOV = math.radians(55)
RISE_NEAR = 38.0        # 근거리 기본 %/s
NEAR_BOOST = 1.7        # 붙을수록 가속: d=0 이면 RISE_NEAR * 2.7
RISE_FAR = 15.0         # 원거리 기본 %/s
RISE_HEAR_WALK = 9.0    # 발소리만 들렸을 때 %/s
RISE_HEAR_RUN = 21.0
FALL = 26.0
PICKUP_NOISE = 6.0

# ---- 자고 있는 사람
SLEEP_NEAR = 260.0      # 이 안으로 들어가면 게이지가 오른다 (음식 166px → 반드시 안쪽)
RISE_SLEEP = 40.0       # 자는 사람 근접 기본 %/s (기존 46에서 완만하게)
SLEEP_BOOST = 1.7       # d=0 이면 RISE_SLEEP * 2.7 (기존 3.0배에서 완만하게)

# ---- 텐트
DOOR_LOCK = 0.6         # 들어가고 나온 직후 출입구 재입력 방지

# ---- 2번 맵 낚싯배 / 낚시
BOAT_SPEED = 190.0      # WASD / 방향키로 배를 조종하는 속도
BOAT_HULL_HALF_W = 98.0 # 배 그림 반폭 — 물 영역 좌우 끝에 배를 붙일 때 사용
BOAT_HULL_HALF_H = 42.0 # 배 그림 반높이 — 물 영역 위아래 끝에 배를 붙일 때 사용
BOARD_RADIUS = 150.0    # 부두 위에서 바로 옆 물에 매어진 배까지 탑승 가능 거리
BOAT_HALF_W = 46.0      # 배 안에서 움직일 수 있는 가로 반폭
BOAT_HALF_H = 17.0      # 배 안에서 움직일 수 있는 세로 반폭
FISH_TIME = 1.8         # E 홀드로 게이지가 차는 시간 (더 오래 기다려야 한다)
FISH_ZONE_W = 0.14      # 움직이는 초록 구간 폭 (게이지 비율, 더 좁아졌다)
FISH_ZONE_SPEED = 2.9   # 초록 구간이 왕복하는 속도 (더 빠르게 지나간다)
FISH_PATIENCE = 2.4     # 걸린 뒤 이 시간 넘게 떼지 않으면 줄이 끊긴다 (한 바퀴는 보장)
FISH_COOLDOWN = 0.65    # 한 번 낚은 뒤 다시 시도할 수 있는 시간
FISH_ANIM = 1.2         # 물고기가 떠오르는 연출 시간
FISH_NOISE = 26.0       # 낚시 성공 시 발소리 대신 퍼지는 소음

# ---- 3번 맵 심야 푸드트럭 주문 (메뉴 선택 → 카운트 → 글자 테스트 → 접시 셔플)
# 쉬운 단어는 빼고, 영어 메뉴 이름 아래에 한글 뜻을 함께 보여준다.
MENU_ITEMS = (
    {"word": "CHOWDER", "meaning": "조개 수프"},
    {"word": "GAZPACHO", "meaning": "스페인 차가운 수프"},
    {"word": "BISQUE", "meaning": "비스크 수프"},
)
MENU_WORD = MENU_ITEMS[0]["word"]   # 기본 선택 메뉴 (이전 세이브 호환용)
ORDER_TALK_TIME = 3.6       # 글자 입력 성공 후 피코 말풍선 → 요리사 속마음 말풍선 (조리 전)
ORDER_TALK_PICO = 1.8       # 이 시간까지는 피코의 말풍선, 이후에는 요리사의 속마음
ORDER_COUNTDOWN = 3.0       # 메뉴 확정 후 글자 입력 전 카운트
ORDER_TIME = 2.5            # 오타 없이 입력해야 하는 제한 시간
ORDER_COOK_TIME = 3.0       # 글자 입력 성공 후 조리·서빙·덮기 장면 전체 시간
ORDER_COOK_SERVE_AT = 1.0   # 이 시간부터 진짜 수프를 가운데 접시에 담아 보여준다
ORDER_COOK_COVER_AT = 2.2   # 이 시간부터 접시를 덮는다
ORDER_SHUFFLE_SWAPS = 5     # 접시 섞기 횟수
ORDER_SHUFFLE_DUR = 0.32    # 한 번 섞는 애니메이션 시간
ORDER_PICK_TIME = 3.8       # 섞인 뒤 접시를 고를 수 있는 시간
ORDER_FAIL_GAUGE = 50.0     # 오타/시간 초과/틀린 접시 시 감지 게이지 상승
ORDER_CUT_GAUGE = 30.0      # 새치기(사이드 규칙) 시 추가 상승
ORDER_COOLDOWN = 0.8        # 실패 후 다시 주문할 수 있는 시간
ORDER_GRACE = 4.0           # 주문 성공 후 맵으로 나와도 잠깐 발각되지 않는 시간
ORDER_OK_TOAST = 2.6        # 음식 획득 성공 토스트를 크게 띄우는 시간
ORDER_NOISE = 6.0           # 주문 성공 시 퍼지는 작은 소음

# ---- 오프닝 (동굴에서 깨어나 밖으로 나오는 영상, assets/opening 의 JPEG 프레임)
OPENING_FPS = 24
OPENING_FRAMES = 470
OPENING_DUR = OPENING_FRAMES / OPENING_FPS
OPENING_SKIP_HINT_AT = 1.0   # 이 시간부터 화면 오른쪽 아래에 E 건너뛰기 안내를 보여준다
ENDING_FPS = 24              # 엔딩 영상 (make_ending.py 가 assets/ending 에 만든다)
ENDING_FRAMES = 432
ENDING_DUR = ENDING_FRAMES / ENDING_FPS
HELP_TEXT = ("help_text_goal.png", "help_text_detect.png", "help_text_map1.png",
             "help_text_map2.png", "help_text_map3.png")         # 게임 소개 글 (쪽마다)
HELP_SHOT = ("help_shot_map1.png", "help_shot_gauge.png", "help_shot_map1.png",
             "help_shot_map2.png", "help_shot_map3.png")         # 글 옆 게임 화면 캡처
HELP_PAGES = len(HELP_TEXT) + 1  # 마지막 쪽은 피코 소개 (게임 시작 버튼이 함께 나온다)
# 메인 화면 그림(assets/title_screen.png, 1672×941)에 그려진 버튼 가운데 좌표
TITLE_IMG = (1672, 941)
TITLE_BTN_START = (837.5, 542.5)     # START = 게임 시작
TITLE_BTN_HELP = (838, 643.5)        # SETTINGS 자리 = 설정 화면
TITLE_BTN_QUIT = (838, 734.5)        # QUIT 자리 = 게임 종료

# ---- 썩은 음식
GOOD_OUTDOOR = 2        # 1·2번 맵의 야외 정상 음식 수
GOOD_OUTDOOR_BY_MAP = (2, 2, 2)
#       1번 맵: 야외 4개 중 2개 썩음 + 텐트 음식 1개(정상·필수) = 정상 3개
#       2번 맵: 야외 4개(생선 제외) 중 2개 썩음 + 낚시 생선 1개 = 정상 3개
#       3번 맵: 야외 4개 중 3개 썩음 + 푸드트럭 주문 수프 1개 = 정상 2개

# ---- 추격
CHASE_SPEED = 240.0     # 달리기(320)보다 느리다 → 달리면 따돌릴 수 있다
CHASE_HOLD = 100.0      # 추격 중 게이지 상한
CHASE_FALL = 24.0       # 시야에서 벗어나면 게이지가 내려가는 속도
CHASE_ESCAPE = 34.0     # 게이지가 이 아래로 떨어지면 추격 종료
CHASE_GIVEUP = 1.7      # 이 시간 동안 못 보면 포기
CHASE_MAX = 9.0         # 최대 추격 시간
CATCH_DIST = 46.0       # 이 안까지 붙으면 잡힌다


def _food_layout():
    """음식 전역 인덱스 — 캠핑장 야외 음식 다음에 그 텐트 음식이 온다."""
    order, base, n = [], [], 0
    for m in MAPS:
        base.append(n)
        kinds = [k for (k, _, _) in m["foods"]]
        if m.get("tent"):
            kinds.append(m["tent"]["food"][0])
        if m.get("truck"):
            kinds.append(m["truck"]["food"][0])
        order.extend(kinds)
        n += len(kinds)
    return order, base


FOOD_ORDER, FOOD_BASE = _food_layout()
FOOD_BASES = FOOD_BASE + [len(FOOD_ORDER)]

# 맵의 마지막 음식 = 진짜 음식 (숲속 마시멜로 / 호숫가 샌드위치 / 축제 수프).
# 절대 썩지 않고, 이걸 먹어야만 맵이 클리어된다 → 3개 맵에서 진짜 음식 3개.
REAL_INDICES = tuple(FOOD_BASES[i + 1] - 1 for i in range(len(MAPS)))
REAL_SET = frozenset(REAL_INDICES)

LAKE_MAP = 1                    # 호숫가 — 텐트 대신 낚싯배가 있는 맵
TRUCK_MAP = 2                   # 야간 축제 — 조리 부스 없이 푸드트럭 주문
FISH_INDEX = REAL_INDICES[LAKE_MAP]   # 생선 = 호수에서 낚시로만 얻는 진짜 음식
SOUP_INDEX = REAL_INDICES[TRUCK_MAP]  # 수프 = 카운터에서 글자로 주문해야 얻는 진짜 음식

HUD_SLOTS = len(FOOD_ORDER)     # 상단 음식 칸 수 (15칸 유지)

PROP_SPECS = {
    # name: (solid w,h / cover w,h or None / pad / shadow w)
    "prop_tree":       dict(solid=(34, 24), cover=(104, 132), pad=2, shadow=110),
    "prop_pine":       dict(solid=(30, 22), cover=(96, 122), pad=2, shadow=96),
    "prop_bush":       dict(solid=(0, 0), cover=(92, 74), pad=2, shadow=84,
                            hide=True, sprite=(90, 56)),
    "prop_rock":       dict(solid=(52, 26), cover=None, pad=2, shadow=66),
    "prop_tent":       dict(solid=(150, 64), cover=(168, 120), pad=8, shadow=150),
    "prop_tent_teal":  dict(solid=(150, 64), cover=(168, 120), pad=8, shadow=150),
    "prop_fire":       dict(solid=(54, 26), cover=None, pad=2, shadow=62),
    "prop_table":      dict(solid=(100, 30), cover=(104, 42), pad=2, shadow=104),
    "prop_cooler":     dict(solid=(44, 24), cover=None, pad=2, shadow=54),
    "prop_log":        dict(solid=(88, 22), cover=None, pad=2, shadow=92),
    "prop_booth":      dict(solid=(200, 58), cover=(212, 156), pad=6, shadow=196),
    "prop_booth_teal": dict(solid=(200, 58), cover=(212, 156), pad=6, shadow=196),
    "prop_booth_amber": dict(solid=(200, 58), cover=(212, 156), pad=6, shadow=196),
    "prop_lantern":    dict(solid=(18, 12), cover=None, pad=2, shadow=0, glow=132),
    "prop_crate":      dict(solid=(46, 26), cover=None, pad=2, shadow=52),
    "prop_speaker":    dict(solid=(40, 18), cover=None, pad=2, shadow=48),
    "prop_bench":      dict(solid=(104, 20), cover=None, pad=2, shadow=104),
    "prop_grill":      dict(solid=(60, 22), cover=None, pad=2, shadow=64),
    "prop_sleepbag":   dict(solid=(0, 0), cover=None, pad=2, shadow=118),
    "prop_sleeper":    dict(solid=(0, 0), cover=None, pad=2, shadow=0),
    # 텐트 장식 소품 — 통과는 못 하지만 시야 차단·은신 기능은 없다
    "prop_backpack":   dict(solid=(48, 60), cover=None, pad=1, shadow=44),
    "prop_rollmat":    dict(solid=(88, 24), cover=None, pad=1, shadow=80),
    "prop_mug":        dict(solid=(24, 28), cover=None, pad=1, shadow=24),
    "prop_book":       dict(solid=(36, 20), cover=None, pad=1, shadow=36),
    "prop_stool":      dict(solid=(40, 34), cover=None, pad=1, shadow=40),
    "prop_rope":       dict(solid=(60, 20), cover=None, pad=1, shadow=60),
    "prop_firstaid":   dict(solid=(44, 28), cover=None, pad=1, shadow=44),
}


# ---------------------------------------------------------------- geometry
def circle_rect(cx, cy, r, rect):
    x0, y0, x1, y1 = rect
    nx = max(x0, min(cx, x1))
    ny = max(y0, min(cy, y1))
    return (cx - nx) ** 2 + (cy - ny) ** 2 < r * r


def seg_hits_rect(x1, y1, x2, y2, rect):
    """선분이 사각형과 교차하면 True (Liang-Barsky)."""
    xmin, ymin, xmax, ymax = rect
    dx, dy = x2 - x1, y2 - y1
    p = (-dx, dx, -dy, dy)
    q = (x1 - xmin, xmax - x1, y1 - ymin, ymax - y1)
    t0, t1 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if pi == 0:
            if qi < 0:
                return False
        else:
            t = qi / pi
            if pi < 0:
                if t > t1:
                    return False
                if t > t0:
                    t0 = t
            else:
                if t < t0:
                    return False
                if t < t1:
                    t1 = t
    return True


def rect_at(x, y, w, h):
    """발밑 중앙 (x,y) 기준 사각형."""
    return (x - w / 2, y - h, x + w / 2, y)


def in_rect(x, y, rect):
    x0, y0, x1, y1 = rect
    return x0 <= x <= x1 and y0 <= y <= y1


def path_markers(points, spacing=54.0):
    """출구까지 이어지는 길 위의 표지 좌표를 일정 간격으로 뽑는다."""
    out = []
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        d = math.hypot(x2 - x1, y2 - y1)
        n = max(1, int(d // spacing))
        for i in range(n + 1):
            t = i / n
            out.append((x1 + (x2 - x1) * t, y1 + (y2 - y1) * t))
    return out


# ---------------------------------------------------------------- entities
class Player:
    RADIUS = 15

    def __init__(self, x, y):
        self.x, self.y = float(x), float(y)
        self.dir = "down"
        self.frame = 0
        self.anim = 0.0
        self.moving = False
        self.sprinting = False
        self.sitting = False
        self.speed = WALK_SPEED
        self.moved = 0.0

    def update(self, dt, hold, solids, no_go):
        if self.sitting:
            # 수풀에 앉아 있으면 움직이지 않는다 — 발소리도 나지 않는다
            self.moving = False
            self.sprinting = False
            self.speed = 0.0
            self.moved = 0.0
            self.anim = 0.0
            self.frame = 0
            return
        dx = (1 if "right" in hold else 0) - (1 if "left" in hold else 0)
        dy = (1 if "down" in hold else 0) - (1 if "up" in hold else 0)
        self.moving = bool(dx or dy)
        self.sprinting = self.moving and "sprint" in hold
        speed = RUN_SPEED if self.sprinting else WALK_SPEED
        self.speed = speed
        ox, oy = self.x, self.y
        if self.moving:
            ln = math.hypot(dx, dy)
            dx, dy = dx / ln, dy / ln
            if abs(dx) >= abs(dy):
                self.dir = "right" if dx > 0 else "left"
            else:
                self.dir = "down" if dy > 0 else "up"
            nx = self.x + dx * speed * dt
            if self._free(nx, self.y, solids, no_go):
                self.x = nx
            ny = self.y + dy * speed * dt
            if self._free(self.x, ny, solids, no_go):
                self.y = ny
            self.anim += dt * (1.5 if self.sprinting else 1.0)
            self.frame = int(self.anim / 0.14) % 2
        else:
            self.anim = 0.0
            self.frame = 0
        self.moved = math.hypot(self.x - ox, self.y - oy)

    def _free(self, x, y, solids, no_go):
        if not (36 <= x <= W - 36 and 128 <= y <= H - 18):
            return False
        for r in solids:
            if circle_rect(x, y, self.RADIUS, r):
                return False
        for r in no_go:
            if circle_rect(x, y, self.RADIUS, r):
                return False
        return True


class Camper:
    def __init__(self, data):
        self.path = [tuple(p) for p in data["path"]]
        self.x, self.y = self.path[0]
        self.idx = 1 % len(self.path)
        self.speed = data.get("speed", 50)
        self.wait = data.get("wait", 0.8)
        self.variant = data.get("variant", 0)
        self.sit = data.get("sit", False)
        self.angler = data.get("angler", False)   # 호숫가에 앉아 낚시하는 사람
        self.cook = data.get("cook", False)       # 푸드트럭에서 냄비를 젓는 사람
        self.customer = data.get("customer", False)  # 카운터에 줄 선 손님 (새치기 판정용)
        self.chat = data.get("chat")              # 서로 얘기하는 두 사람: 0·1 (번갈아 말한다)
        self.scan = data.get("scan", 0.55)
        self.alarm = 0.0
        self.t = 0.0
        self.timer = 0.0
        self.frame = 0
        self.anim = 0.0
        f = data.get("facing")
        self.base = math.atan2(f[1], f[0]) if f else 0.0
        self.chat_face = self.base if self.chat is not None else None
        self.angle = self.base
        self.mode = "patrol"      # patrol / chase / return
        self.lost = 0.0           # 추격 중 시야를 놓친 시간
        self.chase_t = 0.0
        self.ret = 0              # 복귀 목표 경로 index
        self.heard = False
        self.napper = data.get("sleep", False)
        self.sleeping = self.napper
        self.home = self.path[0]

    # ---------------------------------------------------------- 상태
    def dist_to(self, p):
        return math.hypot(p.x - self.x, (p.y - 24) - (self.y - 26))

    def begin_chase(self):
        self.mode = "chase"
        self.lost = 0.0
        self.chase_t = 0.0
        self.alarm = 1.0
        self.sleeping = False      # 자다가 깬다

    def give_up(self):
        self.mode = "return"
        self.ret = self.nearest_node()
        self.alarm = 0.0

    def nearest_node(self):
        best, bd = 0, 1e9
        for i, (x, y) in enumerate(self.path):
            d = math.hypot(x - self.x, y - self.y)
            if d < bd:
                bd, best = d, i
        return best

    def hears(self, p, radius):
        if radius <= 0 or self.sleeping:
            return False
        d = math.hypot(p.x - self.x, (p.y - 24) - (self.y - 26))
        return d <= radius

    def look_at(self, p):
        self.angle = math.atan2((p.y - 24) - (self.y - 26), p.x - self.x)
        self.base = self.angle

    def _free(self, x, y, solids):
        if not (24 <= x <= W - 24 and 120 <= y <= H - 14):
            return False
        for r in solids:
            if circle_rect(x, y, 20.0, r):
                return False
        return True

    def move_toward(self, tx, ty, dt, speed, solids):
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if d < 2:
            return 0.0
        self.angle = math.atan2(dy, dx)
        self.base = self.angle
        step = min(d, speed * dt)
        ux, uy = dx / d * step, dy / d * step
        if self._free(self.x + ux, self.y + uy, solids):
            self.x += ux
            self.y += uy
        elif not self._free(self.x, self.y, solids):
            # 순찰 중 소품 안에 들어가 버린 경우 충돌 검사 없이 빠져나온다 (그대로 두면 영영 멈춘다)
            self.x += ux
            self.y += uy
        else:                      # 소품에 걸리면 축별로 미끄러진다
            if self._free(self.x + ux, self.y, solids):
                self.x += ux
            if self._free(self.x, self.y + uy, solids):
                self.y += uy
        self.anim += dt
        self.frame = int(self.anim / 0.20) % 2
        return step

    def update(self, dt):
        self.t += dt
        self.alarm = max(0.0, self.alarm - dt * 3.0)
        if self.sleeping:
            self.frame = int(self.t * 0.9) % 2      # 천천히 숨쉬는 느낌
            return
        if self.mode != "patrol":
            return
        if self.chat is not None:
            self.base = self.chat_face      # 얘기하는 자세로 돌아가서 서로 마주 본다
        if self.cook:
            # 냄비를 젓는 2.5초 / 방 안을 보는 2.5초를 번갈다.
            self.angle = self.base if (self.t % 5.0) < 2.5 else self.base + math.pi
            self.frame = int(self.t * 2) % 2
            return
        if self.sit or len(self.path) == 1:
            self.angle = self.base + math.sin(self.t * 0.9) * (self.scan * 0.5 if self.sit else self.scan)
            self.frame = 0
            return
        if self.timer > 0:
            self.timer -= dt
            self.angle = self.base + math.sin(self.t * 1.7) * self.scan
            self.frame = 0
            return
        tx, ty = self.path[self.idx]
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if d < 5:
            self.idx = (self.idx + 1) % len(self.path)
            self.timer = self.wait
            self.anim = 0.0
            self.frame = 0
            return
        self.angle = math.atan2(dy, dx)
        self.base = self.angle
        step = min(d, self.speed * dt)
        self.x += dx / d * step
        self.y += dy / d * step
        self.anim += dt
        self.frame = int(self.anim / 0.20) % 2

    def sees(self, p, covers):
        if self.sleeping:
            return None
        dx = p.x - self.x
        dy = (p.y - 24) - (self.y - 26)
        d = math.hypot(dx, dy)
        if d > FAR:
            return None
        if self.chat is not None:
            # 얘기에 빠져 있어서 아주 가까이 와야만 알아챈다.
            return "near" if d <= 60.0 else None
        if d <= NEAR:
            return "near"
        a = math.atan2(dy, dx)
        diff = abs((a - self.angle + math.pi) % (2 * math.pi) - math.pi)
        if diff > HALF_FOV:
            return None
        ex, ey = self.x, self.y - 26
        for r in covers:
            if seg_hits_rect(ex, ey, p.x, p.y - 24, r):
                return None
        return "far"

    def facing(self):
        c, s = math.cos(self.angle), math.sin(self.angle)
        if abs(c) >= abs(s):
            return "right" if c > 0 else "left"
        return "down" if s > 0 else "up"


class Prop:
    def __init__(self, name, x, y, scale):
        spec = PROP_SPECS[name]
        self.name, self.x, self.y, self.scale = name, x, y, scale
        sw, sh = spec["solid"]
        self.solid = rect_at(x, y, sw * scale, sh * scale) if sw > 0 else None
        self.cover = rect_at(x, y, *spec["cover"]) if spec["cover"] else None
        self.pad = spec["pad"]
        self.shadow = spec["shadow"]
        self.glow = spec.get("glow", 0)
        self.hide = spec.get("hide", False)
        self.sprite = spec.get("sprite")

    def hide_rect(self):
        """수풀 잎에 실제로 가려지는 영역 (발 위치 기준)."""
        if not self.sprite:
            return None
        w, h = self.sprite
        return (self.x - w * self.scale / 2 + 6, self.y - h * self.scale + 2,
                self.x + w * self.scale / 2 - 6, self.y - 2)


class Food:
    def __init__(self, kind, x, y, index):
        self.kind, self.x, self.y, self.index = kind, float(x), float(y), index
        self.collected = False
        self.t = (index * 1.7) % 6.28


class Game:
    def __init__(self, seed=None, opening=False):
        self.seed = seed            # 테스트에서 썩은 음식 배치를 고정할 수 있다
        self.images = {}
        base = os.path.dirname(os.path.abspath(__file__))
        if base not in os.sys.path:
            os.sys.path.insert(0, base)
        os.chdir(base)          # pico2d 는 상대 경로로 이미지를 읽는다
        self.paused = False
        self.pause_sel = 0           # 0 계속 실행 · 1 다시 실행 · 2 메인 화면으로 · 3 게임 종료 · 4 사운드 조절
        self.win_sel = 0             # 게임 성공 화면: 0 다시 실행하기 · 1 끝내기
        self.quit_requested = False
        self.volume_steps = 10       # 사운드 조절 단계 (0~10)
        self.bgm_steps = 10          # 설정 화면의 배경음 단계 (0~10)
        self.sfx_steps = 10          # 설정 화면의 효과음 단계 (0~10)
        self.settings_sel = 0        # 설정 화면 선택: 0 배경음, 1 효과음, 2 뒤로
        self.sfx_base = {}
        self.sfx = {}
        self.snore_channel = None
        for name, vol in (("sfx_tiptoe", 35), ("sfx_step_run", 92), ("sfx_snore", 127),
                          ("sfx_rustle", 30), ("sfx_fish_jump", 80),
                          ("sfx_pickup_good", 70), ("sfx_pickup_bad", 70),
                          ("sfx_mumble", 80)):
            try:
                w = load_wav(os.path.join("assets", name + ".wav"))
                self.sfx_base[name] = vol
                w.set_volume(int(vol * self.master_volume()))
                self.sfx[name] = w
            except Exception:
                pass            # 사운드 장치가 없어도 게임은 돈다
        self.bgm = {}
        self.bgm_now = None
        for i in range(len(MAPS)):
            try:
                m = load_music(os.path.join("assets", "bgm_map%d.wav" % (i + 1)))
                m.set_volume(int(36 * self.master_volume()))
                self.bgm[i] = m
            except Exception:
                pass
        self.reset()
        self.opening_t = 0.0
        self.opening_ch = None
        self.opening_frame = (-1, None)
        self.ending_t = 0.0
        self.ending_ch = None
        self.ending_frame = (-1, None)
        self.ending_wav = None
        self.title_sel = 0            # 메인 메뉴 선택: 0 게임 시작, 1 게임 소개
        self.help_page = 0            # 게임 소개 페이지
        if opening and os.path.exists(os.path.join("assets", "opening", "f00000.jpg")):
            self.state = "title"

    def master_volume(self):
        return self.volume_steps / 10.0

    def _apply_volume(self):
        for name, w in self.sfx.items():
            w.set_volume(int(self.sfx_base.get(name, 64) * self.master_volume() * self.sfx_ratio()))
        self._apply_bgm_volume()

    def sfx_ratio(self):
        return self.sfx_steps / 10.0

    def bgm_ratio(self):
        return self.bgm_steps / 10.0

    def _apply_bgm_volume(self):
        """텐트 안에서는 배경음을 낮춰 코골이가 잘 들리게 한다."""
        factor = 0.4 if getattr(self, "in_tent", False) else 1.0
        for m in self.bgm.values():
            m.set_volume(int(36 * self.master_volume() * self.bgm_ratio() * factor))

    def _set_audio_paused(self, on):
        """일시정지하면 배경음과 효과음을 함께 멈추고, 풀면 같은 위치에서 이어 재생한다."""
        if on:
            Mix_PauseMusic()
            Mix_Pause(-1)
        else:
            Mix_ResumeMusic()
            Mix_Resume(-1)

    def _halt_audio(self):
        Mix_HaltMusic()
        Mix_HaltChannel(-1)

    def _update_pause(self, press, menu_move):
        """일시정지 메뉴: W/S로 고르고, E로 실행, 사운드 조절은 A/D로 바꾼다."""
        if "menu_up" in press:
            self.pause_sel = (self.pause_sel - 1) % 5
        if "menu_down" in press:
            self.pause_sel = (self.pause_sel + 1) % 5
        if menu_move and self.pause_sel == 4:
            self.volume_steps = max(0, min(10, self.volume_steps + menu_move))
            self._apply_volume()
        if "collect" in press:
            if self.pause_sel == 0:
                self.paused = False
                self._set_audio_paused(False)
            elif self.pause_sel == 1:
                self.paused = False
                self._set_audio_paused(False)
                self.reset()
            elif self.pause_sel == 2:
                self.paused = False
                self.reset()
                self._halt_audio()
                self.state = "title"
                self.title_sel = 0
            elif self.pause_sel == 3:
                self.quit_requested = True

    def render_pause(self):
        self.img("pause_overlay.png").draw(W / 2, H / 2, W, H)
        self.img("pause_panel.png").draw(W / 2, H / 2, 460, 500)
        buttons = (("resume", 470), ("restart", 405), ("menu", 340), ("quit", 275), ("sound", 210))
        for i, (key, y) in enumerate(buttons):
            suffix = "_sel" if i == self.pause_sel else ""
            self.img("pause_btn_%s%s.png" % (key, suffix)).draw(W / 2, y, 340, 60)
        for i in range(10):
            x0 = 473 + i * 34
            col = (233, 166, 63) if i < self.volume_steps else (58, 70, 62)
            draw_rectangle(x0, 160, x0 + 28, 180, *col, filled=True)
        self.img("pause_hint.png").draw(W / 2, 130, 460, 40)

    def _start_opening(self):
        """처음 실행할 때 동굴 오프닝을 보여준다 (프레임은 JPEG, 소리는 WAV)."""
        self.state = "opening"
        self.opening_t = 0.0
        try:
            w = load_wav(os.path.join("assets", "opening", "opening_audio.wav"))
            w.set_volume(int(90 * self.master_volume()))
            self.opening_ch = Mix_PlayChannel(-1, w.wav, 0)
            self.opening_wav = w
        except Exception:
            self.opening_ch = None

    def _end_opening(self):
        if self.opening_ch is not None:
            Mix_HaltChannel(self.opening_ch)
            self.opening_ch = None
        self.opening_frame = (-1, None)
        self.state = "intro"
        self.timer = 2.2

    def _update_menu(self, press):
        if self.state == "title":
            if "menu_up" in press:
                self.title_sel = (self.title_sel - 1) % 3
            if "menu_down" in press:
                self.title_sel = (self.title_sel + 1) % 3
            if "collect" in press:
                if self.title_sel == 0:
                    self.state = "help"
                    self.help_page = 0
                elif self.title_sel == 1:
                    self.state = "settings"
                    self.settings_sel = 0
                else:
                    self.quit_requested = True
            return
        if self.state == "settings":
            if "pause" in press or ("collect" in press and self.settings_sel == 2):
                self.state = "title"
                return
            if "menu_up" in press:
                self.settings_sel = (self.settings_sel - 1) % 3
            if "menu_down" in press:
                self.settings_sel = (self.settings_sel + 1) % 3
            step = (1 if "menu_right" in press else 0) - (1 if "menu_left" in press else 0)
            if step and self.settings_sel == 0:
                self.bgm_steps = max(0, min(10, self.bgm_steps + step))
                self._apply_volume()
            elif step and self.settings_sel == 1:
                self.sfx_steps = max(0, min(10, self.sfx_steps + step))
                self._apply_volume()
            return
        if "pause" in press:
            self.state = "title"
            return
        if "menu_left" in press:
            self.help_page = max(0, self.help_page - 1)
        if "menu_right" in press or ("collect" in press and self.help_page < HELP_PAGES - 1):
            self.help_page = min(HELP_PAGES - 1, self.help_page + 1)
        elif "collect" in press:
            self._start_opening()

    def _draw_title(self):
        self.img("title_screen.png").draw(W / 2, H / 2, W, H)
        sx, sy = W / TITLE_IMG[0], H / TITLE_IMG[1]
        start_x, start_y = TITLE_BTN_START[0] * sx, H - TITLE_BTN_START[1] * sy
        if self.title_sel == 0:
            self.img("title_frame_start.png").draw(start_x, start_y, 272, 74)
        else:
            self.img("title_dim_start.png").draw(start_x, start_y, 264, 65)
            bx, by = (TITLE_BTN_HELP if self.title_sel == 1 else TITLE_BTN_QUIT)
            self.img("title_frame_help.png").draw(bx * sx, H - by * sy, 252, 62)
        if int(self.time * 2) % 2 == 0:
            self.img("title_prompt.png").draw(W / 2, 40, 360, 64)

    def _draw_settings(self):
        self.img("title_bg.png").draw_to_origin(0, 0)
        self.img("help_panel.png").draw(W / 2, H / 2, 900, 470)
        self.img("settings_title.png").draw(W / 2, H / 2 + 170, 200, 60)
        rows = (("settings_bgm", self.bgm_steps, 430), ("settings_sfx", self.sfx_steps, 330))
        for i, (name, steps, y) in enumerate(rows):
            suffix = "_on" if self.settings_sel == i else ""
            self.img(name + suffix + ".png").draw(W / 2 - 170, y, 220, 60)
            for j in range(10):
                x0 = W / 2 - 20 + j * 30
                col = (233, 166, 63) if j < steps else (58, 70, 62)
                draw_rectangle(x0, y - 12, x0 + 24, y + 12, *col, filled=True)
        suffix = "_on" if self.settings_sel == 2 else ""
        self.img("menu_back%s.png" % suffix).draw(W / 2, 200, 330, 76)

    def _draw_help(self):
        self.img("title_bg.png").draw_to_origin(0, 0)
        self.img("help_panel.png").draw(W / 2, H / 2 + 10, 900, 470)
        if self.help_page < len(HELP_TEXT):
            self.img(HELP_TEXT[self.help_page]).draw(W / 2 - 200, H / 2 + 10, 440, 380)
            self.img(HELP_SHOT[self.help_page]).draw(W / 2 + 230, H / 2 + 30, 380, 214)
        else:
            self.img("help_ape.png").draw(W / 2 - 200, H / 2 + 100, 160, 200)
            self.img("help_arrow.png").draw(W / 2, H / 2 + 100, 60, 40)
            self.img("pico_down_0.png").draw(W / 2 + 200, H / 2 + 100, 160, 200)
            self.img("help_profile.png").draw(440, H / 2 - 100, 480, 200)
        self.img("help_footer.png").draw(W / 2, 60, 520, 44)
        if self.help_page == HELP_PAGES - 1:
            self.img("menu_start_on.png").draw(940, 180, 300, 64)

    def _draw_opening(self):
        idx = min(OPENING_FRAMES - 1, int(self.opening_t * OPENING_FPS))
        if self.opening_frame[0] != idx:
            self.opening_frame = (idx, load_image(os.path.join("assets", "opening", "f%05d.jpg" % idx)))
        self.opening_frame[1].draw(W / 2, H / 2, W, H)
        if self.opening_t >= OPENING_SKIP_HINT_AT:
            self.img("hud_opening_skip.png").draw_to_origin(W - 244, 24)

    # ---------------------------------------------------------- assets
    def img(self, name):
        im = self.images.get(name)
        if im is None:
            im = load_image(os.path.join("assets", name))
            self.images[name] = im
        return im

    # ---------------------------------------------------------- setup
    def reset(self):
        self._snore(False)
        self.map_index = 0
        self.collected = set()
        self.gauge = 0.0
        self.time = 0.0
        self.toast_timer = 0.0
        self.toast_kind = "good"
        self.rotten_found = set()
        self.prompt_food = None
        self.fish_rng = random.Random((self.seed or 0) + 991)
        self._assign_rotten()
        self.load_map(0)
        self.state = "intro"
        self.timer = 2.2

    def _assign_rotten(self):
        """맵마다 야외 정상 음식 수를 고정하고 나머지를 썩힌다.

        1번 맵: 야외 4개 중 2개 정상 + 텐트 마시멜로(진짜 음식).
        2번 맵: 야외 4개(생선 제외) 중 2개 정상 + 낚시 생선(진짜 음식).
        3번 맵: 야외 4개 중 2개 정상 + 푸드트럭 주문 수프(진짜 음식).
        서브 맵의 진짜 음식은 절대 썩히지 않는다.
        """
        rng = random.Random(self.seed)
        self.rotten = set()
        for i, m in enumerate(MAPS):
            base = FOOD_BASES[i]
            outdoor = range(base, base + len(m["foods"]))
            # 생선은 호수에서 낚시로 얻으므로 야외 음식 계산에서 제외한다.
            candidates = [j for j in outdoor if j != FISH_INDEX]
            pool = [j for j in candidates if j != REAL_INDICES[i]]
            target = GOOD_OUTDOOR_BY_MAP[i]
            n_rotten = max(0, len(pool) - target)
            self.rotten.update(rng.sample(pool, min(n_rotten, len(pool))))

    def _play_bgm(self, i):
        """맵이 바뀔 때만 그 맵의 BGM으로 바꾼다. 텐트에 드나들 때는 같은 맵이라 그대로 둔다."""
        if i == self.bgm_now:
            return
        m = self.bgm.get(i)
        if m is not None:
            m.repeat_play()
            self.bgm_now = i

    def load_map(self, i):
        d = MAPS[i]
        self.map = d
        self.scene = d
        self._play_bgm(i)
        self.in_tent = False
        self.tent = None
        # 심야 푸드트럭 주문 상태 — 트럭 안으로 들어가지 않는다.
        self.order_active = False
        self.order_stage = "idle"      # idle/menu/talk/countdown/typing/cooking/shuffle/pick
        self.order_menu_index = 0
        self.order_talk_t = 0.0
        self.order_countdown = 0.0
        self.order_typed = ""
        self.order_time = 0.0
        self.order_cd = 0.0
        self.order_grace = 0.0
        self.order_cut = False
        self.order_cook_timer = 0.0
        self.order_shuffle_i = 0
        self.order_shuffle_t = 0.0
        self.order_shuffle_a = 0
        self.order_shuffle_b = 1
        self.order_pick_index = 0
        self.order_pick_time = 0.0
        self.order_plate_slots = [0, 1, 2]   # 슬롯별 접시 id, 진짜 음식은 id 0
        self.order_reveal = None            # pick 후 공개 상태
        self.prompt_truck = False
        self.props = [Prop(n, x, y, s) for (n, x, y, s) in d["props"]]
        self.solids = [p.solid for p in self.props if p.solid]
        self.covers = [p.cover for p in self.props if p.cover]
        self.hides = [p for p in self.props if p.hide]
        self.no_go = [tuple(r) for r in d["no_go"]]
        self.foods = [Food(k, x, y, FOOD_BASE[i] + j)
                      for j, (k, x, y) in enumerate(d["foods"])]
        # 수프도 전역 음식 목록(15칸)에 포함돼야 하지만, 주문 전에는 보이지 않는다.
        if d.get("truck"):
            k, fx, fy = d["truck"]["food"]
            self.foods.append(Food(k, fx, fy, FOOD_BASE[i] + len(d["foods"])))
        self._mark_taken()
        self.campers = [Camper(c) for c in d["campers"]]
        self.player = Player(*d["player"])
        self.door = d.get("tent_door")   # 푸드트럭은 문이 아니라 카운터 주문이다
        self.gauge = 0.0
        self.prompt_food = None
        self.prompt_door = False
        self.door_lock = 0.0
        self.hidden = False
        self.hidden_bush = None
        self.chaser = None
        self.noise = 0.0
        self.step_acc = 0.0
        self.chase_count = 0
        self.escaped = 0
        # 낚싯배 / 낚시 상태
        self.boat_mode = None          # None / "sailing" / "fishing"
        self.boat = None
        self.lake = None
        self.prompt_boat = False
        self.fishing = 0.0
        self.fish_hooked = False       # 게이지가 차서 E를 떼기를 기다리는 중
        self.fish_hold = 0.0
        self.fish_cd = 0.0
        self.fish_anim = 0.0
        self.fish_miss = False
        # 진짜 음식을 다 먹으면 출구가 열리고, 피코가 걸어가야 다음 맵으로 간다.
        self.exit_open = False
        self.prompt_exit = False

        # 2번 맵의 낚싯배는 처음부터 원래 부두에 매어 있다.
        if i == LAKE_MAP and d.get("boat"):
            bx, by = d["boat"]
            self.boat = {"x": float(bx), "y": float(by)}

    # ---------------------------------------------------------- 텐트 출입
    def tent_food_index(self, i=None):
        i = self.map_index if i is None else i
        t = MAPS[i].get("tent")
        if not t:
            return None
        return FOOD_BASE[i] + len(MAPS[i]["foods"])

    def map_complete(self):
        """현재 맵의 정상 음식을 모두 모았는가 — 낚시 맵에 있어도 맵 기준으로 판정."""
        i = self.map_index
        # 마지막 음식(진짜 음식)은 썩지도 않고 반드시 먹어야 한다
        if REAL_INDICES[i] not in self.collected:
            return False
        lo, hi = FOOD_BASES[i], FOOD_BASES[i + 1]
        # 썩은 음식은 카운트에서 제외 — 안 주워도 맵 클리어가 가능하다
        return all(j in self.collected for j in range(lo, hi) if j not in self.rotten)

    def real_eaten(self):
        """먹은 진짜 음식 개수 (0~3)."""
        return len(self.collected & REAL_SET)

    def remaining_food(self):
        """현재 맵에 남은 음식 개수 — 썩은 음식도 주우기 전까지는 남은 것으로 센다."""
        lo, hi = FOOD_BASES[self.map_index], FOOD_BASES[self.map_index + 1]
        taken = self.collected | self.rotten_found
        return sum(1 for j in range(lo, hi) if j not in taken)

    def normal_remaining(self):
        """현재 맵에 남은 정상 음식 개수 — 썩은 음식은 세지 않는다."""
        lo, hi = FOOD_BASES[self.map_index], FOOD_BASES[self.map_index + 1]
        taken = self.collected | self.rotten_found
        return sum(1 for j in range(lo, hi) if j not in taken and j not in self.rotten)

    def _rustle(self):
        w = self.sfx.get("sfx_rustle")
        if w is not None:
            w.play()

    def _snore(self, on):
        """코골이는 반복 재생하고, 텐트를 나가면 그 채널만 멈춘다."""
        w = self.sfx.get("sfx_snore")
        if w is None:
            return
        if on:
            if self.snore_channel is None:
                self.snore_channel = Mix_PlayChannel(-1, w.wav, -1)
        elif self.snore_channel is not None:
            Mix_HaltChannel(self.snore_channel)
            self.snore_channel = None

    def enter_tent(self):
        t = self.map["tent"]
        self._snore(True)
        self.in_tent = True
        self._apply_bgm_volume()
        self.tent = t
        self.scene = t
        self.props = [Prop(n, x, y, s) for (n, x, y, s) in t["props"]]
        self.solids = [p.solid for p in self.props if p.solid]
        self.covers = []
        self.hides = []
        self.no_go = [tuple(r) for r in t["no_go"]]
        k, fx, fy = t["food"]
        idx = self.tent_food_index()
        food = Food(k, fx, fy, idx)
        food.collected = idx in self.collected
        self.foods = [food]
        self.campers = [Camper(c) for c in t["campers"]]
        self.player = Player(*t["player"])
        self.door = t["door"]
        self.gauge = 0.0
        self.prompt_food = None
        self.prompt_door = False
        self.door_lock = DOOR_LOCK
        self.hidden = False
        self.hidden_bush = None
        self.chaser = None
        self.noise = 0.0
        self.step_acc = 0.0

    def _mark_taken(self):
        """이미 주운 음식(정상·썩은 음식 모두)은 맵을 다시 만들어도 사라진 채로 둔다."""
        taken = self.collected | self.rotten_found
        for f in self.foods:
            if f.index in taken:
                f.collected = True

    def exit_tent(self):
        self._snore(False)
        i = self.map_index
        self.load_map(i)
        self._mark_taken()
        self._apply_bgm_volume()
        ex, ey = self.map["tent_exit"]
        self.player.x, self.player.y = float(ex), float(ey)
        self.player.dir = "down"
        self.state = "playing"
        self.door_lock = DOOR_LOCK
        if self.map_complete():
            self._finish_map()      # 자동 전환 대신 출구를 연다

    # ---------------------------------------------------------- 심야 푸드트럭 주문
    def truck_food_index(self, i=None):
        """수프의 전역 인덱스 — 15칸 HUD의 마지막 칸."""
        if i is None:
            i = next((k for k, m in enumerate(MAPS) if m is self.map),
                     self.map_index)
        if not MAPS[i].get("truck"):
            return None
        return FOOD_BASE[i] + len(MAPS[i]["foods"])

    def at_truck_counter(self):
        t = self.map.get("truck")
        if t is None or self.chaser is not None:
            return False
        return in_rect(self.player.x, self.player.y, t["counter"])

    def customer_at_counter(self):
        """새치기 판정 — 카운터에 줄 선 손님이 있는가 (사이드 규칙)."""
        t = self.map.get("truck")
        if t is None:
            return False
        x0, y0, x1, y1 = t["counter"]
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        radius = t.get("customer_radius", 110.0)
        # 카운터에 줄 선 손님(customer)이 있을 때만 새치기다.
        # 단순히 근처를 지나가는 순찰 캠퍼는 새치기가 아니다.
        return any(c.customer and not c.sleeping
                   and math.hypot(c.x - cx, c.y - cy) <= radius
                   for c in self.campers)

    def menu_word(self):
        """지금 메뉴판에서 고른 영어 단어."""
        return MENU_ITEMS[self.order_menu_index]["word"]

    def start_order(self):
        """카운터 앞에서 E — 트럭에 들어가지 않고 1인칭 메뉴판을 연다."""
        t = self.map.get("truck")
        idx = self.truck_food_index()
        if (t is None or idx is None or idx in self.collected
                or self.chaser is not None or self.order_cd > 0
                or not self.at_truck_counter()):
            return False
        self.order_active = True
        self.order_stage = "menu"
        self.order_menu_index = 0
        self.order_countdown = ORDER_COUNTDOWN
        self.order_typed = ""
        self.order_time = 0.0
        self.order_cut = False
        self.player.sitting = False
        self.hidden = False
        self.noise = 0.0
        self.step_acc = 0.0
        return True

    def move_menu(self, direction):
        """메뉴판에서 A/D·좌우 방향키로 메뉴를 고른다."""
        if not self.order_active or self.order_stage != "menu":
            return False
        self.order_menu_index = (self.order_menu_index + direction) % len(MENU_ITEMS)
        return True

    def confirm_menu(self):
        """메뉴판에서 E — 주문하기 버튼을 누르면 3초 카운트가 시작된다."""
        if not self.order_active or self.order_stage != "menu":
            return False
        if self.customer_at_counter():
            # 새치기: 조리사가 힐끗 보고 감지 게이지가 오른다. 그래도 주문은 가능.
            self.order_cut = True
            self.gauge = min(100.0, self.gauge + ORDER_CUT_GAUGE)
            self.toast_kind = "cut"
            self.toast_timer = ORDER_OK_TOAST
            if self.gauge >= 100.0:
                self.start_chase()
                self._close_order()
                return False
        self.order_stage = "countdown"
        self.order_countdown = ORDER_COUNTDOWN
        self.order_typed = ""
        return True

    def update_talk(self, dt):
        """글자 입력 성공 후 피코가 메뉴를 말하고, 요리사가 속마음을 떠올린 뒤 조리를 시작한다."""
        self.update_campers(dt)
        for c in self.campers:
            c.heard = False
        if self.state != "playing" or self.chaser is not None:
            self._close_order()
            return
        self.order_talk_t += dt
        if self.order_talk_t >= ORDER_TALK_TIME:
            self._start_cooking()

    def _close_order(self):
        self.order_active = False
        self.order_stage = "idle"
        self.order_talk_t = 0.0
        self.order_countdown = 0.0
        self.order_typed = ""
        self.order_time = 0.0
        self.order_cook_timer = 0.0
        self.order_shuffle_i = 0
        self.order_shuffle_t = 0.0
        self.order_pick_time = 0.0
        self.order_reveal = None

    def begin_typing(self):
        """카운트가 끝나면 고른 메뉴의 글자 입력을 띄운다."""
        self.order_stage = "typing"
        self.order_typed = ""
        self.order_time = ORDER_TIME

    def update_countdown(self, dt):
        self.update_campers(dt)
        for c in self.campers:
            c.heard = False
        if self.state != "playing" or self.chaser is not None:
            self._close_order()
            return
        self.order_countdown = max(0.0, self.order_countdown - dt)
        if self.order_countdown <= 0.0:
            self.begin_typing()

    def begin_cooking(self):
        """글자 입력 성공 후 피코의 대사와 요리사의 속마음을 먼저 보여준다."""
        self.order_stage = "talk"
        self.order_talk_t = 0.0
        self.order_typed = ""
        self.order_time = 0.0
        self._play_sfx("sfx_mumble")

    def _start_cooking(self):
        self.order_stage = "cooking"
        self.order_cook_timer = ORDER_COOK_TIME

    def update_cooking(self, dt):
        self.update_campers(dt)
        for c in self.campers:
            c.heard = False
        if self.state != "playing" or self.chaser is not None:
            self._close_order()
            return
        self.order_cook_timer = max(0.0, self.order_cook_timer - dt)
        if self.order_cook_timer <= 0.0:
            self.begin_shuffle()

    def begin_shuffle(self):
        """사장님이 가운데 접시에 담아 보여준 음식을, 그 자리에서부터 섞는다."""
        self.order_stage = "shuffle"
        self.order_plate_slots = [1, 0, 2]   # id 0(진짜 음식)이 가운데에서 시작
        self.order_pick_index = 1
        self.order_pick_time = 0.0
        self.order_reveal = None
        self.order_shuffle_i = 0
        self.order_shuffle_t = 0.0
        self._next_shuffle_swap()

    def _next_shuffle_swap(self):
        a, b = random.sample([0, 1, 2], 2)
        self.order_shuffle_a = a
        self.order_shuffle_b = b

    def update_shuffle(self, dt):
        self.update_campers(dt)
        for c in self.campers:
            c.heard = False
        if self.state != "playing" or self.chaser is not None:
            self._close_order()
            return
        self.order_shuffle_t += dt
        if self.order_shuffle_t >= ORDER_SHUFFLE_DUR:
            a, b = self.order_shuffle_a, self.order_shuffle_b
            self.order_plate_slots[a], self.order_plate_slots[b] = (
                self.order_plate_slots[b], self.order_plate_slots[a])
            self.order_shuffle_i += 1
            self.order_shuffle_t = 0.0
            if self.order_shuffle_i >= ORDER_SHUFFLE_SWAPS:
                self.begin_pick()
            else:
                self._next_shuffle_swap()

    def begin_pick(self):
        self.order_stage = "pick"
        self.order_pick_time = ORDER_PICK_TIME
        self.order_pick_index = 1
        self.order_reveal = None

    def move_pick(self, direction):
        if not self.order_active or self.order_stage != "pick":
            return False
        self.order_pick_index = max(0, min(2, self.order_pick_index + direction))
        return True

    def confirm_pick(self):
        if not self.order_active or self.order_stage != "pick":
            return False
        chosen = self.order_plate_slots[self.order_pick_index]
        self.order_reveal = {
            "chosen": self.order_pick_index,
            "correct": chosen == 0,
        }
        if chosen == 0:
            self.finish_order()
        else:
            self.fail_order("wrong")
        return True

    def update_pick(self, dt):
        self.update_campers(dt)
        for c in self.campers:
            c.heard = False
        if self.state != "playing" or self.chaser is not None:
            self._close_order()
            return
        self.order_pick_time = max(0.0, self.order_pick_time - dt)
        if self.order_pick_time <= 0.0:
            self.fail_order("timeout")

    def update_order(self, dt, typed):
        """제한 시간 안에 고른 메뉴 단어를 오타 없이 입력하는지 검사한다.

        주문 화면은 1인칭 시점이라 순찰 시야·발소리·추격 감지가 전혀 없다.
        게이지 변화는 오타/시간초과/새치기 벌칙에서만 발생한다.
        """
        self.update_campers(dt)
        for c in self.campers:
            c.heard = False
        if self.state != "playing" or self.chaser is not None:
            self._close_order()
            return
        self.order_time = max(0.0, self.order_time - dt)
        word = self.menu_word()

        for ch in typed:
            ch = ch.upper()
            expected = word[len(self.order_typed)]
            if ch == expected:
                self.order_typed += ch
                if len(self.order_typed) == len(word):
                    self.begin_cooking()
                    return
            else:
                self.fail_order("typo")
                return

        if self.order_time <= 0.0:
            self.fail_order("timeout")

    def fail_order(self, reason):
        self._close_order()
        self.order_cd = ORDER_COOLDOWN
        self.gauge = min(100.0, self.gauge + ORDER_FAIL_GAUGE)
        if reason == "typo":
            self.toast_kind = "typo"
        elif reason == "wrong":
            self.toast_kind = "wrong"
        else:
            self.toast_kind = "timeout"
        self.toast_timer = ORDER_OK_TOAST
        if self.gauge >= 100.0:
            self.start_chase()

    def finish_order(self):
        self._close_order()
        self.prompt_truck = False
        idx = self.truck_food_index()
        self.collected.add(idx)
        for f in self.foods:
            if f.index == idx:
                f.collected = True
        self.gauge = min(100.0, self.gauge + ORDER_NOISE)
        self.order_grace = ORDER_GRACE
        self.toast_kind = "order_ok"
        self.toast_timer = ORDER_OK_TOAST
        if self.map_complete():
            self._finish_map()

    # ---------------------------------------------------------- 낚싯배 / 낚시
    def visible_foods(self):
        """호숫가의 생선과 푸드트럭 수프는 각각 이벤트로만 얻는다."""
        hidden = set()
        if self.map_index == LAKE_MAP and self.boat_mode is None:
            hidden.add(FISH_INDEX)
        if self.map.get("truck") and SOUP_INDEX not in self.collected:
            hidden.add(SOUP_INDEX)
        return [f for f in self.foods if f.index not in hidden]

    def board_boat(self):
        if self.map_index != LAKE_MAP or self.boat_mode is not None:
            return False
        bx, by = self.map["boat"]
        self.boat = {"x": float(bx), "y": float(by)}
        self.boat_mode = "sailing"
        self.player.x, self.player.y = bx, by
        self.player.sitting = False
        self.hidden = False
        self.chaser = None
        self.gauge = 0.0
        self.fishing = 0.0
        self.fish_hooked = False
        self.fish_hold = 0.0
        self.toast_kind = "boat"
        self.toast_timer = 1.1
        return True

    def enter_lake(self):
        """배가 호수 끝에 닿으면 낚시 전용 맵으로 전환된다."""
        lake = self.map["lake"]
        self.boat_mode = "fishing"
        self.lake = lake
        self.scene = lake
        bx, by = lake["boat"]
        self.boat = {"x": float(bx), "y": float(by)}
        self.player.x, self.player.y = bx, by
        self.player.sitting = False
        self.props, self.covers, self.hides = [], [], []
        self.solids, self.no_go = [], []
        self.campers = []
        self.foods = []
        self.door = None
        self.prompt_food = None
        self.prompt_door = False
        self.prompt_boat = False
        self.hidden = False
        self.hidden_bush = None
        self.chaser = None
        self.gauge = 0.0
        self.noise = 0.0
        self.fishing = 0.0
        self.fish_hooked = False
        self.fish_hold = 0.0

    def at_fishing_spot(self):
        """배가 낚시 맵 아래쪽 끝(2번 맵 부두로 돌아가는 지점)에 닿았는가."""
        if self.boat_mode != "fishing" or self.lake is None:
            return False
        _, _, _, bottom = self.water_rect()
        return self.boat["y"] >= bottom - BOAT_HULL_HALF_H - 10.0

    def at_home_dock(self):
        """배가 2번 맵 원래 부두에 매어 있는가."""
        bp = self.map.get("boat")
        return (bp is not None and self.boat is not None
                and math.hypot(bp[0] - self.boat["x"],
                               bp[1] - self.boat["y"]) < 24.0)

    def return_to_dock(self):
        """Q — 호숫가 아래쪽 끝에서 2번 맵으로 돌아온다. 배는 아직 탄 상태."""
        was_open = self.exit_open
        self.load_map(self.map_index)
        self.exit_open = was_open
        bx, by = self.map["boat"]
        self.boat = {"x": float(bx), "y": float(by)}
        self.boat_mode = "sailing"
        self.player.x, self.player.y = float(bx), float(by)
        self.player.dir = "down"
        self.player.sitting = False
        self.state = "playing"
        self.prompt_boat = False
        self.fishing = 0.0
        self.fish_hooked = False
        self.fish_hold = 0.0
        self.fish_cd = 0.0
        self.fish_anim = 0.0
        self.fish_miss = False
        self.toast_kind = "spot"
        self.toast_timer = 1.1
        self._mark_taken()

    def leave_boat(self):
        """Q — 원래 부두에서 하선한다. 배는 부두 자리에 그대로 둔다."""
        if self.boat is None:
            return
        bx, by = self.map["boat"]
        self.boat = {"x": float(bx), "y": float(by)}
        self.boat_mode = None
        self.lake = None
        self.scene = self.map
        # 배는 물에 그대로 두고, 사람은 부두 위 지정된 자리로 내린다.
        sx, sy = self.map.get("dock_stand", (bx, by - 72))
        self.player.x, self.player.y = float(sx), float(sy)
        self.player.dir = "down"
        self.player.sitting = False
        self.fishing = 0.0
        self.fish_hooked = False
        self.fish_hold = 0.0
        self.state = "playing"
        self.prompt_boat = False
        self._mark_taken()

    def clamp_to_boat(self):
        bx, by = self.boat["x"], self.boat["y"]
        self.player.x = max(bx - BOAT_HALF_W, min(bx + BOAT_HALF_W, self.player.x))
        self.player.y = max(by - BOAT_HALF_H, min(by + BOAT_HALF_H, self.player.y))

    def water_rect(self):
        """현재 장면에서 배가 다닐 수 있는 물 영역 (x0, y0, x1, y1)."""
        return self.scene.get("water", (0, 0, W, H))

    def clamp_boat_to_water(self):
        """배 그림 전체가 물 안에 들어오도록 중심 좌표를 제한한다."""
        x0, y0, x1, y1 = self.water_rect()
        self.boat["x"] = max(x0 + BOAT_HULL_HALF_W,
                             min(x1 - BOAT_HULL_HALF_W, self.boat["x"]))
        self.boat["y"] = max(y0 + BOAT_HULL_HALF_H,
                             min(y1 - BOAT_HULL_HALF_H, self.boat["y"]))

    def update_boat(self, dt, hold):
        # 항해 중이든 낚시 맵이든 WASD / 방향키로 배 자체를 조종한다.
        dx = (1 if "right" in hold else 0) - (1 if "left" in hold else 0)
        dy = (1 if "down" in hold else 0) - (1 if "up" in hold else 0)
        if dx or dy:
            ln = math.hypot(dx, dy)
            dx, dy = dx / ln, dy / ln
            self.boat["x"] += dx * BOAT_SPEED * dt
            self.boat["y"] += dy * BOAT_SPEED * dt
            if abs(dx) >= abs(dy):
                self.player.dir = "right" if dx > 0 else "left"
            else:
                self.player.dir = "down" if dy > 0 else "up"
            self.player.moving = True
            self.player.anim += dt
            self.player.frame = int(self.player.anim / 0.14) % 2
        else:
            self.player.moving = False
            self.player.anim = 0.0
            self.player.frame = 0
        self.player.sprinting = False

        # 육지 쪽으로는 절대 못 간다 — 물 영역 끝에서 멈춘다.
        self.clamp_boat_to_water()
        self.player.x, self.player.y = self.boat["x"], self.boat["y"]
        self.clamp_to_boat()

        if self.boat_mode == "sailing":
            # 육지 쪽(물 시작선)이 아니라 물의 먼 쪽 끝(화면 아래)에 닿아야 전환.
            _, _, _, water_bottom = self.water_rect()
            if self.boat["y"] >= water_bottom - BOAT_HULL_HALF_H - 0.01:
                self.enter_lake()
        elif self.boat_mode == "fishing":
            self.update_fishing(dt, hold)

    def fish_zone_center(self):
        """게이지 위를 왕복하는 초록 구간의 중심 (0~1)."""
        return 0.5 + 0.34 * math.sin(self.time * FISH_ZONE_SPEED)

    def fish_on_target(self):
        """가운데 낚시 바늘이 초록 구간 안에 있는가 — E를 떼는 순간 판정."""
        return abs(self.fish_zone_center() - 0.5) <= FISH_ZONE_W / 2.0

    def update_fishing(self, dt, hold):
        self.fish_anim = max(0.0, self.fish_anim - dt)
        self.fish_cd = max(0.0, self.fish_cd - dt)
        if FISH_INDEX in self.collected:
            self.fishing = 0.0
            self.fish_hooked = False
            return

        held = "collect" in hold
        if self.fish_hooked:
            self.fish_hold += dt
            if not held:
                # E를 뗀 순간 타이밍 판정 — 랜덤 도망은 없다.
                self.resolve_fishing(self.fish_on_target())
            elif self.fish_hold >= FISH_PATIENCE:
                self.resolve_fishing(False)     # 너무 오래 잡고 있으면 줄이 끊긴다
            return

        if held and self.fish_cd <= 0:
            self.fishing += dt / FISH_TIME
            if self.fishing >= 1.0:
                self.fishing = 1.0
                self.fish_hooked = True
                self.fish_hold = 0.0
        else:
            self.fishing = max(0.0, self.fishing - dt / FISH_TIME * 1.6)

    def resolve_fishing(self, success):
        self.fishing = 0.0
        self.fish_hooked = False
        self.fish_hold = 0.0
        self.fish_cd = FISH_COOLDOWN
        if not success:
            self.fish_miss = True
            self.toast_kind = "fish_miss"
            self.toast_timer = 1.1
            return
        self.fish_miss = False
        self.fish_anim = FISH_ANIM
        self.collected.add(FISH_INDEX)
        self.gauge = min(100.0, self.gauge + FISH_NOISE)
        self.toast_kind = "big"
        self.toast_timer = 1.1
        w = self.sfx.get("sfx_fish_jump")
        if w is not None:
            try:
                w.play()
            except Exception:
                pass
        if self.map_complete():
            self._finish_map()

    def goto_next_map(self):
        self.map_index += 1
        self.load_map(self.map_index)
        self.state = "intro"
        self.timer = 2.0

    def bush_at(self, x, y):
        """발밑 (x,y)가 수풀 잎 안이면 그 수풀 Prop 을 돌려준다."""
        for p in self.hides:
            r = p.hide_rect()
            if r and in_rect(x, y, r):
                return p
        return None

    def update_campers(self, dt):
        """캠핑객 순찰·귀환 이동 — 낚싯배를 탄 뒤에도 계속 움직인다."""
        for c in self.campers:
            c.heard = False
            if c.mode == "chase":
                continue
            if c.mode == "return":
                c.update(dt)
                tx, ty = c.path[c.ret]
                c.move_toward(tx, ty, dt, CHASE_SPEED * 0.5, self.solids)
                if math.hypot(tx - c.x, ty - c.y) < 8:
                    # 8px 안에서 멈추면 침낭(y=330)보다 위에 남을 수 있다.
                    # 그대로 두면 y 정렬에서 침낭이 위에 그려져 자는 사람을 가린다.
                    c.x, c.y = float(tx), float(ty)   # 침낭 위치에 정확히 눕힌다
                    c.mode = "patrol"
                    c.idx = (c.ret + 1) % len(c.path)
                    c.timer = c.wait
                    c.frame = 0
                    if c.napper:
                        c.sleeping = True      # 다시 눕는다
                continue
            c.update(dt)

    # ---------------------------------------------------------- update
    def update(self, dt, hold=frozenset(), press=frozenset(), typed="",
               menu_move=0):
        if self.state in ("title", "help", "settings"):
            self.time += dt
            self._update_menu(press)
            return
        if "pause" in press:
            self.paused = not self.paused
            self.pause_sel = 0
            self._set_audio_paused(self.paused)
            return
        if self.paused:
            self._update_pause(press, menu_move)
            return
        self.time += dt
        if "restart" in press:
            self.reset()
            return
        if self.toast_timer > 0:
            self.toast_timer = max(0.0, self.toast_timer - dt)

        if self.state == "opening":
            self.opening_t += dt
            if self.opening_t >= OPENING_DUR or "collect" in press:
                self._end_opening()
            return
        if self.state == "ending":
            self.ending_t += dt
            if self.ending_t >= ENDING_DUR or "collect" in press:
                self._end_ending()
            return
        if self.state == "intro":
            self.timer -= dt
            if self.timer <= 0:
                self.state = "playing"
            return
        if self.state == "win":
            self._update_win(press)
            return
        if self.state == "caught":
            return
        if self.state == "map_clear":
            self.timer -= dt
            if self.timer <= 0:
                self.goto_next_map()
            return

        # ---- playing
        if self.door_lock > 0:
            self.door_lock = max(0.0, self.door_lock - dt)
        self.order_cd = max(0.0, self.order_cd - dt)
        self.order_grace = max(0.0, self.order_grace - dt)

        # 심야 푸드트럭 주문 중에는 이동을 멈추고 주문 단계를 진행한다.
        if self.order_active:
            self.prompt_truck = False
            self.prompt_food = None
            self.prompt_door = False
            self.prompt_exit = False
            if self.order_stage == "menu":
                if menu_move:
                    self.move_menu(menu_move)
                if "collect" in press:
                    self.confirm_menu()
            elif self.order_stage == "talk":
                self.update_talk(dt)
            elif self.order_stage == "countdown":
                self.update_countdown(dt)
            elif self.order_stage == "typing":
                self.update_order(dt, typed)
            elif self.order_stage == "cooking":
                self.update_cooking(dt)
            elif self.order_stage == "shuffle":
                self.update_shuffle(dt)
            elif self.order_stage == "pick":
                if menu_move:
                    self.move_pick(menu_move)
                if "collect" in press:
                    self.confirm_pick()
                if self.order_active:
                    self.update_pick(dt)
            return

        # 카운터 앞에서 E — 주문 모드 시작 (트럭 안으로 들어가지 않는다).
        self.prompt_truck = (self.at_truck_counter()
                             and self.truck_food_index() not in self.collected
                             and self.order_cd <= 0)
        if self.prompt_truck and "collect" in press:
            self.start_order()
            return

        # Q: 낚싯배 타기 / 부두 복귀 / 원래 부두에서 하선
        if "boat" in press:
            if self.boat_mode == "fishing":
                # 호숫가 맵에서는 내리지 않고 2번 맵 원래 부두로 돌아간다.
                if self.at_fishing_spot():
                    self.return_to_dock()
                return
            if self.boat_mode == "sailing":
                # 하선은 원래 부두에 배를 매어 둔 뒤에만 가능하다.
                if self.at_home_dock():
                    self.leave_boat()
                return
            bp = self.map.get("boat")
            if (self.map_index == LAKE_MAP and bp is not None
                    and math.hypot(bp[0] - self.player.x,
                                   bp[1] - self.player.y) < BOARD_RADIUS):
                self.board_boat()
                return

        # 배에 탄 동안에는 WASD / 방향키로 배를 조종하고, 화면 끝에서 낚시 맵으로 간다
        if self.boat_mode is not None:
            self.prompt_boat = False
            self.prompt_food = None
            # 2번 맵 사람들은 배가 출발한 뒤에도 원래 순찰을 계속한다.
            self.update_campers(dt)
            self.update_boat(dt, hold)
            return

        # X: 수풀 안에서만 앉기 / 일어나기 토글
        if "sit" in press:
            if self.player.sitting:
                self.player.sitting = False
            elif self.bush_at(self.player.x, self.player.y) is not None:
                self.player.sitting = True
                self._rustle()

        self.player.update(dt, hold, self.solids, self.no_go)

        self.update_campers(dt)

        # 수풀 속에 몸을 숨겼는가 (수풀 잎에 발이 들어가면 은신)
        was_hidden = self.hidden
        self.hidden_bush = self.bush_at(self.player.x, self.player.y)
        if self.hidden_bush is None and self.player.sitting:
            self.player.sitting = False    # 수풀을 나오면 자동으로 일어난다
        self.hidden = self.hidden_bush is not None
        if self.hidden and not was_hidden:
            self._rustle()

        # 발소리 (걷기 작게 / 달리기 크게)
        self.update_noise(dt)

        # 소리를 들은 사람은 걸음을 멈추고 고개를 돌린다
        for c in self.campers:
            c.heard = False
            if c.mode != "patrol" or c.sleeping or c.cook or c.chat is not None:
                continue
            if c.hears(self.player, self.noise):
                c.heard = True
                c.look_at(self.player)
                c.alarm = 1.0
                if c.timer <= 0 and len(c.path) > 1:
                    c.timer = 0.35

        if self.chaser is not None:
            self.update_chase(dt)
        else:
            self.update_gauge(dt)
        if self.state != "playing":
            return

        # 출입구 앞인가
        self.prompt_door = (self.door is not None and self.door_lock <= 0
                            and in_rect(self.player.x, self.player.y, self.door))

        # 부두 바로 옆 물에 매어진 낚싯배 앞인가
        bp = self.map.get("boat")
        self.prompt_boat = (bp is not None and self.boat_mode is None
                            and math.hypot(bp[0] - self.player.x,
                                           bp[1] - self.player.y) < BOARD_RADIUS)

        # 열린 출구 앞에 서 있는가 — 배/텐트 안에서는 사용할 수 없다
        ex = self.map.get("exit")
        self.prompt_exit = (self.exit_open and ex is not None
                            and self.boat_mode is None and not self.in_tent
                            and in_rect(self.player.x, self.player.y, ex["rect"]))

        # 마지막 맵은 음식을 모으고 길을 걸어 출구에 닿으면 바로 엔딩 영상이 나온다
        if self.prompt_exit and self.map_index >= len(MAPS) - 1:
            self._start_ending()
            return

        # 텐트 안에서 쫓기면 문으로 도망칠 수 있다
        if self.in_tent and self.chaser is not None and self.prompt_door:
            self.exit_tent()
            return

        self.prompt_food = self.nearest_food(78)
        if "collect" in press:
            if self.prompt_exit:
                self.use_exit()
                return
            if self.prompt_food is not None:
                self._collect(self.prompt_food)
                if self.state != "playing":
                    return
            elif self.prompt_door:
                if self.in_tent:
                    self.exit_tent()
                elif self.chaser is None and self.map.get("tent"):
                    self.enter_tent()
                return

    def _play_sfx(self, name):
        w = self.sfx.get(name)
        if w is not None:
            try:
                w.play()
            except Exception:
                pass

    def _collect(self, f):
        f.collected = True
        self.prompt_food = None
        if f.index in self.rotten:
            # 썩은 음식: 주워지지만 수집 카운트에는 넣지 않고 경고만 띄운다
            self.rotten_found.add(f.index)
            self.toast_kind = "bad"
            self.toast_timer = 1.1
            self._play_sfx("sfx_pickup_bad")
            if self.map_complete() and not self.in_tent:
                self._finish_map()
            return
        self.collected.add(f.index)
        self.gauge = min(100.0, self.gauge + PICKUP_NOISE)
        self._play_sfx("sfx_pickup_good")
        self.toast_kind = "good"
        self.toast_timer = 1.1
        if self.map_complete() and not self.in_tent:
            self._finish_map()

    def _finish_map(self):
        """진짜 음식을 먹어도 바로 넘어가지 않고 출구를 연다."""
        if self.exit_open or self.state != "playing":
            return
        self.exit_open = True
        self.prompt_exit = False
        self.toast_kind = "exit"
        self.toast_timer = 1.1

    def use_exit(self):
        """출구 게이트에서 E — 피코가 직접 걸어온 뒤에만 다음 맵/엔딩으로 간다."""
        if not self.exit_open or not self.prompt_exit:
            return
        if self.map_index >= len(MAPS) - 1:
            self._start_ending()
        else:
            self.goto_next_map()

    def _start_ending(self):
        """마지막 맵을 끝내면 엔딩 영상(불꽃놀이, 동굴로 걸어 들어가는 피코)을 보여준다."""
        self._halt_audio()
        self.state = "ending"
        self.ending_t = 0.0
        self.ending_frame = (-1, None)
        try:
            w = load_wav(os.path.join("assets", "ending", "ending_audio.wav"))
            w.set_volume(int(90 * self.master_volume()))
            self.ending_ch = Mix_PlayChannel(-1, w.wav, 0)
            self.ending_wav = w
        except Exception:
            self.ending_ch = None

    def _end_ending(self):
        if self.ending_ch is not None:
            Mix_HaltChannel(self.ending_ch)
            self.ending_ch = None
        self.ending_frame = (-1, None)
        self.state = "win"
        self.win_sel = 0

    def _update_win(self, press):
        """게임 성공 화면: W/S로 고르고 E(Enter·Space)로 실행."""
        if "menu_up" in press or "menu_down" in press:
            self.win_sel = 1 - self.win_sel
        if "collect" in press:
            if self.win_sel == 0:
                self.reset()
                self._halt_audio()
                self.state = "title"
                self.title_sel = 0
            else:
                self.quit_requested = True

    def _draw_win(self):
        self.img("over_win.png").draw_to_origin(0, 0)
        for i, (key, y) in enumerate((("restart", 330), ("quit", 250))):
            suffix = "_sel" if i == self.win_sel else ""
            self.img("win_btn_%s%s.png" % (key, suffix)).draw(W / 2, y, 340, 60)

    def _draw_ending(self):
        idx = min(ENDING_FRAMES - 1, int(self.ending_t * ENDING_FPS))
        if self.ending_frame[0] != idx:
            self.ending_frame = (idx, load_image(os.path.join("assets", "ending", "f%05d.jpg" % idx)))
        self.ending_frame[1].draw(W / 2, H / 2, W, H)
        if self.ending_t >= OPENING_SKIP_HINT_AT:
            self.img("hud_opening_skip.png").draw_to_origin(W - 244, 24)

    # ---------------------------------------------------------- 발소리 / 감지
    def update_noise(self, dt):
        p = self.player
        if p.moved > 0.4:
            base = NOISE_RUN if p.sprinting else NOISE_WALK
            self.noise = base * (NOISE_BUSH if self.hidden else 1.0)
            self.step_acc += p.moved
            stride = STRIDE_RUN if p.sprinting else STRIDE_WALK
            if self.step_acc >= stride:
                self.step_acc -= stride
                w = self.sfx.get("sfx_step_run" if p.sprinting else "sfx_tiptoe")
                if w is not None:
                    try:
                        w.play()
                    except Exception:
                        pass
        else:
            self.noise = 0.0
            self.step_acc = 0.0

    def heard_by(self, camper):
        return self.noise > 0 and camper.hears(self.player, self.noise)

    def update_gauge(self, dt):
        if self.order_grace > 0.0:
            # 주문을 성공하고 막 나온 직후에는 잠깐 눈치채지 못한다
            self.gauge = max(0.0, self.gauge - FALL * dt)
            return
        if self.player.sitting and self.hidden:
            # 수풀에 앉아 있으면 근거리·원거리·청각·자는 사람 전부 무시
            # (감지 반경 안에 있어도 눈치채지 못한다)
            self.gauge = max(0.0, self.gauge - FALL * dt)
            return
        rise = 0.0
        for c in self.campers:
            if c.cook:
                # 조리사는 주문 실패/새치기 때만 반응한다 — 평상시 시선은 게이지에 안 넣는다.
                continue
            d = c.dist_to(self.player)
            if c.sleeping:
                if d < SLEEP_NEAR:      # 자는 사람에게 붙을수록 급격히 오른다
                    f = 1.0 - d / SLEEP_NEAR
                    rise = max(rise, RISE_SLEEP * (1.0 + SLEEP_BOOST * f ** 1.15))
                continue
            s = c.sees(self.player, self.covers)
            if s == "far" and self.hidden:
                s = None          # 수풀에 숨으면 멀리서는 보이지 않는다
            if s:
                c.alarm = 1.0
            if s == "near":
                # 붙을수록 가속 — d=0 이면 RISE_NEAR * 2.7
                f = max(0.0, 1.0 - d / NEAR)
                rise = max(rise, RISE_NEAR * (1.0 + NEAR_BOOST * f ** 1.4))
            elif s == "far":
                f = max(0.0, 1.0 - (d - NEAR) / max(1.0, FAR - NEAR))
                rise = max(rise, RISE_FAR * (0.7 + 0.6 * f))

        heard = any(c.heard for c in self.campers)
        if heard:
            rise = max(rise, RISE_HEAR_RUN if self.player.sprinting
                       else RISE_HEAR_WALK)
        if rise <= 0.0:
            rise = -FALL

        self.gauge = max(0.0, min(100.0, self.gauge + rise * dt))
        if self.gauge >= 100.0:
            self.start_chase()

    def start_chase(self):
        if not self.campers:
            return
        pool = [c for c in self.campers
                if c.mode == "patrol" and not c.sleeping and not c.cook] \
            or [c for c in self.campers if not c.cook] or self.campers
        c = min(pool, key=lambda k: math.hypot(k.x - self.player.x,
                                              k.y - self.player.y))
        c.begin_chase()
        self.chaser = c
        self.gauge = CHASE_HOLD
        self.chase_count += 1

    def update_chase(self, dt):
        c = self.chaser
        c.chase_t += dt
        c.move_toward(self.player.x, self.player.y, dt, CHASE_SPEED, self.solids)
        d = math.hypot(c.x - self.player.x, (c.y - 26) - (self.player.y - 24))
        invisible = self.player.sitting and self.hidden
        if d <= CATCH_DIST and not invisible:
            self.state = "caught"
            self.chaser = None
            return

        s = c.sees(self.player, self.covers)
        if s == "far" and self.hidden:
            s = None
        if invisible:
            s = None      # 앉아 있으면 추격 중에도 시야에서 사라진다
        if s:
            c.lost = 0.0
            self.gauge = CHASE_HOLD
        else:
            c.lost += dt
            self.gauge = max(0.0, self.gauge - CHASE_FALL * dt)

        if (c.lost >= CHASE_GIVEUP or self.gauge <= CHASE_ESCAPE
                or c.chase_t >= CHASE_MAX):
            c.give_up()
            self.chaser = None
            self.escaped += 1
            self.gauge = min(self.gauge, 50.0)

    def nearest_food(self, r):
        best, bd = None, r
        for f in self.visible_foods():
            if f.collected:
                continue
            d = math.hypot(f.x - self.player.x, f.y - self.player.y)
            if d < bd:
                best, bd = f, d
        return best

    # ---------------------------------------------------------- render
    def render(self):
        clear_canvas()
        if self.state == "title":
            self._draw_title()
            return
        if self.state == "help":
            self._draw_help()
            return
        if self.state == "settings":
            self._draw_settings()
            return
        if self.state == "opening":
            self._draw_opening()
            return
        if self.state == "ending":
            self._draw_ending()
            return
        if self.order_active:
            self.draw_order_view()
            return
        self.img(self.scene["bg"]).draw_to_origin(0, 0)
        cone_name = self.scene.get("cone")

        # 물 끝 안내 표지 — 호숫가 이동 / 낚시터로 이동
        sign = self.scene.get("sign")
        if sign is not None and self.state == "playing":
            sx, sy, sname = sign
            im = self.img(sname)
            im.draw(sx, H - sy + im.h / 2, im.w, im.h)

        # 갈색 흙길은 세 맵 배경에 처음부터 깔려 있다. 음식을 다 모아도
        # 새로운 길이 열리는 연출은 없고, 게이트 표지만 나타난다.
        ex = self.map.get("exit")
        if self.exit_open and ex is not None and self.boat_mode is None and not self.in_tent:
            gx, gy = ex["gate"]
            gate = self.img("fx_exit_win.png" if self.map_index == len(MAPS) - 1
                            else "fx_exit_next.png")
            gate.draw(gx, H - gy + gate.h / 2 - 10, gate.w, gate.h)

        # 조명 웅덩이 (밤)
        for p in self.props:
            if p.glow:
                g = self.img("glow_lamp.png")
                g.opacify(0.55)
                g.draw(p.x, H - p.y + p.glow * 0.55, p.glow * 2.2, p.glow * 2.2)
                g.opacify(1.0)

        # 시야 콘
        if cone_name:
            cone = self.img(cone_name)
            for c in self.campers:
                if c.sleeping:
                    continue        # 자는 사람은 시야가 없다
                cone.composite_draw(-c.angle, "", c.x, H - c.y + 26, 680, 680)

        # 텐트 출입구 표시
        if self.door is not None and self.state == "playing":
            x0, y0, x1, y1 = self.door
            mk = self.img("fx_door.png")
            mk.opacify(0.55 + 0.25 * math.sin(self.time * 3.4))
            mk.draw((x0 + x1) / 2, H - (y0 + y1) / 2 + 6, 168, 76)
            mk.opacify(1.0)

        # 발소리가 퍼지는 반경 (걷기 작게 / 달리기 크게)
        if self.noise > 0 and self.state == "playing":
            ring = self.img("fx_ring.png")
            a = 0.46 if self.player.sprinting else 0.30
            ring.opacify(a * (0.82 + 0.18 * math.sin(self.time * 8.0)))
            ring.draw(self.player.x, H - self.player.y + 4,
                      self.noise * 2.0, self.noise * 1.12)
            ring.opacify(1.0)

        # 음식 발광
        for f in self.visible_foods():
            if f.collected:
                continue
            g = self.img("glow_food.png")
            g.opacify(0.42 + 0.14 * math.sin(self.time * 3.2 + f.t))
            g.draw(f.x, H - f.y, 108, 108)
            g.opacify(1.0)

        # y 정렬
        items = []
        for p in self.props:
            items.append((p.y, "prop", p))
        for f in self.visible_foods():
            if not f.collected:
                items.append((f.y + 0.1, "food", f))
        for c in self.campers:
            items.append((c.y, "camper", c))
        items.append((self.player.y, "player", self.player))
        items.sort(key=lambda t: t[0])

        for _, kind, obj in items:
            if kind == "prop":
                self.draw_prop(obj)
            elif kind == "food":
                self.draw_food(obj)
            elif kind == "camper":
                self.draw_camper(obj)
            else:
                self.draw_player(obj)

        if self.boat is not None:
            self.draw_boat()
        self.draw_queue_guide()
        self.draw_hud()

    def draw_queue_guide(self):
        """푸드트럭 줄 쪽 안내 — 수프를 받기 전까지 '줄서기'와 화살표를 띄운다."""
        if not self.map.get("truck") or self.in_tent or self.order_active:
            return
        if SOUP_INDEX in self.collected:
            return
        self.img("hud_queue_arrow.png").draw(672, H - 250, 120, 120)
        self.img("hud_queue_guide.png").draw(830, H - 200, 230, 64)

    def draw_boat(self):
        bx, by = self.boat["x"], self.boat["y"]
        self.img("shadow.png").draw(bx, H - by - 4, 168, 30)
        im = self.img("boat.png")
        im.draw(bx, H - by + 12, 196, 84)
        if self.boat_mode == "fishing":
            # 낚싯줄
            from pico2d import draw_line
            draw_line(bx + 62, H - by + 2, bx + 104, H - by - 118,
                      236, 214, 170, 2)
            if self.fish_anim > 0:
                t = 1.0 - self.fish_anim / FISH_ANIM
                fish = self.img("fx_fish_jump.png")
                lift = math.sin(min(1.0, t * 1.5) * math.pi) * 96
                fish.opacify(min(1.0, self.fish_anim * 2.2))
                fish.draw(bx + 104, H - by + lift, 76, 64)
                fish.opacify(1.0)
            ripple = self.img("fx_ring.png")
            ripple.opacify(0.20 + 0.12 * math.sin(self.time * 5.0))
            ripple.draw(bx + 104, H - by + 20, 86, 26)
            ripple.opacify(1.0)

    def draw_fishing_hud(self):
        if self.boat_mode != "fishing" or FISH_INDEX in self.collected:
            return
        self.img("hud_fish_bg.png").draw_to_origin(470, 518)
        frac = max(0.0, min(1.0, self.fishing))
        if frac > 0.002:
            draw_rectangle(486, 530, 486 + 310 * frac, 556,
                           240, 196, 104, filled=True)

        # 움직이는 초록 구간 — 게이지가 찬 뒤 E를 떼는 순간 여기로 판정한다.
        c = self.fish_zone_center()
        half = FISH_ZONE_W / 2.0
        z0 = 486 + 310 * max(0.0, c - half)
        z1 = 486 + 310 * min(1.0, c + half)
        if self.fish_hooked:
            draw_rectangle(int(z0), 530, int(z1), 556, 122, 190, 118, filled=True)
        else:
            draw_rectangle(int(z0), 530, int(z1), 556, 74, 126, 76, filled=True)

        # 가운데 고정 낚시 바늘
        draw_rectangle(638, 526, 642, 560, 250, 246, 236, filled=True)

    def draw_order_view(self):
        """1인칭 주문 화면 — 큰 메뉴판 → 작은 메뉴판 + 카운트 → 입력 → 조리 → 셔플 → 선택."""
        self.img("order_view.png").draw_to_origin(0, 0)
        word = self.menu_word().lower()
        if self.order_stage == "menu":
            # 사장님과 마주친 순간에는 메뉴판을 화면 가운데 크게 보여준다.
            self.img("menu_board_big_%s.png" % word).draw_to_origin(360, 34)
            self.img("order_button.png").draw(W / 2, 518, 300, 74)
        else:
            # 메뉴를 고른 뒤에는 원래 있던 왼쪽 자리에 작게 남긴다.
            self.img("menu_board_%s.png" % word).draw_to_origin(224, 212)
            if self.order_stage == "talk":
                self.draw_order_talk()
            elif self.order_stage == "countdown":
                n = max(1, int(math.ceil(self.order_countdown)))
                self.img("order_count_%d.png" % n).draw(W / 2, 330, 440, 300)
            elif self.order_stage == "typing":
                self.draw_order_hud()
            elif self.order_stage == "cooking":
                self.draw_order_cooking()
            elif self.order_stage in ("shuffle", "pick"):
                self.draw_order_plates()
        if self.toast_timer > 0:
            t = self.toast_timer / 1.1
            names = {"bad": "hud_toast_bad.png", "boat": "hud_toast_boat.png",
                     "fish_miss": "hud_toast_miss.png", "big": "hud_toast_big.png",
                     "spot": "hud_toast_spot.png", "exit": "hud_toast_exit.png",
                     "order_ok": "hud_toast_order_ok.png",
                     "typo": "hud_toast_typo.png",
                     "timeout": "hud_toast_timeout.png",
                     "cut": "hud_toast_cut.png",
                     "wrong": "hud_toast_wrong.png"}
            name = names.get(self.toast_kind, "hud_toast.png")
            self.img(name).draw(W / 2, 130 + (1 - t) * 14, 180, 52)

    def draw_order_talk(self):
        """피코의 "으어어.." 말풍선 뒤에 요리사의 "이상한 손님이네.." 속마음 말풍선을 띄운다."""
        if self.order_talk_t < ORDER_TALK_PICO:
            self.img("bubble_talk_pico.png").draw(W / 2, 120, 440, 100)
        else:
            self.img("bubble_talk_cook.png").draw(1010, 470, 440, 110)

    def draw_order_cooking(self):
        """접시를 카운터 위에 놓고, 가운데 접시에 수프를 담아 보여준 뒤 덮는다."""
        elapsed = ORDER_COOK_TIME - self.order_cook_timer
        slot_x = [430, 640, 850]
        base_y = 560
        if elapsed < ORDER_COOK_SERVE_AT:
            for x in slot_x:
                self.img("order_plate_empty.png").draw(x, base_y, 170, 132)
            frame = 0
        elif elapsed < ORDER_COOK_COVER_AT:
            self.img("order_plate_empty.png").draw(slot_x[0], base_y, 170, 132)
            self.img("order_plate_food.png").draw(slot_x[1], base_y, 170, 132)
            self.img("order_plate_empty.png").draw(slot_x[2], base_y, 170, 132)
            self.img("order_ladle.png").draw(slot_x[1], base_y - 90, 160, 220)
            frame = 1
        else:
            for x in slot_x:
                self.img("order_plate.png").draw(x, base_y, 170, 132)
            frame = 2
        self.img("order_cook_%d.png" % frame).draw(W / 2, 442, 640, 60)

    def draw_order_plates(self):
        slot_x = [430, 640, 850]
        base_y = 560
        xs = list(slot_x)
        if self.order_stage == "shuffle" and self.order_shuffle_i < ORDER_SHUFFLE_SWAPS:
            t = min(1.0, self.order_shuffle_t / ORDER_SHUFFLE_DUR)
            # smoothstep
            t = t * t * (3 - 2 * t)
            a, b = self.order_shuffle_a, self.order_shuffle_b
            ax, bx = slot_x[a], slot_x[b]
            xs[a] = ax + (bx - ax) * t
            xs[b] = bx + (ax - bx) * t
            lift = math.sin(t * math.pi) * 28
            ys = [base_y, base_y, base_y]
            ys[a] += lift
            ys[b] += lift * 0.7
        else:
            ys = [base_y, base_y, base_y]
        for slot in range(3):
            im = self.img("order_plate.png")
            im.draw(xs[slot], ys[slot], 170, 132)
        if self.order_stage == "pick":
            sel = self.order_pick_index
            self.img("order_plate_sel.png").draw(xs[sel], ys[sel] + 2, 190, 150)
            self.img("hud_pick_prompt.png").draw(W / 2, 430, 460, 58)
        else:
            self.img("hud_shuffle_prompt.png").draw(W / 2, 430, 420, 54)

    def draw_order_hud(self):
        """글자 입력 단계에서만 남은 시간과 입력한 글자를 보여준다."""
        if not self.order_active or self.order_stage != "typing":
            return
        word = self.menu_word()
        self.img("hud_order_%s_%d.png" % (word.lower(), len(self.order_typed))).draw_to_origin(370, 496)
        frac = max(0.0, min(1.0, self.order_time / ORDER_TIME))
        if frac > 0.002:
            if frac < 0.35:
                col = (220, 83, 48)
            else:
                col = (233, 166, 63)
            draw_rectangle(390, 514, 390 + 500 * frac, 530, *col, filled=True)

    def draw_prop(self, p):
        if p.shadow:
            self.img("shadow.png").draw(p.x, H - p.y + 3, p.shadow * p.scale,
                                        p.shadow * 0.34)
        if p.name == "prop_fire":
            im = self.img("prop_fire_%d.png" % (int(self.time * 5) % 2))
        else:
            im = self.img(p.name + ".png")
        w, h = im.w * p.scale, im.h * p.scale
        im.draw(p.x, H - p.y + h / 2 - p.pad * p.scale, w, h)
        if p.name == "prop_lantern":
            self.img("glow_lamp.png").draw(p.x, H - p.y + 150, 150, 150)

    def draw_food(self, f):
        bob = math.sin(self.time * 2.4 + f.t) * 2.5
        self.img("shadow.png").draw(f.x, H - f.y + 20, 52, 18)
        self.img("food_%s.png" % f.kind).draw(f.x, H - f.y + bob, 54, 54)

    def draw_camper(self, c):
        self.img("shadow.png").draw(c.x, H - c.y + 3, 44, 18)
        if c.sleeping:
            # 침낭 위에서 자는 사람 + 떠오르는 Z
            im = self.img("prop_sleeper.png")
            im.draw(c.x, H - c.y + im.h / 2 - 2, im.w, im.h)
            z = self.img("fx_zzz.png")
            zz = 0.55 + 0.45 * math.sin(self.time * 1.8)
            z.opacify(zz)
            z.draw(c.x - 26, H - c.y + 86 + 4 * math.sin(self.time * 1.4), 104, 96)
            z.opacify(1.0)
            return
        if c.angler:
            # 앉아서 호숫가를 바라보며 낚시 — 낚싯줄과 물결을 물 쪽으로 뻗는다.
            tx, ty = c.x + 72, H - c.y - 112
            draw_line(c.x + 10, H - c.y - 34, tx, ty, 236, 214, 170, 2)
            ripple = self.img("fx_ring.png")
            ripple.opacify(0.22 + 0.10 * math.sin(self.time * 4.0))
            ripple.draw(tx, ty, 46, 14)
            ripple.opacify(1.0)
        if c.sit:
            im = self.img("camper_sit.png")
        else:
            im = self.img("camper%d_%s.png" % (c.variant % 4, c.facing()))
        bob = 0.0
        if c.chat is not None:
            # 얘기하는 동안: 말하는 쪽은 몸이 들썩이고, 듣는 쪽은 고개만 끄덕인다.
            talker = int(self.time / 1.6) % 2
            if talker == c.chat:
                bob = 3.0 * abs(math.sin(self.time * 6.0))
            else:
                bob = 1.0 * max(0.0, math.sin(self.time * 2.0))
        im.draw(c.x, H - c.y + im.h / 2 - 3 + bob, im.w, im.h)
        if c.alarm > 0 and int(self.time * 8) % 2 == 0:
            self.img("mark_alert.png").draw(c.x + 16, H - c.y + 74, 26, 34)

    def draw_player(self, p):
        self.img("shadow.png").draw(p.x, H - p.y + 3, 46, 19)
        if p.sitting and self.hidden_bush:
            # 수풀 잎 위로 머리만 빼꼼 — 몸은 잎에 완전히 가린다
            b = self.hidden_bush
            leaf = self.img("prop_bush.png")
            sw, sh = leaf.w * b.scale, leaf.h * b.scale
            ly = H - b.y + sh / 2 - b.pad * b.scale
            leaf_top = ly + sh / 2
            peek = self.img("pico_peek.png")
            peek.draw(p.x, leaf_top + peek.h * 0.30, peek.w, peek.h)
            leaf.draw(b.x, ly, sw, sh)
            return
        im = self.img("pico_%s_%d.png" % (p.dir, p.frame))
        if self.hidden:
            im.opacify(0.9)
        im.draw(p.x, H - p.y + im.h / 2 - 4, im.w, im.h)
        im.opacify(1.0)
        if self.hidden and self.hidden_bush:
            b = self.hidden_bush
            leaf = self.img("prop_bush.png")
            sw, sh = leaf.w * b.scale, leaf.h * b.scale
            leaf.opacify(0.80)
            leaf.draw(b.x, H - b.y + sh / 2 - b.pad * b.scale, sw, sh)
            leaf.opacify(1.0)

    # ---------------------------------------------------------- HUD
    def draw_hud(self):
        # 월드 위 어두운 비네트
        self.img("vignette_dark.png").draw(W / 2, H / 2, W, H)

        if self.gauge > 55:
            r = self.img("vignette_red.png")
            r.opacify(min(1.0, (self.gauge - 55) / 45.0))
            r.draw(W / 2, H / 2, W, H)
            r.opacify(1.0)

        self.img("hud_bar.png").draw_to_origin(0, H - 86)
        self.img(self.scene["label"]).draw_to_origin(24, H - 75)

        # 은신 / 수풀 앉기 표시
        if self.hidden and self.state == "playing":
            name = "hud_sit.png" if self.player.sitting else "hud_hidden.png"
            badge = self.img(name)
            badge.opacify(0.80 + 0.16 * math.sin(self.time * 4.0))
            badge.draw(self.player.x, H - self.player.y + 82, 124, 34)
            badge.opacify(1.0)

        # 추격 중 표시
        if self.chaser is not None and self.state == "playing":
            b = self.img("hud_chase.png")
            b.opacify(0.82 + 0.18 * math.sin(self.time * 9.0))
            b.draw(W / 2, H - 116, 372, 60)
            b.opacify(1.0)

        # 음식 15칸 유지 — 썩은 음식은 주운 뒤 붉은 칸으로 표시하고 카운트에서 제외
        sx = W / 2 - HUD_SLOTS * 24
        for i in range(HUD_SLOTS):
            x = sx + i * 48
            if i in self.collected:
                self.img("slot_full.png").draw_to_origin(x, H - 63)
                self.img("food_%s.png" % FOOD_ORDER[i]).draw(x + 20, H - 43, 34, 34)
            elif i in self.rotten_found:
                self.img("slot_rotten.png").draw_to_origin(x, H - 63)
            else:
                self.img("slot_empty.png").draw_to_origin(x, H - 63)
            if i in REAL_SET:
                # 맵의 마지막 칸 = 진짜 음식 (별 표시)
                self.img("hud_real_mark.png").draw_to_origin(x + 28, H - 55)

        # 왼쪽 위: 남은 음식 / 정상 음식 (두 값은 같은 음식 목록에서 센다)
        remain = max(0, min(15, self.remaining_food()))
        self.img("hud_remain_%d.png" % remain).draw_to_origin(222, 600)
        normal = max(0, min(15, self.normal_remaining()))
        self.img("hud_normal_%d.png" % normal).draw_to_origin(400, 600)

        # 감지 게이지 / 낚시 타이밍 / 푸드트럭 주문 패널
        self.draw_fishing_hud()
        self.draw_order_hud()

        self.img("hud_gauge.png").draw_to_origin(1000, H - 40)
        self.img("hud_gauge_bg.png").draw_to_origin(1000, H - 74)
        frac = max(0.0, min(1.0, self.gauge / 100.0))
        g = self.gauge
        if g < 50:
            t = g / 50.0
            col = (int(92 + (233 - 92) * t), int(160 + (166 - 160) * t),
                   int(108 + (63 - 108) * t))
        else:
            t = (g - 50) / 50.0
            col = (int(233 + (220 - 233) * t), int(166 + (83 - 166) * t),
                   int(63 + (48 - 63) * t))
        if frac > 0.002:
            draw_rectangle(1004, 651, 1004 + 232 * frac, 667, *col, filled=True)

        self.img("hud_controls.png").draw_to_origin(24, 24)

        # 획득 / 썩은 음식 경고 토스트 — 음식 획득 성공·실패는 크고 오래 띄운다
        if self.toast_timer > 0:
            if self.toast_kind == "order_ok":
                t = self.toast_timer / ORDER_OK_TOAST
                self.img("hud_toast_order_big.png").draw(W / 2, H - 150 + (1 - t) * 14, 340, 98)
            elif self.toast_kind in ("typo", "timeout", "cut", "wrong"):
                t = self.toast_timer / ORDER_OK_TOAST
                self.img("hud_toast_fail_big.png").draw(W / 2, H - 150 + (1 - t) * 14, 340, 98)
            else:
                t = self.toast_timer / 1.1
                names = {"bad": "hud_toast_bad.png", "boat": "hud_toast_boat.png",
                         "fish_miss": "hud_toast_miss.png", "big": "hud_toast_big.png",
                         "spot": "hud_toast_spot.png", "exit": "hud_toast_exit.png"}
                name = names.get(self.toast_kind, "hud_toast.png")
                self.img(name).draw(W / 2, H - 128 + (1 - t) * 14, 150, 44)

        # E 프롬프트
        if self.state == "playing" and self.prompt_food is not None:
            f = self.prompt_food
            self.img("hud_prompt.png").draw(f.x, H - f.y + 62, 112, 44)
        elif self.state == "playing" and self.prompt_truck:
            t = self.map["truck"]
            x0, y0, x1, y1 = t["counter"]
            im = self.img("hud_prompt_order.png")
            im.draw((x0 + x1) / 2, H - (y0 + y1) / 2 - 44, im.w, im.h)
        elif self.state == "playing" and self.prompt_door and self.door is not None:
            x0, y0, x1, y1 = self.door
            name = "hud_prompt_out.png" if self.in_tent else "hud_prompt_door.png"
            im = self.img(name)
            im.draw((x0 + x1) / 2, H - (y0 + y1) / 2 - 44,
                    im.w, im.h)
        elif self.state == "playing" and self.hidden_bush is not None:
            name = "hud_prompt_stand.png" if self.player.sitting else "hud_prompt_sit.png"
            im = self.img(name)
            im.draw(self.player.x, H - self.player.y + 62, im.w, im.h)

        # 출구 프롬프트 — 길을 따라 걸어온 뒤에만 뜬다
        if self.state == "playing" and self.prompt_exit:
            name = ("hud_prompt_win.png" if self.map_index == len(MAPS) - 1
                    else "hud_prompt_next.png")
            im = self.img(name)
            im.draw(self.player.x, H - self.player.y + 100, im.w, im.h)

        # 낚싯배 프롬프트
        if self.state == "playing" and self.prompt_boat:
            im = self.img("hud_prompt_boat.png")
            bx, by = self.map["boat"]
            im.draw(bx, H - by + 56, im.w, im.h)
        elif self.state == "playing" and self.boat_mode is not None:
            # 호숫가에서는 내리지 않고, 2번 맵 원래 부두에서만 하선 문구가 뜬다.
            name = None
            if self.boat_mode == "sailing":
                if self.at_home_dock():
                    name = "hud_prompt_land.png"
            elif self.at_fishing_spot():
                name = "hud_prompt_return.png"
            elif self.boat["y"] >= 600:
                name = "hud_prompt_to_spot.png"
            if name is not None:
                im = self.img(name)
                im.draw(self.player.x + 96, H - self.player.y + 42, im.w, im.h)
            if self.boat_mode == "fishing":
                fi = self.img("hud_prompt_release.png" if self.fish_hooked
                              else "hud_prompt_fish.png")
                fi.draw(self.player.x, H - self.player.y + 92, fi.w, fi.h)

        # 상태 오버레이
        if self.state == "intro":
            self.img(self.map["intro"]).draw_to_origin(0, 0)
        elif self.state == "map_clear":
            self.img("over_mapclear.png").draw_to_origin(0, 0)
        elif self.state == "caught":
            self.img("over_caught.png").draw_to_origin(0, 0)
        elif self.state == "win":
            self._draw_win()

    # ---------------------------------------------------------- helpers
    @property
    def total_collected(self):
        return len(self.collected)
