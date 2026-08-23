"""design.py -> Autodesk EAGLE / Fusion Electronics XML (.sch + .brd).

Fusion 의 Electronics 환경은 EAGLE 9.x XML 을 그대로 읽는다.
따라서 여기서 만든 .brd/.sch 를 Fusion 에서 열면 편집 가능한 실제 설계가 된다.

회로도는 "네트 라벨" 방식으로 그린다. EAGLE 은 이름이 같은 net 의 segment 를
하나의 네트로 합치므로, 각 핀에 짧은 스텁 + 라벨을 붙이면 전기적으로 완전히
동일하면서도 선이 엉키지 않는 도면이 나온다.
"""
import os
from xml.sax.saxutils import escape

import design as D

LIB = "csi_node"

LAYERS = [
    (1, "Top", 4, 1), (16, "Bottom", 1, 1), (17, "Pads", 2, 1),
    (18, "Vias", 2, 1), (19, "Unrouted", 6, 1), (20, "Dimension", 15, 1),
    (21, "tPlace", 7, 1), (22, "bPlace", 7, 1), (23, "tOrigins", 15, 1),
    (24, "bOrigins", 15, 1), (25, "tNames", 7, 1), (26, "bNames", 7, 1),
    (27, "tValues", 7, 1), (28, "bValues", 7, 1), (29, "tStop", 7, 3),
    (30, "bStop", 7, 6), (31, "tCream", 7, 4), (32, "bCream", 7, 5),
    (39, "tKeepout", 4, 11), (40, "bKeepout", 1, 11),
    (41, "tRestrict", 4, 10), (42, "bRestrict", 1, 10),
    (43, "vRestrict", 12, 10), (44, "Drills", 7, 1), (45, "Holes", 7, 1),
    (46, "Milling", 3, 1), (47, "Measures", 7, 1), (48, "Document", 7, 1),
    (49, "Reference", 7, 1), (51, "tDocu", 7, 1), (52, "bDocu", 7, 1),
    (91, "Nets", 2, 1), (92, "Busses", 1, 1), (93, "Pins", 2, 1),
    (94, "Symbols", 4, 1), (95, "Names", 7, 1), (96, "Values", 7, 1),
    (97, "Info", 7, 1), (98, "Guide", 6, 1),
]


def _layers_xml():
    return "\n".join(
        f'<layer number="{n}" name="{nm}" color="{c}" fill="{f}" '
        f'visible="yes" active="yes"/>' for (n, nm, c, f) in LAYERS)


def _f(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".") or "0"
    return "0" if s == "-0" else s


# ----------------------------------------------------------------------------
# 라이브러리 (패키지 + 심볼 + 디바이스셋)
# ----------------------------------------------------------------------------
def _package_xml(name, fp):
    out = [f'<package name="{name}">']
    for s in fp["silk"]:
        if s[0] == "line":
            out.append(f'<wire x1="{_f(s[1])}" y1="{_f(s[2])}" '
                       f'x2="{_f(s[3])}" y2="{_f(s[4])}" width="0.15" '
                       f'layer="21"/>')
        elif s[0] == "circle":
            out.append(f'<circle x="{_f(s[1])}" y="{_f(s[2])}" '
                       f'radius="{_f(s[3])}" width="0.15" layer="21"/>')
        elif s[0] == "text":
            out.append(f'<text x="{_f(s[1])}" y="{_f(s[2])}" '
                       f'size="{_f(s[3])}" layer="21">{escape(s[4])}</text>')
    for (pn, x, y, drill, dia, shape) in fp["pads_tht"]:
        sh = "square" if shape == "square" else "round"
        out.append(f'<pad name="{escape(pn)}" x="{_f(x)}" y="{_f(y)}" '
                   f'drill="{_f(drill)}" diameter="{_f(dia)}" shape="{sh}"/>')
    for (pn, x, y, w, h) in fp["pads_smd"]:
        out.append(f'<smd name="{escape(pn)}" x="{_f(x)}" y="{_f(y)}" '
                   f'dx="{_f(w)}" dy="{_f(h)}" layer="1"/>')
    cx1, cy1, cx2, cy2 = fp["courtyard"]
    out.append(f'<text x="{_f(cx1)}" y="{_f(cy2 + 0.4)}" size="1" '
               f'layer="25">&gt;NAME</text>')
    out.append(f'<text x="{_f(cx1)}" y="{_f(cy1 - 1.4)}" size="1" '
               f'layer="27">&gt;VALUE</text>')
    out.append("</package>")
    return "\n".join(out)


def _pin_list(fpname):
    fp = D.FOOTPRINTS[fpname]
    return [p[0] for p in fp["pads_tht"]] + [p[0] for p in fp["pads_smd"]]


def _symbol_xml(name, pins):
    n = len(pins)
    h = n * 2.54 + 2.54
    w = 17.78 if n > 4 else 12.7
    top = h / 2 - 2.54
    out = [f'<symbol name="{name}">',
           f'<wire x1="0" y1="{_f(-h/2)}" x2="{_f(w)}" y2="{_f(-h/2)}" '
           f'width="0.254" layer="94"/>',
           f'<wire x1="{_f(w)}" y1="{_f(-h/2)}" x2="{_f(w)}" y2="{_f(h/2)}" '
           f'width="0.254" layer="94"/>',
           f'<wire x1="{_f(w)}" y1="{_f(h/2)}" x2="0" y2="{_f(h/2)}" '
           f'width="0.254" layer="94"/>',
           f'<wire x1="0" y1="{_f(h/2)}" x2="0" y2="{_f(-h/2)}" '
           f'width="0.254" layer="94"/>',
           f'<text x="0" y="{_f(h/2 + 0.8)}" size="1.778" layer="95">'
           f'&gt;NAME</text>',
           f'<text x="0" y="{_f(-h/2 - 2.6)}" size="1.778" layer="96">'
           f'&gt;VALUE</text>']
    for i, p in enumerate(pins):
        y = top - i * 2.54
        out.append(f'<pin name="{escape(p)}" x="-2.54" y="{_f(y)}" '
                   f'visible="pin" length="short" direction="pas"/>')
    out.append("</symbol>")
    return "\n".join(out)


def _library_xml():
    fps = sorted({c["fp"] for c in D.COMPONENTS})
    pk = "\n".join(_package_xml(f, D.FOOTPRINTS[f]) for f in fps)
    sy = "\n".join(_symbol_xml(f, _pin_list(f)) for f in fps)
    ds = []
    for f in fps:
        conns = "\n".join(
            f'<connect gate="G$1" pin="{escape(p)}" pad="{escape(p)}"/>'
            for p in _pin_list(f))
        ds.append(
            f'<deviceset name="{f}" prefix="U">'
            f'<gates><gate name="G$1" symbol="{f}" x="0" y="0"/></gates>'
            f'<devices><device name="" package="{f}">'
            f'<connects>{conns}</connects>'
            f'<technologies><technology name=""/></technologies>'
            f'</device></devices></deviceset>')
    return (f'<library name="{LIB}">'
            f'<packages>{pk}</packages>'
            f'<symbols>{sy}</symbols>'
            f'<devicesets>{"".join(ds)}</devicesets>'
            f'</library>')


# JLCPCB 2층 표준 공정에 맞춘 설계 규칙.
# EAGLE 기본값은 clearance 8mil / 외곽선 40mil 로 이 보드보다 훨씬 보수적이라
# 그대로 두면 실제로는 문제없는 곳까지 DRC 오류로 잡힌다.
DESIGNRULES = """<designrules name="JLCPCB 2-layer">
<description language="en">JLCPCB standard 2-layer, 1oz</description>
<param name="layerSetup" value="(1*16)"/>
<param name="mtCopper" value="0.035mm 0.035mm"/>
<param name="mtIsolate" value="1.53mm"/>
<param name="mdWireWire" value="0.2mm"/>
<param name="mdWirePad" value="0.2mm"/>
<param name="mdWireVia" value="0.2mm"/>
<param name="mdPadPad" value="0.2mm"/>
<param name="mdPadVia" value="0.2mm"/>
<param name="mdViaVia" value="0.2mm"/>
<param name="mdSmdPad" value="0.2mm"/>
<param name="mdSmdVia" value="0.2mm"/>
<param name="mdSmdSmd" value="0.2mm"/>
<param name="mdViaViaSameLayer" value="0.2mm"/>
<param name="mnLayersViaInSmd" value="2"/>
<param name="mdCopperDimension" value="0.3mm"/>
<param name="mdDrill" value="0.3mm"/>
<param name="mdSmdStop" value="0mm"/>
<param name="msWidth" value="0.127mm"/>
<param name="msDrill" value="0.3mm"/>
<param name="msMicroVia" value="9.9mm"/>
<param name="msBlindViaRatio" value="0.5"/>
<param name="rvPadTop" value="0.25"/>
<param name="rvPadInner" value="0.25"/>
<param name="rvPadBottom" value="0.25"/>
<param name="rvViaOuter" value="0.25"/>
<param name="rvViaInner" value="0.25"/>
<param name="rlMinPadTop" value="0.13mm"/>
<param name="rlMaxPadTop" value="1mm"/>
<param name="rlMinPadInner" value="0.13mm"/>
<param name="rlMaxPadInner" value="1mm"/>
<param name="rlMinPadBottom" value="0.13mm"/>
<param name="rlMaxPadBottom" value="1mm"/>
<param name="rlMinViaOuter" value="0.13mm"/>
<param name="rlMaxViaOuter" value="1mm"/>
<param name="rlMinViaInner" value="0.13mm"/>
<param name="rlMaxViaInner" value="1mm"/>
<param name="mlMinStopFrame" value="0.05mm"/>
<param name="mlMaxStopFrame" value="0.05mm"/>
<param name="mlViaStopLimit" value="0mm"/>
<param name="srRoundness" value="0"/>
<param name="slThermalIsolate" value="0.2mm"/>
<param name="slThermalsForVias" value="0"/>
<param name="checkGrid" value="0"/>
<param name="checkAngle" value="0"/>
<param name="checkFont" value="1"/>
<param name="checkRestrict" value="1"/>
<param name="useDiameter" value="13"/>
<param name="maxErrors" value="200"/>
</designrules>"""

HEADER = ('<?xml version="1.0" encoding="utf-8"?>\n'
          '<!DOCTYPE eagle SYSTEM "eagle.dtd">\n'
          '<eagle version="9.6.2">\n<drawing>\n'
          '<settings><setting alwaysvectorfont="no"/>'
          '<setting verticaltext="up"/></settings>\n'
          '<grid distance="1" unitdist="mm" unit="mm" style="lines" '
          'multiple="1" display="yes" altdistance="0.1" altunitdist="mm" '
          'altunit="mm"/>\n<layers>\n')


# ----------------------------------------------------------------------------
# BOARD
# ----------------------------------------------------------------------------
def board_xml():
    plain = []
    for e in D.OUTLINE:
        if e[0] == "line":
            plain.append(f'<wire x1="{_f(e[1])}" y1="{_f(e[2])}" '
                         f'x2="{_f(e[3])}" y2="{_f(e[4])}" width="0.1" '
                         f'layer="20"/>')
        else:
            import math
            _, cx, cy, r, a0, a1 = e
            p0 = (cx + r * math.cos(math.radians(a0)),
                  cy + r * math.sin(math.radians(a0)))
            p1 = (cx + r * math.cos(math.radians(a1)),
                  cy + r * math.sin(math.radians(a1)))
            plain.append(f'<wire x1="{_f(p0[0])}" y1="{_f(p0[1])}" '
                         f'x2="{_f(p1[0])}" y2="{_f(p1[1])}" width="0.1" '
                         f'layer="20" curve="{_f(a1 - a0)}"/>')
    for s in D.SILK_TOP:
        if s[0] == "line":
            plain.append(f'<wire x1="{_f(s[1])}" y1="{_f(s[2])}" '
                         f'x2="{_f(s[3])}" y2="{_f(s[4])}" width="0.15" '
                         f'layer="21"/>')
        elif s[0] == "text":
            plain.append(f'<text x="{_f(s[1])}" y="{_f(s[2])}" '
                         f'size="{_f(s[3])}" layer="21" ratio="12">'
                         f'{escape(s[4])}</text>')
    for s in D.SILK_BOT:
        if s[0] == "text":
            plain.append(f'<text x="{_f(s[1])}" y="{_f(s[2])}" '
                         f'size="{_f(s[3])}" layer="22" ratio="12" '
                         f'rot="MR0">{escape(s[4])}</text>')
    for h in D.HOLES:
        plain.append(f'<hole x="{_f(h["x"])}" y="{_f(h["y"])}" '
                     f'drill="{_f(h["d"])}"/>')

    elements = []
    for c in D.COMPONENTS:
        rot = int(round(c["rot"])) % 360
        attrs = ""
        if c.get("lcsc"):
            # Fusion/EAGLE 의 BOM ULP 가 읽는 속성. JLCPCB 주문용 부품번호.
            attrs = (f'<attribute name="LCSC" value="{escape(c["lcsc"])}" '
                     f'x="{_f(c["x"])}" y="{_f(c["y"])}" size="0.6" layer="27" display="off"/>')
        if not c.get("populate", True):
            # 'POPULATE' 는 EAGLE 예약 속성(어셈블리 변형)이라 쓰면 Fusion 이 파일을 열지 못한다.
            attrs += (f'<attribute name="ASSEMBLY" value="HAND-SOLDER" '
                      f'x="{_f(c["x"])}" y="{_f(c["y"])}" size="0.6" layer="27" display="off"/>')
        elements.append(
            f'<element name="{c["ref"]}" library="{LIB}" package="{c["fp"]}" '
            f'value="{escape(c["value"])}" x="{_f(c["x"])}" y="{_f(c["y"])}" '
            f'rot="R{rot}">{attrs}</element>' if attrs else
            f'<element name="{c["ref"]}" library="{LIB}" package="{c["fp"]}" '
            f'value="{escape(c["value"])}" x="{_f(c["x"])}" y="{_f(c["y"])}" '
            f'rot="R{rot}"/>')

    # T자 접합에서 쪼갠 선분을 쓴다 (그래야 EAGLE 이 연결로 인식한다)
    split = D.split_traces()

    signals = []
    for net, members in D.NETS.items():
        s = [f'<signal name="{net}">']
        for (ref, pin) in members:
            s.append(f'<contactref element="{ref}" pad="{escape(pin)}"/>')
        for (n2, layer, w, a, b) in split:
            if n2 != net:
                continue
            s.append(f'<wire x1="{_f(a[0])}" y1="{_f(a[1])}" '
                     f'x2="{_f(b[0])}" y2="{_f(b[1])}" '
                     f'width="{_f(w)}" layer="{layer}"/>')
        for (n2, x, y) in D.VIAS:
            if n2 == net:
                s.append(f'<via x="{_f(x)}" y="{_f(y)}" extent="1-16" '
                         f'drill="{_f(D.VIA_DRILL)}" '
                         f'diameter="{_f(D.VIA_DIA)}"/>')
        s.append("</signal>")
        signals.append("\n".join(s))

    return (HEADER + _layers_xml() + "\n</layers>\n<board>\n"
            f'<plain>\n{chr(10).join(plain)}\n</plain>\n'
            f'<libraries>{_library_xml()}</libraries>\n'
            '<attributes/>\n<variantdefs/>\n'
            '<classes><class number="0" name="default" width="0.2" '
            'drill="0.3"/></classes>\n'
            f'{DESIGNRULES}\n'
            f'<elements>\n{chr(10).join(elements)}\n</elements>\n'
            f'<signals>\n{chr(10).join(signals)}\n</signals>\n'
            "</board>\n</drawing>\n</eagle>\n")


# ----------------------------------------------------------------------------
# SCHEMATIC (네트 라벨 방식)
# ----------------------------------------------------------------------------
SCH_COLS = [20.0, 80.0, 140.0, 200.0]
SCH_ROW_TOP = 150.0


def _sch_placement():
    pos = {}
    col_h = [SCH_ROW_TOP] * len(SCH_COLS)
    for c in D.COMPONENTS:
        n = len(_pin_list(c["fp"]))
        h = n * 2.54 + 2.54 + 12.0
        k = min(range(len(SCH_COLS)), key=lambda i: SCH_ROW_TOP - col_h[i])
        y = col_h[k] - h / 2
        pos[c["ref"]] = (SCH_COLS[k], y)
        col_h[k] -= h
    return pos


def schematic_xml():
    pos = _sch_placement()
    parts, instances, nets_xml = [], [], []

    for c in D.COMPONENTS:
        parts.append(f'<part name="{c["ref"]}" library="{LIB}" '
                     f'deviceset="{c["fp"]}" device="" '
                     f'value="{escape(c["value"])}"/>')
        x, y = pos[c["ref"]]
        instances.append(f'<instance part="{c["ref"]}" gate="G$1" '
                         f'x="{_f(x)}" y="{_f(y)}"/>')

    def pin_xy(ref, pin):
        c = D.COMP[ref]
        pins = _pin_list(c["fp"])
        i = pins.index(pin)
        n = len(pins)
        top = (n * 2.54 + 2.54) / 2 - 2.54
        px, py = pos[ref]
        return (px - 2.54, py + top - i * 2.54)

    for net, members in D.NETS.items():
        segs = []
        for (ref, pin) in members:
            x, y = pin_xy(ref, pin)
            segs.append(
                f'<segment>'
                f'<pinref part="{ref}" gate="G$1" pin="{escape(pin)}"/>'
                f'<wire x1="{_f(x)}" y1="{_f(y)}" x2="{_f(x - 7.62)}" '
                f'y2="{_f(y)}" width="0.1524" layer="91"/>'
                f'<label x="{_f(x - 7.4)}" y="{_f(y + 0.6)}" size="1.27" '
                f'layer="95"/>'
                f'</segment>')
        nets_xml.append(f'<net name="{net}" class="0">'
                        f'{"".join(segs)}</net>')

    lines = getattr(D, "SCH_NOTES", None) or [
        f'{D.TITLE} {D.REV} - Wi-Fi CSI Node Power Carrier',
        'XIAO ESP32-C6 + 18650 Li-ion (Samsung SDI, button top) '
        '+ Coms BB521 SMT holder + AT1D-2M3 + U.FL antenna',
        'Power path: BT1+ -> F1(PTC) -> Q1(P-MOS) -> VSYS -> J2 (B+/B-) -> XIAO underside BAT pads.',
        'NOTE: SW1 controls Q1 gate only. Keep SW1 ON while charging via USB-C. '
        'External antenna needs GPIO3=LOW and GPIO14=HIGH.',
    ]
    notes = []
    for i, t in enumerate(lines):
        size = 3.048 if i == 0 else 1.778
        y = 175 - (0 if i == 0 else 6 + 5 * (i - 1))
        notes.append(f'<text x="10" y="{y}" size="{size}" layer="97">{escape(t)}</text>')

    return (HEADER + _layers_xml() + "\n</layers>\n"
            '<schematic xreflabel="%F%N/%S.%C%R" xrefpart="/%S.%C%R">\n'
            f'<libraries>{_library_xml()}</libraries>\n'
            '<attributes/>\n<variantdefs/>\n'
            '<classes><class number="0" name="default" width="0.2" '
            'drill="0.3"/></classes>\n'
            f'<parts>\n{chr(10).join(parts)}\n</parts>\n'
            f'<sheets><sheet><plain>{"".join(notes)}</plain>\n'
            f'<instances>\n{chr(10).join(instances)}\n</instances>\n'
            '<busses/>\n'
            f'<nets>\n{chr(10).join(nets_xml)}\n</nets>\n'
            '</sheet></sheets>\n</schematic>\n</drawing>\n</eagle>\n')


def build(outdir):
    os.makedirs(outdir, exist_ok=True)
    b = os.path.join(outdir, f"{D.TITLE}.brd")
    s = os.path.join(outdir, f"{D.TITLE}.sch")
    open(b, "w", encoding="utf-8").write(board_xml())
    open(s, "w", encoding="utf-8").write(schematic_xml())
    return b, s


if __name__ == "__main__":
    for p in build(os.path.join(os.path.dirname(__file__), "out")):
        print(p, os.path.getsize(p), "bytes")
