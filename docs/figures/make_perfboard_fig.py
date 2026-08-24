#!/usr/bin/env python3
"""만능기판 레이더 어댑터 그림 (LD2410C-P = 2.54 mm 피치, 핀 5개가 그대로 꽂힌다).

    python3 docs/figures/make_perfboard_fig.py  ->  docs/figures/perfboard_radar_adapter.png

그림 규칙: 보드 위에는 글자를 얹지 않는다. 구멍에는 색 원판 + 번호(1~5)만 찍고,
모든 설명(어느 선이 어디로, 순서, 주의)은 그림 하단 표/텍스트에 둔다.
부품면(모듈이 꽂힌 면, 안테나가 보이는 면)에서 본 그림. 11 x 8 구멍 = 28 x 22 mm.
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
COLS, ROWS = 11, 8
ROW_NAMES = "ABCDEFGH"          # A = 아래, H = 위
PIN_ROW = "G"                   # 모듈 핀이 꽂히는 줄
PIN_COLS = [4, 5, 6, 7, 8]      # 왼쪽부터 TX RX OUT GND VCC (부품면 기준)

# 번호·색은 노드 그림(make_perfboard_node_fig.py)·WIRING.md 와 동일한 약속:
# 1 VCC 빨강 · 2 GND 검정 · 3 TX 초록 · 4 RX 노랑 · 5 OUT 보라
WIRE = {  # 핀 이름 -> (번호, 색, 번호 글자색)
    "VCC": (1, "#d32f2f", "white"), "GND": (2, "#212121", "white"),
    "TX": (3, "#2e7d32", "white"), "RX": (4, "#f9a825", "black"), "OUT": (5, "#6a1b9a", "white"),
}
PIN_NAMES = ["TX", "RX", "OUT", "GND", "VCC"]  # G4~G8 순서

INK, SUB, RED = "#222222", "#555555", "#b71c1c"


def xy(col, row):
    return (col - 1) * P, ROW_NAMES.index(row) * P


def disc(ax, x, y, name, r=1.2, fs=10.5):
    n, col, tcol = WIRE[name]
    ax.add_patch(Circle((x, y), r, facecolor=col, edgecolor="white", lw=1.4, zorder=8))
    ax.text(x, y, str(n), ha="center", va="center", fontsize=fs, color=tcol, weight="bold", zorder=9)


def legend_row(ax, x, y, name, text, fs=10.5):
    disc(ax, x, y, name, r=1.05, fs=9.5)
    ax.text(x + 2.0, y, text, ha="left", va="center", fontsize=fs, color=INK)


def main(out):
    fig, ax = plt.subplots(figsize=(10.5, 12.2), dpi=160)
    fig.patch.set_facecolor("white")

    # ---------- 위: 보드 (글자 없음) ----------
    ax.add_patch(FancyBboxPatch((-1.3, -1.3), (COLS - 1) * P + 2.6, (ROWS - 1) * P + 2.6, boxstyle="round,pad=0.6",
                                facecolor="#c9a86a", edgecolor="#5b4a2a", lw=2, zorder=0))
    for c in range(1, COLS + 1):
        for r in ROW_NAMES:
            x, y = xy(c, r)
            ax.add_patch(Circle((x, y), 0.95, facecolor="#e9dcb8", edgecolor="#8a7a55", lw=0.6, zorder=2))
            ax.add_patch(Circle((x, y), 0.45, facecolor="#3a3a3a", edgecolor="none", zorder=3))
    for c in range(1, COLS + 1):
        ax.text(xy(c, "A")[0], -3.6, str(c), ha="center", va="center", fontsize=10, color=SUB)
    for r in ROW_NAMES:
        ax.text(-3.8, xy(1, r)[1], r, ha="center", va="center", fontsize=10, color=SUB)

    # 모듈 자리: 점선 윤곽만 (덮지 않는다). 핀 줄 G 에서 아래로 몸체 22 x 16 mm
    px0, py = xy(PIN_COLS[0], PIN_ROW)
    px1 = xy(PIN_COLS[-1], PIN_ROW)[0]
    cx = (px0 + px1) / 2
    ax.add_patch(Rectangle((cx - 11.0, py - 13.46), 22.0, 16.0, facecolor="none",
                           edgecolor="#1b4d35", lw=2.2, ls=(0, (5, 3)), zorder=4))
    ax.annotate("LD2410C-P 모듈 자리\n(안테나 면이 앞, 핀이 관통)", xy=(cx - 11.0, py - 8.0), xytext=(-14.8, py - 8.0),
                ha="center", va="center", fontsize=10, color="#1b4d35",
                arrowprops=dict(arrowstyle="-", color="#1b4d35", lw=1.2))

    # 핀 5개 = 번호 원판
    for c, n in zip(PIN_COLS, PIN_NAMES):
        x, y = xy(c, PIN_ROW)
        disc(ax, x, y, n)
    ax.annotate("핀 5개 → G4~G8", xy=(xy(PIN_COLS[-1], PIN_ROW)[0] + 1.4, py), xytext=(xy(COLS, PIN_ROW)[0] + 6.2, py + 3.2),
                ha="center", va="center", fontsize=10, color=INK,
                arrowprops=dict(arrowstyle="->", color=SUB, lw=1.2))

    ax.text(cx, xy(1, "H")[1] + 4.6, "만능기판 레이더 어댑터 (부품면, 모듈 쪽에서 본 그림)",
            ha="center", fontsize=14.5, weight="bold", color=INK)
    ax.text(cx, xy(1, "H")[1] + 2.6, "28 × 22 mm (11 × 8 구멍) · 구멍 간격 2.54 mm = 모듈 핀 간격과 동일",
            ha="center", fontsize=10.5, color=SUB)

    # ---------- 아래: 설명 ----------
    yb = -6.6
    ax.text(-3.8, yb, "각 핀이 가는 곳 (하네스 5가닥, 선 색 = 원판 색)", fontsize=11.5, weight="bold", color=INK)
    rows_l = [("VCC", "빨강 · 전원 +  → 캐리어 보드 5V"),
              ("GND", "검정 · 전원 -  → 캐리어 보드 GND"),
              ("TX",  "초록 · 레이더가 말하는 선 → XIAO D7")]
    rows_r = [("RX",  "노랑 · 레이더가 듣는 선 → XIAO D6"),
              ("OUT", "보라 · “사람 있음” 신호 → XIAO D5")]
    for i, (n, t) in enumerate(rows_l):
        legend_row(ax, -2.6, yb - 2.4 - i * 2.3, n, t)
    for i, (n, t) in enumerate(rows_r):
        legend_row(ax, 16.4, yb - 2.4 - i * 2.3, n, t)

    ys = yb - 10.4
    ax.text(-3.8, ys, "순서", fontsize=11.5, weight="bold", color=INK)
    steps = [
        "1.  모듈 뒷면(핀 쪽) 인쇄 글자로 VCC 가 어느 끝인지 확인한다  (안테나 면을 보고 핀 줄이 위쪽이면 왼쪽부터 3 4 5 2 1 순서)",
        "2.  핀 5개를 G4~G8 구멍에 그대로 꽂고, 뒤집어서 5곳을 납땜한다  (다리 굽히기·점퍼 없음)",
        "3.  같은 핀 끝 봉우리에 하네스 5가닥을 색대로 납땜하고, 캐리어 보드 아랫면으로 보낸다  (좌표는 WIRING.md 3절)",
    ]
    for i, s in enumerate(steps):
        ax.text(-3.8, ys - 2.2 - i * 2.2, s, fontsize=10.2, color=INK)
    ax.text(-3.8, ys - 2.2 - len(steps) * 2.2 - 0.6,
            "주의:  VCC(1번·빨강) 위치를 꽂기 전에 꼭 확인한다.  거꾸로 꽂으면 모듈이 탈 수 있다.",
            fontsize=10.5, color=RED, weight="bold")

    ax.set_xlim(-5.8, (COLS - 1) * P + 13.0)
    ax.set_ylim(ys - 11.4, (ROWS - 1) * P + 6.4)
    ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(out, dpi=160, facecolor="white", bbox_inches="tight")
    print(out)


if __name__ == "__main__":
    main(os.path.join(HERE, "perfboard_radar_adapter.png"))
