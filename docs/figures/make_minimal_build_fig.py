#!/usr/bin/env python3
"""v2.2 보드 '최소 부품' 조립 그림: 브릿지 2곳 + 생략 부품 + 배선 탭.

    python3 docs/figures/make_minimal_build_fig.py
    -> docs/figures/v22_minimal_build.png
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
import design as D          # v2.2 single source
import fab

# 한글 폰트
for cand in ["AppleGothic", "Apple SD Gothic Neo", "NanumGothic", "Malgun Gothic"]:
    if any(f.name == cand for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = cand
        break
plt.rcParams["axes.unicode_minus"] = False

C_BOARD, C_PAD, C_SILK = "#1f6b3a", "#e8c15a", "#f2f2f2"
C_SKIP = "#9aa0a6"


def draw_board(ax, x0, x1, y0, y1, show_silk=True):
    ax.add_patch(Rectangle((0, 0), D.BOARD_W, D.BOARD_H, facecolor=C_BOARD, edgecolor="#0d3a20", lw=1.5, zorder=0))
    for (ref, pin), p in D.PADS.items():
        if p["kind"] == "tht":
            ax.add_patch(Circle((p["x"], p["y"]), p["dia"] / 2, facecolor=C_PAD, edgecolor="none", zorder=3))
            ax.add_patch(Circle((p["x"], p["y"]), p["drill"] / 2, facecolor="#111", edgecolor="none", zorder=4))
        else:
            ax.add_patch(Rectangle((p["x"] - p["w"] / 2, p["y"] - p["h"] / 2), p["w"], p["h"],
                                   facecolor=C_PAD, edgecolor="none", zorder=3))
    for h in D.HOLES:
        ax.add_patch(Circle((h["x"], h["y"]), h["d"] / 2, facecolor="#111", edgecolor="#bbb", lw=0.5, zorder=5))
    if show_silk:
        for poly in fab.silk_items("top"):
            ax.plot([p[0] for p in poly], [p[1] for p in poly], color=C_SILK, lw=0.9, zorder=6,
                    solid_capstyle="round")
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.axis("off")


def label(ax, x, y, text, color, dx=0, dy=0, fs=9, ha="center"):
    ax.annotate(text, (x, y), xytext=(x + dx, y + dy), fontsize=fs, color="white", ha=ha, va="center",
                bbox=dict(boxstyle="round,pad=0.3", fc=color, ec="none"),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6), zorder=10)


def main(out):
    fig = plt.figure(figsize=(13, 9.2), dpi=160, facecolor="#14171a")
    gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 1.25, 1.25], width_ratios=[1, 1], hspace=0.25, wspace=0.12)

    # --- (1) 전체 보드: 어디를 납땜하고 어디를 비우는가 -------------------------
    ax = fig.add_subplot(gs[0, :])
    draw_board(ax, -4, D.BOARD_W + 4, -5, D.BOARD_H + 7)
    skip = {"C1": "C1 생략", "R1": "R1 생략", "D1": "D1 생략", "R2": "R2 생략", "SW1": "SW1 생략(스위치 없음)"}
    for ref, txt in skip.items():
        c = D.COMP[ref]
        fp = D.FOOTPRINTS[c["fp"]]
        cx1, cy1, cx2, cy2 = fp["courtyard"]
        pts = [D.xf(c, cx1, cy1), D.xf(c, cx2, cy2)]
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
        y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
        ax.add_patch(Rectangle((x0 - 0.4, y0 - 0.4), x1 - x0 + 0.8, y1 - y0 + 0.8, facecolor="none",
                               edgecolor=C_SKIP, lw=1.2, ls="--", zorder=7))
    ax.text(78.0, -3.4, "점선 = 부품 없이 비워 둔다 (C1, R1, D1, R2, SW1)", color=C_SKIP, fontsize=9, ha="left")
    # 브릿지 2곳
    ax.add_patch(Rectangle((35.0, 17.0), 8.0, 7.0, facecolor="none", edgecolor="#ff5252", lw=2.0, zorder=8))
    ax.add_patch(Rectangle((34.0, 0.8), 6.8, 6.6, facecolor="none", edgecolor="#ff5252", lw=2.0, zorder=8))
    label(ax, 39.0, 24.2, "브릿지 ① F1 자리", "#d32f2f", dx=14, dy=5.5)
    label(ax, 37.4, 0.8, "브릿지 ② Q1 자리", "#d32f2f", dx=14, dy=-4.2)
    # 납땜하는 것
    label(ax, 12.5, 1.7, "XIAO 14핀 납땜 (USB-C가 왼쪽 끝)", "#1565c0", dx=-4, dy=-4.9, fs=8.5)
    label(ax, 45.0, 17.5, "홀더 ⊕ 러그", "#2e7d32", dx=18, dy=8.5, fs=8.5)
    label(ax, 125.0, 17.5, "홀더 ⊖ 러그", "#2e7d32", dx=-6, dy=8.5, fs=8.5)
    ax.set_title("① 어디를 납땜하고(파랑·초록·빨강) 어디를 비우나(점선)  —  CSI-NODE-PWR v2.2, 수동소자 0개",
                 color="#e6e6e6", fontsize=11, pad=4)

    # --- (2) 브릿지 ①: F1 패드 두 개를 선 토막으로 잇는다 ---------------------------
    ax = fig.add_subplot(gs[1, 0])
    draw_board(ax, 33.5, 45.0, 16.0, 25.0)
    f1 = D.PADS[("F1", "1")]; f2 = D.PADS[("F1", "2")]
    ax.plot([f1["x"], f2["x"]], [f1["y"], f2["y"]], color="#c0c0c0", lw=9, solid_capstyle="round", zorder=7)
    ax.plot([f1["x"], f2["x"]], [f1["y"], f2["y"]], color="#ff5252", lw=2.5, ls="--", zorder=8)
    ax.text(f1["x"], 23.9, "VBAT_F → Q1", color="#ffd54f", fontsize=8, ha="center")
    ax.text(f2["x"], 23.9, "VBAT+ ← 홀더 ⊕", color="#ffd54f", fontsize=8, ha="center")
    ax.text(39.5, 16.8, "브릿지 ①  F1(퓨즈) 두 패드 사이 2.7 mm —\n저항 다리 토막이나 하네스 심선을 얹고 양끝 납땜",
            color="white", fontsize=9, ha="center", va="bottom")
    ax.set_title("② 브릿지 ① 확대 (x 37.4 / 41.6, y 20.5)", color="#e6e6e6", fontsize=10)

    # --- (3) 브릿지 ②: Q1 패드 3개를 납으로 전부 잇는다 ------------------------------
    ax = fig.add_subplot(gs[1, 1])
    draw_board(ax, 33.0, 42.5, -1.2, 8.2)
    g = D.PADS[("Q1", "G")]; s = D.PADS[("Q1", "S")]; d = D.PADS[("Q1", "D")]
    blob = FancyBboxPatch((g["x"] - 0.9, g["y"] - 1.0), (s["x"] - g["x"]) + 1.8, (d["y"] - g["y"]) + 2.0,
                          boxstyle="round,pad=0.25", facecolor="#c0c0c0", alpha=0.85, edgecolor="#ff5252", lw=2.0, zorder=7)
    ax.add_patch(blob)
    ax.text(g["x"] - 1.2, g["y"] - 2.0, "G (GATE, 미접속)", color="#ffd54f", fontsize=7.5, ha="center")
    ax.text(s["x"] + 1.4, s["y"] - 2.0, "S ← VBAT_F", color="#ffd54f", fontsize=7.5, ha="center")
    ax.text(d["x"], d["y"] + 1.5, "D → VSYS", color="#ffd54f", fontsize=7.5, ha="center")
    ax.text(37.7, -1.0, "브릿지 ②  Q1(FET) 자리: 패드 3개를 납 한 덩어리로 전부 잇는다.\nGATE는 아무 데도 안 가므로 같이 붙어도 된다",
            color="white", fontsize=9, ha="center", va="bottom")
    ax.set_title("③ 브릿지 ② 확대 (x 36.5~38.5, y 3.4~5.6)", color="#e6e6e6", fontsize=10)

    # --- (4) XIAO 배터리선 + 레이더선 탭 (보드 아랫면 핀 끝) ------------------------
    ax = fig.add_subplot(gs[2, 0])
    draw_board(ax, 0.5, 24.5, 0.5, 24.5)
    taps = [("J2", "1", "B+ (빨강) → XIAO 뒷면 BAT+", "#d32f2f", (9.5, 16.5)),
            ("J2", "2", "B- (검정) → XIAO 뒷면 BAT-", "#37474f", (9.5, 8.5)),
            ("U1", "GND", "GND → 레이더 GND", "#37474f", (3.2, 23.7)),
            ("U1", "D7", "D7 → 레이더 TX", "#2e7d32", (22.6, 23.7)),
            ("U1", "D6", "D6 → 레이더 RX", "#f9a825", (22.0, 1.6)),
            ("U1", "D5", "D5 → 레이더 OUT", "#6a1b9a", (12.0, -0.9)),
            ("U1", "5V", "5V 핀 (USB 시연 때만 레이더 VCC)", "#ef6c00", (12.5, 22.0))]
    for ref, pin, txt, col, (tx, ty) in taps:
        p = D.PADS[(ref, pin)]
        ax.add_patch(Circle((p["x"], p["y"]), 1.25, facecolor="none", edgecolor=col, lw=2.2, zorder=8))
        ax.annotate(txt, (p["x"], p["y"]), xytext=(tx, ty), fontsize=7.5, color="white", ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.25", fc=col, ec="none"),
                    arrowprops=dict(arrowstyle="-", color=col, lw=1.2), zorder=10)
    ax.set_title("④ 선을 납땜하는 핀 (XIAO 쪽, 보드 아랫면 핀 끝)", color="#e6e6e6", fontsize=10)

    # --- (5) XIAO 뒷면 BAT 패드 개념도 -------------------------------------------------
    ax = fig.add_subplot(gs[2, 1])
    ax.set_xlim(-2, 26); ax.set_ylim(-2, 24); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(FancyBboxPatch((2, 1), 20, 17.8, boxstyle="round,pad=0.3", facecolor="#2b2b2b", edgecolor="#888", lw=1.2))
    ax.add_patch(Rectangle((2.5, 7.0), 2.0, 6.0, facecolor="#777", edgecolor="none"))   # USB-C (왼쪽 끝)
    ax.text(3.5, 14.2, "USB-C", color="#ccc", fontsize=7, ha="center")
    for i in range(7):
        ax.add_patch(Circle((4.5 + i * 2.54, 2.2), 0.55, facecolor="#d4af37", edgecolor="none"))
        ax.add_patch(Circle((4.5 + i * 2.54, 17.6), 0.55, facecolor="#d4af37", edgecolor="none"))
    ax.add_patch(Rectangle((17.6, 8.6), 2.2, 2.6, facecolor="#d4af37", edgecolor="#fff", lw=0.8))
    ax.add_patch(Rectangle((17.6, 4.8), 2.2, 2.6, facecolor="#d4af37", edgecolor="#fff", lw=0.8))
    ax.text(21.4, 9.9, "BAT+\n(D5 글자 쪽)", color="#ff5252", fontsize=8, va="center", weight="bold")
    ax.text(21.4, 6.1, "BAT-\n(D8 글자 쪽)", color="#80cbc4", fontsize=8, va="center", weight="bold")
    ax.text(12, 20.8, "XIAO 뒷면(핀이 튀어나온 면)을 보고 그린 개념도 — 패드 옆 실크 글자로 반드시 실물 확인",
            color="#ffd54f", fontsize=7.8, ha="center")
    ax.text(12, -1.2, "반대로 연결하면 XIAO가 즉사한다. 납땜 전에 두 번 본다.", color="#ff5252", fontsize=8.5, ha="center", weight="bold")
    ax.set_title("⑤ XIAO 뒷면 배터리 패드 (B+ / B- 선이 가는 곳)", color="#e6e6e6", fontsize=10)

    fig.suptitle("CSI-NODE-PWR v2.2 최소 부품 조립 — 납땜 포인트 한눈에", color="#ffffff", fontsize=13, y=0.995)
    fig.savefig(out, dpi=160, facecolor=fig.get_facecolor(), bbox_inches="tight")
    print(out)


if __name__ == "__main__":
    main(os.path.join(HERE, "v22_minimal_build.png"))
