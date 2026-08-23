#!/usr/bin/env python3
"""경로 3: PCB 없이 만능기판 한 장으로 노드 만들기 — 구멍 번호 배치도.

    python3 docs/figures/make_perfboard_node_fig.py -> docs/figures/perfboard_node.png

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


def xy(col, row):
    return (col - 1) * P, RN.index(row) * P


XIAO_BOT = ["D0", "D1", "D2", "D3", "D4", "D5", "D6"]          # row C, cols 2..8
XIAO_TOP = ["5V", "GND", "3V3", "D10", "D9", "D8", "D7"]       # row I, cols 2..8
RADAR = [("D", "TX", "#2e7d32"), ("E", "RX", "#f9a825"), ("F", "OUT", "#6a1b9a"), ("G", "GND", "#212121"), ("H", "VCC", "#d32f2f")]
RCOL = 13
WIRES = [  # (레이더 핀 행, XIAO 줄, XIAO 열, 색, 라벨)
    ("H", "I", 2, "#d32f2f", "VCC -> 5V (USB 전원)  /  배터리 빌드: 홀더 +"),
    ("G", "I", 3, "#212121", "GND -> GND"),
    ("D", "I", 8, "#2e7d32", "TX -> D7"),
    ("E", "C", 8, "#f9a825", "RX -> D6"),
    ("F", "C", 7, "#6a1b9a", "OUT -> D5"),
]


def main(out):
    fig, ax = plt.subplots(figsize=(15, 8.4), dpi=150)
    ax.add_patch(FancyBboxPatch((-1.3, -1.3), (COLS - 1) * P + 2.6, (ROWS - 1) * P + 2.6, boxstyle="round,pad=0.6",
                                facecolor="#c9a86a", edgecolor="#5b4a2a", lw=2, zorder=0))
    for c in range(1, COLS + 1):
        for r in RN:
            x, y = xy(c, r)
            ax.add_patch(Circle((x, y), 0.95, facecolor="#e9dcb8", edgecolor="#8a7a55", lw=0.5, zorder=2))
            ax.add_patch(Circle((x, y), 0.45, facecolor="#3a3a3a", edgecolor="none", zorder=3))
    for c in range(1, COLS + 1):
        ax.text(xy(c, "A")[0], -3.6, str(c), ha="center", va="center", fontsize=9, color="#333")
    for r in RN:
        ax.text(-3.8, xy(1, r)[1], r, ha="center", va="center", fontsize=9, color="#333")

    # XIAO 몸체 (21 x 17.8), USB-C 왼쪽
    x0 = xy(2, "C")[0] - 2.1; y0 = xy(2, "C")[1] - 1.3
    ax.add_patch(Rectangle((x0 - 1.2, y0), 21.0, 17.8, facecolor="#1b3a5c", alpha=0.25, edgecolor="#1b3a5c", lw=2, ls="--", zorder=4))
    ax.add_patch(Rectangle((x0 - 3.2, y0 + 5.5), 2.2, 6.8, facecolor="#777", edgecolor="#444", zorder=5))
    ax.text(x0 - 2.1, y0 + 13.4, "USB-C", ha="center", fontsize=8, color="#333")
    ax.text(x0 + 9.3, y0 + 8.9, "XIAO ESP32-C6 (윗면, U.FL 소켓 이쪽 →)", ha="center", va="center", fontsize=9.5, color="#1b3a5c", zorder=6)
    for i, (nb, nt) in enumerate(zip(XIAO_BOT, XIAO_TOP)):
        xb, yb = xy(2 + i, "C"); xt, yt = xy(2 + i, "I")
        ax.add_patch(Circle((xb, yb), 1.15, facecolor="none", edgecolor="#1565c0", lw=2.0, zorder=7))
        ax.add_patch(Circle((xt, yt), 1.15, facecolor="none", edgecolor="#1565c0", lw=2.0, zorder=7))
        ax.text(xb, yb - 2.2, nb, ha="center", va="top", fontsize=8.5, color="#1565c0", weight="bold")
        ax.text(xt, yt + 2.1, nt, ha="center", va="bottom", fontsize=8.5, color="#1565c0", weight="bold")

    # 레이더 (핀 세로, 몸체 오른쪽)
    px = xy(RCOL, "D")[0]; pyc = (xy(RCOL, "D")[1] + xy(RCOL, "H")[1]) / 2
    ax.add_patch(Rectangle((px - 2.54, pyc - 11.0), 16.0, 22.0, facecolor="#2f6f4f", alpha=0.25, edgecolor="#1b4d35", lw=2, ls="--", zorder=4))
    for (ox, oy) in [(2.0, -8.0), (2.0, 3.5), (8.5, -2.5)]:
        ax.add_patch(Rectangle((px + ox, pyc + oy), 3.0, 4.0, facecolor="#b8860b", alpha=0.4, edgecolor="none", zorder=5))
    ax.text(px + 6.5, pyc + 9.2, "LD2410C-P (안테나 면 위)", ha="center", fontsize=9, color="#1b4d35", zorder=6)
    for (r, n, col) in RADAR:
        x, y = xy(RCOL, r)
        ax.add_patch(Circle((x, y), 1.15, facecolor="none", edgecolor=col, lw=2.4, zorder=7))
        ax.text(x - 2.0, y, n, ha="right", va="center", fontsize=8.5, color=col, weight="bold", zorder=8)

    # 배선 (납땜면에서 잇는 선 — 개념)
    for (rr, xr, xc, col, lab) in WIRES:
        x1, y1 = xy(RCOL, rr); x2, y2 = xy(xc, xr)
        ax.plot([x1, x2], [y1, y2], color=col, lw=2.0, alpha=0.55, ls=(0, (4, 2)), zorder=1)
    ax.text(xy(20, "A")[0], -8.0, "점선 = 납땜면에서 잇는 선 5가닥 (하네스 심선). 핀 끝 봉우리끼리 직접 납땜하거나 인접 구멍으로 빼서 잇는다",
            ha="center", fontsize=9, color="#333")
    legend_y = -11.0
    for i, (rr, xr, xc, col, lab) in enumerate(WIRES):
        ax.text(2 + (i % 3) * 26, legend_y - (i // 3) * 2.3, "— " + lab, color=col, fontsize=9, weight="bold")

    ax.text(-1, xy(1, "L")[1] + 4.6, "경로 ③ 만능기판 단독 노드 — 부품면에서 본 배치 (28 × 12 구멍 = 71 × 30 mm 조각)", fontsize=13, weight="bold")
    ax.text(-1, xy(1, "L")[1] + 2.6, "주의: 레이더는 꽂기 전에 뒷면 글자로 VCC 위치 확인. XIAO는 실크 글자(D0·5V)를 보고 줄을 맞춘다.", fontsize=9.5, color="#b71c1c")
    ax.set_xlim(-6, (COLS - 1) * P + 4); ax.set_ylim(-15.5, (ROWS - 1) * P + 7)
    ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(out, dpi=150, facecolor="white", bbox_inches="tight")
    print(out)


if __name__ == "__main__":
    main(os.path.join(HERE, "perfboard_node.png"))
