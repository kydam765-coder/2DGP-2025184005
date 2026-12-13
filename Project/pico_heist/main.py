# -*- coding: utf-8 -*-
"""피코의 캠핑장 습격 — 실행 파일.

    python main.py

WASD 이동  ·  E 음식 줍기/텐트 출입/배 위 낚시 홀드→초록 구간에서 떼기/푸드트럭 1인칭 주문  ·  푸드트럭: E 메뉴판 열기 → A/D·좌우로 메뉴 선택 → E 주문하기 → 3초 카운트 → 영문 글자 입력 → 조리 → 접시 3개 셔플 → A/D 선택·E 확인(감지 OFF)  ·  Q 낚싯배 타기·낚시터 하선  ·  X 수풀 앉기  ·  R 다시 시작  ·  ESC 일시 정지 메뉴(계속 실행 · 다시 실행 · 사운드 조절)
"""
import pico2d
from pico2d import (SDLK_a, SDLK_d, SDLK_e, SDLK_LEFT, SDLK_LSHIFT, SDLK_RETURN, SDLK_SPACE,
                    SDLK_q, SDLK_RSHIFT, SDLK_RIGHT, SDLK_r, SDLK_x,
                    SDLK_s, SDLK_DOWN, SDLK_UP, SDLK_w, SDLK_ESCAPE,
                    SDL_KEYDOWN, SDL_KEYUP, SDL_QUIT, close_canvas,
                    get_events, get_time, hide_lattice, open_canvas,
                    update_canvas)

from game import Game

KEYMAP = {
    SDLK_a: "left", SDLK_LEFT: "left",
    SDLK_d: "right", SDLK_RIGHT: "right",
    SDLK_w: "up", SDLK_UP: "up",
    SDLK_s: "down", SDLK_DOWN: "down",
    SDLK_e: "collect", SDLK_RETURN: "collect", SDLK_SPACE: "collect",
    SDLK_x: "sit",
    SDLK_q: "boat",
    SDLK_r: "restart",
    SDLK_LSHIFT: "sprint", SDLK_RSHIFT: "sprint",
}
ONESHOT = {"collect", "restart", "sit", "boat"}
# 글자 입력 단계에서는 WASD·방향키 대신 영문 글자 키가 메뉴를 타이핑한다.
# S·W·D·R·E처럼 이동/재시작에 쓰는 키도 이때는 글자로 먼저 처리한다.
LETTER_KEYS = {getattr(pico2d, "SDLK_" + ch): ch.upper()
               for ch in "abcdefghijklmnopqrstuvwxyz"}
# 메뉴판 단계에서는 A/D·좌우 방향키로 메뉴를 고르고 E로 주문하기를 누른다.
MENU_MOVE = {SDLK_a: -1, SDLK_LEFT: -1, SDLK_d: 1, SDLK_RIGHT: 1}
# 메인 메뉴·게임 소개 화면: W/S로 고르고 E로 확인, A/D로 쪽을 넘긴다.
MENU_KEYS = {SDLK_w: "menu_up", SDLK_UP: "menu_up", SDLK_s: "menu_down", SDLK_DOWN: "menu_down",
             SDLK_a: "menu_left", SDLK_LEFT: "menu_left", SDLK_d: "menu_right", SDLK_RIGHT: "menu_right",
             SDLK_e: "collect", SDLK_RETURN: "collect", SDLK_SPACE: "collect"}
# 확인 키: Enter·Space (E도 그대로 된다)
CONFIRM_KEYS = (SDLK_e, SDLK_RETURN, SDLK_SPACE)
# collect(E)는 음식 줍기엔 press, 낚시 게이지엔 hold 로 둘 다 필요하다.
HOLDS = {"left", "right", "up", "down", "sprint", "collect"}


def main():
    open_canvas(1280, 720)
    hide_lattice()
    game = Game(opening=True)

    hold = set()
    press = set()
    typed = []
    menu_move = 0
    running = True
    last = get_time()

    while running:
        for e in get_events():
            if e.type == SDL_QUIT:
                running = False
            elif e.type == SDL_KEYDOWN:
                if e.key == SDLK_ESCAPE:
                    press.add("pause")
                    hold.clear()
                    continue
                if game.state == "ending" and e.key == SDLK_e:
                    continue   # 엔딩 영상은 E로 넘기지 않는다 (Enter·Space로만 건너뛴다)
                if game.state in ("title", "help", "settings") and not game.paused:
                    act = MENU_KEYS.get(e.key)
                    if act is not None:
                        press.add(act)
                    continue
                if game.paused:
                    if e.key in (SDLK_w, SDLK_UP):
                        press.add("menu_up")
                    elif e.key in (SDLK_s, SDLK_DOWN):
                        press.add("menu_down")
                    elif e.key in CONFIRM_KEYS:
                        press.add("collect")
                    elif e.key in MENU_MOVE:
                        menu_move = MENU_MOVE[e.key]
                    continue
                if game.order_active:
                    hold.clear()   # 주문 화면에서는 이동 키가 남지 않게 한다
                    if game.order_stage == "typing":
                        ch = LETTER_KEYS.get(e.key)
                        if ch is not None:
                            typed.append(ch)
                    elif game.order_stage in ("menu", "pick"):
                        if e.key in CONFIRM_KEYS:
                            press.add("collect")   # 주문하기/접시 선택
                        else:
                            mv = MENU_MOVE.get(e.key)
                            if mv is not None:
                                menu_move = mv
                    continue
                act = KEYMAP.get(e.key)
                if act is None:
                    continue
                if act in ONESHOT:
                    press.add(act)
                if act in HOLDS:
                    hold.add(act)
            elif e.type == SDL_KEYUP:
                if game.order_active:
                    hold.clear()
                    continue
                act = KEYMAP.get(e.key)
                if act in HOLDS:
                    hold.discard(act)

        now = get_time()
        dt = min(0.05, max(0.0, now - last))
        last = now

        game.update(dt, hold, press, "".join(typed), menu_move)
        if game.quit_requested:
            running = False
        game.render()
        if game.paused:
            game.render_pause()
        update_canvas()
        press.clear()
        typed.clear()
        menu_move = 0

    close_canvas()


if __name__ == "__main__":
    main()
