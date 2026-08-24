"""Verify the exported enclosure STLs against enclosure_spec.py.

Looking at a render only shows the faces pointing at the camera. This instead
ray-casts the exported mesh: for every opening the spec promises, one probe
point must be OUTSIDE the solid and a nearby control point INSIDE. That catches
a cut that silently selected the wrong sketch profile, which a screenshot from a
single viewpoint would not.
"""
from __future__ import annotations

import importlib.util
import struct
import sys
from pathlib import Path

EXPORTS = Path.home() / "grounding" / "enclosure" / "exports"
SPEC_PATH = (Path.home() / "Library" / "Application Support" / "Autodesk"
             / "Autodesk Fusion 360" / "API" / "Scripts" / "CsiNodeEnclosure"
             / "enclosure_spec.py")


def load_spec():
    loader = importlib.util.spec_from_file_location("enclosure_spec", str(SPEC_PATH))
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    return module


def read_stl(path: Path):
    """Return triangles in millimetres. Fusion writes STL in centimetres."""
    data = path.read_bytes()
    if data[:5] == b"solid" and b"facet" in data[:512]:
        raise ValueError(f"{path.name}: ASCII STL not handled")
    count = struct.unpack("<I", data[80:84])[0]
    tris = []
    off = 84
    for _ in range(count):
        vals = struct.unpack("<12fH", data[off:off + 50])
        tris.append(((vals[3], vals[4], vals[5]),
                     (vals[6], vals[7], vals[8]),
                     (vals[9], vals[10], vals[11])))
        off += 50
    return tris


def bbox(tris):
    xs = [v[0] for t in tris for v in t]
    ys = [v[1] for t in tris for v in t]
    zs = [v[2] for t in tris for v in t]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def volume(tris):
    total = 0.0
    for a, b, c in tris:
        total += (a[0] * (b[1] * c[2] - b[2] * c[1])
                  - a[1] * (b[0] * c[2] - b[2] * c[0])
                  + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
    return abs(total)


def inside(tris, point):
    """Ray cast along +x with a slight skew so the ray misses shared edges."""
    px, py, pz = point
    dx, dy, dz = 1.0, 0.0031415, 0.0027183
    hits = 0
    for a, b, c in tris:
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        h = (dy * e2[2] - dz * e2[1], dz * e2[0] - dx * e2[2], dx * e2[1] - dy * e2[0])
        det = e1[0] * h[0] + e1[1] * h[1] + e1[2] * h[2]
        if -1e-12 < det < 1e-12:
            continue
        inv = 1.0 / det
        s = (px - a[0], py - a[1], pz - a[2])
        u = (s[0] * h[0] + s[1] * h[1] + s[2] * h[2]) * inv
        if u < 0.0 or u > 1.0:
            continue
        q = (s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2],
             s[0] * e1[1] - s[1] * e1[0])
        v = (dx * q[0] + dy * q[1] + dz * q[2]) * inv
        if v < 0.0 or u + v > 1.0:
            continue
        t = (e2[0] * q[0] + e2[1] * q[1] + e2[2] * q[2]) * inv
        if t > 1e-9:
            hits += 1
    return hits % 2 == 1


def main() -> int:
    S = load_spec()
    files = {
        "tray": EXPORTS / "CSI-NODE-PWR_Enclosure_Tray.stl",
        "cover": EXPORTS / "CSI-NODE-PWR_Enclosure_Cover.stl",
        "coupon": EXPORTS / "CSI-NODE-PWR_Clearance_Coupon.stl",
    }
    missing = [str(p) for p in files.values() if not p.exists()]
    if missing:
        print("MISSING:", *missing, sep="\n  ")
        return 1

    meshes, scale = {}, None
    for name, path in files.items():
        tris = read_stl(path)
        if scale is None:
            # Fusion may write cm or mm depending on export settings. Decide from
            # the tray's known outer length rather than from an absolute guess.
            lo, hi = bbox(tris)
            span = hi[0] - lo[0]
            scale = 1.0 if abs(span - S.OUTER_LENGTH_MM) < 1.0 else 10.0
            print(f"unit scale x{scale:.0f} (tray x-span {span:.2f} vs "
                  f"expected {S.OUTER_LENGTH_MM:.1f} mm)")
        if scale != 1.0:
            tris = [tuple(tuple(c * scale for c in v) for v in t) for t in tris]
        meshes[name] = tris
        lo, hi = bbox(tris)
        print(f"{name:7s} tris={len(tris):6d}  bbox "
              f"[{lo[0]:8.2f} {lo[1]:7.2f} {lo[2]:7.2f}] .. "
              f"[{hi[0]:8.2f} {hi[1]:7.2f} {hi[2]:7.2f}]  vol={volume(tris)/1000:.2f} cm3")

    checks = []

    def expect(body, point, want_inside, label):
        got = inside(meshes[body], point)
        checks.append((got == want_inside, label,
                       f"{body} at ({point[0]:.1f},{point[1]:.1f},{point[2]:.1f}) "
                       f"{'inside' if got else 'outside'}"))

    mid_y = S.PCB_WIDTH_MM / 2.0

    # Cover openings.
    wall_y_rp = S.OUT_Y_MAX - S.WALL_MM / 2
    expect("cover", (S.RPSMA_X_MM, wall_y_rp, S.RPSMA_CENTRE_Z), False,
           "RP-SMA bulkhead hole is open (side wall)")
    expect("cover", (S.RPSMA_X_MM, wall_y_rp, S.RPSMA_CENTRE_Z + S.RPSMA_HOLE_DIA_MM / 2 + 1.5), True,
           "wall above the RP-SMA hole is solid")
    expect("cover", (S.RPSMA_X_MM + 4.3, S.OUT_Y_MAX - 0.4, S.RPSMA_CENTRE_Z), False,
           "RP-SMA spotface is recessed")
    expect("cover", (S.RPSMA_X_MM + 4.3, S.OUT_Y_MAX - 1.8, S.RPSMA_CENTRE_Z), True,
           "wall under the spotface is solid")
    expect("cover", (S.INT_X_MIN - S.WALL_MM / 2, S.XIAO_Y_MM, S.PARTING_Z + 3.0), False,
           "USB-C doorway is open")
    expect("cover", (S.INT_X_MIN - S.WALL_MM / 2, S.XIAO_Y_MM, S.LOW_TOP_Z - 1.0), True,
           "roof above the USB-C doorway is solid")
    if getattr(S, "HAS_SWITCH", True):
        expect("cover", (S.SWITCH_X_MM, S.SWITCH_Y_MM, S.LOW_CEIL_Z + 1.0), False,
               "toggle lever slot is open")
        expect("cover", (S.SWITCH_X_MM, S.SWITCH_Y_MM + 8.0, S.LOW_CEIL_Z + 1.0), True,
               "roof beside the toggle slot is solid")
    for i, (lx, ly) in enumerate(S.LED_POSITIONS):
        expect("cover", (lx, ly, S.LOW_CEIL_Z + 1.0), False, f"LED window {i} is open")
    for i, (sx, side) in enumerate([(x, sd) for x in S.SNAP_POSITIONS_X
                                    for sd in (-1, 1)]):
        wall_y = (S.OUT_Y_MIN + S.INT_Y_MIN) / 2 if side < 0 else (S.OUT_Y_MAX + S.INT_Y_MAX) / 2
        mid_z = (S.SNAP_WINDOW_Z0 + S.SNAP_WINDOW_Z1) / 2
        expect("cover", (sx, wall_y, mid_z), False, f"snap window {i} is open")
        expect("cover", (sx, wall_y, S.SNAP_WINDOW_Z1 + 1.5), True,
               f"wall above snap window {i} is solid")

    # Cover cavity must clear the tallest component and the low zone must not.
    expect("cover", (S.HOLDER_CENTRE_X_MM, mid_y, S.BOARD_TOP_Z + S.HOLDER_BODY_HEIGHT_MM - 0.5),
           False, "battery holder envelope is clear inside the tall zone")
    expect("cover", (S.RADAR_X_MM, S.RADAR_Y_MM, S.HIGH_CEIL_Z + 0.5), True, "tall-zone roof is solid under the radome")
    expect("cover", (S.RADAR_X_MM, S.RADAR_Y_MM, S.HIGH_TOP_Z - 0.5), False, "radome recess is open on the outside")
    if getattr(S, "HAS_RADAR_POCKET", True):
        rib_x = S.RADAR_X_MM + S.RADAR_PCB_L_MM / 2 + S.RADAR_FIT_MM + S.RADAR_RIB_W_MM / 2
        rib_y = S.RADAR_Y_MM + S.RADAR_PCB_W_MM / 2 + S.RADAR_FIT_MM - 2.0
        expect("cover", (rib_x, rib_y, S.HIGH_CEIL_Z - 1.0), True, "perfboard corner rib hangs from the ceiling")
        expect("cover", (S.RADAR_X_MM, S.RADAR_Y_MM, S.HIGH_CEIL_Z - 1.0), False, "perfboard pocket is clear in the middle")
        expect("cover", (S.RADAR_X_MM, S.RADAR_Y_MM, S.HIGH_CEIL_Z - S.RADAR_STANDOFF_MM - S.RADAR_STACK_MM - 0.5), False, "perfboard stack has air below it")
    else:
        expect("cover", (S.RADAR_X_MM, S.RADAR_Y_MM, S.LOW_CEIL_Z - 1.0), False,
               "no lid pocket above the on-board radar")

    # Tray features.
    expect("tray", (S.PCB_LENGTH_MM / 2, mid_y, S.BOARD_TOP_Z / 2), False,
           "board pocket is clear")
    rail_mid = (S.RAIL_Y_OUTER + S.RAIL_Y_INNER) / 2
    expect("tray", (S.PCB_LENGTH_MM / 2, rail_mid, S.FLOOR_TOP_Z + 1.0), True,
           "board support rail has material")
    # The channel outboard of the rail must stay empty, or the snap arms have
    # nothing to flex into and the closure jams shut.
    expect("tray", (S.PCB_LENGTH_MM / 2, S.INT_Y_MIN + 1.0, S.FLOOR_TOP_Z + 1.0), False,
           "snap channel is clear of the rail")
    for i, (sx, side) in enumerate([(x, sd) for x in S.SNAP_POSITIONS_X
                                    for sd in (-1, 1)]):
        back = (S.INT_Y_MIN + S.SNAP_ARM_CLEAR_MM if side < 0
                else S.INT_Y_MAX - S.SNAP_ARM_CLEAR_MM)
        arm_mid = back + (S.SNAP_ARM_THICK_MM / 2 if side < 0 else -S.SNAP_ARM_THICK_MM / 2)
        hook_mid = back + (-S.SNAP_HOOK_PROJ_MM / 2 if side < 0 else S.SNAP_HOOK_PROJ_MM / 2)
        hook_z = (S.SNAP_HOOK_Z0 + S.SNAP_HOOK_Z1) / 2
        expect("tray", (sx, arm_mid, 0.0), True, f"snap arm {i} has material")
        inward = 1.0 if side < 0 else -1.0
        root_y = back + inward * (S.SNAP_ARM_THICK_MM + S.SNAP_ROOT_EXTRA_MM / 2)
        expect("tray", (sx, root_y, S.FLOOR_TOP_Z + 0.4), True,
               f"snap root taper {i} has material at the floor")
        expect("tray", (sx, root_y, S.SNAP_ROOT_TAPER_MM + S.FLOOR_TOP_Z + 1.0), False,
               f"snap root taper {i} is gone above the taper")
        expect("tray", (sx, hook_mid, hook_z), True, f"snap hook {i} projects")
        expect("tray", (sx, hook_mid, S.SNAP_HOOK_Z1 + S.SNAP_RAMP_MM + 0.3), False,
               f"snap hook {i} ramps away above the band")
        expect("tray", (sx, arm_mid, S.SNAP_ARM_TOP_Z + 1.0), False,
               f"snap arm {i} ends below the low ceiling")

    for i, (kx, ky) in enumerate(S.KEYHOLE_POSITIONS):
        expect("tray", (kx, ky, S.OUT_BOTTOM_Z + S.FLOOR_MM / 2), False,
               f"keyhole {i} head is open")
        expect("tray", (kx + S.KEYHOLE_SLOT_RUN_MM / 2, ky,
                        S.OUT_BOTTOM_Z + S.FLOOR_MM / 2), False,
               f"keyhole {i} slot is open")

    # Coupon must carry the two gated openings.
    off = -60.0
    expect("coupon", (S.INT_X_MIN - S.WALL_MM / 2, S.XIAO_Y_MM + off, S.PARTING_Z + 3.0),
           False, "coupon USB-C doorway is open")
    if getattr(S, "HAS_SWITCH", True):
        expect("coupon", (S.SWITCH_X_MM, S.SWITCH_Y_MM + off, S.LOW_CEIL_Z + 1.0), False,
               "coupon toggle slot is open")

    print()
    failed = 0
    for ok, label, detail in checks:
        if not ok:
            failed += 1
        print(f"  {'PASS' if ok else 'FAIL'}  {label:52s} ({detail})")
    print(f"\n{len(checks) - failed}/{len(checks)} checks passed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
