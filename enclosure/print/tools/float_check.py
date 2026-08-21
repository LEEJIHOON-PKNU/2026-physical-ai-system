"""Find floating islands (layer regions with nothing beneath) and steep overhang faces in STLs."""
import sys, numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

LAYER = 0.2
def section_polys(mesh, z):
    s = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None:
        return []
    p2, _ = s.to_2D()
    out = []
    for poly in p2.polygons_full:
        if poly.area > 0.05:
            out.append(poly)
    return out

for path in sys.argv[1:]:
    m = trimesh.load(path, force='mesh')
    zmin, zmax = m.bounds[0][2], m.bounds[1][2]
    print(f"\n=== {path.split('/')[-1]}  bounds min={m.bounds[0].round(2)} max={m.bounds[1].round(2)} watertight={m.is_watertight}")
    # overhang faces: normal pointing down with angle from -z < 45deg (i.e. overhang > 45deg from vertical)
    n = m.face_normals
    areas = m.area_faces
    down = n[:, 2] < -1e-6
    ang = np.degrees(np.arccos(np.clip(-n[:, 2], -1, 1)))  # 0 = facing straight down (horizontal ceiling)
    cz = m.triangles_center[:, 2]
    for lo, hi, label in [(0, 30, "flat ceilings (0-30deg, bridges/floating)"), (30, 45, "30-45deg steep overhang")]:
        sel = down & (ang >= lo) & (ang < hi) & (cz > zmin + 0.3)
        a = areas[sel].sum()
        if a > 1:
            cs = m.triangles_center[sel]
            zs = np.unique(np.round(cs[:, 2], 1))
            print(f"  {label}: area={a:.0f} mm2 at z levels {zs[:12]}")
    # floating islands per layer
    prev = None
    z = zmin + LAYER / 2
    reported = 0
    while z < zmax:
        polys = section_polys(m, z)
        if prev is not None:
            prev_u = unary_union(prev) if prev else None
            for poly in polys:
                if prev_u is None or poly.intersection(prev_u).area < 1e-3:
                    c = poly.centroid
                    print(f"  FLOATING at z={z:.2f}: area={poly.area:.1f} mm2 centroid=({c.x:.1f},{c.y:.1f}) bbox={np.round(poly.bounds,1)}")
                    reported += 1
        prev = polys
        z += LAYER
        if reported > 30:
            print("  ... more"); break
    if reported == 0:
        print("  no floating islands")
