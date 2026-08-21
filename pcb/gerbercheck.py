"""생성된 Gerber/Excellon 을 '다시 읽어서' 렌더링하는 독립 검증기.

design.py 를 보지 않고 오직 출력 파일만 파싱한다. 즉 여기서 그림이 제대로
나오면 JLCPCB CAM 이 보는 것과 같은 것을 본 셈이다.
"""
import math
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle


def parse_gerber(path):
    """-> (strokes, flashes)  strokes: [(pts, width)], flashes: [(shape, x, y, ...)]"""
    txt = open(path, encoding="ascii", errors="replace").read()
    scale = None
    aps = {}
    strokes, flashes = [], []
    cur = None
    x = y = 0.0
    pen = []

    m = re.search(r"%FSLAX(\d)(\d)Y\d\d\*%", txt)
    if not m:
        raise ValueError(f"{path}: FS 지시자 없음")
    dec = int(m.group(2))
    scale = 10.0 ** dec

    for m in re.finditer(r"%ADD(\d+)([CR]),([0-9.X]+)\*%", txt):
        d = int(m.group(1))
        if m.group(2) == "C":
            aps[d] = ("C", float(m.group(3)))
        else:
            w, h = m.group(3).split("X")
            aps[d] = ("R", float(w), float(h))

    for line in txt.splitlines():
        line = line.strip()
        if line.startswith("%") or line.startswith("G04"):
            continue
        m = re.fullmatch(r"D(\d+)\*", line)
        if m:
            d = int(m.group(1))
            if d >= 10:
                if pen:
                    strokes.append((pen, aps[cur][1]))
                    pen = []
                cur = d
            continue
        m = re.fullmatch(r"(?:X(-?\d+))?(?:Y(-?\d+))?D0?([123])\*", line)
        if m:
            if m.group(1) is not None:
                x = int(m.group(1)) / scale
            if m.group(2) is not None:
                y = int(m.group(2)) / scale
            op = m.group(3)
            if op == "2":
                if pen:
                    strokes.append((pen, aps[cur][1]))
                pen = [(x, y)]
            elif op == "1":
                if not pen:
                    pen = [(x, y)]
                else:
                    pen.append((x, y))
            elif op == "3":
                if pen:
                    strokes.append((pen, aps[cur][1]))
                    pen = []
                flashes.append((aps[cur], x, y))
    if pen:
        strokes.append((pen, aps[cur][1]))
    return strokes, flashes


def parse_drill(path):
    txt = open(path, encoding="ascii", errors="replace").read()
    tools, holes = {}, []
    cur = None
    for line in txt.splitlines():
        line = line.strip()
        m = re.fullmatch(r"T(\d+)C([\d.]+)", line)
        if m:
            tools[int(m.group(1))] = float(m.group(2))
            continue
        m = re.fullmatch(r"T(\d+)", line)
        if m:
            cur = tools.get(int(m.group(1)))
            continue
        m = re.fullmatch(r"X(-?[\d.]+)Y(-?[\d.]+)", line)
        if m and cur:
            holes.append((float(m.group(1)), float(m.group(2)), cur))
    return holes


def render(outdir, base, path, side="top", dpi=200):
    G = lambda ext: os.path.join(outdir, f"{base}{ext}")

    edge_s, _ = parse_gerber(G(".GKO"))
    xs = [p[0] for s, _ in edge_s for p in s]
    ys = [p[1] for s, _ in edge_s for p in s]
    w, h = max(xs) - min(xs), max(ys) - min(ys)

    fig, ax = plt.subplots(figsize=(w / 8.0, h / 8.0 + 0.6), dpi=dpi)
    ax.set_xlim(min(xs) - 3, max(xs) + 3)
    ax.set_ylim(min(ys) - 3, max(ys) + 3)
    ax.set_aspect("equal"); ax.axis("off")
    fig.patch.set_facecolor("#14171a")
    fig.canvas.draw()
    bb = ax.get_window_extent()
    k = bb.width / (ax.get_xlim()[1] - ax.get_xlim()[0]) * 72.0 / fig.dpi

    # 보드 바탕
    ax.fill([p[0] for s, _ in edge_s for p in s],
            [p[1] for s, _ in edge_s for p in s],
            color="#1f6b3a", zorder=0)

    order = [(".GBL", "#2f7fd0", 0.35), (".GTL", "#d98a2b", 1.0)] \
        if side == "top" else [(".GTL", "#d98a2b", 0.30), (".GBL", "#2f7fd0", 1.0)]
    for ext, col, alpha in order:
        st, fl = parse_gerber(G(ext))
        for pts, wid in st:
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color=col,
                    lw=wid * k, alpha=alpha, solid_capstyle="round",
                    solid_joinstyle="round", zorder=1)
        for ap, fx, fy in fl:
            if ap[0] == "C":
                ax.add_patch(Circle((fx, fy), ap[1] / 2, color="#e8c15a",
                                    alpha=alpha, zorder=2))
            else:
                ax.add_patch(Rectangle((fx - ap[1] / 2, fy - ap[2] / 2),
                                       ap[1], ap[2], color="#e8c15a",
                                       alpha=alpha, zorder=2))

    silk_ext = ".GTO" if side == "top" else ".GBO"
    st, _ = parse_gerber(G(silk_ext))
    for pts, wid in st:
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color="#f4f4f4",
                lw=max(wid * k, 0.35), solid_capstyle="round", zorder=4)

    for (hx, hy, hd) in parse_drill(G("-PTH.DRL")):
        ax.add_patch(Circle((hx, hy), hd / 2, color="#101010", zorder=3))
    for (hx, hy, hd) in parse_drill(G("-NPTH.DRL")):
        ax.add_patch(Circle((hx, hy), hd / 2, color="#101010",
                            ec="#cfcfcf", lw=0.4, zorder=5))

    ax.plot([p[0] for s, _ in edge_s for p in s],
            [p[1] for s, _ in edge_s for p in s],
            color="#f0e68c", lw=0.8, zorder=6)

    ax.set_title(f"GERBER 재파싱 검증 - {side.upper()}   "
                 f"({w:.1f} x {h:.1f} mm)", color="#e6e6e6", fontsize=9, pad=6)
    fig.tight_layout()
    fig.savefig(path, dpi=dpi, facecolor=fig.get_facecolor())
    plt.close(fig)
    return path, w, h


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "out")
    for side in ("top", "bottom"):
        p, w, h = render(out, "CSI-NODE-PWR",
                         os.path.join(out, f"gerber_{side}.png"), side)
        print(f"{p}   보드 {w:.2f} x {h:.2f} mm")
