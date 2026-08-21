"""설계를 PNG 로 렌더링해서 눈으로 확인한다 (상면/하면/조립)."""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon, Wedge, FancyBboxPatch
from matplotlib.path import Path
import matplotlib.patches as mpatches

import design as D

C_BOARD = "#1f6b3a"
C_TOP = "#d98a2b"
C_BOT = "#2f7fd0"
C_PAD = "#e8c15a"
C_SILK = "#f2f2f2"
C_HOLE = "#101010"


def _outline_path():
    verts, codes = [], []
    for e in D.OUTLINE:
        if e[0] == "line":
            _, x1, y1, x2, y2 = e
            if not verts:
                verts.append((x1, y1)); codes.append(Path.MOVETO)
            verts.append((x2, y2)); codes.append(Path.LINETO)
        else:
            _, cx, cy, r, a0, a1 = e
            n = 16
            for k in range(n + 1):
                t = math.radians(a0 + (a1 - a0) * k / n)
                p = (cx + r * math.cos(t), cy + r * math.sin(t))
                if not verts:
                    verts.append(p); codes.append(Path.MOVETO)
                elif k > 0 or True:
                    verts.append(p); codes.append(Path.LINETO)
    verts.append(verts[0]); codes.append(Path.CLOSEPOLY)
    return Path(verts, codes)


def _draw_trace(ax, pts, width, color, alpha=1.0, z=2):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ax.plot(xs, ys, color=color, linewidth=width, alpha=alpha,
            solid_capstyle="round", solid_joinstyle="round", zorder=z)


def _pt_per_mm(ax, fig):
    bb = ax.get_window_extent()
    xr = ax.get_xlim()[1] - ax.get_xlim()[0]
    return bb.width / xr * 72.0 / fig.dpi


def render(path, side="top", show_assembly=True, dpi=200):
    fig, ax = plt.subplots(figsize=(D.BOARD_W / 8.0, D.BOARD_H / 8.0 + 0.6),
                           dpi=dpi)
    ax.set_xlim(-3, D.BOARD_W + 3)
    ax.set_ylim(-3, D.BOARD_H + 3)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("#14171a")

    ax.add_patch(mpatches.PathPatch(_outline_path(), facecolor=C_BOARD,
                                    edgecolor="#0d3a20", lw=1.2, zorder=0))
    fig.canvas.draw()
    k = _pt_per_mm(ax, fig)   # mm -> linewidth points

    layers = [D.BOT, D.TOP] if side == "top" else [D.TOP, D.BOT]
    for lay in layers:
        col = C_TOP if lay == D.TOP else C_BOT
        alpha = 1.0 if ((side == "top") == (lay == D.TOP)) else 0.35
        for (net, l, w, pts) in D.TRACES:
            if l != lay:
                continue
            _draw_trace(ax, pts, w * k, col, alpha,
                        z=2 if alpha == 1.0 else 1)

    # 패드
    for (ref, pin), p in D.PADS.items():
        if p["kind"] == "tht":
            if p["shape"] == "square":
                ax.add_patch(Rectangle((p["x"] - p["dia"] / 2,
                                        p["y"] - p["dia"] / 2),
                                       p["dia"], p["dia"],
                                       facecolor=C_PAD, edgecolor="none", zorder=3))
            else:
                ax.add_patch(Circle((p["x"], p["y"]), p["dia"] / 2,
                                    facecolor=C_PAD, edgecolor="none", zorder=3))
            ax.add_patch(Circle((p["x"], p["y"]), p["drill"] / 2,
                                facecolor=C_HOLE, edgecolor="none", zorder=4))
        else:
            vis = (side == "top")
            ax.add_patch(Rectangle((p["x"] - p["w"] / 2, p["y"] - p["h"] / 2),
                                   p["w"], p["h"], facecolor=C_PAD,
                                   alpha=1.0 if vis else 0.3,
                                   edgecolor="none", zorder=3))

    for (net, x, y) in D.VIAS:
        ax.add_patch(Circle((x, y), D.VIA_DIA / 2, facecolor=C_PAD, zorder=3))
        ax.add_patch(Circle((x, y), D.VIA_DRILL / 2, facecolor=C_HOLE, zorder=4))

    for h in D.HOLES:
        ax.add_patch(Circle((h["x"], h["y"]), h["d"] / 2, facecolor=C_HOLE,
                            edgecolor="#c9c9c9", lw=0.4, zorder=5))

    # 실크 - Gerber 와 완전히 같은 내용을 쓰기 위해 fab.silk_items() 를 재사용
    import fab
    for poly in fab.silk_items(side):
        ax.plot([p[0] for p in poly], [p[1] for p in poly], color=C_SILK,
                lw=max(fab.SILK_W * k, 0.35), zorder=6,
                solid_capstyle="round", solid_joinstyle="round")

    title = (f"{D.TITLE} {D.REV}  -  "
             f"{'TOP (부품면)' if side=='top' else 'BOTTOM (하면, X-ray)'}  "
             f"{D.BOARD_W:.0f} x {D.BOARD_H:.0f} mm")
    ax.set_title(title, color="#e6e6e6", fontsize=9, pad=6)
    fig.tight_layout()
    fig.savefig(path, dpi=dpi, facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


if __name__ == "__main__":
    import os
    out = os.path.join(os.path.dirname(__file__), "out")
    os.makedirs(out, exist_ok=True)
    print(render(os.path.join(out, "preview_top.png"), "top"))
    print(render(os.path.join(out, "preview_bottom.png"), "bottom"))
