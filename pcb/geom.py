"""볼록도형 거리 계산 유틸.

모든 동박 형상을 "볼록다각형 + 반경 오프셋" 으로 표현한다.
    원      -> 꼭짓점 1개 + r
    캡슐    -> 꼭짓점 2개 + r  (선폭 있는 트레이스)
    사각패드 -> 꼭짓점 4개 + 0
따라서 두 형상 사이 거리 = poly_dist(A,B) - rA - rB.
"""
import math


def _seg_seg_dist(p, q, r, s):
    """선분 pq 와 rs 사이 최단거리."""
    px, py = p; qx, qy = q; rx, ry = r; sx, sy = s
    ux, uy = qx - px, qy - py
    vx, vy = sx - rx, sy - ry
    wx, wy = px - rx, py - ry
    a = ux * ux + uy * uy
    b = ux * vx + uy * vy
    c = vx * vx + vy * vy
    d = ux * wx + uy * wy
    e = vx * wx + vy * wy
    den = a * c - b * b
    if den > 1e-12:
        sc = (b * e - c * d) / den
        tc = (a * e - b * d) / den
        sc = min(1.0, max(0.0, sc))
        tc = min(1.0, max(0.0, tc))
    else:
        sc = 0.0
        tc = (e / c) if c > 1e-12 else 0.0
        tc = min(1.0, max(0.0, tc))
    # 클램프 후 재투영 (정확도)
    for _ in range(2):
        if a > 1e-12:
            sc = min(1.0, max(0.0, (b * tc - d) / a))
        if c > 1e-12:
            tc = min(1.0, max(0.0, (b * sc + e) / c))
    dx = (px + sc * ux) - (rx + tc * vx)
    dy = (py + sc * uy) - (ry + tc * vy)
    return math.hypot(dx, dy)


def _edges(poly):
    n = len(poly)
    if n == 1:
        return [(poly[0], poly[0])]
    if n == 2:
        return [(poly[0], poly[1])]
    return [(poly[i], poly[(i + 1) % n]) for i in range(n)]


def _point_in_poly(pt, poly):
    if len(poly) < 3:
        return False
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xi:
                inside = not inside
    return inside


def poly_dist(A, B):
    """볼록다각형(또는 점/선분) A,B 사이 거리. 겹치면 0."""
    for p in A:
        if _point_in_poly(p, B):
            return 0.0
    for p in B:
        if _point_in_poly(p, A):
            return 0.0
    best = float("inf")
    for (a1, a2) in _edges(A):
        for (b1, b2) in _edges(B):
            d = _seg_seg_dist(a1, a2, b1, b2)
            if d < best:
                best = d
                if best == 0.0:
                    return 0.0
    return best


class Shape:
    """poly + r 형태의 동박 형상."""
    __slots__ = ("poly", "r", "layers", "net", "tag", "bbox")

    def __init__(self, poly, r, layers, net, tag):
        self.poly = poly
        self.r = r
        self.layers = frozenset(layers)
        self.net = net
        self.tag = tag
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        self.bbox = (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)

    def dist(self, other):
        return poly_dist(self.poly, other.poly) - self.r - other.r

    def bbox_gap(self, other):
        ax1, ay1, ax2, ay2 = self.bbox
        bx1, by1, bx2, by2 = other.bbox
        dx = max(bx1 - ax2, ax1 - bx2, 0.0)
        dy = max(by1 - ay2, ay1 - by2, 0.0)
        return math.hypot(dx, dy)


def circle(x, y, r, layers, net=None, tag=""):
    return Shape([(x, y)], r, layers, net, tag)


def capsule(x1, y1, x2, y2, width, layers, net=None, tag=""):
    return Shape([(x1, y1), (x2, y2)], width / 2.0, layers, net, tag)


def rect(cx, cy, w, h, layers, net=None, tag=""):
    hw, hh = w / 2.0, h / 2.0
    poly = [(cx - hw, cy - hh), (cx + hw, cy - hh),
            (cx + hw, cy + hh), (cx - hw, cy + hh)]
    return Shape(poly, 0.0, layers, net, tag)
