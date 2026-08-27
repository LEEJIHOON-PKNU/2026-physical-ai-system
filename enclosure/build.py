"""Build the CSI-NODE v2.7 enclosure straight to STL -- no CAD application.

Everything in this case is a prism on the XY plane, so the model is a short
ordered list of "add this outline between these two heights" / "cut this one"
operations, evaluated with shapely for the 2-D outlines and manifold3d for the
solid booleans.  Running headless is not a convenience: it means the clearance
contract in spec.py, the mesh, and the printed part are checked by the same
command, and a dimension change is a one-line edit followed by `python3
enclosure/build.py`, not a session in Fusion.

    python3 enclosure/build.py            # spec check, build, verify, write STLs

Bodies:
    Enclosure Tray     z -21.0 .. 0.8   floor, module bays, snap arms, antenna
    Enclosure Cover    z   0.2 .. 8.0   bare pan, USB doorway, inside radome
    Clearance Coupon                    the XIAO end of the tray, printed first
    Desk Stand                          holds the node upright, USB out the back
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import box as sbox
from shapely.geometry import Point
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
EXPORTS = HERE / "exports"
PRINT_STL = HERE / "print" / "stl"
ENGINE = "manifold"


def load_spec():
    path = HERE / "spec.py"
    loader = importlib.util.spec_from_file_location("spec", str(path))
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    return module


S = load_spec()


# ---------------------------------------------------------------------------
# 2-D outlines
# ---------------------------------------------------------------------------
def rect(x0, y0, x1, y1):
    return sbox(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def rrect(x0, y0, x1, y1, r):
    """Rounded rectangle that keeps the given outer extents."""
    if r <= 0:
        return rect(x0, y0, x1, y1)
    r = min(r, (x1 - x0) / 2 - 1e-6, (y1 - y0) / 2 - 1e-6)
    return sbox(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=24)


def disc(x, y, dia):
    return Point(x, y).buffer(dia / 2, quad_segs=32)


def mirror_y(poly):
    return affinity.scale(poly, xfact=1, yfact=-1, origin=(0, 0))


def both_sides(poly):
    """The outline and its mirror across y = 0, as one geometry."""
    return unary_union([poly, mirror_y(poly)])


# ---------------------------------------------------------------------------
# Solids
# ---------------------------------------------------------------------------
def prism(poly, z0, z1):
    """Extrude an outline between two heights; multi-part outlines stay one solid."""
    if poly.is_empty:
        return None
    parts = list(getattr(poly, "geoms", [poly]))
    meshes = []
    for part in parts:
        if part.is_empty or part.area <= 1e-9:
            continue
        mesh = trimesh.creation.extrude_polygon(part, abs(z1 - z0))
        mesh.apply_translation((0, 0, min(z0, z1)))
        meshes.append(mesh)
    if not meshes:
        return None
    return meshes[0] if len(meshes) == 1 else trimesh.util.concatenate(meshes)


def x_cylinder(x0, x1, y, z, dia):
    """Cylinder whose axis runs along x, for holes through a side wall."""
    mesh = trimesh.creation.cylinder(radius=dia / 2, height=abs(x1 - x0), sections=64)
    mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (0, 1, 0)))
    mesh.apply_translation(((x0 + x1) / 2, y, z))
    return mesh


class Body:
    """An ordered add/cut stack; consecutive same-op steps batch into one boolean."""

    def __init__(self, name):
        self.name = name
        self.steps = []

    def add(self, poly, z0, z1):
        self.steps.append(("add", prism(poly, z0, z1)))
        return self

    def cut(self, poly, z0, z1):
        self.steps.append(("cut", prism(poly, z0, z1)))
        return self

    def add_mesh(self, mesh):
        self.steps.append(("add", mesh))
        return self

    def cut_mesh(self, mesh):
        self.steps.append(("cut", mesh))
        return self

    def solve(self):
        result, pending, op = None, [], None
        for step_op, mesh in self.steps:
            if mesh is None:
                continue
            if op is not None and step_op != op:
                result = _apply(result, op, pending)
                pending = []
            op = step_op
            pending.append(mesh)
        result = _apply(result, op, pending)
        result.merge_vertices()
        result.metadata["name"] = self.name
        return result


def _apply(result, op, pending):
    if not pending:
        return result
    block = pending[0] if len(pending) == 1 else trimesh.boolean.union(pending, engine=ENGINE)
    if result is None:
        if op != "add":
            raise ValueError("a body has to start with an add")
        return block
    if op == "add":
        return trimesh.boolean.union([result, block], engine=ENGINE)
    return trimesh.boolean.difference([result, block], engine=ENGINE)


# ---------------------------------------------------------------------------
# Shared outlines
# ---------------------------------------------------------------------------
def outer_outline(inset=0.0):
    return rrect(S.OUT_X_MIN + inset, S.OUT_Y_MIN + inset,
                 S.OUT_X_MAX - inset, S.OUT_Y_MAX - inset,
                 max(S.CORNER_R_MM - inset, 0.2))


def interior_outline():
    return rrect(S.INT_X_MIN, S.INT_Y_MIN, S.INT_X_MAX, S.INT_Y_MAX, S.INNER_R_MM)


def xiao_pocket():
    """The footprint the XIAO drops into, fit included."""
    return rect(S.INT_X_MIN - 1.0, -(S.XIAO_Y_HALF_MM + S.FIT_MM),
                S.XIAO_STOP_X, S.XIAO_Y_HALF_MM + S.FIT_MM)


def radar_pocket():
    return rect(S.RADAR_X0_MM - S.FIT_MM, -(S.RADAR_Y_HALF_MM + S.FIT_MM),
                S.RADAR_X1_MM + S.FIT_MM, S.RADAR_Y_HALF_MM + S.FIT_MM)


def xiao_rails():
    return [rect(x0, -S.XIAO_RAIL_Y, x1, S.XIAO_RAIL_Y)
            for x0, x1 in (S.XIAO_RAIL_X0, S.XIAO_RAIL_X1)]


def radar_rails():
    y0, y1 = S.RADAR_RAIL_Y
    return [both_sides(rect(S.RADAR_RAIL_X[0], y0, S.RADAR_RAIL_X[1], y1))]


def snap_sites():
    """(x, side) for each of the four arms; side is -1 for the -y wall."""
    return [(sx, side) for sx in S.SNAP_X_MM for side in (-1, 1)]


def arm_band(side, back_off, thick):
    """y-span of a feature `back_off` in from the wall on `side`, `thick` deep."""
    if side < 0:
        back = S.INT_Y_MIN + back_off
        return back, back + thick
    back = S.INT_Y_MAX - back_off
    return back - thick, back


# ---------------------------------------------------------------------------
# Tray
# ---------------------------------------------------------------------------
def build_tray(coupon=False):
    x_end = S.COUPON_X_MAX if coupon else S.OUT_X_MAX
    body = Body(S.COUPON_NAME if coupon else S.TRAY_NAME)

    outer = outer_outline()
    interior = interior_outline()
    if coupon:
        clip = rect(S.OUT_X_MIN - 1, S.OUT_Y_MIN - 1, x_end, S.OUT_Y_MAX + 1)
        outer, interior = outer.intersection(clip), interior.intersection(clip)

    body.add(outer, S.OUT_BOT_Z, S.PARTING_Z)
    body.cut(interior, S.FLOOR_TOP_Z, S.PARTING_Z + 1.0)

    # Bay rails: the modules rest on these, clear of every jumper shell.
    for poly in xiao_rails():
        body.add(poly, S.FLOOR_TOP_Z, 0.0)
    if not coupon:
        for poly in radar_rails():
            body.add(poly, S.FLOOR_TOP_Z, 0.0)

    # Fences: whatever is left of a rail once the module's own pocket is taken
    # out of it.  Lateral capture only -- nothing presses on a module.
    for poly in xiao_rails():
        body.add(poly.difference(xiao_pocket()), 0.0, S.FENCE_TOP_Z)
    if not coupon:
        for poly in radar_rails():
            body.add(poly.difference(radar_pocket()), 0.0, S.FENCE_TOP_Z)

    # Snap arms, rooted at the basement floor.
    for i, (sx, side) in enumerate(snap_sites()):
        if coupon and sx > x_end - S.SNAP_ARM_W_MM:
            continue
        _snap_arm(body, sx, side)

    # Rim rabbet: the OUTER half of the wall top comes off so the cover's skirt
    # drops over it and the two outer faces finish flush.
    rw = S.RABBET_W_MM
    body.cut(outer.difference(outer_outline(inset=rw)),
             S.PARTING_Z - S.RABBET_DEPTH_MM, S.PARTING_Z + 1.0)

    if not coupon:
        # The one hole in the tray.  A ring-shaped spotface outside thins the
        # wall under the nut so the short 1/4-36 thread bites.
        body.cut_mesh(x_cylinder(S.RPSMA_X_MM - 4.0, S.OUT_X_MAX + 4.0,
                                 S.RPSMA_Y_MM, S.RPSMA_Z_MM, S.RPSMA_HOLE_DIA_MM))
        body.cut_mesh(x_cylinder(S.OUT_X_MAX - S.RPSMA_SPOTFACE_DEPTH_MM,
                                 S.OUT_X_MAX + 1.0, S.RPSMA_Y_MM, S.RPSMA_Z_MM,
                                 S.RPSMA_SPOTFACE_DIA_MM))

        # Foam-tape recesses: this is the wall mount, in place of screw holes
        # that would open into the wiring.
        pw, ph = S.TAPE_PAD_MM
        for px in S.TAPE_PAD_X_MM:
            body.cut(rect(px - pw / 2, -ph / 2, px + pw / 2, ph / 2),
                     S.OUT_BOT_Z - 1.0, S.OUT_BOT_Z + S.TAPE_PAD_DEPTH_MM)

        # Pry scallops, blind: a fingernail gets under the lid without a window.
        for side in (-1, 1):
            y0, y1 = ((S.OUT_Y_MIN - 1.0, S.OUT_Y_MIN + S.PRY_DEPTH_MM) if side < 0
                      else (S.OUT_Y_MAX - S.PRY_DEPTH_MM, S.OUT_Y_MAX + 1.0))
            body.cut(rect(S.PRY_X_MM - S.PRY_W_MM / 2, y0,
                          S.PRY_X_MM + S.PRY_W_MM / 2, y1),
                     S.PARTING_Z - S.RABBET_DEPTH_MM - S.PRY_H_MM,
                     S.PARTING_Z - S.RABBET_DEPTH_MM)

    return body.solve()


def _snap_arm(body, sx, side):
    half = S.SNAP_ARM_W_MM / 2
    a0, a1 = arm_band(side, S.SNAP_ARM_CLEAR_MM, S.SNAP_ARM_T_MM)
    body.add(rect(sx - half, a0, sx + half, a1), S.SNAP_ROOT_Z, S.SNAP_ARM_TOP_Z)

    # Stepped x-flare at the root.  The arm prints standing up, so bending it
    # loads layer bonds in tension; widening the root spreads that peak instead
    # of leaving it on one layer line.
    step = S.SNAP_ROOT_TAPER_MM / S.SNAP_ROOT_STEPS
    for i in range(S.SNAP_ROOT_STEPS):
        extra = S.SNAP_ROOT_FLARE_MM * (S.SNAP_ROOT_STEPS - i) / S.SNAP_ROOT_STEPS
        body.add(rect(sx - half - extra, a0, sx + half + extra, a1),
                 S.SNAP_ROOT_Z + i * step, S.SNAP_ROOT_Z + (i + 1) * step)

    # Hook: the full-projection band, a lead-in ABOVE it (the descending cover's
    # rim meets that face first and deflects the arm) and a release BELOW it
    # (the pocket's lip rides up that one when the lid comes off).
    # Both ramps are stepped rather than sloped: every feature in this model is
    # an XY extrude, and a stair whose step is exactly one layer tall slices to
    # the same thing as a true 45 degree face.  Steeper than 45, or steps
    # shorter than a layer, and it stops being a stair and starts being droop --
    # spec.check() enforces both.
    z0, z1 = S.SNAP_HOOK_Z
    steps = S.SNAP_RAMP_STEPS
    lead, release = S.SNAP_LEAD_MM / steps, S.SNAP_RELEASE_MM / steps
    bands = [(z0, z1 - z0, S.SNAP_HOOK_PROJ_MM)]
    for i in range(steps):
        bands.append((z0 - S.SNAP_RELEASE_MM + i * release, release,
                      S.SNAP_HOOK_PROJ_MM * (i + 1) / steps))
        bands.append((z1 + i * lead, lead,
                      S.SNAP_HOOK_PROJ_MM * (steps - 1 - i) / steps))
    for bz0, dz, proj in bands:
        if proj <= 1e-6 or dz <= 1e-6:
            continue
        h0, h1 = arm_band(side, S.SNAP_ARM_CLEAR_MM - proj, proj)
        body.add(rect(sx - half, h0, sx + half, h1), bz0, bz0 + dz)


# ---------------------------------------------------------------------------
# Cover
# ---------------------------------------------------------------------------
def build_cover():
    body = Body(S.COVER_NAME)
    skirt = S.RABBET_W_MM - S.TONGUE_FIT_MM
    skirt_h = S.RABBET_DEPTH_MM - S.TONGUE_FIT_MM

    body.add(outer_outline(), S.PARTING_Z, S.OUT_TOP_Z)
    body.add(outer_outline().difference(outer_outline(inset=skirt)),
             S.PARTING_Z - skirt_h, S.PARTING_Z)
    body.cut(interior_outline(), S.PARTING_Z - skirt_h - 1.0, S.CEIL_Z)

    # The only opening in the cover.  It runs from the rim to the ceiling, so
    # printed roof-down it is an open-topped notch: no bridge, no support.
    body.cut(rect(S.OUT_X_MIN - 1.0, -S.USB_DOOR_W_MM / 2,
                  S.INT_X_MIN + 0.5, S.USB_DOOR_W_MM / 2),
             S.PARTING_Z - skirt_h - 1.0, S.USB_DOOR_TOP_Z)

    # Blind snap pockets in the inner wall face; the outside stays unbroken.
    half = S.SNAP_POCKET_W_MM / 2
    for sx, side in snap_sites():
        p0, p1 = arm_band(side, 0.0, -S.SNAP_POCKET_DEPTH_MM)
        body.cut(rect(sx - half, p0, sx + half, p1), *S.SNAP_POCKET_Z)

    # Radome, thinned from the inside so the outer panel stays smooth.
    body.cut(rect(S.RADOME_X_MM[0], -S.RADOME_Y_MM, S.RADOME_X_MM[1], S.RADOME_Y_MM),
             S.CEIL_Z, S.OUT_TOP_Z - S.RADOME_T_MM)
    return body.solve()


# ---------------------------------------------------------------------------
# Desk stand
# ---------------------------------------------------------------------------
def stand_frame():
    """Outer corner and pocket corner of the stand, in the model frame."""
    fit, wall = S.STAND_FIT_MM, S.STAND_WALL_MM
    px = S.OUTER_H_MM + 2 * fit
    py = S.OUTER_W_MM + 2 * fit
    bx, by = px + 2 * wall, py + 2 * wall
    x0, y0 = -bx / 2, S.STAND_OFFSET_Y_MM - by / 2
    return x0, y0, x0 + wall, y0 + wall, px, py


def stand_insert():
    """Node coordinates -> stand coordinates, seated at the bottom of the pocket.

    The node goes in USB end first: its height runs along the stand's x, its
    width along y, and its length straight down z.
    """
    _, _, qx0, qy0, _, _ = stand_frame()
    fit = S.STAND_FIT_MM
    return np.array([
        [0.0, 0.0, 1.0, qx0 + fit - S.OUT_BOT_Z],
        [0.0, 1.0, 0.0, qy0 + fit - S.OUT_Y_MIN],
        [1.0, 0.0, 0.0, S.STAND_BASE_MM - S.OUT_X_MIN],
        [0.0, 0.0, 0.0, 1.0],
    ])


def build_stand():
    """A block with a pocket the shape of the node's USB end.

    Lying flat the radar stares at the ceiling, so on a desk the node stands on
    its USB end: the lid faces the room and the antenna points straight up.  In
    the stand's own frame the node's thickness runs along x and its width along
    y, and the charger plugs in from underneath.
    """
    x0, y0, qx0, qy0, px, py = stand_frame()
    fit, wall = S.STAND_FIT_MM, S.STAND_WALL_MM
    bx, by = px + 2 * wall, py + 2 * wall
    height = S.STAND_BASE_MM + S.STAND_DEPTH_MM

    body = Body(S.STAND_NAME)
    body.add(rrect(x0, y0, x0 + bx, y0 + by, 4.0), 0.0, height)
    # The pocket is a SQUARE-cornered rectangle on purpose.  The case's R3
    # fillets run along its length, so the end face the stand swallows has four
    # sharp corners; a pocket rounded to R3 clamps every one of them and the
    # node stops at the mouth.  check_stand() below proves the node goes in.
    body.cut(rect(qx0, qy0, qx0 + px, qy0 + py),
             S.STAND_BASE_MM, height + 1.0)

    # USB pass-through under the doorway, plus a slot so the cable leaves
    # sideways instead of being crushed under the stand.
    ux = qx0 + fit + ((S.PARTING_Z + S.USB_DOOR_TOP_Z) / 2 - S.OUT_BOT_Z)
    uy = qy0 + fit + (0.0 - S.OUT_Y_MIN)
    hx = (S.USB_DOOR_TOP_Z - S.PARTING_Z) / 2 + 3.0
    hy = S.STAND_CABLE_W_MM / 2
    body.cut(rect(ux - hx, uy - hy, ux + hx, uy + hy), -1.0, S.STAND_BASE_MM + 1.0)
    body.cut(rect(x0 - 1.0, uy - hy, ux, uy + hy), -1.0, S.STAND_BASE_MM + 1.0)
    return body.solve()


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------
def component_boxes():
    """Schematic solids for everything that goes inside, in the case frame."""
    parts = {}
    parts["XIAO board"] = (S.XIAO_X0_MM, -S.XIAO_Y_HALF_MM, 0.0,
                           S.XIAO_X1_MM, S.XIAO_Y_HALF_MM, S.XIAO_PCB_T_MM)
    parts["USB-C shell"] = (S.XIAO_X0_MM - S.XIAO_USB_OVERHANG_MM, -S.XIAO_USB_W_MM / 2,
                            S.XIAO_PCB_T_MM, S.XIAO_X0_MM + 7.0, S.XIAO_USB_W_MM / 2,
                            S.XIAO_PCB_T_MM + S.XIAO_USB_H_MM)
    parts["radar board"] = (S.RADAR_X0_MM, -S.RADAR_Y_HALF_MM, 0.0,
                            S.RADAR_X1_MM, S.RADAR_Y_HALF_MM,
                            S.RADAR_PCB_T_MM + S.RADAR_TOP_PARTS_MM)
    parts["XIAO headers"] = (S.XIAO_SHELL_X0, -S.XIAO_SHELL_Y_OUT, S.SHELL_BOT_Z,
                             S.XIAO_SHELL_X1, S.XIAO_SHELL_Y_OUT, 0.0)
    parts["radar headers"] = (S.RADAR_SHELL_X0, -S.RADAR_SHELL_Y, S.SHELL_BOT_Z,
                              S.RADAR_SHELL_X1, S.RADAR_SHELL_Y, 0.0)
    return parts


def check_fit(tray, cover):
    """Does anything solid stand where a bought part has to be?"""
    problems = []
    shell = trimesh.boolean.union([tray, cover], engine=ENGINE)
    for name, (x0, y0, z0, x1, y1, z1) in component_boxes().items():
        part = trimesh.creation.box(bounds=[[x0, y0, z0], [x1, y1, z1]])
        hit = trimesh.boolean.intersection([shell, part], engine=ENGINE)
        if hit.volume > 0.5:
            problems.append(f"{name}: {hit.volume:.1f} mm3 of plastic inside it")
    return problems


def check_closes(tray, cover):
    """Do tray and cover share any volume when the lid is on?

    Both are modelled in the closed position, so a shut lid means the two solids
    only touch.  Any real overlap is a part that cannot seat: a fence taller than
    the cavity, a snap hook that misses its pocket, a skirt fouling the rabbet.
    """
    overlap = trimesh.boolean.intersection([tray, cover], engine=ENGINE)
    volume = 0.0 if overlap.is_empty else abs(overlap.volume)
    if volume > 1.0:
        return [f"tray and cover overlap by {volume:.1f} mm3; the lid cannot close"]
    return []


def check_stand(tray, cover, stand):
    """Does the finished node actually drop into the stand?

    The lid-close check has a twin here for the same reason: on paper the pocket
    was 0.3 mm bigger than the node all the way round, and the part still would
    not go in, because the pocket was rounded at the corners and the node's end
    face is not.  Sit the closed node in the pocket and intersect.
    """
    node = trimesh.boolean.union([tray, cover], engine=ENGINE)
    node.apply_transform(stand_insert())
    overlap = trimesh.boolean.intersection([node, stand], engine=ENGINE)
    volume = 0.0 if overlap.is_empty else abs(overlap.volume)
    if volume > 1.0:
        return [f"the node fouls the stand pocket by {volume:.1f} mm3; "
                "it will not seat"]
    return []


def report(mesh):
    ok = "watertight" if mesh.is_watertight else "NOT WATERTIGHT"
    b = mesh.bounds
    size = b[1] - b[0]
    return (f"{mesh.metadata['name']:<18} {mesh.volume / 1000:6.2f} cm3  "
            f"{size[0]:5.1f} x {size[1]:5.1f} x {size[2]:5.1f} mm  {ok}")


def main():
    ok, messages = S.check()
    print(f"{S.TITLE}   {S.OUTER_L_MM:.0f} x {S.OUTER_W_MM:.0f} x {S.OUTER_H_MM:.0f} mm")
    print("clearance check:", "PASS" if ok else "FAIL")
    for line in messages:
        print("   ", line)
    if not ok:
        return 1

    print("\nbuilding")
    tray = build_tray()
    cover = build_cover()
    coupon = build_tray(coupon=True)
    stand = build_stand()
    bodies = [tray, cover, coupon, stand]
    for mesh in bodies:
        print("   ", report(mesh))

    bad = [m.metadata["name"] for m in bodies if not m.is_watertight]
    problems = (check_fit(tray, cover) + check_closes(tray, cover)
                + check_stand(tray, cover, stand))
    for line in problems:
        print("    FIT:", line)
    if bad or problems:
        print("\nnot written:", ", ".join(bad + problems))
        return 1
    print("    fit check: every bought part has its own air, the lid closes,\n                and the node seats in the stand")

    EXPORTS.mkdir(parents=True, exist_ok=True)
    PRINT_STL.mkdir(parents=True, exist_ok=True)
    for mesh in bodies:
        stem = f"CSI-NODE_{mesh.metadata['name'].replace(' ', '_')}"
        mesh.export(EXPORTS / f"{stem}.stl")
        write_print_stl(mesh, PRINT_STL / f"{stem}.stl")
        print("    wrote", (EXPORTS / f"{stem}.stl").relative_to(HERE.parent))
    print("    print-oriented copies in", PRINT_STL.relative_to(HERE.parent),
          "(cover flipped roof-down; nothing needs support)")
    return 0


def write_print_stl(mesh, target):
    """A copy sitting on z = 0 in the orientation it is printed in.

    Only the cover is turned over.  Printed roof-down it has no bridge and no
    overhang anywhere -- the USB doorway becomes an open-topped notch and the
    radome pocket faces up -- and the face people look at comes off the build
    plate smooth.  Everything else prints as modelled.
    """
    out = mesh.copy()
    if mesh.metadata["name"] == S.COVER_NAME:
        out.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0)))
    out.apply_translation((0, 0, -out.bounds[0][2]))
    out.export(target)


if __name__ == "__main__":
    sys.exit(main())
