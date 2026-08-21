"""생성된 EAGLE .sch / .brd 를 되읽어 참조 무결성을 검사한다.

Fusion Electronics 가 파일을 받아들이려면 아래가 전부 맞아야 한다.
  - deviceset 의 gate 가 실제 존재하는 symbol 을 가리킬 것
  - device 의 package 가 실제 존재할 것
  - connect 의 pin/pad 가 심볼/패키지에 실제로 있을 것
  - part -> deviceset, instance -> part, pinref -> part 참조가 성립할 것
  - contactref 의 element/pad 가 실제로 있을 것
추가로 .sch 의 네트리스트가 design.py 의 NETS 와 동일한지 대조한다.
"""
import xml.etree.ElementTree as ET

import design as D


def _lib_tables(root):
    lib = root.find(".//library")
    pkgs = {p.get("name"): p for p in lib.findall(".//package")}
    syms = {s.get("name"): s for s in lib.findall(".//symbol")}
    return lib, pkgs, syms


def _pads_of(pkg):
    return ({p.get("name") for p in pkg.findall("pad")}
            | {p.get("name") for p in pkg.findall("smd")})


def _check_library(root):
    errs = []
    lib, pkgs, syms = _lib_tables(root)
    for ds in lib.findall(".//deviceset"):
        name = ds.get("name")
        gates = {g.get("name"): g.get("symbol") for g in ds.findall(".//gate")}
        for g, s in gates.items():
            if s not in syms:
                errs.append(f"deviceset {name}: gate {g} -> 없는 심볼 {s}")
        for dev in ds.findall(".//device"):
            pk = dev.get("package")
            if pk not in pkgs:
                errs.append(f"deviceset {name}: 없는 패키지 {pk}")
                continue
            spins = {p.get("name") for p in syms[gates["G$1"]].findall("pin")}
            ppads = _pads_of(pkgs[pk])
            for c in dev.findall(".//connect"):
                if c.get("pin") not in spins:
                    errs.append(f"{name}: connect pin '{c.get('pin')}' 심볼에 없음")
                if c.get("pad") not in ppads:
                    errs.append(f"{name}: connect pad '{c.get('pad')}' 패키지에 없음")
    return errs


def check_sch(path):
    root = ET.parse(path).getroot()
    errs = _check_library(root)
    lib, pkgs, syms = _lib_tables(root)
    dsets = {d.get("name") for d in lib.findall(".//deviceset")}

    parts = {p.get("name"): p.get("deviceset") for p in root.findall(".//part")}
    for n, ds in parts.items():
        if ds not in dsets:
            errs.append(f"part {n} -> 없는 deviceset {ds}")

    insts = {(i.get("part"), i.get("gate")) for i in root.findall(".//instance")}
    for n in parts:
        if (n, "G$1") not in insts:
            errs.append(f"part {n}: 시트에 인스턴스가 없음")

    nets = {}
    for net in root.findall(".//net"):
        for pr in net.findall(".//pinref"):
            if pr.get("part") not in parts:
                errs.append(f"pinref -> 없는 부품 {pr.get('part')}")
            nets.setdefault(net.get("name"), set()).add(
                (pr.get("part"), pr.get("pin")))

    for name, members in D.NETS.items():
        want = {(r, p) for r, p in members}
        got = nets.get(name)
        if got != want:
            errs.append(f"net {name}: design.py 와 불일치 "
                        f"(sch={sorted(got or [])}, design={sorted(want)})")
    extra = set(nets) - set(D.NETS)
    if extra:
        errs.append(f"design.py 에 없는 네트: {sorted(extra)}")

    return errs, dict(parts=len(parts), instances=len(insts), nets=len(nets))


def check_brd(path):
    root = ET.parse(path).getroot()
    errs = _check_library(root)
    lib, pkgs, syms = _lib_tables(root)

    els = {e.get("name"): e.get("package") for e in root.findall(".//element")}
    for n, pk in els.items():
        if pk not in pkgs:
            errs.append(f"element {n} -> 없는 패키지 {pk}")

    for sig in root.findall(".//signal"):
        for cr in sig.findall("contactref"):
            el = cr.get("element")
            if el not in els:
                errs.append(f"contactref -> 없는 element {el}")
                continue
            if cr.get("pad") not in _pads_of(pkgs[els[el]]):
                errs.append(f"contactref {el}.{cr.get('pad')}: 패드 없음")

    if root.find(".//designrules") is None:
        errs.append("designrules 블록이 없음 (Fusion 이 기본 규칙으로 DRC 함)")

    stats = dict(elements=len(els),
                 signals=len(root.findall(".//signal")),
                 wires=len(root.findall(".//signal/wire")),
                 vias=len(root.findall(".//via")),
                 holes=len(root.findall(".//hole")))
    return errs, stats


def run(brd, sch, verbose=True):
    e1, s1 = check_sch(sch)
    e2, s2 = check_brd(brd)
    if verbose:
        print(f"[EAGLE] .sch  {s1}")
        print(f"[EAGLE] .brd  {s2}")
        for e in e1 + e2:
            print("  ERROR:", e)
        print(f"[EAGLE] {'참조 무결성 통과' if not (e1 + e2) else '실패'}")
    return e1 + e2
