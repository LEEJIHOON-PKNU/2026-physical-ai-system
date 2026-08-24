"""Render assembly-guide figures directly from the exported enclosure STLs.

The figures are drawn from the same meshes that go to the slicer, so a drawing
cannot drift from the part. Board-side items (PCB, holder, cell, XIAO, antenna)
have no CAD model, so they are drawn as boxes built from enclosure_spec.py
dimensions -- schematic, but positioned by the same numbers the shell uses.

Outputs PNG figures plus a JSON of projected callout anchors, so labels in the
HTML guide are placed from the real projection rather than by eye.
"""
from __future__ import annotations

import importlib.util
import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
EXPORTS = HERE / "exports"
FIGURES = HERE / "figures"
SPEC_PATH = (Path.home() / "Library" / "Application Support" / "Autodesk"
             / "Autodesk Fusion 360" / "API" / "Scripts" / "CsiNodeEnclosure"
             / "enclosure_spec.py")

SS = 2  # supersampling factor


def load_spec():
    loader = importlib.util.spec_from_file_location("enclosure_spec", str(SPEC_PATH))
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    return module


def read_stl(path: Path):
    data = path.read_bytes()
    count = struct.unpack("<I", data[80:84])[0]
    tris, off = [], 84
    for _ in range(count):
        v = struct.unpack("<12fH", data[off:off + 50])
        tris.append(((v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11])))
        off += 50
    return tris


def box(x0, y0, z0, x1, y1, z1):
    """Axis-aligned box as triangles, used for the schematic board-side parts."""
    p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    tris = []
    for a, b, c, d in quads:
        tris.append((p[a], p[b], p[c]))
        tris.append((p[a], p[c], p[d]))
    return tris


def cyl(cx, cy, z0, z1, r, segments=24):
    """Z-axis cylinder; stands in for the 18650 cell and the antenna rod."""
    tris = []
    ring = [(cx + r * math.cos(2 * math.pi * i / segments),
             cy + r * math.sin(2 * math.pi * i / segments)) for i in range(segments)]
    for i in range(segments):
        a, b = ring[i], ring[(i + 1) % segments]
        tris.append(((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1)))
        tris.append(((a[0], a[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)))
        tris.append(((cx, cy, z1), (a[0], a[1], z1), (b[0], b[1], z1)))
        tris.append(((cx, cy, z0), (b[0], b[1], z0), (a[0], a[1], z0)))
    return tris


def translate(tris, dx, dy, dz):
    return [tuple((v[0] + dx, v[1] + dy, v[2] + dz) for v in t) for t in tris]


# ---------------------------------------------------------------------------
# Projection and painter's-algorithm rasteriser
# ---------------------------------------------------------------------------
class View:
    def __init__(self, az_deg, el_deg, size, margin=40):
        az, el = math.radians(az_deg), math.radians(el_deg)
        # Unit vector from the model toward the camera.
        self.dir = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
        up_world = (0.0, 0.0, 1.0)
        r = self._cross(up_world, self.dir)
        if self._norm(r) < 1e-6:
            r = (1.0, 0.0, 0.0)
        self.right = self._unit(r)
        self.up = self._unit(self._cross(self.dir, self.right))
        self.size = size
        self.margin = margin
        self.scale = 1.0
        self.offset = (0.0, 0.0)

    @staticmethod
    def _cross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
                a[0] * b[1] - a[1] * b[0])

    @staticmethod
    def _norm(a):
        return math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)

    def _unit(self, a):
        n = self._norm(a)
        return (a[0] / n, a[1] / n, a[2] / n)

    def plane(self, p):
        return (p[0] * self.right[0] + p[1] * self.right[1] + p[2] * self.right[2],
                p[0] * self.up[0] + p[1] * self.up[1] + p[2] * self.up[2])

    def depth(self, p):
        return p[0] * self.dir[0] + p[1] * self.dir[1] + p[2] * self.dir[2]

    def fit(self, all_tris):
        pts = [self.plane(v) for t in all_tris for v in t]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        w, h = self.size
        sx = (w - 2 * self.margin) / max(max(xs) - min(xs), 1e-6)
        sy = (h - 2 * self.margin) / max(max(ys) - min(ys), 1e-6)
        self.scale = min(sx, sy)
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        self.offset = (w / 2 - cx * self.scale, h / 2 + cy * self.scale)

    def px(self, p):
        u, v = self.plane(p)
        return (u * self.scale + self.offset[0], self.offset[1] - v * self.scale)


LIGHT = (0.35, -0.55, 0.76)


def shade(color, tri, view):
    a, b, c = tri
    u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = View._cross(u, v)
    ln = View._norm(n)
    if ln < 1e-12:
        return color
    n = (n[0] / ln, n[1] / ln, n[2] / ln)
    if n[0] * view.dir[0] + n[1] * view.dir[1] + n[2] * view.dir[2] < 0:
        n = (-n[0], -n[1], -n[2])
    lam = max(0.0, n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2])
    k = 0.42 + 0.58 * lam
    return tuple(min(255, int(ch * k)) for ch in color)


def render(parts, view, size, background=(234, 238, 236)):
    """Z-buffered rasteriser. parts: list of (triangles, rgb).

    A painter's-algorithm version came first and tore the cover apart: these
    meshes carry a handful of very large triangles, and sorting them by centroid
    depth puts a wall in front of the roof it belongs behind. Per-pixel depth is
    the only thing that gets an open shell right.
    """
    w, h = size
    width, height = w * SS, h * SS
    zbuf = np.full((height, width), -np.inf, dtype=np.float32)
    img = np.empty((height, width, 3), dtype=np.uint8)
    img[:] = background

    for tris, color in parts:
        for tri in tris:
            pix = [view.px(v) for v in tri]
            xs = [q[0] * SS for q in pix]
            ys = [q[1] * SS for q in pix]
            ds = [view.depth(v) for v in tri]
            x_lo = max(int(min(xs)), 0)
            x_hi = min(int(max(xs)) + 2, width)
            y_lo = max(int(min(ys)), 0)
            y_hi = min(int(max(ys)) + 2, height)
            if x_lo >= x_hi or y_lo >= y_hi:
                continue
            (x0, y0), (x1, y1), (x2, y2) = (xs[0], ys[0]), (xs[1], ys[1]), (xs[2], ys[2])
            denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(denom) < 1e-9:
                continue
            gx = np.arange(x_lo, x_hi, dtype=np.float32) + 0.5
            gy = np.arange(y_lo, y_hi, dtype=np.float32) + 0.5
            grid_x, grid_y = np.meshgrid(gx, gy)
            b0 = ((y1 - y2) * (grid_x - x2) + (x2 - x1) * (grid_y - y2)) / denom
            b1 = ((y2 - y0) * (grid_x - x2) + (x0 - x2) * (grid_y - y2)) / denom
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
# Scene construction
# ---------------------------------------------------------------------------
COL = {
    "tray": (118, 124, 132),
    "cover": (163, 170, 179),
    "coupon": (196, 168, 120),
    "pcb": (28, 92, 66),
    "holder": (44, 46, 50),
    "cell": (196, 58, 48),
    "xiao": (36, 62, 110),
    "switch": (222, 222, 226),
    "metal": (198, 158, 62),
}


def board_parts(S, dz=0.0):
    """Schematic board-side geometry, positioned from the spec's own numbers."""
    top = S.BOARD_TOP_Z
    pcb = box(0, 0, 0, S.PCB_LENGTH_MM, S.PCB_WIDTH_MM, top)
    holder = box(S.HOLDER_X_MIN_MM, S.PCB_WIDTH_MM / 2 - S.HOLDER_BODY_WIDTH_MM / 2, top,
                 S.HOLDER_X_MAX_MM, S.PCB_WIDTH_MM / 2 + S.HOLDER_BODY_WIDTH_MM / 2,
                 top + S.HOLDER_BODY_HEIGHT_MM)
    xiao = box(S.XIAO_X_MM - 8.9, S.XIAO_Y_MM - 10.5, top + S.HEADER_STANDOFF_MM,
               S.XIAO_X_MM + 8.9, S.XIAO_Y_MM + 10.5, top + S.XIAO_TOP_MM)
    usb = box(S.XIAO_X_MM - 12.0, S.XIAO_Y_MM - 4.4, top + S.XIAO_TOP_MM,
              S.XIAO_X_MM - 8.9, S.XIAO_Y_MM + 4.4, top + S.USB_C_TOP_MM)
    sw = box(S.SWITCH_X_MM - 1.6, S.SWITCH_Y_MM - 1.6, top,
             S.SWITCH_X_MM + 1.6, S.SWITCH_Y_MM + 1.6,
             top + S.SWITCH_LEVER_HEIGHT_MM)
    out = [(translate(pcb, 0, 0, dz), COL["pcb"]),
           (translate(xiao, 0, 0, dz), COL["xiao"]),
           (translate(usb, 0, 0, dz), COL["metal"])]
    # v2.6: no battery holder and no toggle on a perfboard node.  The radar lies
    # flat ON the board (pins bent), so it is drawn here instead of in the lid.
    if getattr(S, "HAS_HOLDER", True):
        out.insert(1, (translate(holder, 0, 0, dz), COL["holder"]))
    if getattr(S, "HAS_SWITCH", True):
        out.append((translate(sw, 0, 0, dz), COL["switch"]))
    if not getattr(S, "HAS_RADAR_POCKET", True):
        rl, rw = S.RADAR_MODULE_L_MM / 2.0, S.RADAR_MODULE_W_MM / 2.0
        radar = box(S.RADAR_X_MM - rl, S.RADAR_Y_MM - rw, top + 2.5,
                    S.RADAR_X_MM + rl, S.RADAR_Y_MM + rw, top + S.RADAR_ONBOARD_TOP_MM)
        out.append((translate(radar, 0, 0, dz), COL["xiao"]))
    return out


def cell_part(S, dz=0.0):
    cell = cyl(S.HOLDER_CENTRE_X_MM, S.PCB_WIDTH_MM / 2,
               S.BOARD_TOP_Z + 4.0, S.BOARD_TOP_Z + 4.0 + 69.0, 9.25)
    # Lay the 18650 along x by swapping axes: build along z then map.
    laid = []
    for t in cell:
        laid.append(tuple((v[2] - (S.BOARD_TOP_Z + 4.0) + S.HOLDER_CENTRE_X_MM - 34.5,
                           v[1], v[0] - S.HOLDER_CENTRE_X_MM + S.BOARD_TOP_Z + 11.0)
                          for v in t))
    return (translate(laid, 0, 0, dz), COL["cell"])


def antenna_parts(S, dx=0.0, dz=0.0):
    """RP-SMA bulkhead barrel plus the 5 dBi rod, drawn on the antenna axis.

    The rod is drawn shortened; at full length it would set the figure scale and
    shrink the enclosure to nothing. It attaches to the cover, so it carries the
    cover's explode offset too.
    """
    barrel = cyl(0, 0, 0, 13.0, 3.25)
    rod = cyl(0, 0, 13.0, 13.0 + 52.0, 4.5)
    laid = []
    for tris in (barrel, rod):
        for t in tris:
            laid.append(tuple((v[2] + S.OUT_X_MAX - 4.0 + dx, v[0] + S.PCB_WIDTH_MM / 2,
                               v[1] + S.RPSMA_CENTRE_Z + dz) for v in t))
    return (laid, COL["metal"])


def hook_outline(S, back, outward):
    """(y, z) polygon of one hook, stepped exactly as the generator builds it."""
    steps, proj = S.SNAP_RAMP_STEPS, S.SNAP_HOOK_PROJ_MM
    ramp = S.SNAP_RAMP_MM / steps
    bands = []
    for i in range(steps):
        bands.append((S.SNAP_HOOK_Z0 - S.SNAP_RAMP_MM + i * ramp, proj * (i + 1) / steps))
    bands.append((S.SNAP_HOOK_Z0, proj))
    for i in range(steps):
        bands.append((S.SNAP_HOOK_Z1 + i * ramp, proj * (steps - 1 - i) / steps))
    top = S.SNAP_HOOK_Z1 + S.SNAP_RAMP_MM

    pts = [(back, bands[0][0])]
    for j, (z, pr) in enumerate(bands):
        y = back + outward * pr
        pts.append((y, z))
        nz = bands[j + 1][0] if j + 1 < len(bands) else top
        pts.append((y, nz))
    pts.append((back, top))
    return pts


def write_snap_section(S):
    """Exact 2 mm-scale cross-section of one snap, drawn from the spec numbers.

    A 3 D cutaway was tried first and was useless: these meshes have very few,
    very large triangles, so clipping them left slivers rather than a section.
    This is drawn analytically instead, which also makes it exact.
    """
    k = 22.0
    y0, y1 = -11.5, 6.0
    z0, z1 = -7.0, 14.0
    pad_l, pad_r, pad_t, pad_b = 300, 230, 26, 34

    def X(y):
        return (y - y0) * k

    def Y(z):
        return (z1 - z) * k

    def rect(y_a, z_a, y_b, z_b, cls):
        return (f'<rect class="{cls}" x="{X(min(y_a, y_b)):.1f}" y="{Y(max(z_a, z_b)):.1f}" '
                f'width="{abs(y_b - y_a) * k:.1f}" height="{abs(z_b - z_a) * k:.1f}"/>')

    def poly(points, cls):
        d = " ".join(f"{X(y):.1f},{Y(z):.1f}" for y, z in points)
        return f'<polygon class="{cls}" points="{d}"/>'

    out = []
    out.append(rect(S.OUT_Y_MIN, S.OUT_BOTTOM_Z, y1, S.FLOOR_TOP_Z, "tray"))
    out.append(rect(S.OUT_Y_MIN, S.FLOOR_TOP_Z, S.INT_Y_MIN - S.RABBET_WIDTH_MM,
                    S.PARTING_Z, "tray"))
    out.append(rect(S.INT_Y_MIN - S.RABBET_WIDTH_MM, S.FLOOR_TOP_Z, S.INT_Y_MIN,
                    S.PARTING_Z - S.RABBET_DEPTH_MM, "tray"))
    out.append(rect(S.RAIL_Y_OUTER, S.FLOOR_TOP_Z, S.RAIL_Y_INNER, 0.0, "tray"))
    out.append(rect(-S.BOARD_FIT_MM - S.FRAME_WALL_MM, 0.0, -S.BOARD_FIT_MM,
                    S.FRAME_HEIGHT_MM, "tray"))
    back = S.INT_Y_MIN + S.SNAP_ARM_CLEAR_MM
    out.append(rect(back, S.FLOOR_TOP_Z, back + S.SNAP_ARM_THICK_MM,
                    S.SNAP_ARM_TOP_Z, "tray"))
    out.append(poly(hook_outline(S, back, -1.0), "tray"))
    front = back + S.SNAP_ARM_THICK_MM
    step_h = S.SNAP_ROOT_TAPER_MM / S.SNAP_ROOT_STEPS
    for i in range(S.SNAP_ROOT_STEPS):
        extra = S.SNAP_ROOT_EXTRA_MM * (S.SNAP_ROOT_STEPS - i) / S.SNAP_ROOT_STEPS
        out.append(rect(front, S.FLOOR_TOP_Z + i * step_h,
                        front + extra, S.FLOOR_TOP_Z + (i + 1) * step_h, "tray"))
    out.append(rect(-S.BOARD_FIT_MM, 0.0, y1, S.PCB_THICKNESS_MM, "board"))
    out.append(rect(S.OUT_Y_MIN, S.PARTING_Z, S.INT_Y_MIN, S.SNAP_WINDOW_Z0, "cover"))
    out.append(rect(S.OUT_Y_MIN, S.SNAP_WINDOW_Z1, S.INT_Y_MIN, S.LOW_TOP_Z, "cover"))
    out.append(rect(S.OUT_Y_MIN, S.LOW_CEIL_Z, y1, S.LOW_TOP_Z, "cover"))
    out.append(rect(S.INT_Y_MIN - S.RABBET_WIDTH_MM + S.TONGUE_FIT_MM,
                    S.PARTING_Z - S.RABBET_DEPTH_MM, S.INT_Y_MIN - S.TONGUE_FIT_MM,
                    S.PARTING_Z, "cover"))

    arm_len = S.SNAP_ARM_TOP_Z - S.FLOOR_TOP_Z
    labels = [
        (f"\uc2a4\ub0c5 \uc554 \uae38\uc774 {arm_len:.1f} mm", -5.3, 4.2, 128, 52),
        ("\ubfcc\ub9ac \ud14c\uc774\ud37c \u2014 \uce35 \ubd84\ub9ac \ubc29\uc9c0",
         -3.6, -2.4, 132, 44),
        (f"\ud6c4\ud06c \ubb3c\ub9bc {S.SNAP_HOOK_PROJ_MM:.1f} mm", -7.3, 6.4, -100, 34),
        ("\ucc3d \u2014 \ubb3c\ub9bc \ud655\uc778 \u00b7 \uc190\ud1b1\uc73c\ub85c \ubc00\uc5b4 \ubd84\ub9ac",
         -9.5, 8.05, -110, -52),
        ("\ubcf4\ub4dc 143 \u00d7 25 \u00d7 1.6", 3.0, 0.8, 60, -86),
        (f"\ub808\uc77c + \ud504\ub808\uc784\uc774 \ubcf4\ub4dc\ub97c \uc7a1\ub294\ub2e4", -1.3, 1.0, 118, 30),
        ("\ud600 \u00b7 \ud648 \uacb0\ud569\uc73c\ub85c \ub69c\uaed1 \uc704\uce58 \uacb0\uc815",
         -7.1, 2.2, -108, 74),
    ]
    lbl = []
    for text, ly, lz, dx, dy in labels:
        x, y = X(ly), Y(lz)
        lbl.append(f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="2.6"/>')
        lbl.append(f'<line class="leader" x1="{x:.1f}" y1="{y:.1f}" '
                   f'x2="{x + dx:.1f}" y2="{y + dy:.1f}"/>')
        anchor = "start" if dx >= 0 else "end"
        off = 6 if dx >= 0 else -6
        lbl.append(f'<text class="lbl" text-anchor="{anchor}" x="{x + dx + off:.1f}" '
                   f'y="{y + dy + 4:.1f}">{text}</text>')

    w, h = X(y1), Y(z0)
    svg = (f'<svg viewBox="{-pad_l} {-pad_t} {w + pad_l + pad_r:.0f} {h + pad_t + pad_b:.0f}" '
           f'role="img" aria-label="CSI-NODE-PWR snap fit cross section">\n  '
           + "\n  ".join(out + lbl) + "\n</svg>\n")
    (FIGURES / "snap_section.svg").write_text(svg)
    print(f"snap_section  {len(svg) / 1024:.1f} KB")


def main():
    S = load_spec()
    FIGURES.mkdir(parents=True, exist_ok=True)
    tray = read_stl(EXPORTS / "CSI-NODE-PWR_Enclosure_Tray.stl")
    cover = read_stl(EXPORTS / "CSI-NODE-PWR_Enclosure_Cover.stl")
    coupon = read_stl(EXPORTS / "CSI-NODE-PWR_Clearance_Coupon.stl")

    anchors = {}

    # --- Figure 1: exploded assembly -------------------------------------
    size = (1600, 900)
    lift_cover, lift_cell, lift_board = 78.0, 44.0, 22.0
    parts = [(tray, COL["tray"])]
    parts += board_parts(S, dz=lift_board)
    if getattr(S, "HAS_HOLDER", True):        # v2.6: no 18650 cell to show
        parts.append(cell_part(S, dz=lift_cell))
    parts.append((translate(cover, 0, 0, lift_cover), COL["cover"]))
    parts.append(antenna_parts(S, dx=26.0, dz=lift_cover))
    view = View(-58, 26, size)
    view.fit([t for tris, _ in parts for t in tris])
    render(parts, view, size).save(FIGURES / "exploded.png")
    anchors["exploded"] = {
        "size": size,
        "points": {
            "cover": view.px((S.PCB_LENGTH_MM / 2, S.PCB_WIDTH_MM / 2, S.HIGH_TOP_Z + lift_cover - 6)),
            "cell": view.px((S.RADAR_X_MM, S.PCB_WIDTH_MM / 2, S.BOARD_TOP_Z + 11 + lift_cell)),
            "board": view.px((S.RADAR_X_MM, S.PCB_WIDTH_MM / 2, S.BOARD_TOP_Z + 18 + lift_board)),
            "tray": view.px((S.PCB_LENGTH_MM / 2, S.PCB_WIDTH_MM / 2, S.FLOOR_TOP_Z)),
            "antenna": view.px((S.OUT_X_MAX + 70.0, S.PCB_WIDTH_MM / 2, S.RPSMA_CENTRE_Z + lift_cover)),
            "usb": view.px((S.OUT_X_MIN, S.PCB_WIDTH_MM / 2, S.PARTING_Z + lift_cover + 4)),
            "lever": view.px((S.SWITCH_X_MM, 12.5, S.LOW_TOP_Z + lift_cover)),
        },
    }

    # --- Figure 2: tray from above ---------------------------------------
    size2 = (1600, 620)
    v2 = View(-78, 30, size2)
    v2.fit(tray)
    render([(tray, COL["tray"])], v2, size2).save(FIGURES / "tray.png")
    anchors["tray"] = {
        "size": size2,
        "points": {
            "snap": v2.px((S.SNAP_POSITIONS_X[0], S.INT_Y_MIN + 1.0, S.SNAP_ARM_TOP_Z)),
            "snap2": v2.px((S.SNAP_POSITIONS_X[1], S.INT_Y_MAX - 1.0, S.SNAP_ARM_TOP_Z)),
            "rail": v2.px((60.0, (S.RAIL_Y_OUTER + S.RAIL_Y_INNER) / 2,
                           S.FLOOR_TOP_Z + S.STANDOFF_MM)),
            "frame": v2.px((110.0, S.PCB_WIDTH_MM + 1.2, S.FRAME_HEIGHT_MM)),
            "keyhole": v2.px((S.KEYHOLE_POSITIONS[0][0], S.KEYHOLE_POSITIONS[0][1],
                              S.FLOOR_TOP_Z)),
            "rabbet": v2.px((S.PCB_LENGTH_MM / 2, S.INT_Y_MAX + 0.6, S.PARTING_Z)),
        },
    }

    # --- Figure 3: cover, inside up --------------------------------------
    size3 = (1600, 620)
    flipped = [tuple((v[0], -v[1], -v[2]) for v in t) for t in cover]
    v3 = View(-78, 30, size3)
    v3.fit(flipped)
    render([(flipped, COL["cover"])], v3, size3).save(FIGURES / "cover.png")
    anchors["cover"] = {
        "size": size3,
        "points": {
            "rpsma": v3.px((S.OUT_X_MAX - 1.5, -S.PCB_WIDTH_MM / 2, -S.RPSMA_CENTRE_Z)),
            "window": v3.px((S.SNAP_POSITIONS_X[0], -(S.INT_Y_MIN + S.OUT_Y_MIN) / 2,
                             -(S.SNAP_WINDOW_Z0 + S.SNAP_WINDOW_Z1) / 2)),
            "tongue": v3.px((70.0, -(S.INT_Y_MIN - 0.6), -(S.PARTING_Z - 0.4))),
            "slot": v3.px((S.SWITCH_X_MM, -S.SWITCH_Y_MM, -S.LOW_CEIL_Z)),
            "usb": v3.px((S.INT_X_MIN - 1.5, -S.XIAO_Y_MM, -(S.PARTING_Z + 4))),
            "step": v3.px((S.ZONE_STEP_X_MM, -S.INT_Y_MAX + 6, -S.LOW_CEIL_Z)),
        },
    }

    # --- Figure 4: print bed layout --------------------------------------
    size4 = (1600, 700)
    # Both shells already sit rim-down in the model frame: the open rim is their
    # lowest face and the roof is the last thing printed, bridging the walls.
    # So print orientation is a drop onto the bed, not a flip.
    cover_low = min(v[2] for t in cover for v in t)
    coupon_low = min(v[2] for t in coupon for v in t)
    cover_print = translate(cover, 0, 0, -cover_low)
    coupon_print = translate(coupon, 0, 0, -coupon_low)
    # A 220 x 220 bed outline, so the three parts read as one plate that fits a
    # common printer rather than as three floating objects.
    bed = box(-40.0, -22.0, -1.6, 180.0, 198.0, 0.0)
    layout = [
        (bed, (222, 224, 228)),
        (translate(tray, 0, 0, 6.0), COL["tray"]),
        (translate(cover_print, 0, 82.0, 0.0), COL["cover"]),
        (translate(coupon_print, 0, 200.0, 0.0), COL["coupon"]),
    ]
    v4 = View(-62, 46, size4)
    v4.fit([t for tris, _ in layout for t in tris])
    render(layout, v4, size4).save(FIGURES / "print_layout.png")
    anchors["print_layout"] = {
        "size": size4,
        "points": {
            "tray": v4.px((S.PCB_LENGTH_MM / 2, 12.5, 6.0)),
            "cover": v4.px((S.PCB_LENGTH_MM / 2, 82.0 - 12.5, S.HIGH_TOP_Z - S.PARTING_Z)),
            "coupon": v4.px((12.0, 200.0 - 47.5, S.LOW_TOP_Z - S.PARTING_Z)),
        },
    }

    write_snap_section(S)

    (FIGURES / "anchors.json").write_text(json.dumps(anchors, indent=2))
    for name in ("exploded", "tray", "cover", "print_layout"):
        path = FIGURES / f"{name}.png"
        print(f"{name:13s} {path.stat().st_size / 1024:7.1f} KB")
    print("anchors ->", FIGURES / "anchors.json")


if __name__ == "__main__":
    main()
