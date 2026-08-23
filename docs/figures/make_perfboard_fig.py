#!/usr/bin/env python3
"""만능기판 레이더 어댑터 그림 (LD2410C-P = 2.54 mm 피치, 핀 5개가 그대로 꽂힌다).

    python3 docs/figures/make_perfboard_fig.py  ->  docs/figures/perfboard_radar_adapter.png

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
PIN_NAMES = ["TX", "RX", "OUT", "GND", "VCC"]
PIN_COL = {"TX": "#2e7d32", "RX": "#f9a825", "OUT": "#6a1b9a", "GND": "#212121", "VCC": "#d32f2f"}


def xy(col, row):
    return (col - 1) * P, ROW_NAMES.index(row) * P


def main(out):
    fig, ax = plt.subplots(figsize=(11, 8.6), dpi=160)
    fig.patch.set_facecolor("white")
    # 기판
    ax.add_patch(FancyBboxPatch((-1.3, -1.3), (COLS - 1) * P + 2.6, (ROWS - 1) * P + 2.6, boxstyle="round,pad=0.6",
                                facecolor="#c9a86a", edgecolor="#5b4a2a", lw=2, zorder=0))
    for c in range(1, COLS + 1):
        for r in ROW_NAMES:
            x, y = xy(c, r)
            ax.add_patch(Circle((x, y), 0.95, facecolor="#e9dcb8", edgecolor="#8a7a55", lw=0.6, zorder=2))
            ax.add_patch(Circle((x, y), 0.45, facecolor="#3a3a3a", edgecolor="none", zorder=3))
    for c in range(1, COLS + 1):
        ax.text(xy(c, "A")[0], -3.4, str(c), ha="center", va="center", fontsize=10, color="#333")
    for r in ROW_NAMES:
        ax.text(-3.6, xy(1, r)[1], r, ha="center", va="center", fontsize=10, color="#333")

    # 모듈 몸체 (22 x 16): 핀 줄이 위쪽 변에서 2.54 안쪽, 몸체는 핀 줄 아래로 13.46
    px0, py = xy(PIN_COLS[0], PIN_ROW)
    px1 = xy(PIN_COLS[-1], PIN_ROW)[0]
    cx = (px0 + px1) / 2
    body = Rectangle((cx - 11.0, py - 13.46), 22.0, 16.0, facecolor="#2f6f4f", alpha=0.28, edgecolor="#1b4d35",
                     lw=2.0, ls="--", zorder=4)
    ax.add_patch(body)
    # 안테나 패치 3개 (앞면 표시용, 개념도)
    for (ox, oy) in [(-5.5, -8.5), (1.5, -8.5), (-2.0, -3.5)]:
        ax.add_patch(Rectangle((cx + ox, py + oy), 4.0, 3.0, facecolor="#b8860b", alpha=0.45, edgecolor="none", zorder=5))
    ax.text(cx, py - 11.8, "LD2410C-P 모듈 (안테나 면이 위, 핀이 만능기판을 관통)", ha="center", va="center",
            fontsize=9.5, color="#1b4d35", zorder=6)

    # 핀 5개
    for c, n in zip(PIN_COLS, PIN_NAMES):
        x, y = xy(c, PIN_ROW)
        ax.add_patch(Circle((x, y), 1.15, facecolor="none", edgecolor=PIN_COL[n], lw=2.6, zorder=7))
        ax.text(x, y + 1.9, n, ha="center", va="bottom", fontsize=10.5, color=PIN_COL[n], weight="bold", zorder=8)
    ax.text(cx, xy(1, "H")[1] + 3.9, f"핀 5개를 {PIN_ROW}{PIN_COLS[0]}~{PIN_ROW}{PIN_COLS[-1]} 구멍에 그대로 꽂는다 (2.54 mm 피치)",
            ha="center", fontsize=10.5, color="#333")

    # 하네스: 납땜면에서 핀 끝에 직접 납땜해 아래로 뺀다 (개념 화살표)
    for c, n in zip(PIN_COLS, PIN_NAMES):
        x, y = xy(c, PIN_ROW)
        ax.plot([x, x], [y - 1.3, -6.2], color=PIN_COL[n], lw=2.2, alpha=0.55, zorder=1, ls=(0, (3, 2)))
        ax.text(x, -7.0, n, ha="center", va="top", fontsize=9.5, color=PIN_COL[n], weight="bold")
    ax.text(cx, -9.6, "하네스 5가닥(빨강 VCC·검정 GND·노랑 RX·초록 TX·흰 OUT)은 납땜면에서 핀 끝 봉우리에 직접 납땜",
            ha="center", fontsize=9.5, color="#333")
    ax.text(cx, -11.2, "→ 캐리어 보드 아랫면 핀 끝으로 (WIRING.md 3절 좌표). 점퍼·구멍 번호 맞추기 없음",
            ha="center", fontsize=9.5, color="#333")

    ax.text(-1.0, xy(1, "H")[1] + 7.2,
            "주의: 꽂기 전에 모듈 뒷면(핀 쪽) 인쇄 글자로 VCC 위치를 확인한다. 안테나 면을 보고 핀 줄이 위(먼 쪽)에 오게 놓으면 왼쪽부터 TX RX OUT GND VCC",
            ha="left", fontsize=9, color="#b71c1c")

    ax.set_xlim(-5.5, (COLS - 1) * P + 5.0)
    ax.set_ylim(-12.5, (ROWS - 1) * P + 8.6)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("만능기판 레이더 어댑터 28 × 22 mm (11 × 8 구멍) — 부품면(모듈 쪽)에서 본 그림", fontsize=13, pad=8)
    fig.savefig(out, dpi=160, facecolor="white", bbox_inches="tight")
    print(out)


if __name__ == "__main__":
    main(os.path.join(HERE, "perfboard_radar_adapter.png"))
