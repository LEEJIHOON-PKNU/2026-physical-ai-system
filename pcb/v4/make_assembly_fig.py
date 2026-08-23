#!/usr/bin/env python3
"""v4.0 조립 그림: 손납땜 2개(XIAO, 레이더)의 위치·방향 + 셀 극성 + 커넥터/스위치/LED 위치.

    python3 make_assembly_fig.py  -> out/assembly_v4.png, ../../docs/figures/pcb_v4_assembly.png
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D
import fab

for cand in ["AppleGothic", "Apple SD Gothic Neo", "NanumGothic", "Malgun Gothic"]:
    if any(f.name == cand for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = cand
        break
plt.rcParams["axes.unicode_minus"] = False

C_BOARD, C_PAD, C_SILK = "#1f6b3a", "#e8c15a", "#f2f2f2"


def draw_board(ax, silk=True, smd_alpha=1.0):
    ax.add_patch(Rectangle((0, 0), D.BOARD_W, D.BOARD_H, facecolor=C_BOARD, edgecolor="#0d3a20", lw=1.5, zorder=0))
    for (ref, pin), p in D.PADS.items():
        if p["kind"] == "tht":
            ax.add_patch(Circle((p["x"], p["y"]), p["dia"] / 2, facecolor=C_PAD, edgecolor="none", zorder=3))
            ax.add_patch(Circle((p["x"], p["y"]), p["drill"] / 2, facecolor="#111", edgecolor="none", zorder=4))
        else:
            ax.add_patch(Rectangle((p["x"] - p["w"] / 2, p["y"] - p["h"] / 2), p["w"], p["h"], facecolor=C_PAD,
                                   alpha=smd_alpha, edgecolor="none", zorder=3))
    for h in D.HOLES:
        ax.add_patch(Circle((h["x"], h["y"]), h["d"] / 2, facecolor="#111", edgecolor="#bbb", lw=0.4, zorder=5))
    if silk:
        for poly in fab.silk_items("top"):
            ax.plot([p[0] for p in poly], [p[1] for p in poly], color=C_SILK, lw=0.8, zorder=6, solid_capstyle="round")
    ax.set_aspect("equal"); ax.axis("off")


def label(ax, x, y, text, color, dx=0, dy=0, fs=9, ha="center"):
    ax.annotate(text, (x, y), xytext=(x + dx, y + dy), fontsize=fs, color="white", ha=ha, va="center",
                bbox=dict(boxstyle="round,pad=0.3", fc=color, ec="none"),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.5), zorder=10)


def main(out_paths):
    fig = plt.figure(figsize=(14, 8.6), dpi=160, facecolor="#14171a")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.35], wspace=0.08, hspace=0.22)

    # (1) 전체: JLCPCB 에서 온 상태 + 우리가 꽂는 2개
    ax = fig.add_subplot(gs[0, :])
    draw_board(ax)
    ax.set_xlim(-4, D.BOARD_W + 4); ax.set_ylim(-7, D.BOARD_H + 8)
    # JLCPCB 실장 부품 = 반투명 흰 사각 (courtyard)
    for c in D.COMPONENTS:
        if not c["populate"]:
            continue
        fp = D.FOOTPRINTS[c["fp"]]
        x0, y0, x1, y1 = fp["courtyard"]
        pts = [D.xf(c, x0, y0), D.xf(c, x1, y1)]
        xa, xb = min(p[0] for p in pts), max(p[0] for p in pts)
        ya, yb = min(p[1] for p in pts), max(p[1] for p in pts)
        ax.add_patch(Rectangle((xa, ya), xb - xa, yb - ya, facecolor="#ffffff", alpha=0.22, edgecolor="#ffffff", lw=0.5, zorder=7))
    u1 = D.COMP["U1"]; j3 = D.COMP["J3"]
    ax.add_patch(Rectangle((0.5, 6.1), 21.0, 17.8, facecolor="none", edgecolor="#64b5f6", lw=2.2, ls="--", zorder=8))
    ax.add_patch(Rectangle((150.46, 4.0), 16.0, 22.0, facecolor="none", edgecolor="#ff8a65", lw=2.2, ls="--", zorder=8))
    label(ax, 11.0, 24.0, "① XIAO ESP32-C6 — 14핀 스루홀에 꽂고 아랫면 납땜 (USB-C 왼쪽 끝)", "#1565c0", dx=36, dy=9.5, fs=9, ha="center")
    label(ax, 158.5, 26.0, "② LD2410C-P — 5핀 꽂고 아랫면 납땜 (안테나 면 위)", "#e64a19", dx=-40, dy=9.5, fs=9)
    ax.text(84, -4.2, "흰 반투명 = JLCPCB 가 실장해서 오는 31개 (손댈 것 없음)", color="#ddd", fontsize=9, ha="center")
    ax.set_title("CSI-NODE-PWR v4.0 — JLCPCB PCBA 완성 보드에 2개만 꽂는다", color="#fff", fontsize=12, pad=6)

    # (2) 왼쪽 확대: XIAO 방향, EXP, CHG, LED, 스위치
    ax = fig.add_subplot(gs[1, 0])
    draw_board(ax)
    ax.set_xlim(-2, 64); ax.set_ylim(-4, 33)
    ax.add_patch(Rectangle((0.5, 6.1), 21.0, 17.8, facecolor="none", edgecolor="#64b5f6", lw=2.0, ls="--", zorder=8))
    ax.text(11.0, 15.0, "XIAO\n(USB-C 이쪽 ←)", color="#64b5f6", fontsize=9, ha="center", va="center", zorder=9)
    label(ax, 33.0, 0.3, "CHG: 충전 USB-C (아래 변)", "#ef6c00", dx=8, dy=-3.4, fs=8.5)
    label(ax, 54.0, 29.8, "전원 스위치 노브 (위 변 밖)", "#6a1b9a", dx=-2, dy=2.4, fs=8.5)
    label(ax, 29.0, 27.5, "PWR · CHG · FULL LED", "#2e7d32", dx=-12, dy=4.2, fs=8.5)
    label(ax, 12.85, 27.0, "EXP 패드 (미실장, 선택)", "#37474f", dx=-2, dy=4.2, fs=8.5)
    ax.set_title("왼쪽 끝 — XIAO 와 커넥터/표시등", color="#e6e6e6", fontsize=10)

    # (3) 오른쪽 확대: 레이더 방향 + 셀 극성
    ax = fig.add_subplot(gs[1, 1])
    draw_board(ax)
    ax.set_xlim(56, 170); ax.set_ylim(-4, 33)
    ax.add_patch(Rectangle((150.46, 4.0), 16.0, 22.0, facecolor="#2f6f4f", alpha=0.35, edgecolor="#ff8a65", lw=2.0, ls="--", zorder=8))
    for name, y in [("TX", 9.92), ("RX", 12.46), ("OUT", 15.0), ("GND", 17.54), ("VCC", 20.08)]:
        ax.text(155.2, y, name, color="#ffd54f", fontsize=8.5, va="center", zorder=9, weight="bold")
    ax.text(158.5, 2.2, "모듈 몸체는 이 사각 안 (핀 줄이 왼쪽, 몸체 오른쪽)", color="#ff8a65", fontsize=8, ha="center", zorder=9)
    label(ax, 64.7, 15.0, "셀 ⊕ (이쪽이 +)", "#d32f2f", dx=14, dy=-12.5, fs=9)
    label(ax, 147.3, 15.0, "셀 ⊖", "#37474f", dx=-14, dy=-12.5, fs=9)
    ax.text(106, 15, "18650 홀더 (JLCPCB 실장) — 셀은 우리가 끼운다", color="#ddd", fontsize=9, ha="center", va="center", zorder=9)
    ax.set_title("오른쪽 끝 — 레이더 방향과 셀 극성", color="#e6e6e6", fontsize=10)

    fig.suptitle("v4.0 조립: 납땜 2곳(①②) → 안테나 IPEX 를 XIAO U.FL 에 → 셀 삽입 → 스위치 ON", color="#fff", fontsize=12, y=0.98)
    for out in out_paths:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        fig.savefig(out, dpi=160, facecolor=fig.get_facecolor(), bbox_inches="tight")
        print(out)


if __name__ == "__main__":
    main([os.path.join(HERE, "out", "assembly_v4.png"),
          os.path.join(HERE, "..", "..", "docs", "figures", "pcb_v4_assembly.png")])
