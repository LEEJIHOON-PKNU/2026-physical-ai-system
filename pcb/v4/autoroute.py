"""Grid autorouter for design.py (2 layers, orthogonal moves, vias).

    python3 autoroute.py          -> writes routes.py (TRACES, VIAS)

Obstacles are rasterised already inflated by (trace_w/2 + clearance), so every
grid cell the search may enter is a legal trace centre.  drc.py is still the
authority: run build.py afterwards.
"""
from __future__ import annotations

import heapq
import math
import sys
import time

import numpy as np

import design as D

G = 0.1                       # grid pitch, mm
CLR = 0.23                    # routing clearance (DRC is 0.20)
EDGE = 0.35                   # copper to board edge
VIA_R = D.VIA_DIA / 2.0
VIA_COST = 60                 # in grid steps
NX = int(round(D.BOARD_W / G)) + 1
NY = int(round(D.BOARD_H / G)) + 1
L_TOP, L_BOT = 0, 1

# 짧고 꽉 막힌 네트부터, 긴 버스와 GND 는 마지막에
ORDER = ["SW", "FB", "CC1", "CC2", "PROG", "CHRG", "STDBY", "LED_C", "LED_S", "LED_P", "VBAT+", "VBAT_PTC",
         "VBAT_F", "GATE", "VBUS", "VSYS", "5V0", "VUSB", "SENSE", "3V3", "E_D1", "E_D2", "E_D3", "E_D4",
         "RTX", "RRX", "ROUT", "GND"]


def width_of(net):
    return D.NET_WIDTH.get(net, D.W_SIG)


# ------------------------------------------------------------------ raster helpers
def _ij(x, y):
    return int(round(x / G)), int(round(y / G))


def fill_rect(mask, cx, cy, w, h, r):
    """Mark cells whose centre is within r of the axis-aligned rect (rounded-rect)."""
    x0, x1 = max(0, int(math.floor((cx - w / 2 - r) / G))), min(NX - 1, int(math.ceil((cx + w / 2 + r) / G)))
    y0, y1 = max(0, int(math.floor((cy - h / 2 - r) / G))), min(NY - 1, int(math.ceil((cy + h / 2 + r) / G)))
    if x1 < x0 or y1 < y0:
        return
    xs = np.arange(x0, x1 + 1) * G
    ys = np.arange(y0, y1 + 1) * G
    dx = np.maximum(np.abs(xs - cx) - w / 2, 0.0)
    dy = np.maximum(np.abs(ys - cy) - h / 2, 0.0)
    d2 = dx[None, :] ** 2 + dy[:, None] ** 2
    mask[y0:y1 + 1, x0:x1 + 1] |= d2 <= r * r + 1e-9


def fill_disc(mask, cx, cy, r):
    fill_rect(mask, cx, cy, 0.0, 0.0, r)


def fill_capsule(mask, x1, y1, x2, y2, r):
    """Cells within r of the segment (x1,y1)-(x2,y2)."""
    x0, xe = max(0, int(math.floor((min(x1, x2) - r) / G))), min(NX - 1, int(math.ceil((max(x1, x2) + r) / G)))
    y0, ye = max(0, int(math.floor((min(y1, y2) - r) / G))), min(NY - 1, int(math.ceil((max(y1, y2) + r) / G)))
    if xe < x0 or ye < y0:
        return
    xs = np.arange(x0, xe + 1) * G
    ys = np.arange(y0, ye + 1) * G
    X, Y = np.meshgrid(xs, ys)
    vx, vy = x2 - x1, y2 - y1
    L2 = vx * vx + vy * vy
    if L2 < 1e-12:
        t = np.zeros_like(X)
    else:
        t = np.clip(((X - x1) * vx + (Y - y1) * vy) / L2, 0.0, 1.0)
    d2 = (X - (x1 + t * vx)) ** 2 + (Y - (y1 + t * vy)) ** 2
    mask[y0:ye + 1, x0:xe + 1] |= d2 <= r * r + 1e-9


# ------------------------------------------------------------------ copper model
class Copper:
    """Everything conductive: pads, routed traces, vias (per net)."""
    def __init__(self):
        self.traces = []   # (net, layer_idx, w, (x1,y1), (x2,y2))   routed by this program
        self.pre = []      # (net, layer_idx, w, (x1,y1), (x2,y2), pin_key)   hand-drawn stubs (PRE_TRACES)
        self.vias = []     # (net, x, y)

    def obstacles(self, net, w):
        """blocked[2][NY,NX] for routing `net` with trace width w; via_ok[NY,NX]."""
        blocked = [np.zeros((NY, NX), dtype=bool), np.zeros((NY, NX), dtype=bool)]
        via_ok = np.ones((NY, NX), dtype=bool)
        r = w / 2.0 + CLR
        rv = VIA_R + CLR
        # board edge
        e = EDGE + w / 2.0
        for m in blocked:
            m[:, :int(math.ceil(e / G))] = True
            m[:, NX - int(math.ceil(e / G)):] = True
            m[:int(math.ceil(e / G)), :] = True
            m[NY - int(math.ceil(e / G)):, :] = True
            # corners (radius D.BOARD_CORNER_R): block outside the rounded corner
            R = D.BOARD_CORNER_R
            for (cx, cy) in ((R, R), (D.BOARD_W - R, R), (R, D.BOARD_H - R), (D.BOARD_W - R, D.BOARD_H - R)):
                xs = np.arange(int(math.floor((cx - R) / G)), int(math.ceil((cx + R) / G)) + 1)
                ys = np.arange(int(math.floor((cy - R) / G)), int(math.ceil((cy + R) / G)) + 1)
                xs = xs[(xs >= 0) & (xs < NX)]; ys = ys[(ys >= 0) & (ys < NY)]
                X, Y = np.meshgrid(xs * G, ys * G)
                # cells in the corner square but farther than R-e from the corner centre, on the outer side
                outer = ((X - cx) * (1 if cx < D.BOARD_W / 2 else -1) < 0) & ((Y - cy) * (1 if cy < D.BOARD_H / 2 else -1) < 0)
                bad = outer & ((X - cx) ** 2 + (Y - cy) ** 2 > (R - e) ** 2)
                sub = m[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
                sub |= bad
        ev = EDGE + VIA_R
        k = int(math.ceil(ev / G))
        via_ok[:, :k] = False; via_ok[:, NX - k:] = False; via_ok[:k, :] = False; via_ok[NY - k:, :] = False
        # NPTH holes
        for h in D.HOLES:
            hc = max(h.get("clr", EDGE), 0.2) + 0.05
            for m in blocked:
                fill_disc(m, h["x"], h["y"], h["d"] / 2.0 + hc + w / 2.0)
            tmp = np.zeros((NY, NX), dtype=bool); fill_disc(tmp, h["x"], h["y"], h["d"] / 2.0 + hc + VIA_R); via_ok &= ~tmp
        # pads
        for (ref, pin), p in D.PADS.items():
            same = (p["net"] == net) and p["net"] is not None
            if p["kind"] == "tht":
                if not same:
                    for m in blocked:
                        if p["shape"] == "square":
                            fill_rect(m, p["x"], p["y"], p["dia"], p["dia"], r)
                        else:
                            fill_disc(m, p["x"], p["y"], p["dia"] / 2.0 + r)
                # vias never inside / next to any THT pad
                tmp = np.zeros((NY, NX), dtype=bool); fill_disc(tmp, p["x"], p["y"], p["dia"] / 2.0 + rv); via_ok &= ~tmp
            else:
                if not same:
                    fill_rect(blocked[L_TOP], p["x"], p["y"], p["w"], p["h"], r)
                # Smd-Via rule: no via near any SMD pad, same net included
                tmp = np.zeros((NY, NX), dtype=bool); fill_rect(tmp, p["x"], p["y"], p["w"], p["h"], rv); via_ok &= ~tmp
        # routed copper of other nets (+ hand-drawn stubs)
        for (n2, li, w2, a, b) in self.traces + [t[:5] for t in self.pre]:
            if n2 == net:
                continue
            fill_capsule(blocked[li], a[0], a[1], b[0], b[1], w2 / 2.0 + r)
            tmp = np.zeros((NY, NX), dtype=bool); fill_capsule(tmp, a[0], a[1], b[0], b[1], w2 / 2.0 + rv); via_ok &= ~tmp
        for (n2, x, y) in self.vias:
            if n2 == net:
                # same-net vias: no new via on top of them, but traces may touch
                tmp = np.zeros((NY, NX), dtype=bool); fill_disc(tmp, x, y, VIA_R + rv); via_ok &= ~tmp
                continue
            for m in blocked:
                fill_disc(m, x, y, VIA_R + r)
            tmp = np.zeros((NY, NX), dtype=bool); fill_disc(tmp, x, y, VIA_R + rv); via_ok &= ~tmp
        return blocked, via_ok

    def net_mask(self, net, w, only_pads=None):
        """Cells that are already this net's copper (targets), per layer.

        only_pads: list of pad dicts to include (the already-connected pins);
        the pin being routed must not be a target of itself."""
        tgt = [np.zeros((NY, NX), dtype=bool), np.zeros((NY, NX), dtype=bool)]
        for (ref, pin), p in D.PADS.items():
            if p["net"] != net:
                continue
            if only_pads is not None and not any(p is q for q in only_pads):
                continue
            if p["kind"] == "tht":
                for m in tgt:
                    fill_disc(m, p["x"], p["y"], max(p["dia"] / 2.0 - w / 2.0, 0.05))
            else:
                fill_rect(tgt[L_TOP], p["x"], p["y"], max(p["w"] - w, 0.1), max(p["h"] - w, 0.1), 0.0)
        for (n2, li, w2, a, b) in self.traces:
            if n2 == net:
                fill_capsule(tgt[li], a[0], a[1], b[0], b[1], 0.05)
        for (n2, li, w2, a, b, key) in self.pre:
            if n2 == net and (only_pads is None or any(D.PADS[key] is q for q in only_pads)):
                fill_capsule(tgt[li], a[0], a[1], b[0], b[1], 0.05)
        for (n2, x, y) in self.vias:
            if n2 == net:
                for m in tgt:
                    fill_disc(m, x, y, 0.05)
        return tgt


def pad_seed(p, w, copper=None, net=None):
    """Cells inside a pad from which a trace may start (keeps the trace inside the pad).
    If the pad has a hand-drawn stub (PRE_TRACES), the stub copper is the seed instead."""
    m = [np.zeros((NY, NX), dtype=bool), np.zeros((NY, NX), dtype=bool)]
    if copper is not None:
        stub = [t for t in copper.pre if t[0] == net and D.PADS[t[5]] is p]
        if stub:
            for (n2, li, w2, a, b, key) in stub:
                fill_capsule(m[li], a[0], a[1], b[0], b[1], 0.05)
            return m
    if p["kind"] == "tht":
        for mm in m:
            fill_disc(mm, p["x"], p["y"], max(p["dia"] / 2.0 - w / 2.0, 0.05))
    else:
        fill_rect(m[L_TOP], p["x"], p["y"], max(p["w"] - w, 0.1), max(p["h"] - w, 0.1), 0.0)
    return m


# ------------------------------------------------------------------ search
def dijkstra(blocked, via_ok, seeds, targets, bbox):
    """Multi-source multi-target shortest path on 2 layers; returns list of (layer, i, j)."""
    x0, y0, x1, y1 = bbox
    W, H = x1 - x0 + 1, y1 - y0 + 1
    N = W * H
    INF = 1e18
    dist = np.full(2 * N, INF, dtype=np.float64)
    parent = np.full(2 * N, -1, dtype=np.int64)
    blk = [blocked[0][y0:y1 + 1, x0:x1 + 1].ravel(), blocked[1][y0:y1 + 1, x0:x1 + 1].ravel()]
    vok = via_ok[y0:y1 + 1, x0:x1 + 1].ravel()
    tg = [targets[0][y0:y1 + 1, x0:x1 + 1].ravel(), targets[1][y0:y1 + 1, x0:x1 + 1].ravel()]
    heap = []
    for li in (0, 1):
        sd = seeds[li][y0:y1 + 1, x0:x1 + 1].ravel()
        for k in np.flatnonzero(sd & ~blk[li]):
            idx = li * N + k
            dist[idx] = 0.0
            heapq.heappush(heap, (0.0, idx))
    if not heap:
        return None
    while heap:
        d, idx = heapq.heappop(heap)
        if d > dist[idx]:
            continue
        li, k = divmod(idx, N)
        if tg[li][k]:
            # reconstruct
            path = []
            cur = idx
            while cur != -1:
                l2, k2 = divmod(cur, N)
                path.append((l2, x0 + k2 % W, y0 + k2 // W))
                cur = parent[cur]
            return path[::-1]
        x, y = k % W, k // W
        # orthogonal moves
        if x > 0:
            nk = k - 1
            if not blk[li][nk] and d + 1 < dist[li * N + nk]:
                dist[li * N + nk] = d + 1; parent[li * N + nk] = idx; heapq.heappush(heap, (d + 1, li * N + nk))
        if x < W - 1:
            nk = k + 1
            if not blk[li][nk] and d + 1 < dist[li * N + nk]:
                dist[li * N + nk] = d + 1; parent[li * N + nk] = idx; heapq.heappush(heap, (d + 1, li * N + nk))
        if y > 0:
            nk = k - W
            if not blk[li][nk] and d + 1 < dist[li * N + nk]:
                dist[li * N + nk] = d + 1; parent[li * N + nk] = idx; heapq.heappush(heap, (d + 1, li * N + nk))
        if y < H - 1:
            nk = k + W
            if not blk[li][nk] and d + 1 < dist[li * N + nk]:
                dist[li * N + nk] = d + 1; parent[li * N + nk] = idx; heapq.heappush(heap, (d + 1, li * N + nk))
        # via
        ol = 1 - li
        if vok[k] and not blk[ol][k]:
            nidx = ol * N + k
            if d + VIA_COST < dist[nidx]:
                dist[nidx] = d + VIA_COST; parent[nidx] = idx; heapq.heappush(heap, (d + VIA_COST, nidx))
    return None


def path_to_geometry(path, net, w, copper):
    """Append polylines/vias of a grid path to copper."""
    segs = []
    cur_layer = path[0][0]
    pts = [(round(path[0][1] * G, 2), round(path[0][2] * G, 2))]
    for (li, i, j) in path[1:]:
        pt = (round(i * G, 2), round(j * G, 2))
        if li != cur_layer:
            if len(pts) >= 2:
                segs.append((cur_layer, pts))
            copper.vias.append((net, pt[0], pt[1]))
            cur_layer = li
            pts = [pt]
        else:
            pts.append(pt)
    if len(pts) >= 2:
        segs.append((cur_layer, pts))
    for (li, pl) in segs:
        # merge collinear
        merged = [pl[0]]
        for p in pl[1:]:
            if len(merged) >= 2:
                (ax, ay), (bx, by) = merged[-2], merged[-1]
                if (bx - ax) * (p[1] - by) - (by - ay) * (p[0] - bx) == 0 and ((p[0] - bx) * (bx - ax) + (p[1] - by) * (by - ay)) >= 0:
                    merged[-1] = p
                    continue
            merged.append(p)
        for a, b in zip(merged[:-1], merged[1:]):
            copper.traces.append((net, li, w, a, b))


def _pre_done(net, pin):
    """손배선 스텁(PRE_TRACES)이 이 패드에서 시작/끝나는가."""
    for (n2, li, w2, pts) in getattr(D, "PRE_TRACES", []):
        if n2 != net:
            continue
        for (x, y) in (pts[0], pts[-1]):
            if abs(x - pin["x"]) <= pin["w"] / 2 and abs(y - pin["y"]) <= pin["h"] / 2:
                return True
    return False


def route_net(net, copper, log):
    w = width_of(net)
    pins = [D.PADS[(r, p)] for (r, p) in D.NETS[net]]
    pre = [p for p in pins if _pre_done(net, p)]
    rest = [p for p in pins if not _pre_done(net, p)]
    # pins joined to each other by one hand-drawn stub are already connected
    def stub_mates(p):
        out = []
        for (n2, li, w2, a, b, key) in copper.pre:
            if n2 != net:
                continue
            pts = (a, b)
            touch = [q for q in pins if any(abs(x - q["x"]) <= q["w"] / 2 and abs(y - q["y"]) <= q["h"] / 2 for (x, y) in pts)]
            if any(q is p for q in touch):
                out += [q for q in touch if q is not p]
        return out
    # start from one pre-stubbed pin (its stub is reachable copper) or the first pin; every other
    # pin -- stubbed or not -- is then routed to the copper already connected to `done`.
    if pre:
        done = [pre[0]] + stub_mates(pre[0])
        todo = [p for p in pre[1:] + rest if not any(p is q for q in done)]
    else:
        done = [pins[0]]
        todo = pins[1:]
    if not todo:
        return
    while todo:
        blocked, via_ok = copper.obstacles(net, w)
        targets = copper.net_mask(net, w, only_pads=done)
        # nearest pending pin (by distance to any routed pin)
        todo.sort(key=lambda p: min(math.hypot(p["x"] - q["x"], p["y"] - q["y"]) for q in done))
        p = todo.pop(0)
        seeds = pad_seed(p, w, copper, net)
        # bbox: around the pin and the net's existing copper, generous
        ys, xs = np.nonzero(targets[0] | targets[1])
        bx0, bx1 = min(xs.min(), _ij(p["x"], p["y"])[0]), max(xs.max(), _ij(p["x"], p["y"])[0])
        by0, by1 = min(ys.min(), _ij(p["x"], p["y"])[1]), max(ys.max(), _ij(p["x"], p["y"])[1])
        pad_cells = int(round(14.0 / G))
        bbox = (max(0, bx0 - pad_cells), max(0, by0 - 300), min(NX - 1, bx1 + pad_cells), min(NY - 1, by1 + 300))
        t0 = time.time()
        path = dijkstra(blocked, via_ok, seeds, targets, bbox)
        if path is None:
            log.append(f"FAILED {net}: pin {p['x']},{p['y']}")
            print(f"  !! {net}: no route to ({p['x']}, {p['y']})")
            done.append(p)
            continue
        nv = sum(1 for a, b in zip(path[:-1], path[1:]) if a[0] != b[0])
        path_to_geometry(path, net, w, copper)
        done.append(p)
        for q in stub_mates(p):
            if not any(q is r for r in done):
                done.append(q)
                todo = [t for t in todo if t is not q]
        print(f"  {net:6s} -> ({p['x']:6.2f},{p['y']:6.2f}) len {len(path) * G:6.1f} mm vias {nv} ({time.time() - t0:.1f}s)")


def main():
    copper = Copper()
    log = []
    layer_idx = {D.TOP: L_TOP, D.BOT: L_BOT}
    for (net, layer, w, pts) in getattr(D, "PRE_TRACES", []):
        key = None
        for (ref, pin) in D.NETS[net]:
            q = D.PADS[(ref, pin)]
            for (x, y) in (pts[0], pts[-1]):
                if abs(x - q["x"]) <= q["w"] / 2 and abs(y - q["y"]) <= q["h"] / 2:
                    key = (ref, pin)
        assert key is not None, f"PRE_TRACE of {net} does not start/end on a pad"
        for a, b in zip(pts[:-1], pts[1:]):
            copper.pre.append((net, layer_idx[layer], w, a, b, key))
    nets = [n for n in ORDER if n in D.NETS] + [n for n in D.NETS if n not in ORDER]
    t0 = time.time()
    for net in nets:
        print(f"[route] {net} ({len(D.NETS[net])} pins, w {width_of(net)})")
        route_net(net, copper, log)
    # write routes
    lines = ["# generated by autoroute.py -- do not edit; re-run the router",
             "TOP, BOT = 1, 16", "TRACES = ["]
    layer_name = {0: "TOP", 1: "BOT"}
    for (net, li, w, a, b) in [t[:5] for t in copper.pre] + copper.traces:
        lines.append(f"    ({net!r}, {layer_name[li]}, {w}, [({a[0]}, {a[1]}), ({b[0]}, {b[1]})]),")
    lines.append("]")
    lines.append("VIAS = [")
    for (net, x, y) in copper.vias:
        lines.append(f"    ({net!r}, {x}, {y}),")
    lines.append("]")
    open("routes.py", "w").write("\n".join(lines) + "\n")
    print(f"\n[route] {len(copper.traces)} segments, {len(copper.vias)} vias, {time.time() - t0:.0f}s")
    for l in log:
        print(l)
    return 1 if log else 0


if __name__ == "__main__":
    sys.exit(main())
