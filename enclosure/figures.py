"""Draw the v2.7 build figures from the same meshes that go to the slicer.

Nothing here is drawn by eye.  The 3-D views rasterise the exported STLs, the
sections are cut out of those meshes with a plane, and the wiring diagram reads
its pin coordinates out of spec.py -- so a figure cannot drift away from the
part the way a hand-drawn one does.

    python3 enclosure/figures.py      # -> docs/figures/node_*.png

Outputs
    node_exploded.png   what goes where, cover lifted off
    node_bays.png       the tray from above: two bays, one basement
    node_section.png    cut across the XIAO: why the case is 29 mm tall
    node_wiring.png     the five jumpers, pin name to pin name
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
EXPORTS = HERE / "exports"
OUT = HERE.parent / "docs" / "figures"
SS = 2  # supersampling

FONTS = ("/System/Library/Fonts/AppleSDGothicNeo.ttc",
         "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
         "/Library/Fonts/AppleGothic.ttf")


def load_spec():
    loader = importlib.util.spec_from_file_location("spec", str(HERE / "spec.py"))
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    return module


S = load_spec()

INK = (34, 38, 44)
MUTED = (110, 118, 128)
PAPER = (247, 246, 243)
COL = {
    "tray": (126, 132, 140),
    "cover": (176, 182, 190),
    "xiao": (30, 58, 104),
    "radar": (26, 96, 68),
    "shell": (44, 46, 50),
    "metal": (196, 158, 66),
    "rod": (52, 54, 58),
    "wire": [(206, 62, 52), (40, 42, 46), (54, 148, 84),
             (222, 176, 40), (150, 96, 190)],
}
WIRE_LABEL = ["빨강", "검정", "초록", "노랑", "보라"]


def font(size):
    for path in FONTS:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Triangle soup helpers
# ---------------------------------------------------------------------------
def box_tris(x0, y0, z0, x1, y1, z1):
    p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    tris = []
    for a, b, c, d in quads:
        tris.append((p[a], p[b], p[c]))
        tris.append((p[a], p[c], p[d]))
    return tris


def cyl_tris(axis, c0, c1, u, v, r, segments=24):
    """Cylinder along `axis` ('x'|'y'|'z') from c0 to c1, centred at (u, v)."""
    ring = [(u + r * math.cos(2 * math.pi * i / segments),
             v + r * math.sin(2 * math.pi * i / segments)) for i in range(segments)]

    def pt(a, b, c):
        return {"x": (c, a, b), "y": (a, c, b), "z": (a, b, c)}[axis]

    tris = []
    for i in range(segments):
        a, b = ring[i], ring[(i + 1) % segments]
        tris.append((pt(*a, c0), pt(*b, c0), pt(*b, c1)))
        tris.append((pt(*a, c0), pt(*b, c1), pt(*a, c1)))
        tris.append((pt(u, v, c1), pt(*a, c1), pt(*b, c1)))
        tris.append((pt(u, v, c0), pt(*b, c0), pt(*a, c0)))
    return tris


def shift(tris, dx=0.0, dy=0.0, dz=0.0):
    return [tuple((v[0] + dx, v[1] + dy, v[2] + dz) for v in t) for t in tris]


def mesh_tris(path: Path):
    return [tuple(map(tuple, tri)) for tri in trimesh.load(path).triangles]


# ---------------------------------------------------------------------------
# Projection and z-buffered rasteriser
# ---------------------------------------------------------------------------
def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def _norm(a):
    return math.sqrt(sum(c * c for c in a))


def _unit(a):
    n = _norm(a)
    return tuple(c / n for c in a)


class View:
    def __init__(self, az_deg, el_deg, size, margin=54):
        az, el = math.radians(az_deg), math.radians(el_deg)
        self.dir = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
        r = _cross((0.0, 0.0, 1.0), self.dir)
        self.right = _unit(r if _norm(r) > 1e-6 else (1.0, 0.0, 0.0))
        self.up = _unit(_cross(self.dir, self.right))
        self.size, self.margin = size, margin
        self.scale, self.offset = 1.0, (0.0, 0.0)

    def plane(self, p):
        return (sum(p[i] * self.right[i] for i in range(3)),
                sum(p[i] * self.up[i] for i in range(3)))

    def depth(self, p):
        return sum(p[i] * self.dir[i] for i in range(3))

    def fit(self, tris):
        pts = [self.plane(v) for t in tris for v in t]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        w, h = self.size
        self.scale = min((w - 2 * self.margin) / max(max(xs) - min(xs), 1e-6),
                         (h - 2 * self.margin) / max(max(ys) - min(ys), 1e-6))
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        self.offset = (w / 2 - cx * self.scale, h / 2 + cy * self.scale)

    def px(self, p):
        u, v = self.plane(p)
        return (u * self.scale + self.offset[0], self.offset[1] - v * self.scale)


LIGHT = (0.32, -0.58, 0.75)


def shade(color, tri, view):
    a, b, c = tri
    n = _cross((b[0] - a[0], b[1] - a[1], b[2] - a[2]),
               (c[0] - a[0], c[1] - a[1], c[2] - a[2]))
    if _norm(n) < 1e-12:
        return color
    n = _unit(n)
    if sum(n[i] * view.dir[i] for i in range(3)) < 0:
        n = tuple(-c for c in n)
    lam = max(0.0, sum(n[i] * LIGHT[i] for i in range(3)))
    k = 0.44 + 0.56 * lam
    return tuple(min(255, int(ch * k)) for ch in color)


def render(parts, view, size):
    """parts: [(triangles, rgb)].  Per-pixel depth, because these meshes have a
    few very large triangles and centroid sorting puts walls in front of roofs."""
    w, h = size
    width, height = w * SS, h * SS
    zbuf = np.full((height, width), -np.inf, dtype=np.float32)
    img = np.empty((height, width, 3), dtype=np.uint8)
    img[:] = PAPER
    for tris, color in parts:
        for tri in tris:
            pix = [view.px(v) for v in tri]
            xs = [q[0] * SS for q in pix]
            ys = [q[1] * SS for q in pix]
            ds = [view.depth(v) for v in tri]
            x_lo, x_hi = max(int(min(xs)), 0), min(int(max(xs)) + 2, width)
            y_lo, y_hi = max(int(min(ys)), 0), min(int(max(ys)) + 2, height)
            if x_lo >= x_hi or y_lo >= y_hi:
                continue
            (x0, y0), (x1, y1), (x2, y2) = zip(xs, ys)
            denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(denom) < 1e-9:
                continue
            gx = np.arange(x_lo, x_hi, dtype=np.float32) + 0.5
            gy = np.arange(y_lo, y_hi, dtype=np.float32) + 0.5
            mx, my = np.meshgrid(gx, gy)
            b0 = ((y1 - y2) * (mx - x2) + (x2 - x1) * (my - y2)) / denom
            b1 = ((y2 - y0) * (mx - x2) + (x0 - x2) * (my - y2)) / denom
            b2 = 1.0 - b0 - b1
            inside = (b0 >= 0) & (b1 >= 0) & (b2 >= 0)
            if not inside.any():
                continue
            depth = b0 * ds[0] + b1 * ds[1] + b2 * ds[2]
            window = zbuf[y_lo:y_hi, x_lo:x_hi]
            paint = inside & (depth > window)
            if not paint.any():
                continue
            window[paint] = depth[paint]
            img[y_lo:y_hi, x_lo:x_hi][paint] = shade(color, tri, view)
    return Image.fromarray(img).resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------------------
# The parts that are not printed
# ---------------------------------------------------------------------------
def xiao_parts(dz=0.0):
    t = S.XIAO_PCB_T_MM
    out = [(shift(box_tris(S.XIAO_X0_MM, -S.XIAO_Y_HALF_MM, 0,
                           S.XIAO_X1_MM, S.XIAO_Y_HALF_MM, t), dz=dz), COL["xiao"]),
           (shift(box_tris(S.XIAO_X0_MM - S.XIAO_USB_OVERHANG_MM, -S.XIAO_USB_W_MM / 2, t,
                           S.XIAO_X0_MM + 7.0, S.XIAO_USB_W_MM / 2,
                           t + S.XIAO_USB_H_MM), dz=dz), COL["metal"])]
    for _, x, y in S.xiao_pins():
        out.append((shift(box_tris(x - S.DUPONT_SHELL_ROW_MM / 2,
                                   y - S.DUPONT_SHELL_CROSS_MM / 2, S.SHELL_BOT_Z,
                                   x + S.DUPONT_SHELL_ROW_MM / 2,
                                   y + S.DUPONT_SHELL_CROSS_MM / 2, S.SHELL_TOP_Z),
                          dz=dz), COL["shell"]))
    return out


def radar_parts(dz=0.0):
    out = [(shift(box_tris(S.RADAR_X0_MM, -S.RADAR_Y_HALF_MM, 0,
                           S.RADAR_X1_MM, S.RADAR_Y_HALF_MM,
                           S.RADAR_PCB_T_MM + S.RADAR_TOP_PARTS_MM), dz=dz), COL["radar"])]
    for _, x, y in S.radar_pins():
        out.append((shift(box_tris(x - S.DUPONT_SHELL_CROSS_MM / 2,
                                   y - S.DUPONT_SHELL_ROW_MM / 2, S.SHELL_BOT_Z,
                                   x + S.DUPONT_SHELL_CROSS_MM / 2,
                                   y + S.DUPONT_SHELL_ROW_MM / 2, S.SHELL_TOP_Z),
                          dz=dz), COL["shell"]))
    return out


def jumper_parts(dz=0.0):
    """One polyline per wire: down out of a shell, across the basement, back up."""
    xp = {n: (x, y) for n, x, y in S.xiao_pins()}
    rp = {n: (x, y) for n, x, y in S.radar_pins()}
    floor = S.SHELL_BOT_Z - 0.9
    out = []
    for i, (r_name, x_name) in enumerate(S.WIRING):
        (rx, ry), (xx, xy) = rp[r_name], xp[x_name]
        drop = 0.7 + 0.35 * i
        tris = []
        tris += box_tris(xx - 0.6, xy - 0.6, floor - drop, xx + 0.6, xy + 0.6, S.SHELL_BOT_Z)
        tris += box_tris(rx - 0.6, ry - 0.6, floor - drop, rx + 0.6, ry + 0.6, S.SHELL_BOT_Z)
        lo, hi = (xx, rx) if xx < rx else (rx, xx)
        tris += box_tris(lo, min(xy, ry) - 0.6, floor - drop - 1.2,
                         hi, min(xy, ry) + 0.6, floor - drop)
        tris += box_tris(rx - 0.6, min(xy, ry), floor - drop - 1.2,
                         rx + 0.6, max(xy, ry), floor - drop)
        out.append((shift(tris, dz=dz), COL["wire"][i]))
    return out


def antenna_parts(dz=0.0, rod=44.0):
    barrel = cyl_tris("x", S.OUT_X_MAX - 2.0, S.OUT_X_MAX + 9.0,
                      S.RPSMA_Y_MM, S.RPSMA_Z_MM, 3.3)
    stick = cyl_tris("x", S.OUT_X_MAX + 9.0, S.OUT_X_MAX + 9.0 + rod,
                     S.RPSMA_Y_MM, S.RPSMA_Z_MM, 4.4)
    return [(shift(barrel, dz=dz), COL["metal"]), (shift(stick, dz=dz), COL["rod"])]


# ---------------------------------------------------------------------------
# Labels
# ---------------------------------------------------------------------------
def label(draw, view, xyz, text, dx=0, dy=0, size=17, colour=INK, anchor="lm"):
    px, py = view.px(xyz)
    tx, ty = px + dx, py + dy
    draw.line([(px, py), (tx - (6 if dx > 0 else -6 if dx < 0 else 0), ty)],
              fill=MUTED, width=2)
    draw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=MUTED)
    draw.text((tx, ty), text, font=font(size), fill=colour, anchor=anchor)


# ---------------------------------------------------------------------------
# Figure 1 -- exploded
# ---------------------------------------------------------------------------
def fig_exploded(path):
    size = (1180, 760)
    lift_cover, lift_mod = 34.0, 15.0
    scene = [(mesh_tris(EXPORTS / "CSI-NODE_Enclosure_Cover.stl"), COL["cover"])]
    scene += [(shift(t, dz=lift_cover), c) for t, c in []]
    scene[0] = ([tuple((v[0], v[1], v[2] + lift_cover) for v in t)
                 for t in scene[0][0]], COL["cover"])
    scene += xiao_parts(dz=lift_mod) + radar_parts(dz=lift_mod) + jumper_parts(dz=lift_mod)
    scene += [(mesh_tris(EXPORTS / "CSI-NODE_Enclosure_Tray.stl"), COL["tray"])]
    scene += antenna_parts(rod=32.0)

    view = View(-52, 26, size)
    view.fit([t for tris, _ in scene for t in tris])
    img = render(scene, view, size)
    draw = ImageDraw.Draw(img)
    label(draw, view, (30.0, 0.0, S.OUT_TOP_Z + lift_cover), "뚜껑 (구멍 없음)", 70, -34)
    label(draw, view, ((S.RADAR_X0_MM + S.RADAR_X1_MM) / 2, 0.0,
                       S.OUT_TOP_Z + lift_cover - 1.0), "레이더 창은 안쪽만 얇다", 76, 24)
    label(draw, view, (14.0, -6.0, lift_mod + 1.2), "XIAO ESP32-C6", -130, -66, anchor="rm")
    label(draw, view, (38.0, 0.0, lift_mod + 2.4), "LD2410C-P (글자면 위)", 74, -18)
    label(draw, view, (23.0, 0.0, lift_mod + S.SHELL_BOT_Z + 4.0),
          "점퍼선 5가닥", -128, 46, anchor="rm")
    label(draw, view, (S.OUT_X_MAX + 22.0, 0.0, S.RPSMA_Z_MM), "안테나", 46, -22)
    label(draw, view, (16.0, 0.0, S.FLOOR_TOP_Z + 2.0), "남는 선은 여기 지하실로",
          -110, 60, anchor="rm")
    draw.text((size[0] - 26, size[1] - 30),
              f"{S.OUTER_L_MM:.0f} × {S.OUTER_W_MM:.0f} × {S.OUTER_H_MM:.0f} mm",
              font=font(19), fill=MUTED, anchor="rs")
    img.save(path)
    return path


# ---------------------------------------------------------------------------
# Figure 2 -- tray from above
# ---------------------------------------------------------------------------
def fig_bays(path):
    """The tray with both modules seated, so the orientation is unambiguous.

    A straight-down view of the bare tray was tried first: with no colour and no
    parts in it, every rail and fence read as the same grey rectangle.
    """
    size = (1180, 680)
    scene = [(mesh_tris(EXPORTS / "CSI-NODE_Enclosure_Tray.stl"), COL["tray"])]
    scene += xiao_parts() + radar_parts() + antenna_parts(rod=18.0)
    view = View(-104, 46, size, margin=150)
    view.fit([t for tris, _ in scene for t in tris])
    img = render(scene, view, size)
    draw = ImageDraw.Draw(img)
    label(draw, view, (10.5, -4.0, S.XIAO_PCB_T_MM), "① XIAO, USB-C 가 왼쪽 벽으로",
          -46, -104, anchor="rm")
    label(draw, view, (38.0, -2.0, S.RADAR_PCB_T_MM), "② 레이더, 무늬면이 위", 96, -116)
    label(draw, view, (22.0, 9.5, S.FLOOR_TOP_Z + 2.0), "③ 남는 선은 이 아래로",
          -128, 150, anchor="rm")
    label(draw, view, (S.OUT_X_MAX + 8.0, 0.0, S.RPSMA_Z_MM), "④ 안테나", 74, 58)
    img.save(path)
    return path


# ---------------------------------------------------------------------------
# Figure 3 -- section across the XIAO
# ---------------------------------------------------------------------------
def _section_polys(mesh, origin, normal, axes):
    """Closed 2-D polygons where a plane cuts a mesh, in (a, b) model axes."""
    section = mesh.section(plane_origin=origin, plane_normal=normal)
    if section is None:
        return []
    out = []
    for entity in section.entities:
        pts = section.vertices[entity.points]
        out.append([(p[axes[0]], p[axes[1]]) for p in pts])
    return out


def fig_section(path):
    size = (940, 700)
    img = Image.new("RGB", (size[0] * SS, size[1] * SS), PAPER)
    draw = ImageDraw.Draw(img)
    k = 18.0 * SS
    cx = size[0] * SS / 2
    cz = 96 * SS + (S.OUT_TOP_Z + 1.5) * k          # z = OUT_TOP_Z + 1.5 sits under the title

    def P(y, z):
        return (cx + y * k, cz - z * k)

    def poly(points, fill, outline=None, width=2):
        draw.polygon([P(*p) for p in points], fill=fill, outline=outline or fill,
                     width=width * SS)

    tray = trimesh.load(EXPORTS / "CSI-NODE_Enclosure_Tray.stl")
    cover = trimesh.load(EXPORTS / "CSI-NODE_Enclosure_Cover.stl")
    x_cut = 10.5
    for mesh, colour in ((tray, COL["tray"]), (cover, COL["cover"])):
        for ring in _section_polys(mesh, [x_cut, 0, 0], [1, 0, 0], (1, 2)):
            poly(ring, colour, INK, 1)

    # The bought parts, at the same cut.
    poly([(-S.XIAO_Y_HALF_MM, 0), (S.XIAO_Y_HALF_MM, 0),
          (S.XIAO_Y_HALF_MM, S.XIAO_PCB_T_MM), (-S.XIAO_Y_HALF_MM, S.XIAO_PCB_T_MM)],
         COL["xiao"])
    for sign in (-1, 1):
        y = sign * S.XIAO_ROW_Y_MM
        h = S.DUPONT_SHELL_CROSS_MM / 2
        poly([(y - h, S.SHELL_BOT_Z), (y + h, S.SHELL_BOT_Z),
              (y + h, S.SHELL_TOP_Z), (y - h, S.SHELL_TOP_Z)], COL["shell"])
        poly([(y - 0.5, S.SHELL_TOP_Z), (y + 0.5, S.SHELL_TOP_Z),
              (y + 0.5, 0), (y - 0.5, 0)], COL["metal"])
    # Slack wire lying on the basement floor, in the gap the spec reserves.
    for i in range(5):
        yy = -4.4 + 2.2 * i
        zz = S.FLOOR_TOP_Z + 0.7
        draw.ellipse([P(yy - 0.7, zz + 0.7), P(yy + 0.7, zz - 0.7)], fill=COL["wire"][i % 5])

    f = font(19 * SS)
    fs = font(16 * SS)

    def note(y, z, text, dy, anchor="lm"):
        x0, y0 = P(y, z)
        draw.line([(x0, y0), (x0, y0 + dy)], fill=MUTED, width=2 * SS)
        draw.text((x0 + (8 * SS if anchor == "lm" else -8 * SS), y0 + dy), text,
                  font=fs, fill=INK, anchor=anchor)

    note(0, S.XIAO_PCB_T_MM, "보드는 여기 얹기만 한다", -40 * SS, "mm")
    x0, y0 = P(S.XIAO_ROW_Y_MM + 2.4, (S.SHELL_TOP_Z + S.SHELL_BOT_Z) / 2)
    xe = P(S.OUT_Y_MAX, 0)[0] + 16 * SS
    draw.line([(x0, y0), (xe, y0)], fill=MUTED, width=2 * SS)
    draw.text((xe + 8 * SS, y0), f"점퍼선 커넥터\n{S.DUPONT_SHELL_LEN_MM:.0f} mm",
              font=fs, fill=INK, anchor="lm")
    note(0, S.FLOOR_TOP_Z + 1.6, "남는 선은 전부 이 아래", -26 * SS, "mm")

    # Height chain on the left.
    xl = P(-S.OUT_Y_MAX, 0)[0] - 30 * SS
    for z0, z1, text in ((S.FLOOR_TOP_Z, 0.0, f"지하실 {S.BASEMENT_MM:.0f}"),
                         (0.0, S.CEIL_Z, f"다락 {S.CEIL_Z:.1f}")):
        a, b = P(0, z0)[1], P(0, z1)[1]
        draw.line([(xl, a), (xl, b)], fill=MUTED, width=2 * SS)
        for yy in (a, b):
            draw.line([(xl - 6 * SS, yy), (xl + 6 * SS, yy)], fill=MUTED, width=2 * SS)
        draw.text((xl - 12 * SS, (a + b) / 2), text, font=fs, fill=MUTED, anchor="rm")

    draw.text((size[0] * SS / 2, 44 * SS),
              f"XIAO 자리를 가로로 자른 모습 · 전체 높이 {S.OUTER_H_MM:.0f} mm",
              font=f, fill=INK, anchor="mm")
    img.resize(size, Image.LANCZOS).save(path)
    return path


# ---------------------------------------------------------------------------
# Figure 5 -- the closed case
# ---------------------------------------------------------------------------
def fig_outside(path):
    size = (1120, 620)
    scene = [(mesh_tris(EXPORTS / "CSI-NODE_Enclosure_Tray.stl"), COL["tray"]),
             (mesh_tris(EXPORTS / "CSI-NODE_Enclosure_Cover.stl"), COL["cover"])]
    scene += antenna_parts(rod=30.0)
    view = View(-128, 22, size)
    view.fit([t for tris, _ in scene for t in tris])
    img = render(scene, view, size)
    draw = ImageDraw.Draw(img)
    label(draw, view, (S.OUT_X_MIN, 0.0, 2.8), "USB-C 구멍", -70, -22, anchor="rm")
    label(draw, view, (S.OUT_X_MAX, 0.0, S.RPSMA_Z_MM), "안테나 구멍", 60, 30)
    label(draw, view, (28.0, S.OUT_Y_MIN, S.PARTING_Z), "뚜껑 이음선", -80, 40, anchor="rm")
    draw.text((size[0] / 2, size[1] - 40),
              "바깥으로 뚫린 곳은 이 둘뿐이다. 선도, 나사도, 납땜 자국도 보이지 않는다.",
              font=font(19), fill=MUTED, anchor="mm")
    img.save(path)
    return path


# ---------------------------------------------------------------------------
# Figure 4 -- wiring
# ---------------------------------------------------------------------------
def fig_wiring(path):
    """Five rows, five straight wires.

    An earlier version drew all 14 XIAO pins with the wires routed between
    them; it was accurate and unreadable.  Only five pins are wired, so only
    five are drawn, in the order the wires run -- then every wire is a straight
    line and nothing crosses anything.
    """
    meaning = ["전원 (+)", "접지 (전원 반대쪽)", "레이더 → XIAO (데이터)",
               "XIAO → 레이더 (명령)", "사람 있음 신호"]
    size = (1180, 560)
    img = Image.new("RGB", (size[0] * SS, size[1] * SS), PAPER)
    draw = ImageDraw.Draw(img)
    f, fs, fb = font(22 * SS), font(18 * SS), font(25 * SS)

    left_x, right_x = 360 * SS, 820 * SS
    top, step = 190 * SS, 58 * SS
    bw, bh = 104 * SS, 38 * SS

    draw.text((left_x - bw / 2, 118 * SS), "XIAO ESP32-C6", font=fb, fill=INK, anchor="mm")
    draw.text((right_x + bw / 2, 118 * SS), "LD2410C-P", font=fb, fill=INK, anchor="mm")

    for i, (r_name, x_name) in enumerate(S.WIRING):
        y = top + i * step
        colour = COL["wire"][i]
        draw.line([(left_x, y), (right_x, y)], fill=colour, width=6 * SS)
        for x, name in ((left_x, x_name), (right_x, r_name)):
            draw.rounded_rectangle([x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2],
                                   7 * SS, fill=(255, 255, 255), outline=INK, width=2 * SS)
            draw.text((x, y), name, font=fs, fill=INK, anchor="mm")
        draw.text(((left_x + right_x) / 2, y - 17 * SS), WIRE_LABEL[i],
                  font=fs, fill=colour, anchor="mm")
        draw.text((right_x + bw / 2 + 26 * SS, y), meaning[i], font=fs, fill=MUTED, anchor="lm")
        draw.text((left_x - bw / 2 - 26 * SS, y), f"{i + 1}", font=fs, fill=MUTED, anchor="rm")

    draw.text((size[0] * SS / 2, 52 * SS),
              f"점퍼선 {len(S.WIRING)}가닥 · 표준 {S.JUMPER_DESIGN_MM / 10:.0f} cm 짜리를 "
              f"자르지 않고 그대로 쓴다", font=f, fill=INK, anchor="mm")
    draw.text((size[0] * SS / 2, size[1] * SS - 52 * SS),
              "암-암(F-F) 점퍼선을 두 보드의 핀에 꽂기만 한다. 나머지 핀은 건드리지 않는다.",
              font=fs, fill=MUTED, anchor="mm")
    img.resize(size, Image.LANCZOS).save(path)
    return path


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("node_exploded.png", fig_exploded),
                     ("node_bays.png", fig_bays),
                     ("node_section.png", fig_section),
                     ("node_wiring.png", fig_wiring),
                     ("node_outside.png", fig_outside)):
        print("   ", fn(OUT / name).relative_to(HERE.parent))


if __name__ == "__main__":
    main()
