#!/usr/bin/env python3
"""경로 3: PCB 없이 만능기판 한 장으로 노드 만들기 — 구멍 번호 배치도.

    python3 docs/figures/make_perfboard_node_fig.py -> docs/figures/perfboard_node.png

그림 규칙: 보드 위에는 글자를 얹지 않는다 — 구멍에는 색 원판 + 번호(1~5)만 찍고,
모든 설명(핀 이름, 어느 선이 어디로, 순서, 주의)은 그림 하단 표/텍스트에 둔다.
부품면(XIAO·레이더가 꽂힌 면)에서 본 그림. 28 x 12 구멍 (71 x 30 mm).
XIAO: USB-C 가 왼쪽. 아랫줄(C) D0..D6, 윗줄(I) 5V GND 3V3 D10 D9 D8 D7 (왼쪽부터).
레이더: 13열 D~H 줄에 세로로 꽂고 몸체는 오른쪽. 아래부터 TX RX OUT GND VCC.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
for cand in ["AppleGothic", "Apple SD Gothic Neo", "NanumGothic", "Malgun Gothic"]:
    if any(f.name == cand for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = cand
        break
plt.rcParams["axes.unicode_minus"] = False

P = 2.54
COLS, ROWS = 28, 12
RN = "ABCDEFGHIJKL"          # A = 아래
RCOL = 13                    # 레이더 핀 열

# 번호·색은 어댑터 그림(make_perfboard_fig.py)·WIRING.md 와 동일한 약속:
# 1 VCC 빨강 · 2 GND 검정 · 3 TX 초록 · 4 RX 노랑 · 5 OUT 보라
WIRE = {  # 이름 -> (번호, 색, 번호 글자색)
    "VCC": (1, "#d32f2f", "white"), "GND": (2, "#212121", "white"),
    "TX": (3, "#2e7d32", "white"), "RX": (4, "#f9a825", "black"), "OUT": (5, "#6a1b9a", "white"),
}
RADAR_PINS = [("D", "TX"), ("E", "RX"), ("F", "OUT"), ("G", "GND"), ("H", "VCC")]   # 13열, 아래부터
XIAO_PINS = {"VCC": ("I", 2), "GND": ("I", 3), "TX": ("I", 8), "RX": ("C", 8), "OUT": ("C", 7)}  # 5V·GND·D7·D6·D5

INK, SUB, RED, BLUE = "#222222", "#555555", "#b71c1c", "#1565c0"


def xy(col, row):
    return (col - 1) * P, RN.index(row) * P


def disc(ax, x, y, name, r=1.2, fs=10):
    n, col, tcol = WIRE[name]
    ax.add_patch(Circle((x, y), r, facecolor=col, edgecolor="white", lw=1.3, zorder=8))
    ax.text(x, y, str(n), ha="center", va="center", fontsize=fs, color=tcol, weight="bold", zorder=9)


def legend_row(ax, x, y, name, text, fs=10.5):
    disc(ax, x, y, name, r=1.05, fs=9.5)
    ax.text(x + 2.0, y, text, ha="left", va="center", fontsize=fs, color=INK)


def main(out):
    fig, ax = plt.subplots(figsize=(15, 10.6), dpi=150)
    fig.patch.set_facecolor("white")

    # ---------- 위: 보드 (글자 없음) ----------
    ax.add_patch(FancyBboxPatch((-1.3, -1.3), (COLS - 1) * P + 2.6, (ROWS - 1) * P + 2.6, boxstyle="round,pad=0.6",
                                facecolor="#c9a86a", edgecolor="#5b4a2a", lw=2, zorder=0))
    for c in range(1, COLS + 1):
        for r in RN:
            x, y = xy(c, r)
            ax.add_patch(Circle((x, y), 0.95, facecolor="#e9dcb8", edgecolor="#8a7a55", lw=0.5, zorder=2))
            ax.add_patch(Circle((x, y), 0.45, facecolor="#3a3a3a", edgecolor="none", zorder=3))
    for c in range(1, COLS + 1):
        ax.text(xy(c, "A")[0], -3.6, str(c), ha="center", va="center", fontsize=9, color=SUB)
    for r in RN:
        ax.text(-3.8, xy(1, r)[1], r, ha="center", va="center", fontsize=9, color=SUB)

    # XIAO: 점선 윤곽 + USB-C 스텁, 헤더 14구멍은 얇은 파란 고리(위치 안내)
    x0 = xy(2, "C")[0] - 2.1
    y0 = xy(2, "C")[1] - 1.3
    ax.add_patch(Rectangle((x0 - 1.2, y0), 21.0, 17.8, facecolor="none", edgecolor=BLUE, lw=2.0, ls=(0, (5, 3)), zorder=4))
    ax.add_patch(Rectangle((x0 - 3.2, y0 + 5.5), 2.2, 6.8, facecolor="#9a9a9a", edgecolor="#555", zorder=5))
    for i in range(7):
        for row in ("C", "I"):
            x, y = xy(2 + i, row)
            ax.add_patch(Circle((x, y), 1.1, facecolor="none", edgecolor=BLUE, lw=1.3, zorder=6))
    ax.annotate("XIAO ESP32-C6 — USB-C 가 왼쪽 밖", xy=(x0 + 6.0, y0 + 17.8), xytext=(x0 + 8.0, xy(1, "L")[1] + 5.2),
                ha="center", va="center", fontsize=10.5, color=BLUE,
                arrowprops=dict(arrowstyle="-", color=BLUE, lw=1.1))

    # 레이더: 점선 윤곽 (몸체는 핀 오른쪽), 핀 5개 = 번호 원판
    px = xy(RCOL, "D")[0]
    pyc = (xy(RCOL, "D")[1] + xy(RCOL, "H")[1]) / 2
    ax.add_patch(Rectangle((px - 2.54, pyc - 11.0), 16.0, 22.0, facecolor="none", edgecolor="#1b4d35", lw=2.0, ls=(0, (5, 3)), zorder=4))
    ax.annotate("LD2410C-P 레이더 — 안테나 면이 앞, 핀은 13열 D~H", xy=(px + 8.0, pyc + 11.0), xytext=(px + 16.0, xy(1, "L")[1] + 5.2),
                ha="center", va="center", fontsize=10.5, color="#1b4d35",
                arrowprops=dict(arrowstyle="-", color="#1b4d35", lw=1.1))

    # 납땜면에서 잇는 5가닥 (원판끼리 점선) — 원판보다 아래 층
    for row, name in RADAR_PINS:
        x1, y1 = xy(RCOL, row)
        xr, xc = XIAO_PINS[name]
        x2, y2 = xy(xc, xr)
        ax.plot([x1, x2], [y1, y2], color=WIRE[name][1], lw=2.0, alpha=0.5, ls=(0, (4, 2)), zorder=7)
    for row, name in RADAR_PINS:
        disc(ax, *xy(RCOL, row), name)
    for name, (xr, xc) in XIAO_PINS.items():
        disc(ax, *xy(xc, xr), name)

    ax.text(xy(14, "A")[0], xy(1, "L")[1] + 8.6, "경로 ③ 만능기판 단독 노드 — 부품면에서 본 배치",
            ha="center", fontsize=15, weight="bold", color=INK)
    ax.text(xy(14, "A")[0], xy(1, "L")[1] + 6.8, "28 × 12 구멍 = 71 × 30 mm 조각 · 같은 번호 원판끼리 납땜면에서 점선처럼 잇는다",
            ha="center", fontsize=10.5, color=SUB)

    # ---------- 아래: 설명 ----------
    yb = -7.4
    ax.text(-3.8, yb, "같은 번호끼리 잇기 (선 5가닥, 선 색 = 원판 색)", fontsize=12, weight="bold", color=INK)
    rows = [("VCC", "빨강 — 레이더 VCC → XIAO 5V  (전원 +)"),
            ("GND", "검정 — 레이더 GND → XIAO GND  (전원 -)"),
            ("TX",  "초록 — 레이더 TX → XIAO D7  (레이더가 말하는 선)"),
            ("RX",  "노랑 — 레이더 RX → XIAO D6  (레이더가 듣는 선)"),
            ("OUT", "보라 — 레이더 OUT → XIAO D5  (“사람 있음” 신호)")]
    for i, (n, t) in enumerate(rows[:3]):
        legend_row(ax, -2.6, yb - 2.4 - i * 2.3, n, t)
    for i, (n, t) in enumerate(rows[3:]):
        legend_row(ax, 38.0, yb - 2.4 - i * 2.3, n, t)

    ys = yb - 10.6
    ax.text(-3.8, ys, "순서", fontsize=12, weight="bold", color=INK)
    steps = [
        "1.  XIAO 를 실크 글자로 방향 확인(USB-C 왼쪽 밖, 5V 가 윗줄 2열)하고 파란 고리 14구멍에 꽂아 납땜  —  윗줄(I2→I8): 5V GND 3V3 D10 D9 D8 D7 · 아랫줄(C2→C8): D0 D1 D2 D3 D4 D5 D6",
        "2.  레이더는 꽂기 전에 뒷면 인쇄로 VCC 확인 → 13열 D~H 에 세로로 꽂아 납땜  (아래부터 3 4 5 2 1 = TX RX OUT GND VCC)",
        "3.  뒤집어서(납땜면) 같은 번호 봉우리끼리 선 5가닥으로 잇는다 — 직접 납땜하거나 인접 구멍으로 빼서 연결",
    ]
    for i, s in enumerate(steps):
        ax.text(-3.8, ys - 2.2 - i * 2.2, s, fontsize=10.2, color=INK)
    ax.text(-3.8, ys - 2.2 - len(steps) * 2.2 - 0.6,
            "주의:  1번(빨강 VCC) 위치를 꽂기 전에 꼭 확인 — 거꾸로 꽂으면 모듈이 탈 수 있다.  전원은 XIAO 의 USB-C 로 넣는다.",
            fontsize=10.5, color=RED, weight="bold")

    ax.set_xlim(-6.0, (COLS - 1) * P + 5.0)
    ax.set_ylim(ys - 11.2, xy(1, "L")[1] + 10.2)
    ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(out, dpi=150, facecolor="white", bbox_inches="tight")
    print(out)


if __name__ == "__main__":
    main(os.path.join(HERE, "perfboard_node.png"))
