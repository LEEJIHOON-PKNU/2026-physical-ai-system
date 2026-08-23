#!/usr/bin/env python3
"""EasyEDA 캐시(JSON) -> design.py 용 FOOTPRINTS 파이썬 소스.

    python3 fp_export.py C2765186:USBC-16P C431540:SW-MSK12C02 ... > ../v4/fp_lcsc.py

각 인자는 LCSC코드:풋프린트이름. 패드 좌표는 EasyEDA 원점 기준(Y 위), 단위 mm.
 - SMD 패드: (name, x, y, w, h) 직사각형. ELLIPSE(원형) 패드는 외접 사각형으로 둔다(정확한 원은 fab 이 미지원).
 - THT 패드: (name, x, y, drill, dia, shape)
 - 실크: TopSilk(3) 레이어의 선/원만. 부품 외곽이 없는 경우 bbox 사각형을 courtyard 로만 둔다.
 - 실크가 패드 마스크와 겹치면 drc 가 잡으므로, 겹치는 선은 design.py 쪽에서 빼거나 여기서 자동 제거(--strip-silk).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from easyeda_fp import parse_package, parse_symbol_pins  # noqa: E402

CACHE = os.path.join(HERE, "cache")


def f(v):
    return f"{v:.3f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def export(code, name, strip_silk=True):
    d = json.load(open(os.path.join(CACHE, f"{code}.json")))
    res = d["result"]
    pk = parse_package(res)
    pins = parse_symbol_pins(res)
    title = res.get("title")
    out = [f'# {code}  {title}  (EasyEDA package "{pk["package"]}")']
    if pins:
        out.append(f"#   symbol pins: {pins}")
    out.append(f'FOOTPRINTS["{name}"] = dict(')
    # THT
    tht = []
    for p in pk["pads_tht"]:
        if isinstance(p["drill"], tuple):          # 슬롯 -> 원형 구멍(길이 + 0.1)으로 근사 (fab 이 슬롯 미지원)
            drill = round(p["drill"][1] + 0.1, 2)
        else:
            drill = p["drill"]
        dia = max(p["w"], p["h"])
        if dia < drill + 0.3:                       # 애뉼러링 최소 0.15 확보
            dia = round(drill + 0.3, 2)
        shape = "square" if p["shape"] == "square" else "round"
        tht.append(f'        ("{p["name"]}", {f(p["x"])}, {f(p["y"])}, {f(drill)}, {f(dia)}, "{shape}"),')
    out.append("    pads_tht=[" + ("\n" + "\n".join(tht) + "\n    ]," if tht else "],"))
    smd = []
    for p in pk["pads_smd"]:
        smd.append(f'        ("{p["name"]}", {f(p["x"])}, {f(p["y"])}, {f(p["w"])}, {f(p["h"])}),')
    out.append("    pads_smd=[" + ("\n" + "\n".join(smd) + "\n    ]," if smd else "],"))
    # 실크: TopSilk(3) 만. 패드 마스크(패드+0.05) 에서 0.25mm 이내로 지나는 선은 버린다.
    masks = []
    for p in pk["pads_tht"]:
        r = max(p["w"], p["h"]) / 2 + 0.05 + 0.25
        masks.append((p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r))
    for p in pk["pads_smd"]:
        masks.append((p["x"] - p["w"] / 2 - 0.3, p["y"] - p["h"] / 2 - 0.3, p["x"] + p["w"] / 2 + 0.3, p["y"] + p["h"] / 2 + 0.3))

    def hits(x1, y1, x2, y2):
        for (mx0, my0, mx1, my1) in masks:
            # 선분 bbox 와 마스크 bbox 교차(보수적)
            if max(x1, x2) >= mx0 and min(x1, x2) <= mx1 and max(y1, y2) >= my0 and min(y1, y2) <= my1:
                return True
        return False

    silk = []
    dropped = 0
    for s in pk["silk"]:
        if s[0] == "line" and s[5] == "3":
            if strip_silk and hits(s[1], s[2], s[3], s[4]):
                dropped += 1
                continue
            silk.append(f'        ("line", {f(s[1])}, {f(s[2])}, {f(s[3])}, {f(s[4])}),')
        elif s[0] == "circle" and s[4] == "3":
            if strip_silk and hits(s[1] - s[3], s[2] - s[3], s[1] + s[3], s[2] + s[3]):
                dropped += 1
                continue
            silk.append(f'        ("circle", {f(s[1])}, {f(s[2])}, {f(s[3])}),')
    out.append("    silk=[" + ("\n" + "\n".join(silk) + "\n    ]," if silk else "],"))
    bb = pk["bbox"]
    out.append(f"    courtyard=({f(bb[0])}, {f(bb[1])}, {f(bb[2])}, {f(bb[3])}),")
    holes = [f'dict(x={f(h["x"])}, y={f(h["y"])}, d={f(h["d"])})' for h in pk["holes"]]
    out.append(f"    holes=[{', '.join(holes)}],")
    out.append(f'    lcsc="{code}",')
    out.append(")")
    if dropped:
        out.append(f"#   (패드 근처 실크 {dropped} 개 제거)")
    return "\n".join(out)


if __name__ == "__main__":
    print('"""LCSC/EasyEDA 풋프린트 (tools/fp_export.py 가 생성). 손으로 고치지 말 것."""')
    print("FOOTPRINTS = {}\n")
    for a in sys.argv[1:]:
        code, name = a.split(":")
        print(export(code, name))
        print()
