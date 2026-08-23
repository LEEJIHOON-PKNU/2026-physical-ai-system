#!/usr/bin/env python3
"""오늘 만드는 시연 노드(기존 v2.2 보드 + USB 전원) — 번호만 맞춰 잇는 배선 지도.

    python3 docs/figures/make_build_today_fig.py -> docs/figures/build_today.png

왼쪽: 기판을 뒤집어(아랫면) 본 XIAO 핀 끝 — 선이 붙는 5곳에 번호.
오른쪽: 레이더 어댑터(만능기판) 납땜면 — 같은 번호끼리 선으로 잇는다.
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pcb"))
import design as D

for cand in ["AppleGothic", "Apple SD Gothic Neo", "NanumGothic", "Malgun Gothic"]:
    if any(f.name == cand for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = cand
        break
plt.rcParams["axes.unicode_minus"] = False

# 번호, 색, 레이더 핀, XIAO 핀(ref,pin), 설명
WIRES = [
    (1, "#d32f2f", "VCC", ("U1", "5V"), "빨강  전원 +"),
    (2, "#212121", "GND", ("U1", "GND"), "검정  전원 -"),
    (3, "#2e7d32", "TX", ("U1", "D7"), "초록  레이더가 말하는 선"),
    (4, "#f9a825", "RX", ("U1", "D6"), "노랑  레이더가 듣는 선"),
    (5, "#6a1b9a", "OUT", ("U1", "D5"), "보라  사람 있음 신호"),
]
P = 2.54
RN = "ABCDEFGH"
PIN_COLS = [4, 5, 6, 7, 8]
PIN_NAMES = ["TX", "RX", "OUT", "GND", "VCC"]


def badge(ax, x, y, n, col, r=1.35, fs=11):
    ax.add_patch(Circle((x, y), r, facecolor=col, edgecolor="white", lw=1.6, zorder=12))
    ax.text(x, y, str(n), color="white", fontsize=fs, ha="center", va="center", weight="bold", zorder=13)


def main(out):
    fig = plt.figure(figsize=(15, 7.4), dpi=150, facecolor="white")
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.05], wspace=0.06)

    # ---- 왼쪽: 기판 아랫면(뒤집어 본 모습) ----
    ax = fig.add_subplot(gs[0, 0])
    W = 26.0
    ax.add_patch(Rectangle((0, 0), W, D.BOARD_H, facecolor="#1f6b3a", edgecolor="#0d3a20", lw=1.5, zorder=0))
    # 뒤집어 보므로 x 를 좌우반전해서 그린다 (USB-C 가 오른쪽으로 감)
    def fx(x):
        return W - x
    for (ref, pin), p in D.PADS.items():
        if ref not in ("U1", "J2") or p["kind"] != "tht":
            continue
        ax.add_patch(Circle((fx(p["x"]), p["y"]), p["dia"] / 2, facecolor="#e8c15a", edgecolor="none", zorder=3))
        ax.add_patch(Circle((fx(p["x"]), p["y"]), 0.5, facecolor="#111", edgecolor="none", zorder=4))
        if ref == "U1":
            ax.text(fx(p["x"]), p["y"] + (2.0 if p["y"] > 12.5 else -2.0), pin, color="#eee", fontsize=7,
                    ha="center", va="center", zorder=5)
    ax.add_patch(Rectangle((fx(21.5), 6.1), 21.0, 17.8, facecolor="none", edgecolor="#90caf9", lw=1.2, ls="--", zorder=5))
    ax.text(fx(11.0), 15.3, "XIAO 가 붙어 있는 자리\n(반대면)", color="#90caf9", fontsize=8.5, ha="center", va="center")
    ax.add_patch(Rectangle((W - 0.4, 9.0), 2.0, 7.0, facecolor="#888", edgecolor="#444", zorder=6))
    ax.text(W + 0.9, 17.5, "USB-C\n(이쪽)", color="#333", fontsize=8, ha="center")
    for (n, col, rname, (ref, pin), desc) in WIRES:
        p = D.PADS[(ref, pin)]
        x, y = fx(p["x"]), p["y"]
        ax.add_patch(Circle((x, y), 1.25, facecolor="none", edgecolor=col, lw=2.4, zorder=8))
        off = 4.9 if y > 12.5 else -4.9
        badge(ax, x, y + off, n, col)
    ax.text(fx(12.0), 28.6, "① 기판을 뒤집는다 — XIAO 핀 끝이 14개 튀어나와 있다", color="#111", fontsize=10, ha="center")
    ax.text(fx(12.0), -0.9, "선은 번호가 붙은 핀 끝(납 봉우리)에 댄다", color="#111", fontsize=9.5, ha="center")
    ax.set_xlim(-1.5, W + 3.5); ax.set_ylim(-2.2, 30.5); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("기판(v2.2) 아랫면 — 선이 붙는 곳 5군데", fontsize=12, pad=8)

    # ---- 오른쪽: 레이더 어댑터 납땜면 ----
    ax = fig.add_subplot(gs[0, 1])
    COLS, ROWS = 11, 8
    def xy(col, row):  # 납땜면에서 보므로 열을 좌우반전
        return (COLS - col) * P, RN.index(row) * P
    ax.add_patch(FancyBboxPatch((-1.3, -1.3), (COLS - 1) * P + 2.6, (ROWS - 1) * P + 2.6, boxstyle="round,pad=0.6",
                                facecolor="#c9a86a", edgecolor="#5b4a2a", lw=2, zorder=0))
    for c in range(1, COLS + 1):
        for r in RN:
            x, y = xy(c, r)
            ax.add_patch(Circle((x, y), 0.95, facecolor="#e9dcb8", edgecolor="#8a7a55", lw=0.5, zorder=2))
            ax.add_patch(Circle((x, y), 0.45, facecolor="#3a3a3a", edgecolor="none", zorder=3))
    # 모듈은 반대면: 점선으로만
    px0, py = xy(PIN_COLS[0], "G"); px1 = xy(PIN_COLS[-1], "G")[0]
    cx = (px0 + px1) / 2
    ax.add_patch(Rectangle((cx - 11.0, py - 13.46), 22.0, 16.0, facecolor="none", edgecolor="#1b4d35", lw=1.5, ls="--", zorder=4))
    ax.text(cx, py - 11.0, "레이더 모듈은 반대면(위)에 꽂혀 있음", color="#1b4d35", fontsize=8.5, ha="center", zorder=6)
    for c, nm in zip(PIN_COLS, PIN_NAMES):
        x, y = xy(c, "G")
        w = [w for w in WIRES if w[2] == nm][0]
        ax.add_patch(Circle((x, y), 1.25, facecolor="none", edgecolor=w[1], lw=2.4, zorder=8))
        badge(ax, x, y + 4.6, w[0], w[1])
        ax.text(x, y - 2.1, nm, color=w[1], fontsize=8, ha="center", va="top", weight="bold")
    ax.text(cx, -5.0, "② 어댑터도 뒤집어(납땜면) 본다 — 핀 5개에 같은 번호", color="#111", fontsize=10, ha="center")
    ax.set_xlim(-4, (COLS - 1) * P + 4); ax.set_ylim(-7.5, (ROWS - 1) * P + 8); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("레이더 어댑터(만능기판) 납땜면 — 핀 5개", fontsize=12, pad=8)

    # 범례
    for i, (n, col, rname, (ref, pin), desc) in enumerate(WIRES):
        fig.text(0.10 + (i % 3) * 0.30, 0.055 - (i // 3) * 0.04, f"● {n}  {desc}  ({rname} ↔ {pin})", color=col, fontsize=10.5, weight="bold")
    fig.suptitle("오늘 만드는 노드 — 같은 번호끼리 선 한 가닥으로 잇는다 (5가닥이 전부)", fontsize=14, y=0.985)
    fig.savefig(out, dpi=150, facecolor="white", bbox_inches="tight")
    print(out)


if __name__ == "__main__":
    main(os.path.join(HERE, "build_today.png"))
