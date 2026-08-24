"""Fusion generator for the CSI-NODE-PWR v2.4 printable enclosure.

Modelled directly in the PCB coordinate frame of ~/grounding/pcb/design.py, so
every opening can be audited against a board coordinate without a transform.

Produces four bodies:
    Enclosure Tray    z -6.0 .. 9.5    floor, board retention, snap arms
    Enclosure Cover   z  1.8 .. 31.8   stepped lid, side RP-SMA, LED window,
                                       perfboard radar pocket + radome (v2.4)
    Clearance Coupon                   throwable test print for the gated heights
    Desk Stand                         upright stand: lid faces the room, USB from below

The closure is toolless: no screws, no inserts, no glue.
"""
from __future__ import annotations

import datetime
import importlib.util
import os
from pathlib import Path
import traceback

SCRIPT_DIR = Path(__file__).resolve().parent
EXPORT_DIR = Path.home() / "grounding" / "enclosure" / "exports"
LOG_PATH = EXPORT_DIR / "enclosure_run.log"


def _log(message: str) -> None:
    """Durable stage log; a failed script load must still leave a diagnostic."""
    try:
        EXPORT_DIR.mkdir(parents=True, exist_ok=True)
        line = f"{datetime.datetime.now().isoformat(timespec='seconds')} | {message}\n"
        with LOG_PATH.open("a", encoding="utf-8", buffering=1) as stream:
            stream.write(line)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        pass


_log(f"module load begin | script={SCRIPT_DIR}")

adsk = None
ADSK_IMPORT_ERROR = None
try:  # Allows py_compile and spec review outside Fusion.
    import adsk.core
    import adsk.fusion
    _log("Fusion API import succeeded")
except BaseException:
    ADSK_IMPORT_ERROR = traceback.format_exc()
    _log("Fusion API import failed")

SPEC = None


def _load_spec():
    """Load the adjacent spec without relying on Fusion's sys.path."""
    spec_path = SCRIPT_DIR / "enclosure_spec.py"
    loader_spec = importlib.util.spec_from_file_location("enclosure_spec", str(spec_path))
    module = importlib.util.module_from_spec(loader_spec)
    loader_spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# Units and primitives
# ---------------------------------------------------------------------------
def _mm(value: float):
    return adsk.core.ValueInput.createByString(f"{value} mm")


def _cm(value_mm: float) -> float:
    """Fusion geometry API floats are centimetres; the spec is millimetres."""
    return value_mm / 10.0


def _pt(u_mm: float, v_mm: float):
    return adsk.core.Point3D.create(_cm(u_mm), _cm(v_mm), 0)


def _plane_at_z(comp, z_mm: float):
    planes = comp.constructionPlanes
    plane_input = planes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, _mm(z_mm))
    return planes.add(plane_input)


def _plane_at_x(comp, x_mm: float):
    """Offset of the YZ plane; sketch axes there are (global Y, global Z)."""
    planes = comp.constructionPlanes
    plane_input = planes.createInput()
    plane_input.setByOffset(comp.yZConstructionPlane, _mm(x_mm))
    return planes.add(plane_input)


def _largest_profile(sketch):
    """Pick the intended region when auto-projected geometry splits a sketch."""
    profiles = sketch.profiles
    if profiles.count == 1:
        return profiles.item(0)
    best, best_area = None, -1.0
    for index in range(profiles.count):
        candidate = profiles.item(index)
        try:
            area = candidate.areaProperties(
                adsk.fusion.CalculationAccuracy.MediumCalculationAccuracy).area
        except BaseException:
            continue
        if area > best_area:
            best, best_area = candidate, area
    _log(f"profile split | {sketch.name} count={profiles.count} chosen_cm2={best_area:.4f}")
    return best or profiles.item(0)


def _rect(sketch, x1: float, y1: float, x2: float, y2: float) -> None:
    lines = sketch.sketchCurves.sketchLines
    pts = [_pt(x1, y1), _pt(x2, y1), _pt(x2, y2), _pt(x1, y2)]
    for i in range(4):
        lines.addByTwoPoints(pts[i], pts[(i + 1) % 4])


def _rounded_rect(sketch, x1: float, y1: float, x2: float, y2: float,
                  r: float, corners=(True, True, True, True)) -> None:
    """Counter-clockwise rounded rectangle; corners are (BL, BR, TR, TL).

    Arcs are drawn explicitly rather than by sketch fillet so the result does
    not depend on curve-collection ordering, which is not a documented contract.
    """
    if r <= 0:
        _rect(sketch, x1, y1, x2, y2)
        return
    lines = sketch.sketchCurves.sketchLines
    arcs = sketch.sketchCurves.sketchArcs
    bl, br, tr, tl = corners
    # Straight-run endpoints, inset at each rounded corner.
    p_b0 = (x1 + r, y1) if bl else (x1, y1)
    p_b1 = (x2 - r, y1) if br else (x2, y1)
    p_r0 = (x2, y1 + r) if br else (x2, y1)
    p_r1 = (x2, y2 - r) if tr else (x2, y2)
    p_t0 = (x2 - r, y2) if tr else (x2, y2)
    p_t1 = (x1 + r, y2) if tl else (x1, y2)
    p_l0 = (x1, y2 - r) if tl else (x1, y2)
    p_l1 = (x1, y1 + r) if bl else (x1, y1)

    lines.addByTwoPoints(_pt(*p_b0), _pt(*p_b1))
    if br:
        arcs.addByCenterStartSweep(_pt(x2 - r, y1 + r), _pt(*p_b1), 1.5707963267948966)
    lines.addByTwoPoints(_pt(*p_r0), _pt(*p_r1))
    if tr:
        arcs.addByCenterStartSweep(_pt(x2 - r, y2 - r), _pt(*p_r1), 1.5707963267948966)
    lines.addByTwoPoints(_pt(*p_t0), _pt(*p_t1))
    if tl:
        arcs.addByCenterStartSweep(_pt(x1 + r, y2 - r), _pt(*p_t1), 1.5707963267948966)
    lines.addByTwoPoints(_pt(*p_l0), _pt(*p_l1))
    if bl:
        arcs.addByCenterStartSweep(_pt(x1 + r, y1 + r), _pt(*p_l1), 1.5707963267948966)


def _extrude(comp, profile, height_mm: float, operation, name: str, participants=None):
    features = comp.features.extrudeFeatures
    ext_input = features.createInput(profile, operation)
    ext_input.setDistanceExtent(False, _mm(height_mm))
    if participants is not None:
        ext_input.participantBodies = participants
    feature = features.add(ext_input)
    feature.name = name
    return feature


def _solid(comp, name: str, z_mm: float, height_mm: float, draw, target=None):
    """New body (target=None) or a join/cut into `target`, drawn on an XY offset."""
    sketch = comp.sketches.add(_plane_at_z(comp, z_mm))
    sketch.name = name + " sketch"
    draw(sketch)
    if target is None:
        op = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
        feature = _extrude(comp, _largest_profile(sketch), height_mm, op, name)
        return feature.bodies.item(0)
    op = (adsk.fusion.FeatureOperations.JoinFeatureOperation if target[1] == "join"
          else adsk.fusion.FeatureOperations.CutFeatureOperation)
    _extrude(comp, _largest_profile(sketch), height_mm, op, name, participants=[target[0]])
    return target[0]


def _join(comp, body, name, z_mm, height_mm, draw):
    return _solid(comp, name, z_mm, height_mm, draw, target=(body, "join"))


def _cut(comp, body, name, z_mm, height_mm, draw):
    return _solid(comp, name, z_mm, height_mm, draw, target=(body, "cut"))


def _ring_profile(sketch):
    """The annular region of a sketch holding two nested closed loops."""
    profiles = sketch.profiles
    for index in range(profiles.count):
        candidate = profiles.item(index)
        if candidate.profileLoops.count == 2:
            return candidate
    _log(f"ring profile not found in {sketch.name}; falling back to largest")
    return _largest_profile(sketch)


def _solid_ring(comp, name: str, z_mm: float, height_mm: float, draw_outer, draw_inner, target):
    """Join/cut the band between two nested outlines (v2.5 rim rabbet / lid skirt)."""
    sketch = comp.sketches.add(_plane_at_z(comp, z_mm))
    sketch.name = name + " sketch"
    draw_outer(sketch)
    draw_inner(sketch)
    op = (adsk.fusion.FeatureOperations.JoinFeatureOperation if target[1] == "join"
          else adsk.fusion.FeatureOperations.CutFeatureOperation)
    _extrude(comp, _ring_profile(sketch), height_mm, op, name, participants=[target[0]])
    return target[0]


def _join_ring(comp, body, name, z_mm, height_mm, draw_outer, draw_inner):
    return _solid_ring(comp, name, z_mm, height_mm, draw_outer, draw_inner, (body, "join"))


def _cut_ring(comp, body, name, z_mm, height_mm, draw_outer, draw_inner):
    return _solid_ring(comp, name, z_mm, height_mm, draw_outer, draw_inner, (body, "cut"))


def _cut_across_x(comp, body, name, x_centre: float, thickness_mm: float,
                  y_mm: float, z_mm: float, dia_mm: float):
    """Cut a round hole whose axis runs along x, centred on the given wall slice.

    Two things here are deliberately not assumed. The sketch-space orientation of
    an offset YZ plane is resolved by asking the sketch to map a known model point
    rather than by guessing which global axis its local x is; and the extrude uses
    a symmetric extent so the plane's normal direction cannot decide whether the
    cut lands in the wall or in empty air. An earlier version guessed both and
    produced a cover with no antenna hole that still looked correct in a render.
    """
    sketch = comp.sketches.add(_plane_at_x(comp, x_centre))
    sketch.name = name + " sketch"
    model_pt = adsk.core.Point3D.create(_cm(x_centre), _cm(y_mm), _cm(z_mm))
    local = sketch.modelToSketchSpace(model_pt)
    _log(f"{name} | plane x={x_centre} model=({y_mm},{z_mm}) "
         f"sketch=({local.x * 10:.2f},{local.y * 10:.2f})")
    sketch.sketchCurves.sketchCircles.addByCenterRadius(local, _cm(dia_mm / 2.0))

    features = comp.features.extrudeFeatures
    ext_input = features.createInput(_largest_profile(sketch),
                                     adsk.fusion.FeatureOperations.CutFeatureOperation)
    ext_input.setDistanceExtent(True, _mm(thickness_mm / 2.0))
    ext_input.participantBodies = [body]
    feature = features.add(ext_input)
    feature.name = name


def _plane_at_y(comp, y_mm: float):
    """Offset of the XZ plane.  Fusion's XZ plane normal may point -Y, so the
    offset is verified against the plane origin and flipped when needed."""
    planes = comp.constructionPlanes
    for sign in (1.0, -1.0):
        plane_input = planes.createInput()
        plane_input.setByOffset(comp.xZConstructionPlane, _mm(sign * y_mm))
        plane = planes.add(plane_input)
        try:
            got = plane.geometry.origin.y * 10.0
        except BaseException:
            got = None
        if got is None or abs(got - y_mm) < 0.05:
            return plane
        plane.deleteMe()
    raise RuntimeError(f"could not place an XZ offset plane at y={y_mm}")


def _cut_across_y(comp, body, name, y_centre: float, thickness_mm: float,
                  x_mm: float, z_mm: float, dia_mm: float):
    """Round hole whose axis runs along y (through a side wall)."""
    sketch = comp.sketches.add(_plane_at_y(comp, y_centre))
    sketch.name = name + " sketch"
    model_pt = adsk.core.Point3D.create(_cm(x_mm), _cm(y_centre), _cm(z_mm))
    local = sketch.modelToSketchSpace(model_pt)
    _log(f"{name} | plane y={y_centre} model=({x_mm},{z_mm}) "
         f"sketch=({local.x * 10:.2f},{local.y * 10:.2f})")
    sketch.sketchCurves.sketchCircles.addByCenterRadius(local, _cm(dia_mm / 2.0))
    features = comp.features.extrudeFeatures
    ext_input = features.createInput(_largest_profile(sketch),
                                     adsk.fusion.FeatureOperations.CutFeatureOperation)
    ext_input.setDistanceExtent(True, _mm(thickness_mm / 2.0))
    ext_input.participantBodies = [body]
    feature = features.add(ext_input)
    feature.name = name


def _circle(sketch, x, y, dia):
    sketch.sketchCurves.sketchCircles.addByCenterRadius(_pt(x, y), _cm(dia / 2.0))


# ---------------------------------------------------------------------------
# Snap arms
# ---------------------------------------------------------------------------
def _snap_sites(S):
    """Every (x, side) snap location; side is -1 for the -y wall, +1 for +y."""
    return [(sx, side) for sx in S.SNAP_POSITIONS_X for side in (-1, 1)]


def _arm_faces(S, side):
    """(back, front) y of the arm; back is the face nearest the inside wall."""
    if side < 0:
        back = S.INT_Y_MIN + S.SNAP_ARM_CLEAR_MM
        return back, back + S.SNAP_ARM_THICK_MM
    back = S.INT_Y_MAX - S.SNAP_ARM_CLEAR_MM
    return back, back - S.SNAP_ARM_THICK_MM


def _hook_band(back, side, projection):
    """y span of a hook step projecting `projection` outward from the arm back."""
    if side < 0:
        return back - projection, back
    return back, back + projection


def _build_snap_arm(comp, body, S, index, sx, side):
    half = S.SNAP_ARM_WIDTH_MM / 2.0
    back, front = _arm_faces(S, side)
    lo, hi = min(back, front), max(back, front)
    _join(comp, body, f"Snap arm {index}", S.FLOOR_TOP_Z,
          S.SNAP_ARM_TOP_Z - S.FLOOR_TOP_Z,
          lambda sk: _rect(sk, sx - half, lo, sx + half, hi))

    # Root taper, thickest at the floor. Added on the inboard face only, so the
    # outboard face stays flat against the wall clearance the hook depends on.
    inward = 1.0 if front > back else -1.0
    step_h = S.SNAP_ROOT_TAPER_MM / S.SNAP_ROOT_STEPS
    for i in range(S.SNAP_ROOT_STEPS):
        extra = S.SNAP_ROOT_EXTRA_MM * (S.SNAP_ROOT_STEPS - i) / S.SNAP_ROOT_STEPS
        a, b = front, front + inward * extra
        _join(comp, body, f"Snap root {index}.{i}",
              S.FLOOR_TOP_Z + i * step_h, step_h,
              lambda sk, a=a, b=b: _rect(sk, sx - half, min(a, b), sx + half, max(a, b)))

    steps = S.SNAP_RAMP_STEPS
    ramp = S.SNAP_RAMP_MM / steps
    bands = [(S.SNAP_HOOK_Z0, S.SNAP_HOOK_Z1 - S.SNAP_HOOK_Z0, S.SNAP_HOOK_PROJ_MM)]
    for i in range(steps):
        # Lead-in below the band, so pressing the lid down deflects the arm.
        bands.append((S.SNAP_HOOK_Z0 - S.SNAP_RAMP_MM + i * ramp, ramp,
                      S.SNAP_HOOK_PROJ_MM * (i + 1) / steps))
        # Release above it, so a firm pull backs the hook out without a tool.
        bands.append((S.SNAP_HOOK_Z1 + i * ramp, ramp,
                      S.SNAP_HOOK_PROJ_MM * (steps - 1 - i) / steps))
    for j, (z0, dz, proj) in enumerate(bands):
        if proj <= 1e-6:
            continue
        a, b = _hook_band(back, side, proj)
        _join(comp, body, f"Snap hook {index}.{j}", z0, dz,
              lambda sk, a=a, b=b: _rect(sk, sx - half, min(a, b), sx + half, max(a, b)))


# ---------------------------------------------------------------------------
# Tray
# ---------------------------------------------------------------------------
def build_tray(comp):
    S = SPEC
    ir = 1.0  # interior corner radius; a sharp interior corner prints poorly

    body = _solid(
        comp, S.TRAY_BODY_NAME, S.OUT_BOTTOM_Z, S.PARTING_Z - S.OUT_BOTTOM_Z,
        lambda sk: _rounded_rect(sk, S.OUT_X_MIN, S.OUT_Y_MIN, S.OUT_X_MAX, S.OUT_Y_MAX,
                                 S.CORNER_RADIUS_MM))
    body.name = S.TRAY_BODY_NAME
    _log("tray outer built")

    _cut(comp, body, "Tray interior", S.FLOOR_TOP_Z, S.PARTING_Z - S.FLOOR_TOP_Z,
         lambda sk: _rounded_rect(sk, S.INT_X_MIN, S.INT_Y_MIN, S.INT_X_MAX, S.INT_Y_MAX, ir))

    # Board support rails: the board rests on these, not on the floor, so the
    # clipped THT tails of U1/J2/SW1 hang free.
    _join(comp, body, "Support rail -y", S.FLOOR_TOP_Z, S.STANDOFF_MM,
          lambda sk: _rect(sk, S.INT_X_MIN, S.RAIL_Y_OUTER, S.INT_X_MAX, S.RAIL_Y_INNER))
    _join(comp, body, "Support rail +y", S.FLOOR_TOP_Z, S.STANDOFF_MM,
          lambda sk: _rect(sk, S.INT_X_MIN, S.PCB_WIDTH_MM - S.RAIL_Y_INNER,
                           S.INT_X_MAX, S.PCB_WIDTH_MM - S.RAIL_Y_OUTER))

    # Retaining frame. The board carries no mounting holes, so it is captured
    # between these walls, the rails below, and the lid above.
    f = S.BOARD_FIT_MM
    fw = S.FRAME_WALL_MM
    x0, y0 = -f, -f
    x1, y1 = S.PCB_LENGTH_MM + f, S.PCB_WIDTH_MM + f
    for tag, (a, b, c, d) in (
            ("-x", (x0 - fw, y0 - fw, x0, y1 + fw)),
            ("+x", (x1, y0 - fw, x1 + fw, y1 + fw)),
            ("-y", (x0, y0 - fw, x1, y0)),
            ("+y", (x0, y1, x1, y1 + fw))):
        _join(comp, body, f"Retaining frame {tag}", 0.0, S.FRAME_HEIGHT_MM,
              lambda sk, a=a, b=b, c=c, d=d: _rect(sk, a, b, c, d))

    # Toolless closure: cantilever snap arms, rooted at the interior floor.
    for i, (sx, side) in enumerate(_snap_sites(S)):
        _build_snap_arm(comp, body, S, i, sx, side)

    # Rim rabbet (v2.5): the OUTER half of the wall top is removed so the lid's
    # skirt drops over it. The outer faces of tray and lid stay flush, and the
    # lid's only overhang at the seam faces inward, where its interior support
    # already stands.
    rw = S.RABBET_WIDTH_MM
    _cut_ring(comp, body, "Rim rabbet", S.PARTING_Z - S.RABBET_DEPTH_MM, S.RABBET_DEPTH_MM,
              lambda sk: _rounded_rect(sk, S.OUT_X_MIN - 1.0, S.OUT_Y_MIN - 1.0,
                                       S.OUT_X_MAX + 1.0, S.OUT_Y_MAX + 1.0,
                                       S.CORNER_RADIUS_MM + 1.0),
              lambda sk: _rounded_rect(sk, S.OUT_X_MIN + rw, S.OUT_Y_MIN + rw,
                                       S.OUT_X_MAX - rw, S.OUT_Y_MAX - rw,
                                       max(S.CORNER_RADIUS_MM - rw, 0.2)))

    # Wall-mount keyholes, in the end chambers where a screw head has headroom.
    for i, (kx, ky) in enumerate(S.KEYHOLE_POSITIONS):
        _cut(comp, body, f"Keyhole head {i}", S.OUT_BOTTOM_Z, S.FLOOR_MM,
             lambda sk, kx=kx, ky=ky: _circle(sk, kx, ky, S.KEYHOLE_HEAD_DIA_MM))
        half = S.KEYHOLE_SLOT_WIDTH_MM / 2.0
        _cut(comp, body, f"Keyhole slot {i}", S.OUT_BOTTOM_Z, S.FLOOR_MM,
             lambda sk, kx=kx, ky=ky, half=half: _rect(
                 sk, kx, ky - half, kx + S.KEYHOLE_SLOT_RUN_MM, ky + half))

    # Anti-slip pad recesses for desk use.
    for i, (px, py) in enumerate(S.FOOT_PAD_POSITIONS):
        _cut(comp, body, f"Foot pad {i}", S.OUT_BOTTOM_Z, S.FOOT_PAD_DEPTH_MM,
             lambda sk, px=px, py=py: _circle(sk, px, py, S.FOOT_PAD_DIA_MM))

    _log(f"tray complete | volume_cm3={body.volume:.3f}")
    return body


# ---------------------------------------------------------------------------
# Cover
# ---------------------------------------------------------------------------
def build_cover(comp):
    S = SPEC
    ir = 1.0

    body = _solid(
        comp, S.COVER_BODY_NAME, S.PARTING_Z, S.LOW_TOP_Z - S.PARTING_Z,
        lambda sk: _rounded_rect(sk, S.OUT_X_MIN, S.OUT_Y_MIN, S.OUT_X_MAX, S.OUT_Y_MAX,
                                 S.CORNER_RADIUS_MM))
    body.name = S.COVER_BODY_NAME

    # Tall zone over the battery holder. Square at the step, rounded at the far
    # end; the vertical step face needs no support when printed rim-down.
    # v2.6: a perfboard node has no holder, so the roof is flat and this is skipped.
    if getattr(S, "HAS_TALL_ZONE", True):
        _join(comp, body, "Tall zone", S.LOW_TOP_Z, S.HIGH_TOP_Z - S.LOW_TOP_Z,
              lambda sk: _rounded_rect(sk, S.ZONE_STEP_X_MM, S.OUT_Y_MIN, S.OUT_X_MAX,
                                       S.OUT_Y_MAX, S.CORNER_RADIUS_MM,
                                       corners=(False, True, True, False)))

    _cut(comp, body, "Cover cavity low", S.PARTING_Z, S.LOW_CEIL_Z - S.PARTING_Z,
         lambda sk: _rounded_rect(sk, S.INT_X_MIN, S.INT_Y_MIN, S.INT_X_MAX, S.INT_Y_MAX, ir))
    if getattr(S, "HAS_TALL_ZONE", True):
        _cut(comp, body, "Cover cavity high", S.LOW_CEIL_Z, S.HIGH_CEIL_Z - S.LOW_CEIL_Z,
             lambda sk: _rounded_rect(sk, S.ZONE_STEP_X_MM, S.INT_Y_MIN, S.INT_X_MAX,
                                      S.INT_Y_MAX, ir, corners=(False, True, True, False)))

    # Skirt (v2.5): a ring flush with the outer faces that drops over the tray's
    # outer rabbet. It is TONGUE_FIT shorter than the rabbet so the wall's butt
    # face, not the skirt edge, carries the lid.
    rw, fit = S.RABBET_WIDTH_MM, S.TONGUE_FIT_MM
    skirt = rw - fit
    skirt_h = S.RABBET_DEPTH_MM - fit
    _join_ring(comp, body, "Lid skirt", S.PARTING_Z - skirt_h, skirt_h,
               lambda sk: _rounded_rect(sk, S.OUT_X_MIN, S.OUT_Y_MIN, S.OUT_X_MAX, S.OUT_Y_MAX,
                                        S.CORNER_RADIUS_MM),
               lambda sk: _rounded_rect(sk, S.OUT_X_MIN + skirt, S.OUT_Y_MIN + skirt,
                                        S.OUT_X_MAX - skirt, S.OUT_Y_MAX - skirt,
                                        max(S.CORNER_RADIUS_MM - skirt, 0.2)))

    # Snap windows: the hooks show through them, and a fingernail can push a
    # stiff hook back in to release the lid.
    half = S.SNAP_WINDOW_WIDTH_MM / 2.0
    for i, (sx, side) in enumerate(_snap_sites(S)):
        if side < 0:
            y0, y1 = S.OUT_Y_MIN - 1.0, S.INT_Y_MIN
        else:
            y0, y1 = S.INT_Y_MAX, S.OUT_Y_MAX + 1.0
        _cut(comp, body, f"Snap window {i}", S.SNAP_WINDOW_Z0,
             S.SNAP_WINDOW_Z1 - S.SNAP_WINDOW_Z0,
             lambda sk, sx=sx, y0=y0, y1=y1: _rect(sk, sx - half, y0, sx + half, y1))

    # USB-C doorway in the left wall, rising from the parting plane so the tray
    # rim stays a continuous closed loop.
    uw = S.USB_OPENING_WIDTH_MM / 2.0
    _cut(comp, body, "USB-C doorway", S.PARTING_Z, S.USB_OPENING_TOP_Z - S.PARTING_Z,
         lambda sk: _rect(sk, S.OUT_X_MIN - 1.0, S.XIAO_Y_MM - uw,
                          S.INT_X_MIN, S.XIAO_Y_MM + uw))

    # RP-SMA bulkhead on the +y side wall (v3.0).  A ring-shaped spotface on the
    # outside thins the wall under the nut so the short 1/4-36 thread bites.
    wall_y = S.INT_Y_MAX + S.WALL_MM / 2.0
    _cut_across_y(comp, body, "RP-SMA hole", wall_y, 20.0, S.RPSMA_X_MM, S.RPSMA_CENTRE_Z, S.RPSMA_HOLE_DIA_MM)
    _cut_across_y(comp, body, "RP-SMA spotface", S.OUT_Y_MAX - S.RPSMA_SPOTFACE_DEPTH_MM / 2.0,
                  S.RPSMA_SPOTFACE_DEPTH_MM, S.RPSMA_X_MM, S.RPSMA_CENTRE_Z, S.RPSMA_SPOTFACE_DIA_MM)

    # Toggle lever slot and LED windows through the roof (v2.6: neither exists).
    sx, sy = S.SWITCH_SLOT_X_MM / 2.0, S.SWITCH_SLOT_Y_MM / 2.0
    if getattr(S, "HAS_SWITCH", True):
        _cut(comp, body, "Toggle slot", S.LOW_CEIL_Z, S.ROOF_MM,
             lambda sk: _rect(sk, S.SWITCH_X_MM - sx, S.SWITCH_Y_MM - sy,
                              S.SWITCH_X_MM + sx, S.SWITCH_Y_MM + sy))
    for i, (lx, ly) in enumerate(S.LED_POSITIONS):
        _cut(comp, body, f"LED window {i}", S.LOW_CEIL_Z, S.ROOF_MM,
             lambda sk, lx=lx, ly=ly: _circle(sk, lx, ly, S.LED_HOLE_DIA_MM))

    # v2.6: the radar rides on the MAIN board, so the lid needs no pocket at all.
    rx, ry = S.RADAR_X_MM, S.RADAR_Y_MM
    if getattr(S, "HAS_RADAR_POCKET", True):
        # --- v2.4: perfboard radar adapter under the tall roof ----------------------
        # Four corner standoffs (module face 1.5 mm off the ceiling) and four L-ribs
        # that locate the PERFBOARD edges; all hang from the ceiling as XY extrudes.
        rx, ry = S.RADAR_X_MM, S.RADAR_Y_MM
        hl = S.RADAR_PCB_L_MM / 2.0 + S.RADAR_FIT_MM
        hw = S.RADAR_PCB_W_MM / 2.0 + S.RADAR_FIT_MM
        pad = S.RADAR_STANDOFF_PAD_MM
        for i, (cx, cy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            x0 = rx + cx * (hl - S.RADAR_FIT_MM) - (pad if cx > 0 else 0)
            y0 = ry + cy * (hw - S.RADAR_FIT_MM) - (pad if cy > 0 else 0)
            _join(comp, body, f"Radar standoff {i}", S.HIGH_CEIL_Z - S.RADAR_STANDOFF_MM, S.RADAR_STANDOFF_MM,
                  lambda sk, x0=x0, y0=y0: _rect(sk, x0, y0, x0 + pad, y0 + pad))
        rw, leg, rh = S.RADAR_RIB_W_MM, S.RADAR_RIB_LEG_MM, S.RADAR_RIB_H_MM
        for i, (cx, cy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            ex, ey = rx + cx * hl, ry + cy * hw
            ax0, ax1 = (ex, ex + leg) if cx < 0 else (ex - leg, ex)
            ay0, ay1 = (ey - rw, ey) if cy < 0 else (ey, ey + rw)
            _join(comp, body, f"Radar rib {i}x", S.HIGH_CEIL_Z - rh, rh,
                  lambda sk, a=ax0, b=ay0, c=ax1, d=ay1: _rect(sk, a, b, c, d))
            bx0, bx1 = (ex - rw, ex) if cx < 0 else (ex, ex + rw)
            by0, by1 = (ey, ey + leg) if cy < 0 else (ey - leg, ey)
            _join(comp, body, f"Radar rib {i}y", S.HIGH_CEIL_Z - rh, rh,
                  lambda sk, a=bx0, b=by0, c=bx1, d=by1: _rect(sk, a, b, c, d))

    # Radome: thin the tall roof over the MODULE (not the whole perfboard) from the OUTSIDE.
    m = S.RADOME_MARGIN_MM
    ml, mw = S.RADAR_MODULE_L_MM / 2.0, S.RADAR_MODULE_W_MM / 2.0
    _cut(comp, body, "Radome recess", S.HIGH_TOP_Z - S.RADOME_RECESS_MM, S.RADOME_RECESS_MM + 0.5,
         lambda sk: _rect(sk, rx - ml - m, ry - mw - m, rx + ml + m, ry + mw + m))

    _log(f"cover complete | volume_cm3={body.volume:.3f}")
    return body


# ---------------------------------------------------------------------------
# Clearance coupon
# ---------------------------------------------------------------------------
def build_coupon(comp):
    """A short slice of the low zone carrying every measurement-gated height.

    Printing this first costs minutes and settles whether the assumed header
    standoff, USB-C shell height, and lever height are right, before committing
    to the full lid. Offset in -y so it does not overlap the real bodies.
    """
    S = SPEC
    off = -60.0
    # v2.6: the coupon only has to prove the XIAO stack + USB-C doorway; there is no
    # toggle and no LED any more, so it stops just past the XIAO.
    x_end = 46.0 if getattr(S, "HAS_SWITCH", True) else 30.0

    def shift(fn):
        return fn

    body = _solid(comp, S.COUPON_BODY_NAME, S.PARTING_Z, S.LOW_TOP_Z - S.PARTING_Z,
                  lambda sk: _rect(sk, S.OUT_X_MIN, S.OUT_Y_MIN + off,
                                   x_end, S.OUT_Y_MAX + off))
    body.name = S.COUPON_BODY_NAME

    _cut(comp, body, "Coupon cavity", S.PARTING_Z, S.LOW_CEIL_Z - S.PARTING_Z,
         lambda sk: _rect(sk, S.INT_X_MIN, S.INT_Y_MIN + off, x_end + 1.0, S.INT_Y_MAX + off))

    uw = S.USB_OPENING_WIDTH_MM / 2.0
    _cut(comp, body, "Coupon USB-C doorway", S.PARTING_Z, S.USB_OPENING_TOP_Z - S.PARTING_Z,
         lambda sk: _rect(sk, S.OUT_X_MIN - 1.0, S.XIAO_Y_MM - uw + off,
                          S.INT_X_MIN, S.XIAO_Y_MM + uw + off))

    sx, sy = S.SWITCH_SLOT_X_MM / 2.0, S.SWITCH_SLOT_Y_MM / 2.0
    if getattr(S, "HAS_SWITCH", True):
        _cut(comp, body, "Coupon toggle slot", S.LOW_CEIL_Z, S.ROOF_MM,
             lambda sk: _rect(sk, S.SWITCH_X_MM - sx, S.SWITCH_Y_MM - sy + off,
                              S.SWITCH_X_MM + sx, S.SWITCH_Y_MM + sy + off))
    for i, (lx, ly) in enumerate(S.LED_POSITIONS):
        _cut(comp, body, f"Coupon LED window {i}", S.LOW_CEIL_Z, S.ROOF_MM,
             lambda sk, lx=lx, ly=ly: _circle(sk, lx, ly + off, S.LED_HOLE_DIA_MM))

    _log(f"coupon complete | volume_cm3={body.volume:.3f}")
    return body


# ---------------------------------------------------------------------------
# Desk stand (v2.3)
# ---------------------------------------------------------------------------
def build_stand(comp):
    """Upright stand: a block with a pocket shaped like the enclosure cross-section.

    Stand frame: the enclosure stands on its USB end, so the enclosure's z
    (thickness, OUT_BOTTOM_Z..HIGH_TOP_Z) runs along the stand's x, and the
    enclosure's y (width) stays y.  Modelled at STAND_OFFSET_Y_MM so it never
    overlaps the other bodies.  Only XY-plane extrudes, like everything else.
    """
    S = SPEC
    oy = S.STAND_OFFSET_Y_MM
    fit = S.STAND_POCKET_FIT_MM
    px = (S.HIGH_TOP_Z - S.OUT_BOTTOM_Z) + 2 * fit          # pocket size along x (enclosure thickness)
    py = (S.OUT_Y_MAX - S.OUT_Y_MIN) + 2 * fit              # pocket size along y (enclosure width)
    bx, by = px + 2 * S.STAND_WALL_MM, py + 2 * S.STAND_WALL_MM
    h = S.STAND_BASE_MM + S.STAND_POCKET_DEPTH_MM
    x0, y0 = -bx / 2.0, oy - by / 2.0                       # block corner
    body = _solid(comp, S.STAND_BODY_NAME, 0.0, h,
                  lambda sk: _rounded_rect(sk, x0, y0, x0 + bx, y0 + by, 4.0))
    body.name = S.STAND_BODY_NAME
    # pocket
    qx0, qy0 = x0 + S.STAND_WALL_MM, y0 + S.STAND_WALL_MM
    _cut(comp, body, "Stand pocket", S.STAND_BASE_MM, S.STAND_POCKET_DEPTH_MM + 0.5,
         lambda sk: _rounded_rect(sk, qx0, qy0, qx0 + px, qy0 + py, S.CORNER_RADIUS_MM + fit))
    # USB-C through hole in the pocket floor.  The doorway is centred on the XIAO
    # (y = XIAO_Y_MM in PCB frame) and spans PARTING_Z..USB_OPENING_TOP_Z in z.
    ux_c = qx0 + fit + ((S.PARTING_Z + S.USB_OPENING_TOP_Z) / 2.0 - S.OUT_BOTTOM_Z)
    uy_c = qy0 + fit + (S.XIAO_Y_MM - S.OUT_Y_MIN)
    hx, hy = S.STAND_USB_HOLE_Z_MM / 2.0, S.STAND_USB_HOLE_Y_MM / 2.0
    _cut(comp, body, "Stand USB hole", -0.5, S.STAND_BASE_MM + 1.0,
         lambda sk: _rect(sk, ux_c - hx, uy_c - hy, ux_c + hx, uy_c + hy))
    # cable slot from the hole out of the -x face, through the full base height
    sw = S.STAND_CABLE_SLOT_MM / 2.0
    _cut(comp, body, "Stand cable slot", -0.5, S.STAND_BASE_MM + 1.0,
         lambda sk: _rect(sk, x0 - 1.0, uy_c - sw, ux_c, uy_c + sw))
    _log(f"stand complete | volume_cm3={body.volume:.3f}")
    return body


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------
def export_stl(design, bodies) -> list:
    written = []
    try:
        EXPORT_DIR.mkdir(parents=True, exist_ok=True)
        manager = design.exportManager
        for body in bodies:
            safe = body.name.replace(" ", "_")
            target = EXPORT_DIR / f"CSI-NODE-PWR_{safe}.stl"
            options = manager.createSTLExportOptions(body, str(target))
            options.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
            manager.execute(options)
            written.append(str(target))
            _log(f"exported {target}")
    except BaseException:
        _log("STL export failed:\n" + traceback.format_exc())
    return written


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def _target_component(root, name: str):
    """Return the component to build into, and clear any previous run's bodies.

    A 'Part Design' document permits only one component, so a sub-component is
    attempted and the root is used when that is refused. Either way the three
    named bodies are removed first, which is what makes a re-run idempotent --
    the timeline still grows, but the result does not double up.
    """
    for index in range(root.occurrences.count - 1, -1, -1):
        occurrence = root.occurrences.item(index)
        if occurrence.component.name == name:
            occurrence.deleteMe()
    try:
        occurrence = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occurrence.component.name = name
        _log("building into a new sub-component")
        return occurrence.component
    except BaseException:
        _log("sub-component refused (part-design document); building into root")

    wanted = {SPEC.TRAY_BODY_NAME, SPEC.COVER_BODY_NAME, SPEC.COUPON_BODY_NAME, SPEC.STAND_BODY_NAME}
    for index in range(root.bRepBodies.count - 1, -1, -1):
        body = root.bRepBodies.item(index)
        if body.name in wanted:
            body.deleteMe()
    return root


def run(context):
    global SPEC
    app = None
    try:
        if ADSK_IMPORT_ERROR:
            raise RuntimeError("Fusion API unavailable:\n" + ADSK_IMPORT_ERROR)

        app = adsk.core.Application.get()
        ui = app.userInterface
        SPEC = _load_spec()
        _log("spec loaded")

        ok, messages = SPEC.check_clearances()
        _log("clearance check " + ("PASS" if ok else "FAIL"))
        for line in messages:
            _log("  " + line)
        if not ok:
            ui.messageBox("Enclosure spec failed its own clearance check:\n\n"
                          + "\n".join(messages))
            return

        design = app.activeProduct
        if not design or design.classType() != adsk.fusion.Design.classType():
            design = app.documents.add(
                adsk.core.DocumentTypes.FusionDesignDocumentType).products.itemByProductType(
                    "DesignProductType")
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType

        comp = _target_component(design.rootComponent, SPEC.COMPONENT_NAME)
        _log("component created")

        tray = build_tray(comp)
        cover = build_cover(comp)
        coupon = build_coupon(comp)
        stand = build_stand(comp)

        written = export_stl(design, [tray, cover, coupon, stand])

        summary = (
            f"{SPEC.COMPONENT_NAME} built.\n\n"
            f"Outer  {SPEC.OUTER_LENGTH_MM:.1f} x {SPEC.OUTER_WIDTH_MM:.1f} "
            f"x {SPEC.OUTER_HEIGHT_MM:.1f} mm\n"
            f"Tray   {tray.volume:.1f} cm3\n"
            f"Cover  {cover.volume:.1f} cm3\n"
            f"Coupon {coupon.volume:.1f} cm3\n"
            f"Stand  {stand.volume:.1f} cm3\n\n"
            + "\n".join(messages)
            + ("\n\nSTL:\n" + "\n".join(written) if written else "\n\nSTL export skipped.")
            + "\n\nMEASUREMENT GATE\n" + SPEC.MEASUREMENT_GATE)
        _log("run complete")
        ui.messageBox(summary)

    except BaseException:
        trace = traceback.format_exc()
        _log("run failed:\n" + trace)
        try:
            if app and app.userInterface:
                app.userInterface.messageBox("CsiNodeEnclosure failed:\n\n" + trace)
        except BaseException:
            pass
