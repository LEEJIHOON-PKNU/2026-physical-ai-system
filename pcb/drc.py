"""설계 규칙 검사 + 연결성 검사.

Gerber 를 내보내기 전에 손으로 라우팅한 결과를 기하학적으로 전수 검증한다.
  1. 서로 다른 네트의 동박이 같은 층에서 DRC_MIN_CLEARANCE 이상 떨어져 있는가
  2. 각 네트가 정확히 하나의 연결 성분인가 (끊김/미배선 없음)
  3. 동박이 보드 외곽/NPTH 구멍에서 충분히 떨어져 있는가
  4. 선폭 / 드릴 / 애뉼러링 최소치
"""
import math

import design as D
from geom import Shape, circle, capsule, rect, poly_dist

BOTH = (D.TOP, D.BOT)


def build_shapes():
    shapes = []

    # --- 패드 ---
    for (ref, pin), p in D.PADS.items():
        tag = f"{ref}.{pin}"
        if p["kind"] == "tht":
            if p["shape"] == "square":
                shapes.append(rect(p["x"], p["y"], p["dia"], p["dia"],
                                   BOTH, p["net"], tag))
            else:
                shapes.append(circle(p["x"], p["y"], p["dia"] / 2.0,
                                     BOTH, p["net"], tag))
        else:
            shapes.append(rect(p["x"], p["y"], p["w"], p["h"],
                               (D.TOP,), p["net"], tag))

    # --- 트레이스 ---
    for i, (net, layer, w, pts) in enumerate(D.TRACES):
        for j in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[j], pts[j + 1]
            shapes.append(capsule(x1, y1, x2, y2, w, (layer,), net,
                                  f"T{i}.{j}[{net}]"))

    # --- 비아 ---
    for (net, x, y) in D.VIAS:
        shapes.append(circle(x, y, D.VIA_DIA / 2.0, BOTH, net, f"VIA[{net}]"))

    return shapes


def outline_segments(steps=24):
    segs = []
    for e in D.OUTLINE:
        if e[0] == "line":
            segs.append((e[1], e[2], e[3], e[4]))
        else:
            _, cx, cy, r, a0, a1 = e
            for k in range(steps):
                t0 = math.radians(a0 + (a1 - a0) * k / steps)
                t1 = math.radians(a0 + (a1 - a0) * (k + 1) / steps)
                segs.append((cx + r * math.cos(t0), cy + r * math.sin(t0),
                             cx + r * math.cos(t1), cy + r * math.sin(t1)))
    return segs


def run(verbose=True):
    errors, warnings = [], []
    shapes = build_shapes()

    # ---------- 1. 클리어런스 ----------
    n = len(shapes)
    worst = (float("inf"), None)
    for i in range(n):
        a = shapes[i]
        for j in range(i + 1, n):
            b = shapes[j]
            if a.net is not None and a.net == b.net:
                continue
            if not (a.layers & b.layers):
                continue
            if a.bbox_gap(b) > 3.0:
                continue
            d = a.dist(b)
            if d < worst[0]:
                worst = (d, f"{a.tag} <-> {b.tag}")
            if d < D.DRC_MIN_CLEARANCE - 1e-9:
                errors.append(
                    f"CLEARANCE {d:.3f}mm < {D.DRC_MIN_CLEARANCE}mm : "
                    f"{a.tag}[{a.net}] <-> {b.tag}[{b.net}] "
                    f"layer{sorted(a.layers & b.layers)}")

    # ---------- 2. 연결성 ----------
    idx = {id(s): k for k, s in enumerate(shapes)}
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[ry] = rx

    for i in range(n):
        a = shapes[i]
        if a.net is None:
            continue
        for j in range(i + 1, n):
            b = shapes[j]
            if b.net != a.net:
                continue
            if not (a.layers & b.layers):
                continue
            if a.bbox_gap(b) > 0.05:
                continue
            if a.dist(b) <= 0.005:
                union(i, j)

    for net, members in D.NETS.items():
        want = set()
        for (ref, pin) in members:
            p = D.PADS.get((ref, pin))
            if p is None:
                errors.append(f"NET {net}: 존재하지 않는 핀 {ref}.{pin}")
                continue
            want.add((ref, pin))
        roots = {}
        for k, s in enumerate(shapes):
            if s.net == net:
                roots.setdefault(find(k), []).append(s.tag)
        if len(roots) > 1:
            groups = " | ".join(",".join(sorted(v)) for v in roots.values())
            errors.append(f"OPEN NET {net}: {len(roots)}개 조각으로 분리됨 -> {groups}")
        elif len(roots) == 0:
            errors.append(f"NET {net}: 동박이 하나도 없음")

    # 배선이 없는데 네트에 속한 패드
    for net, members in D.NETS.items():
        for (ref, pin) in members:
            tag = f"{ref}.{pin}"
            touched = False
            for s in shapes:
                if s.tag == tag:
                    k = idx[id(s)]
                    for m, t in enumerate(shapes):
                        if m != k and t.net == net and find(m) == find(k):
                            touched = True
                            break
            if not touched:
                errors.append(f"UNROUTED PAD {tag} (net {net})")

    # ---------- 3. 보드 외곽 / NPTH ----------
    edges = outline_segments()
    for s in shapes:
        for (x1, y1, x2, y2) in edges:
            d = poly_dist(s.poly, [(x1, y1), (x2, y2)]) - s.r
            if d < D.DRC_MIN_EDGE_CLEARANCE - 1e-9:
                errors.append(f"EDGE CLEARANCE {d:.3f}mm : {s.tag}")
                break

    for h in D.HOLES:
        # 부품 풋프린트의 위치결정 핀 구멍(NPTH, ø0.7~0.9)은 제조사 랜드패턴 자체가
        # 패드와 가깝다. 그런 구멍은 dict 에 clr 를 따로 준다 (JLCPCB NPTH-동박 0.2mm).
        need = h.get("clr", D.DRC_MIN_EDGE_CLEARANCE)
        for s in shapes:
            d = poly_dist(s.poly, [(h["x"], h["y"])]) - s.r - h["d"] / 2.0
            if d < need - 1e-9:
                errors.append(
                    f"HOLE CLEARANCE {d:.3f}mm : hole({h['x']},{h['y']}"
                    f" ø{h['d']}) <-> {s.tag}")

    # 구멍끼리
    for i, h in enumerate(D.HOLES):
        for g in D.HOLES[i + 1:]:
            dd = math.hypot(h["x"] - g["x"], h["y"] - g["y"]) \
                 - h["d"] / 2 - g["d"] / 2
            if dd < 0.5:
                warnings.append(f"구멍 간격 {dd:.2f}mm: {h['tag']} / {g['tag']}")

    # ---------- 3b. 실크가 보드 밖으로 나가지 않는지 ----------
    import fab
    for side in ("top", "bottom"):
        for poly in fab.silk_items(side):
            for (px, py) in poly:
                if not (0.0 <= px <= D.BOARD_W and 0.0 <= py <= D.BOARD_H):
                    errors.append(
                        f"SILK OUT OF BOARD ({side}): ({px:.2f}, {py:.2f})")
                    break
            else:
                continue
            break

    # ---------- 3b2. 비아 <-> SMD 패드 (같은 네트라도 검사) ----------
    #   EAGLE/Fusion 의 Smd-Via 규칙은 네트가 같아도 적용된다. 실물에서도
    #   SMD 패드 옆에 비아가 붙어 있으면 납이 비아로 빨려 들어간다.
    for (net, vx, vy) in D.VIAS:
        for (ref, pin), p in D.PADS.items():
            if p["kind"] != "smd":
                continue
            dx = max(abs(vx - p["x"]) - p["w"] / 2.0, 0.0)
            dy = max(abs(vy - p["y"]) - p["h"] / 2.0, 0.0)
            gap = math.hypot(dx, dy) - D.VIA_DIA / 2.0
            if gap < D.DRC_MIN_CLEARANCE:
                errors.append(f"SMD-VIA {gap:.3f}mm < {D.DRC_MIN_CLEARANCE}mm : "
                              f"VIA[{net}]({vx},{vy}) <-> {ref}.{pin}")

    # ---------- 3c. 실크가 솔더마스크 개구부를 침범하지 않는지 ----------
    #   Fusion Electronics 의 Soldermask-Silkscreen DRC 와 같은 검사.
    #   마스크 개구부 = 패드 + MASK_EXPAND, 비아도 마스크를 열어 두므로 포함.
    masks = []      # (side, x0,y0,x1,y1) 축정렬 사각(원은 외접사각으로 근사)
    me = fab.MASK_EXPAND
    for (ref, pin), p in D.PADS.items():
        if p["kind"] == "tht":
            r = p["dia"] / 2.0 + me
            for sd in ("top", "bottom"):
                masks.append((sd, f"{ref}.{pin}",
                              p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r))
        else:
            masks.append(("top", f"{ref}.{pin}",
                          p["x"] - p["w"] / 2 - me, p["y"] - p["h"] / 2 - me,
                          p["x"] + p["w"] / 2 + me, p["y"] + p["h"] / 2 + me))
    if not fab.TENT_VIAS:          # 텐팅하면 비아에는 마스크 개구부가 없다
        for (net, x, y) in D.VIAS:
            r = D.VIA_DIA / 2.0 + me
            for sd in ("top", "bottom"):
                masks.append((sd, f"VIA[{net}]", x - r, y - r, x + r, y + r))

    # JLCPCB 는 실크와 패드 사이에 여유를 권장한다. 폭의 절반 + 0.10mm 로 본다.
    hw = fab.SILK_W / 2.0 + 0.10
    for side in ("top", "bottom"):
        cand = [m for m in masks if m[0] == side]
        for poly in fab.silk_items(side):
            for k in range(len(poly) - 1):
                (ax, ay), (bx, by) = poly[k], poly[k + 1]
                sx0, sx1 = min(ax, bx) - hw, max(ax, bx) + hw
                sy0, sy1 = min(ay, by) - hw, max(ay, by) + hw
                for (_, tag, mx0, my0, mx1, my1) in cand:
                    if sx1 > mx0 and mx1 > sx0 and sy1 > my0 and my1 > sy0:
                        errors.append(
                            f"SILK OVER MASK ({side}): {tag} <-> "
                            f"({ax:.2f},{ay:.2f})-({bx:.2f},{by:.2f})")

    # ---------- 4. 최소치 ----------
    for (net, layer, w, pts) in D.TRACES:
        if w < D.DRC_MIN_TRACE:
            errors.append(f"선폭 {w} < {D.DRC_MIN_TRACE} (net {net})")
    for (ref, pin), p in D.PADS.items():
        if p["kind"] == "tht":
            if p["drill"] < D.DRC_MIN_DRILL:
                errors.append(f"드릴 {p['drill']} 너무 작음: {ref}.{pin}")
            ann = (p["dia"] - p["drill"]) / 2.0
            if ann < D.DRC_MIN_ANNULAR:
                errors.append(f"애뉼러링 {ann:.3f} < {D.DRC_MIN_ANNULAR}: "
                              f"{ref}.{pin}")
    ann = (D.VIA_DIA - D.VIA_DRILL) / 2.0
    if ann < D.DRC_MIN_ANNULAR:
        errors.append(f"비아 애뉼러링 {ann:.3f} 부족")

    if verbose:
        print(f"[DRC] 동박 형상 {n}개, 네트 {len(D.NETS)}개")
        print(f"[DRC] 최소 클리어런스 {worst[0]:.3f}mm  ({worst[1]})")
        for w_ in warnings:
            print("  WARN :", w_)
        for e in errors:
            print("  ERROR:", e)
        print(f"[DRC] {'통과' if not errors else str(len(errors)) + '건 실패'}")
    return errors, warnings, worst


if __name__ == "__main__":
    import sys
    errs, _, _ = run()
    sys.exit(1 if errs else 0)
