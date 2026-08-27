#!/usr/bin/env python3
"""판 위의 부품을 다시 배치해서 서로 떨어뜨린다.

Bambu 의 자동 배치는 부품 사이를 **2.42 mm** 만 띄운다. 베드가 180 x 180 인데 우리 판은
118 x 117 밖에 안 쓰므로, 자리는 남는데 굳이 붙여 놓는 셈이다. 2.42 mm 는 이런 이유로 위험하다.

  * 노즐 옆의 실리콘 양말과 팬 덕트는 노즐 끝보다 굵다. 같은 층을 인쇄하는 동안 옆 부품의
    갓 깔린 벽이 그 반경 안에 들어온다.
  * PETG 는 가장자리가 말려 올라간다. 1 mm 만 말려도 2.42 mm 옆을 지나는 노즐이 걸고 간다.
    이 팀은 이미 PETG 출력물이 노즐에 맞아 실패한 적이 있다.
  * 한 부품이 뜯기면 그대로 옆 부품을 친다.

CLI 에는 간격 옵션이 없다(--arrange 는 켜고 끄는 것뿐이고, 프리셋에도 관련 키가 없다).
그래서 자동 배치가 만든 프로젝트를 받아 build item 의 위치만 다시 쓴다. 형상도 설정도
건드리지 않는다. 두 번째 패스를 `--arrange 0` 으로 돌리면 여기서 정한 자리가 그대로 나온다.

    python3 tools/layout.py in.3mf out.3mf --gap 8 --bed 180 --pack

길이 둘이다.

`--pack` (make_print.sh 의 기본): 자동 배치의 자리를 버리고 줄을 직접 짠다(`shelf`). 깊은
부품부터 한 줄씩 채우고, 목표 간격으로 안 들어가면 간격을 조금씩 줄여 가며 다시 짜고, 남는
자리를 나눠 가지도록 벌린 뒤, 판 전체를 베드 한가운데에 놓는다. 자동 배치가 돌려 놓은 부품은
원래 방향으로 되돌린다. Z 축 회전일 뿐이라 출력물은 같고, 돌아간 부품이 섞이면 줄이 깊어져
간격이 줄기 때문이다.

`--pack` 없이: 자동 배치가 정한 자리를 유지한 채 베드 중심에서 바깥으로 밀기만 한다. 판이
빽빽하면 이 방법이 막힌다. 부품 열 개짜리 판은 3.7 mm 까지밖에 안 벌어진다.

어느 쪽이든 배치가 틀리면 티가 난다. 부품이 겹치면 슬라이서가 conflict 로 거절하고, 베드를
벗어나면 gcode_check.py 가 잡는다.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import zipfile
from pathlib import Path

GAP_MM = 8.0
BED_MM = 180.0
EDGE_MM = 6.0        # 베드 가장자리에서 최소한 이만큼
PACK_EDGE_MM = 5.0   # 직접 줄을 짤 때는 조금 더 쓴다 (검사 기준은 3 mm)
MAX_GAP_MM = 20.0    # 남는 자리를 나눠 줄 때의 상한


def mesh_bbox(xml: str) -> tuple[float, float, float, float]:
    """object_N.model 안 vertex 들의 XY 경계."""
    xs, ys = [], []
    for m in re.finditer(r'<vertex\s+x="([-\d.eE]+)"\s+y="([-\d.eE]+)"', xml):
        xs.append(float(m.group(1)))
        ys.append(float(m.group(2)))
    if not xs:
        raise SystemExit("메시에서 vertex 를 못 찾았다")
    return min(xs), min(ys), max(xs), max(ys)


def collect(zin: zipfile.ZipFile) -> list[dict]:
    """판 위 부품마다 (실제 XY 크기, 현재 중심) 을 뽑는다.

    3MF 구조: <object id=N> 안의 <component p:path="/3D/Objects/object_M.model"
    transform="... ox oy oz"> 가 메시와 그 물체 자체의 오프셋을 가리키고,
    <build> 의 <item objectid=N transform="... tx ty tz"> 가 판 위 자리를 정한다.
    따라서 베드 위 중심 = 메시 중심 + 컴포넌트 오프셋 + item 위치."""
    model = zin.read("3D/3dmodel.model").decode("utf-8")
    names = set(zin.namelist())

    inner: dict[str, tuple[str, float, float]] = {}
    for m in re.finditer(r'<object id="(\d+)"[^>]*>(.*?)</object>', model, re.S):
        oid, body = m.group(1), m.group(2)
        c = re.search(r'<component[^>]*p:path="([^"]+)"[^>]*transform="([^"]*)"', body)
        if not c:
            c = re.search(r'<component[^>]*transform="([^"]*)"[^>]*p:path="([^"]+)"', body)
            if not c:
                continue
            path, tr = c.group(2), c.group(1)
        else:
            path, tr = c.group(1), c.group(2)
        v = tr.split()
        inner[oid] = (path.lstrip("/"), float(v[9]), float(v[10]))

    parts = []
    for it in re.finditer(r'<item[^/]*/>', model):
        s_ = it.group(0)
        oid = re.search(r'objectid="(\d+)"', s_).group(1)
        if oid not in inner:
            raise SystemExit(f"object {oid} 의 메시 경로를 못 찾았다")
        path, ox, oy = inner[oid]
        if path not in names:
            raise SystemExit(f"{path} 가 3mf 안에 없다")
        x0, y0, x1, y1 = mesh_bbox(zin.read(path).decode("utf-8"))
        v = [float(t) for t in re.search(r'transform="([^"]*)"', s_).group(1).split()]

        # 자동 배치는 부품을 90도 돌려 놓기도 한다.  돌아간 부품의 판 위 크기는 메시의
        # 크기가 아니다.  행렬의 회전 부분을 실제로 먹여서 크기와 중심을 구한다.
        # (3MF 의 transform 은 행벡터 규약이라 x' = x*m00 + y*m10 이다.)
        def turn(x, y):
            return x * v[0] + y * v[3], x * v[1] + y * v[4]

        corners = [turn(x + ox, y + oy)
                   for x in (x0, x1) for y in (y0, y1)]
        rx0 = min(c[0] for c in corners); rx1 = max(c[0] for c in corners)
        ry0 = min(c[1] for c in corners); ry1 = max(c[1] for c in corners)
        # cx/cy 는 돌려 놓은 물체의 중심, bx/by 는 지금 베드 위 중심.
        cx, cy = (rx0 + rx1) / 2, (ry0 + ry1) / 2
        # 줄을 직접 짤 때는 회전도 우리가 정한다.  그때 쓰려고 돌리기 전 크기도 같이 둔다.
        upright = (abs(v[8] - 1) < 1e-6 and max(abs(v[2]), abs(v[5]),
                                                abs(v[6]), abs(v[7])) < 1e-6)
        parts.append({"oid": oid, "raw": s_,
                      "w": rx1 - rx0, "d": ry1 - ry0, "cx": cx, "cy": cy,
                      "bx": cx + v[9], "by": cy + v[10],
                      "mw": x1 - x0, "md": y1 - y0,
                      "mcx": (x0 + x1) / 2 + ox, "mcy": (y0 + y1) / 2 + oy,
                      "upright": upright})
    if not parts:
        raise SystemExit("판에 부품이 없다")
    return parts


def spread(parts: list[dict], gap: float, bed: float) -> float:
    """자동 배치가 정한 자리를 유지한 채, 베드 중심에서 바깥으로 밀어 간격만 넓힌다.

    줄을 새로 짜지 않는 이유가 있다.  임의로 다시 놓으면 슬라이서가 "partly inside" 로
    거절하는 배치가 나온다(높이 25 mm 가 넘는 부품에 붙는 제약으로 보인다).  CLI 가 이미
    통과시킨 배치를 그대로 두고 서로 멀어지기만 하면 그 제약을 깨지 않는다.

    중심 기준으로 조금씩 키우다가, 목표 간격에 닿거나 베드 밖으로 나가기 직전에 멈춘다."""
    cx0 = sum(p["bx"] for p in parts) / len(parts)
    cy0 = sum(p["by"] for p in parts) / len(parts)
    best = 1.0
    k = 1.0
    while k < 4.0:
        k += 0.01
        ok = True
        for p in parts:
            x = cx0 + (p["bx"] - cx0) * k
            y = cy0 + (p["by"] - cy0) * k
            if not (EDGE_MM + p["w"] / 2 <= x <= bed - EDGE_MM - p["w"] / 2 and
                    EDGE_MM + p["d"] / 2 <= y <= bed - EDGE_MM - p["d"] / 2):
                ok = False
                break
        if not ok:
            break
        best = k
        if _gap_at(parts, cx0, cy0, k) >= gap:
            break

    for p in parts:
        p["tx"] = cx0 + (p["bx"] - cx0) * best
        p["ty"] = cy0 + (p["by"] - cy0) * best
    # 판 전체를 베드 한가운데로
    xs = [(p["tx"] - p["w"] / 2, p["tx"] + p["w"] / 2) for p in parts]
    ys = [(p["ty"] - p["d"] / 2, p["ty"] + p["d"] / 2) for p in parts]
    dx = bed / 2 - (min(a for a, _ in xs) + max(b for _, b in xs)) / 2
    dy = bed / 2 - (min(a for a, _ in ys) + max(b for _, b in ys)) / 2
    for p in parts:
        p["tx"] += dx
        p["ty"] += dy
    return best



def shelf(parts: list[dict], gap: float, bed: float) -> float:
    """줄을 직접 짠다.  자동 배치가 부품을 겹쳐 놓았을 때만 쓴다.

    깊은 부품부터 한 줄씩 채우고(줄 폭이 넘치면 다음 줄), 목표 간격으로 안 들어가면 간격을
    조금씩 줄여 가며 다시 짠다.  자리가 남으면 그만큼 나눠 가지도록 벌린다.  세로가 늘 먼저
    빠듯해지기 때문에, 가로는 대개 목표보다 넉넉해진다."""
    edge = PACK_EDGE_MM
    room_w, room_h = bed - 2 * edge, bed - 2 * edge
    order = sorted(parts, key=lambda p: (-p["d"], -p["w"]))

    g = gap
    while g >= 2.0:
        rows, row = [], []
        used = 0.0
        for p in order:
            add = p["w"] if not row else p["w"] + g
            if row and used + add > room_w:
                rows.append(row)
                row, used = [p], p["w"]
            else:
                row.append(p)
                used += add
        rows.append(row)
        tall = sum(max(q["d"] for q in r) for r in rows) + g * (len(rows) - 1)
        if tall <= room_h:
            break
        g -= 0.25
    else:
        raise SystemExit("베드에 부품이 다 안 들어간다")

    # 남는 세로를 줄 사이가 나눠 가진다.
    depths = [max(q["d"] for q in r) for r in rows]
    gy = min(MAX_GAP_MM, (room_h - sum(depths)) / (len(rows) - 1)) if len(rows) > 1 else 0.0
    gy = max(gy, g)
    block_h = sum(depths) + gy * (len(rows) - 1)
    y = (bed + block_h) / 2                       # 위쪽 줄부터 아래로
    for r, d in zip(rows, depths):
        widths = sum(q["w"] for q in r)
        gx = min(MAX_GAP_MM, (room_w - widths) / (len(r) - 1)) if len(r) > 1 else 0.0
        gx = max(gx, g)
        x = (bed - (widths + gx * (len(r) - 1))) / 2
        for q in r:
            q["tx"] = x + q["w"] / 2
            q["ty"] = y - d / 2
            x += q["w"] + gx
        y -= d + gy
    return 0.0


def _gap_at(parts: list[dict], cx0: float, cy0: float, k: float) -> float:
    pos = [(cx0 + (p["bx"] - cx0) * k, cy0 + (p["by"] - cy0) * k, p["w"], p["d"]) for p in parts]
    worst = float("inf")
    for i, a in enumerate(pos):
        for b in pos[i + 1:]:
            dx = max(0.0, abs(a[0] - b[0]) - (a[2] + b[2]) / 2)
            dy = max(0.0, abs(a[1] - b[1]) - (a[3] + b[3]) / 2)
            worst = min(worst, (dx * dx + dy * dy) ** 0.5 if (dx and dy) else max(dx, dy))
    return worst


def rewrite(src: Path, dst: Path, gap: float, bed: float, pack: bool = False) -> None:
    zin = zipfile.ZipFile(src)
    parts = collect(zin)
    for q in parts:                      # 기본은 "있던 자리 그대로"
        q["tx"], q["ty"] = q["bx"], q["by"]
    before = min_gap(parts)
    # 자동 배치가 부품을 겹쳐 놓았으면(열 개쯤부터 그런다) 지킬 원본이 없다.  직접 짠다.
    packed = len(parts) > 1 and (pack or before < 1.0)
    if packed:
        # 자동 배치가 돌려 놓은 부품이 섞여 있으면 줄이 깊어져 간격이 줄어든다.  Z 축
        # 회전일 뿐이라 되돌려도 출력물은 같으므로, 전부 원래 방향으로 눕히고 짠다.
        for q in parts:
            if q["upright"]:
                q["w"], q["d"] = q["mw"], q["md"]
                q["cx"], q["cy"] = q["mcx"], q["mcy"]
                q["reset"] = True
        shelf(parts, gap, bed)
        k = 1.0
    else:
        k = spread(parts, gap, bed) if len(parts) > 1 else 1.0
    place = {p["oid"]: p for p in parts}

    def fix(m):
        s = m.group(0)
        oid = re.search(r'objectid="(\d+)"', s).group(1)
        p = place.get(oid)
        if not p:
            return s
        return re.sub(
            r'transform="([^"]*)"',
            lambda t: 'transform="%s %.5f %.5f %s"' % (
                "1 0 0 0 1 0 0 0 1" if p.get("reset") else " ".join(t.group(1).split()[:9]),
                p["tx"] - p["cx"], p["ty"] - p["cy"], t.group(1).split()[11]),
            s)

    # 나아지지 않으면 손대지 않는다.  자동 배치가 이미 통과시킨 판을 어설프게 옮겨서
    # 더 나쁜 자리에 놓느니 원본 그대로 두는 편이 낫다.
    after = min_gap(parts)
    if len(parts) > 1 and not packed and after < before + 0.5:
        print(f"== layout: 더 벌릴 자리가 없다 (지금 {before:.2f} mm). 원본 배치를 그대로 쓴다")
        zin.close()
        shutil.copyfile(src, dst)
        return

    model = re.sub(r'<item[^/]*/>', fix, zin.read("3D/3dmodel.model").decode("utf-8"))
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for info in zin.infolist():
            data = model.encode("utf-8") if info.filename == "3D/3dmodel.model" \
                else zin.read(info.filename)
            zo.writestr(info, data)
    zin.close()

    if len(parts) > 1:
        how = "줄을 새로 짬" if packed else f"중심에서 {k:.2f}배로 벌림"
        print(f"== layout: 부품 {len(parts)}개, {how} "
              f"-> 최소 간격 {before:.2f} -> {after:.2f} mm (목표 {gap:g})")
        if after < gap - 0.05:
            print(f"   주의: 베드가 좁아 {gap:g} mm 까지는 못 벌렸다")
    else:
        print("== layout: 부품이 하나뿐이라 그대로 둔다")
    for p in sorted(parts, key=lambda q: (-q["ty"], q["tx"])):
        print(f"   object {p['oid']:>3}  {p['w']:5.1f} x {p['d']:5.1f} mm  "
              f"-> 중심 ({p['tx']:6.1f}, {p['ty']:6.1f})")


def min_gap(parts: list[dict]) -> float:
    worst = float("inf")
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            dx = max(0.0, abs(a["tx"] - b["tx"]) - (a["w"] + b["w"]) / 2)
            dy = max(0.0, abs(a["ty"] - b["ty"]) - (a["d"] + b["d"]) / 2)
            worst = min(worst, (dx * dx + dy * dy) ** 0.5 if (dx and dy) else max(dx, dy))
    return worst


def main() -> int:
    ap = argparse.ArgumentParser(description="판 위 부품을 서로 떨어뜨려 다시 배치한다.")
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--gap", type=float, default=GAP_MM, help=f"부품 사이 최소 간격 (기본 {GAP_MM:g} mm)")
    ap.add_argument("--bed", type=float, default=BED_MM, help=f"베드 한 변 (기본 {BED_MM:g} mm)")
    ap.add_argument("--pack", action="store_true",
                    help="자동 배치의 자리를 버리고 줄을 직접 짠다 (빽빽한 판)")
    a = ap.parse_args()
    rewrite(Path(a.src), Path(a.dst), a.gap, a.bed, a.pack)
    return 0


if __name__ == "__main__":
    sys.exit(main())
