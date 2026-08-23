#!/usr/bin/env python3
"""LCSC/EasyEDA 풋프린트 + 심볼 핀이름 가져오기 (JLCPCB PCBA 방향 규약 일치용).

    python3 easyeda_fp.py C84817 [C...]        # 요약 출력
    python3 easyeda_fp.py --json fp.json C...  # 원본 JSON 저장(캐시)
    python3 easyeda_fp.py --py C...            # design.py 에 붙여넣을 FOOTPRINTS 항목 출력

JLCPCB 는 자체(LCSC/EasyEDA) 풋프린트의 원점·0° 방향을 기준으로 부품을 올린다.
여기서 받은 패드 좌표를 그대로 쓰면 CPL 회전값 보정이 필요 없다.
단위: EasyEDA 1 unit = 10 mil = 0.254 mm, Y 아래 방향 -> 여기서는 Y 위 방향으로 뒤집는다.
"""
import json
import math
import os
import sys
import time
import urllib.request

U = 0.254
API = "https://easyeda.com/api/products/{}/components?version=6.4.19.5"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")


def fetch(code):
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, f"{code}.json")
    if os.path.exists(f):
        return json.load(open(f))
    # urllib 은 CloudFront 에서 403 을 받는다. curl 은 통과하므로 curl 을 쓴다.
    import subprocess
    raw = subprocess.run(["curl", "-s", "-m", "40", API.format(code)], capture_output=True, text=True).stdout
    d = json.loads(raw)
    json.dump(d, open(f, "w"))
    time.sleep(2.5)
    return d


def parse_symbol_pins(res):
    """심볼의 핀 번호 -> 이름."""
    pins = {}
    for s in res.get("dataStr", {}).get("shape", []):
        if not s.startswith("P~"):
            continue
        parts = s.split("^^")
        head = parts[0].split("~")          # P~show~elec~num~x~y~rot~id~locked
        num = head[3] if len(head) > 3 else "?"
        name = "?"
        for seg in parts:
            if seg.startswith("T~") or "~name~" in seg:
                pass
        # 이름 세그먼트: parts[3] = "T~..." ? EasyEDA: 4th segment holds pin name text
        try:
            nameseg = parts[3].split("~")      # "1~x~y~rot~NAME~anchor~..."
            name = nameseg[4] if len(nameseg) > 4 else "?"
        except Exception:
            pass
        pins[num] = name
    return pins


def parse_package(res):
    pk = res.get("packageDetail", {})
    ds = pk.get("dataStr", {})
    head = ds.get("head", {})
    ox, oy = float(head.get("x", 0)), float(head.get("y", 0))
    name = head.get("c_para", {}).get("package", pk.get("title", "?"))
    pads_tht, pads_smd, silk, holes = [], [], [], []
    xs, ys = [], []

    def cv(x, y):
        return round((float(x) - ox) * U, 4), round(-(float(y) - oy) * U, 4)

    for s in ds.get("shape", []):
        f = s.split("~")
        kind = f[0]
        if kind == "PAD":
            shape, cx, cy, w, h, layer, net, num, hole_r = f[1], f[2], f[3], f[4], f[5], f[6], f[7], f[8], f[9]
            pts = f[10]
            rot = float(f[11] or 0) if len(f) > 11 and f[11] not in ("", None) else 0.0
            hole_len = float(f[13]) if len(f) > 13 and f[13] not in ("", None) else 0.0
            x, y = cv(cx, cy)
            w_mm, h_mm = float(w) * U, float(h) * U
            hr = float(hole_r or 0) * U
            if layer == "11" or hr > 0:
                drill = round(2 * hr, 3)
                if hole_len > 0:
                    drill = (drill, round(hole_len * U, 3))
                dia = round(max(w_mm, h_mm), 3)
                shp = "square" if shape == "RECT" else "round"
                pads_tht.append(dict(name=num, x=x, y=y, drill=drill, w=round(w_mm, 3), h=round(h_mm, 3), shape=shp, rot=rot, easyeda_shape=shape))
            else:
                if abs(rot % 180) == 90:
                    w_mm, h_mm = h_mm, w_mm
                pads_smd.append(dict(name=num, x=x, y=y, w=round(w_mm, 3), h=round(h_mm, 3), shape=shape, rot=rot, layer=layer))
            xs += [x - w_mm / 2, x + w_mm / 2]; ys += [y - h_mm / 2, y + h_mm / 2]
        elif kind == "TRACK":
            width, layer, net, pts = f[1], f[2], f[3], f[4]
            if layer not in ("3", "13", "99", "101"):
                continue
            nums = [float(v) for v in pts.replace(",", " ").split()]
            pl = [cv(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
            for a, b in zip(pl[:-1], pl[1:]):
                silk.append(("line", a[0], a[1], b[0], b[1], layer))
            for p in pl:
                xs.append(p[0]); ys.append(p[1])
        elif kind == "CIRCLE":
            cx, cy, r, width, layer = f[1], f[2], f[3], f[4], f[5]
            if layer not in ("3", "13", "99", "101"):
                continue
            x, y = cv(cx, cy)
            silk.append(("circle", x, y, round(float(r) * U, 3), layer))
        elif kind == "ARC":
            width, layer, net, path = f[1], f[2], f[3], f[4]
            if layer not in ("3", "13", "99", "101"):
                continue
            silk.append(("arc_svg", path, layer))
        elif kind == "RECT":
            x0, y0, w, h, layer = f[1], f[2], f[3], f[4], f[5]
            if layer not in ("3", "13", "99", "101"):
                continue
            a = cv(x0, y0); b = cv(float(x0) + float(w), float(y0) + float(h))
            silk += [("line", a[0], a[1], b[0], a[1], layer), ("line", b[0], a[1], b[0], b[1], layer),
                     ("line", b[0], b[1], a[0], b[1], layer), ("line", a[0], b[1], a[0], a[1], layer)]
        elif kind == "HOLE":
            cx, cy, r = f[1], f[2], f[3]
            x, y = cv(cx, cy)
            holes.append(dict(x=x, y=y, d=round(2 * float(r) * U, 3)))
    bbox = (round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)) if xs else None
    return dict(package=name, origin=(ox, oy), pads_tht=pads_tht, pads_smd=pads_smd, silk=silk, holes=holes, bbox=bbox)


def summarize(code):
    d = fetch(code)
    res = d.get("result") or {}
    if not res:
        print(f"{code}: NOT FOUND"); return None
    pk = parse_package(res)
    pins = parse_symbol_pins(res)
    title = res.get("title")
    print(f"\n=== {code}  {title}   package={pk['package']}  bbox={pk['bbox']}")
    print(f"    symbol pins: {pins}")
    for p in pk["pads_tht"]:
        print(f"    THT {p['name']:>4}  ({p['x']:7.3f},{p['y']:7.3f})  drill {p['drill']}  pad {p['w']}x{p['h']} {p['shape']} rot{p['rot']}")
    for p in pk["pads_smd"]:
        print(f"    SMD {p['name']:>4}  ({p['x']:7.3f},{p['y']:7.3f})  {p['w']}x{p['h']} {p['shape']} rot{p['rot']} L{p['layer']}")
    for h in pk["holes"]:
        print(f"    HOLE ({h['x']},{h['y']}) d{h['d']}")
    nl = sum(1 for s in pk["silk"] if s[0] == "line")
    print(f"    silk: {nl} lines, {sum(1 for s in pk['silk'] if s[0]=='circle')} circles, {sum(1 for s in pk['silk'] if s[0]=='arc_svg')} arcs")
    return dict(code=code, title=title, pins=pins, **pk)


if __name__ == "__main__":
    args = sys.argv[1:]
    out = None
    if args and args[0] == "--json":
        out = args[1]; args = args[2:]
    res = {}
    for c in args:
        try:
            res[c] = summarize(c)
        except Exception as e:
            print(f"{c}: ERROR {e}")
    if out:
        json.dump(res, open(out, "w"), indent=1, ensure_ascii=False)
