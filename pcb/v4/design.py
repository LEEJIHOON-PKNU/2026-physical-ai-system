"""
CSI-NODE-PWR v4.0  --  Wi-Fi CSI + 24 GHz 레이더 노드 메인보드, JLCPCB PCBA 완성형 (168 x 30 mm)

"JLCPCB 가 전부 실장해서 오고, 우리는 XIAO ESP32-C6 와 LD2410C-P 두 개만 꽂아 납땜하면
바로 동작하는" 보드. v2.2(전원 캐리어) / v3.0(보류) 에서 배운 것을 전부 반영했다.

  * 전원 입력: 18650 1셀 (JLCPCB 실장 SMD 홀더 BH-18650-B1BA002, BB521 과 같은 77.1 x 20.7 x 18 본체)
  * 충전: 보드의 USB-C(CHG) -> TP4056 0.6 A. XIAO 의 USB-C 는 프로그래밍/USB 급전 전용
  * 역삽입 보호: Q2 (P-FET) -- 셀을 거꾸로 넣어도 보드가 타지 않는다
  * 전원 스위치: SMD 슬라이드 (MSK12C02) 가 Q1 게이트만 당긴다 (37 uA)
  * 5 V 레일: MT3608 승압 5.1 V -> 레이더 VCC (규격 5 V) + XIAO 5V 핀 (D6 를 거쳐 4.75 V)
      XIAO 5V 핀 = VBUS 네트 = 내부 벅(SGM6029C, 5->3.3 V) 입력 (회로도 v1.0 확인). 즉 XIAO 뒷면
      BAT 패드에 전선을 납땜할 필요가 없다.
      USB 만 꽂았을 때는 D7 이 거꾸로 레이더에 4.65 V 를 준다 (책상 위 디버그 모드)
  * 배터리 전압: VSYS -> 100k/100k -> XIAO A0 (GPIO0)
  * 레이더 LD2410C-P: 2.54 mm 5 핀 스루홀 (TX RX OUT GND VCC), UART 256000
  * EXP 헤더(미실장 패드): 3V3 GND D1 D2 D3 D4

전원 경로
    BT1.+ -> F1(PTC 1.1A) -> Q2(역삽입 보호) -> VBAT_F -+-> U2 TP4056 BAT (충전, 스위치와 무관)
                                                       +-> Q1 (SW1 ON 일 때) -> VSYS -> U3 MT3608 -> 5V0
    5V0 -> J3.VCC (레이더)
    5V0 -> D6 -> VUSB (XIAO 5V 핀, PWR LED)       VUSB -> D7 -> 5V0 (USB 전용 모드)
    J4(USB-C CHG) VBUS -> U2 VCC/CE, CHG/FULL LED

좌표: mm, 원점 보드 좌하단. 부품 풋프린트는 LCSC/EasyEDA 원본(fp_lcsc.py, tools/fp_export.py 생성)을
그대로 써서 JLCPCB CPL 회전 규약과 일치시킨다. 배선은 autoroute.py -> routes.py.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fp_lcsc  # noqa: E402

# ----------------------------------------------------------------------------
# 보드 / 제조 파라미터 (JLCPCB 2-layer 표준, Economic PCBA)
# ----------------------------------------------------------------------------
BOARD_W, BOARD_H = 168.0, 30.0
BOARD_CORNER_R = 2.0
BOARD_THICKNESS = 1.6
COPPER_OZ = 1

DRC_MIN_CLEARANCE = 0.20
DRC_MIN_TRACE = 0.127
DRC_MIN_DRILL = 0.30
DRC_MIN_ANNULAR = 0.13
DRC_MIN_EDGE_CLEARANCE = 0.30

TITLE = "CSI-NODE-PWR"
REV = "v4.0"
CY = BOARD_H / 2.0          # 15.0

W_PWR = 0.60
W_GND = 0.60
W_SIG = 0.30
TOP, BOT = 1, 16
VIA_DRILL, VIA_DIA = 0.40, 0.80

# ----------------------------------------------------------------------------
# 풋프린트
#   pads_tht : (name, x, y, drill, dia, shape)   pads_smd : (name, x, y, w, h)
#   silk     : ('line', x1,y1,x2,y2) | ('circle', x,y,r)     holes : [dict(x,y,d)]  (NPTH)
# ----------------------------------------------------------------------------
FOOTPRINTS = {}


def _rect(x1, y1, x2, y2):
    return [("line", x1, y1, x2, y1), ("line", x2, y1, x2, y2),
            ("line", x2, y2, x1, y2), ("line", x1, y2, x1, y1)]


def _uniq(fp):
    """같은 이름의 패드(커넥터 쉘 '13','13' / 스위치 '4' x4)를 a,b,c.. 로 구분한다."""
    seen = {}
    out = dict(fp)
    for key in ("pads_tht", "pads_smd"):
        lst = []
        for p in fp[key]:
            nm = p[0]
            n = seen.get(nm, 0)
            seen[nm] = n + 1
            lst.append(p)
        out[key] = lst
    counts = {}
    for key in ("pads_tht", "pads_smd"):
        for p in out[key]:
            counts[p[0]] = counts.get(p[0], 0) + 1
    idx = {}
    for key in ("pads_tht", "pads_smd"):
        lst = []
        for p in out[key]:
            nm = p[0]
            if counts[nm] > 1:
                k = idx.get(nm, 0)
                idx[nm] = k + 1
                nm = f"{nm}{'abcd'[k]}"
            lst.append((nm,) + tuple(p[1:]))
        out[key] = lst
    return out


for _k, _v in fp_lcsc.FOOTPRINTS.items():
    FOOTPRINTS[_k] = _uniq(_v)

# --- LCSC 풋프린트 손질 ---------------------------------------------------------
# USB-C: 원본 실크(앞면 선)는 보드 밖으로 나가므로 뺀다. 위치결정 핀 구멍은 패드와 가까워 clr 완화.
FOOTPRINTS["USBC-16P-2MD073"]["silk"] = []
for _h in FOOTPRINTS["USBC-16P-2MD073"]["holes"]:
    _h["clr"] = 0.15
# 슬라이드 스위치: 노브 실크가 보드 밖. 본체 외곽만 (핀 마스크 피해서) 다시 그린다.
FOOTPRINTS["SW-MSK12C02"]["silk"] = []
for _h in FOOTPRINTS["SW-MSK12C02"]["holes"]:
    _h["clr"] = 0.2
# TP4056 노출 패드(EP): 페이스트 60 % 로 줄인다 (부품 들뜸 방지)
FOOTPRINTS["ESOP8-TP4056"]["paste"] = {"9": (2.4, 1.8)}
# 18650 홀더: 본체 아래 '+/-' 실크는 어차피 가려지므로 본체 윤곽만 둔다. 패드 1 = (-) , 2 = (+)
FOOTPRINTS["HOLDER-18650-B1BA002"]["silk"] = [s for s in FOOTPRINTS["HOLDER-18650-B1BA002"]["silk"]
                                              if s[0] == "line" and abs(s[1]) > 5.0 and abs(s[3]) > 5.0 or
                                              (s[0] == "line" and abs(s[2]) > 30 and abs(s[4]) > 30)]
FOOTPRINTS["HOLDER-18650-B1BA002"]["holes"][0]["clr"] = 0.3
# 레이더: LCSC 드릴 1.3 은 과하다. 0.64 mm 각핀 기준 드릴 1.0 / 패드 1.8, 핀 이름으로 바꾼다.
_rad = FOOTPRINTS["LD2410C-P"]
_names = {"1": "TX", "2": "RX", "3": "OUT", "4": "GND", "5": "VCC"}
_rad["pads_tht"] = [(_names[p[0]], p[1], p[2], 1.0, 1.8, "square" if p[0] == "1" else "round")
                    for p in _rad["pads_tht"]]
_rad["silk"] = _rect(-11.0, -13.46, 11.0, 2.54) + [("line", -11.0, -13.46, -9.0, -11.46)]  # 모서리 = TX 반대쪽 표시

# --- Seeed XIAO 공식 through-hole 랜드패턴 (v2.2 와 동일) ------------------------
_XIAO_PINS_L = ["D0", "D1", "D2", "D3", "D4", "D5", "D6"]
_XIAO_PINS_R = ["5V", "GND", "3V3", "D10", "D9", "D8", "D7"]
_xiao_pads = []
for _i, _n in enumerate(_XIAO_PINS_L):
    _xiao_pads.append((_n, -7.625, 7.62 - _i * 2.54, 1.00, 1.70, "square" if _i == 0 else "round"))
for _i, _n in enumerate(_XIAO_PINS_R):
    _xiao_pads.append((_n, +7.625, 7.62 - _i * 2.54, 1.00, 1.70, "round"))
FOOTPRINTS["XIAO-THT-2X7"] = dict(
    pads_tht=_xiao_pads, pads_smd=[],
    silk=_rect(-8.9, -10.5, 8.9, 10.5) + [
        ("line", -3.5, 10.5, -3.5, 12.0), ("line", 3.5, 10.5, 3.5, 12.0), ("line", -3.5, 12.0, 3.5, 12.0),
        ("line", -2.0, -10.5, -2.0, -11.8), ("line", 2.0, -10.5, 2.0, -11.8), ("line", -2.0, -11.8, 2.0, -11.8)],
    courtyard=(-8.9, -11.8, 8.9, 12.0), holes=[])


def _hdr_row(n, pitch, drill, dia):
    return [(str(i + 1), (i - (n - 1) / 2.0) * pitch, 0.0, drill, dia, "square" if i == 0 else "round")
            for i in range(n)]


FOOTPRINTS["HDR-1X6-254"] = dict(pads_tht=_hdr_row(6, 2.54, 1.00, 1.70), pads_smd=[], silk=[],
                                  courtyard=(-7.9, -1.3, 7.9, 1.3), holes=[])

# ----------------------------------------------------------------------------
# 부품 배치  (ref, fp, x, y, rot, value, desc, lcsc, populate)
#   populate=False : JLCPCB 가 실장하지 않는다 (손납땜 2개 + 미실장 EXP 헤더)
#
#   x 0~23   U1 XIAO (USB-C 가 왼쪽 보드 밖으로), 분압 R8/R9/C8 아래, EXP 헤더 위
#   x 23~62  전원부: J4 USB-C(CHG, 아래변) / TP4056 / LED 3개(위변) / MT3608 승압 / D6·D7 / SW1(위변) / Q1·Q2·F1
#   x 62~150 BT1 18650 홀더 (랜드 64.7 / 147.3, 본체 67.5~144.5)
#   x 150~167 J3 레이더 (핀 x=153, 본체 150.5~166.5)
# ----------------------------------------------------------------------------
COMPONENTS = [
    dict(ref="U1", fp="XIAO-THT-2X7", x=12.50, y=CY, rot=90, value="XIAO ESP32-C6",
         desc="핀헤더 납땜형 XIAO 직접 실장(손납땜). USB-C 가 보드 왼쪽 끝", lcsc="", populate=False),
    dict(ref="J3", fp="LD2410C-P", x=153.00, y=CY, rot=90, value="HLK-LD2410C-P",
         desc="24 GHz 레이더 모듈 (손납땜). 핀 아래부터 TX RX OUT GND VCC, 안테나 면 위", lcsc="C19723500", populate=False),
    dict(ref="J7", fp="HDR-1X6-254", x=12.85, y=27.00, rot=0, value="EXP",
         desc="확장 패드(미실장): 3V3 GND D1 D2 D3 D4", lcsc="", populate=False),
    dict(ref="BT1", fp="HOLDER-18650-B1BA002", x=106.00, y=CY, rot=90, value="BH-18650-B1BA002",
         desc="18650 SMD 홀더 (MYOUNG, 77.1x20.7x18). 왼쪽 = +", lcsc="C2988620", populate=True),
    # --- 충전: USB-C(CHG) + TP4056 ---
    dict(ref="J4", fp="USBC-16P-2MD073", x=33.00, y=4.17, rot=0, value="USB-C CHG",
         desc="충전 전용 USB-C 16P (SHOU HAN 2MD(073)). 앞면이 아래 변 밖으로 0.8 mm", lcsc="C2765186", populate=True),
    dict(ref="R11", fp="R0603", x=31.75, y=9.30, rot=90, value="5.1k", desc="CC1 풀다운 (5 V 요청)", lcsc="C23186", populate=True),
    dict(ref="R12", fp="R0603", x=34.20, y=9.30, rot=90, value="5.1k", desc="CC2 풀다운", lcsc="C23186", populate=True),
    dict(ref="U2", fp="ESOP8-TP4056", x=33.00, y=14.60, rot=0, value="TP4056",
         desc="Li-ion 충전 IC ESOP-8 (EP=GND). Rprog 2k = 0.6 A", lcsc="C16581", populate=True),
    dict(ref="C2", fp="C0805", x=37.20, y=12.00, rot=90, value="10uF", desc="충전기 입력(VBUS) 커패시터", lcsc="C15850", populate=True),
    dict(ref="C7", fp="C0805", x=37.20, y=17.20, rot=90, value="10uF", desc="충전기 BAT 커패시터", lcsc="C15850", populate=True),
    dict(ref="R5", fp="R0603", x=28.60, y=13.00, rot=90, value="2k", desc="TP4056 PROG -> 0.6 A", lcsc="C22975", populate=True),
    dict(ref="D3", fp="LED0805-RED", x=30.00, y=26.80, rot=90, value="RED", desc="CHG: 충전 중", lcsc="C84256", populate=True),
    dict(ref="R3", fp="R0603", x=27.20, y=27.40, rot=0, value="1k", desc="CHG LED 전류제한", lcsc="C21190", populate=True),
    dict(ref="D4", fp="LED0805-GREEN", x=34.00, y=26.80, rot=90, value="GREEN", desc="FULL: 충전 완료", lcsc="C2297", populate=True),
    dict(ref="R4", fp="R0603", x=36.80, y=27.40, rot=0, value="1k", desc="FULL LED 전류제한", lcsc="C21190", populate=True),
    # --- 전원 표시 ---
    dict(ref="D1", fp="LED0805-GREEN", x=24.00, y=26.80, rot=90, value="GREEN", desc="PWR: 노드 전원 (VUSB)", lcsc="C2297", populate=True),
    dict(ref="R1", fp="R0603", x=26.50, y=24.00, rot=0, value="2.2k", desc="PWR LED 전류제한 (1.2 mA)", lcsc="C4190", populate=True),
    # --- 배터리 전압 분압 -> A0 ---
    dict(ref="R9", fp="R0603", x=5.00, y=3.60, rot=90, value="100k", desc="SENSE -> GND", lcsc="C25803", populate=True),
    dict(ref="R8", fp="R0603", x=8.00, y=3.60, rot=90, value="100k", desc="VSYS -> SENSE (A0 = VSYS/2)", lcsc="C25803", populate=True),
    dict(ref="C8", fp="C0603", x=11.00, y=3.60, rot=90, value="100nF", desc="ADC 필터", lcsc="C14663", populate=True),
    # --- 승압 5.1 V ---
    dict(ref="C1", fp="C1206", x=39.80, y=5.60, rot=90, value="22uF", desc="승압 입력(VSYS) 커패시터", lcsc="C12891", populate=True),
    dict(ref="L1", fp="IND-SWPA4030", x=44.50, y=5.00, rot=0, value="22uH", desc="Sunlord SWPA4030S220MT 1.3 A", lcsc="C83472", populate=True),
    dict(ref="D5", fp="SMA-SS34", x=44.80, y=9.80, rot=0, value="SS34", desc="승압 정류 다이오드 (K=왼쪽=5V0)", lcsc="C8678", populate=True),
    dict(ref="U3", fp="SOT23-6-MT3608", x=50.00, y=9.00, rot=0, value="MT3608", desc="승압 컨버터 1.2 MHz, EN=IN", lcsc="C84817", populate=True),
    dict(ref="C4", fp="C1206", x=41.00, y=12.40, rot=0, value="22uF", desc="5V0 출력 커패시터", lcsc="C12891", populate=True),
    dict(ref="C5", fp="C1206", x=41.00, y=15.40, rot=0, value="22uF", desc="5V0 출력 커패시터", lcsc="C12891", populate=True),
    dict(ref="R6", fp="R0603", x=53.00, y=8.50, rot=90, value="75k", desc="FB 상단 (Vout = 0.6*(1+75/10) = 5.1 V)", lcsc="C23242", populate=True),
    dict(ref="R7", fp="R0603", x=53.00, y=5.30, rot=90, value="10k", desc="FB 하단", lcsc="C25804", populate=True),
    # --- 5V0 <-> VUSB 다이오드 쌍 ---
    dict(ref="D6", fp="SMA-SS34", x=44.00, y=22.20, rot=0, value="SS34", desc="5V0 -> XIAO 5V 핀 (역류 차단)", lcsc="C8678", populate=True),
    dict(ref="D7", fp="SMA-SS34", x=44.00, y=25.60, rot=180, value="SS34", desc="XIAO USB 5V -> 5V0 (USB 전용 모드에서 레이더 급전)", lcsc="C8678", populate=True),
    # --- 스위치 / 로드스위치 / 역삽입 보호 / PTC ---
    dict(ref="SW1", fp="SW-MSK12C02", x=54.00, y=27.20, rot=180, value="MSK12C02",
         desc="슬라이드 SPDT. 노브가 위 변 밖으로. 공통(2) = Q1 게이트, 1 = GND(ON)", lcsc="C431540", populate=True),
    dict(ref="Q1", fp="SOT23-AO3401A", x=51.00, y=16.00, rot=0, value="AO3401A", desc="P-FET 로드스위치 (ON: 게이트 GND)", lcsc="C15127", populate=True),
    dict(ref="R2", fp="R0603", x=51.00, y=19.30, rot=0, value="100k", desc="Q1 게이트 풀업 (OFF 보장)", lcsc="C25803", populate=True),
    dict(ref="Q2", fp="SOT23-AO3401A", x=55.30, y=17.90, rot=180, value="AO3401A", desc="P-FET 역삽입 보호 (게이트 GND)", lcsc="C15127", populate=True),
    dict(ref="F1", fp="F1206", x=59.30, y=17.90, rot=0, value="PTC 1.1A", desc="Littelfuse 1206L110THYR 리셋터블 퓨즈", lcsc="C126818", populate=True),
]
COMP = {c["ref"]: c for c in COMPONENTS}

EXTRA_BOM = [
    dict(ref="BAT1", value="18650 3500mAh 보호회로", desc="메가캐논 (쿠팡 5578995934). 왼쪽 + 로 삽입", lcsc=""),
    dict(ref="ANT1", value="5dBi RP-SMA + IPEX 피그테일", desc="협신전자. IPEX 를 XIAO U.FL 에, RP-SMA 는 케이스 벽", lcsc=""),
]
PURCHASE_ITEMS = []

# ----------------------------------------------------------------------------
# 네트
# ----------------------------------------------------------------------------
NETS = {
    "VBAT+":   [("BT1", "2"), ("F1", "2")],
    "VBAT_PTC": [("F1", "1"), ("Q2", "3")],                                   # Q2.D
    "VBAT_F":  [("Q2", "2"), ("Q1", "2"), ("R2", "1"), ("U2", "5"), ("C7", "1")],  # Q2.S Q1.S BAT
    "GATE":    [("Q1", "1"), ("R2", "2"), ("SW1", "2")],
    "VSYS":    [("Q1", "3"), ("U3", "5"), ("U3", "4"), ("L1", "1"), ("C1", "1"), ("R8", "1")],
    "SW":      [("U3", "1"), ("L1", "2"), ("D5", "2")],
    "5V0":     [("D5", "1"), ("C4", "2"), ("C5", "2"), ("R6", "2"), ("D6", "2"), ("D7", "1"), ("J3", "VCC")],
    "FB":      [("U3", "3"), ("R6", "1"), ("R7", "2")],
    "VUSB":    [("U1", "5V"), ("D6", "1"), ("D7", "2"), ("R1", "2")],
    "LED_P":   [("R1", "1"), ("D1", "1")],
    "VBUS":    [("J4", "A4B9"), ("J4", "B4A9"), ("U2", "4"), ("U2", "8"), ("C2", "1"), ("R3", "1"), ("R4", "2")],
    "CC1":     [("J4", "A5"), ("R11", "1")],
    "CC2":     [("J4", "B5"), ("R12", "1")],
    "PROG":    [("U2", "2"), ("R5", "1")],
    "CHRG":    [("U2", "7"), ("D3", "1")],
    "LED_C":   [("R3", "2"), ("D3", "2")],
    "STDBY":   [("U2", "6"), ("D4", "2")],
    "LED_S":   [("R4", "1"), ("D4", "1")],
    "SENSE":   [("R8", "2"), ("R9", "2"), ("C8", "2"), ("U1", "D0")],
    "RTX":     [("J3", "TX"), ("U1", "D7")],
    "RRX":     [("J3", "RX"), ("U1", "D6")],
    "ROUT":    [("J3", "OUT"), ("U1", "D5")],
    "3V3":     [("U1", "3V3"), ("J7", "1")],
    "E_D1":    [("U1", "D1"), ("J7", "3")],
    "E_D2":    [("U1", "D2"), ("J7", "4")],
    "E_D3":    [("U1", "D3"), ("J7", "5")],
    "E_D4":    [("U1", "D4"), ("J7", "6")],
    "GND":     [("BT1", "1"), ("U1", "GND"), ("J3", "GND"), ("J7", "2"),
                ("J4", "A1B12"), ("J4", "B1A12"), ("J4", "13a"), ("J4", "13b"), ("J4", "14a"), ("J4", "14b"),
                ("R11", "2"), ("R12", "2"), ("U2", "1"), ("U2", "3"), ("U2", "9"), ("C2", "2"), ("C7", "2"), ("R5", "2"),
                ("D1", "2"), ("R9", "1"), ("C8", "1"), ("C1", "2"), ("U3", "2"), ("C4", "1"), ("C5", "1"), ("R7", "1"),
                ("SW1", "1"), ("Q2", "1")],
}
NO_CONNECT = [("SW1", "3"), ("SW1", "4a"), ("SW1", "4b"), ("SW1", "4c"), ("SW1", "4d"),
              ("U1", "D8"), ("U1", "D9"), ("U1", "D10"), ("U3", "6"),
              ("J4", "B8"), ("J4", "B7"), ("J4", "A6"), ("J4", "A7"), ("J4", "B6"), ("J4", "A8")]
NET_WIDTH = {"VBAT+": W_PWR, "VBAT_PTC": W_PWR, "VBAT_F": W_PWR, "VSYS": W_PWR, "SW": W_PWR,
             "5V0": W_PWR, "VUSB": W_PWR, "VBUS": W_PWR, "GND": W_GND}

# ----------------------------------------------------------------------------
# 기구 구멍 (NPTH): 모서리 M2 4개 + 부품 풋프린트의 위치결정 핀 구멍
# ----------------------------------------------------------------------------
HOLES = [
    dict(x=3.0, y=3.0, d=2.2, tag="M2"), dict(x=3.0, y=27.0, d=2.2, tag="M2"),
    dict(x=164.5, y=2.6, d=2.2, tag="M2"), dict(x=164.5, y=27.4, d=2.2, tag="M2"),
]

# ----------------------------------------------------------------------------
# 실크 (틀리면 부품이 죽는 표시 + 조립 안내)
# ----------------------------------------------------------------------------
SILK_TOP = [
    ("text", 38.9, 1.2, 1.1, "CHG"),                        # 충전 USB-C
    ("text", 22.9, 28.9, 0.8, "PWR"), ("text", 28.9, 28.9, 0.8, "CHG"), ("text", 32.7, 28.9, 0.8, "FULL"),
    ("text", 48.3, 23.2, 0.9, "OFF"), ("text", 56.3, 23.2, 0.9, "ON"),
    ("text", 62.6, 20.6, 2.2, "+"), ("text", 145.6, 20.6, 2.2, "-"),
    ("text", 151.0, 1.6, 0.8, "PIN: TX RX OUT GND VCC"),
    ("text", 151.0, 27.3, 0.9, "RADAR  ANT SIDE UP"),
    ("text", 5.7, 28.6, 0.7, "3V3"), ("text", 8.2, 28.6, 0.7, "GND"), ("text", 11.1, 28.6, 0.7, "D1"),
    ("text", 13.6, 28.6, 0.7, "D2"), ("text", 16.2, 28.6, 0.7, "D3"), ("text", 18.7, 28.6, 0.7, "D4"),
    ("text", 13.2, 1.2, 0.8, "A0=VBAT/2"),
    ("text", 70.0, 1.2, 1.0, f"{TITLE} {REV}"), ("text", 118.0, 1.2, 1.0, "PKNU GROUNDING 2026"),
    ("text", 62.6, 26.4, 0.9, "18650"),
]
SILK_BOT = [("text", 110.0, 26.0, 1.5, f"{TITLE} {REV}  PCBA  PKNU GROUNDING")]

SCH_NOTES = [
    f"{TITLE} {REV} - Wi-Fi CSI + 24GHz radar node, JLCPCB PCBA (hand-solder only U1 XIAO and J3 radar)",
    "Power: BT1+ -> F1 PTC -> Q2 (reverse-battery P-FET) -> VBAT_F -> Q1 load switch (SW1 pulls gate low) -> VSYS",
    "VSYS -> U3 MT3608 boost 5.1V -> 5V0 -> J3 radar VCC; 5V0 -> D6 -> VUSB (XIAO 5V pin = its VBUS/buck input)",
    "Charging: J4 USB-C VBUS -> U2 TP4056 (0.6A) -> VBAT_F. D7: XIAO USB 5V -> 5V0 for USB-only bench mode.",
]


# ----------------------------------------------------------------------------
def board_outline(w=BOARD_W, h=BOARD_H, r=BOARD_CORNER_R):
    return [("line", r, 0.0, w - r, 0.0), ("arc", w - r, r, r, -90.0, 0.0), ("line", w, r, w, h - r),
            ("arc", w - r, h - r, r, 0.0, 90.0), ("line", w - r, h, r, h), ("arc", r, h - r, r, 90.0, 180.0),
            ("line", 0.0, h - r, 0.0, r), ("arc", r, r, r, 180.0, 270.0)]


OUTLINE = board_outline()


def xf(comp, lx, ly):
    a = math.radians(comp["rot"])
    ca, sa = math.cos(a), math.sin(a)
    return (comp["x"] + lx * ca - ly * sa, comp["y"] + lx * sa + ly * ca)


# 풋프린트의 NPTH 구멍을 보드 좌표로 HOLES 에 합친다
for _c in COMPONENTS:
    for _h in FOOTPRINTS[_c["fp"]].get("holes", []):
        _x, _y = xf(_c, _h["x"], _h["y"])
        HOLES.append(dict(x=round(_x, 4), y=round(_y, 4), d=_h["d"], tag=f"{_c['ref']} peg",
                          clr=_h.get("clr", DRC_MIN_EDGE_CLEARANCE)))


def pad_positions():
    out = {}
    net_of = {}
    for net, members in NETS.items():
        for ref, pin in members:
            net_of[(ref, pin)] = net
    for c in COMPONENTS:
        fp = FOOTPRINTS[c["fp"]]
        for (name, lx, ly, drill, dia, shape) in fp["pads_tht"]:
            x, y = xf(c, lx, ly)
            out[(c["ref"], name)] = dict(x=round(x, 4), y=round(y, 4), drill=drill, dia=dia, shape=shape, kind="tht",
                                         w=dia, h=dia, rot=c["rot"], net=net_of.get((c["ref"], name)))
        for (name, lx, ly, pw, ph) in fp["pads_smd"]:
            x, y = xf(c, lx, ly)
            w, h = (pw, ph) if c["rot"] % 180 == 0 else (ph, pw)
            out[(c["ref"], name)] = dict(x=round(x, 4), y=round(y, 4), drill=0.0, dia=0.0, shape="rect", kind="smd",
                                         w=w, h=h, rot=c["rot"], net=net_of.get((c["ref"], name)))
    return out


PADS = pad_positions()

# 네트 정의 무결성: 존재하지 않는 핀을 참조하면 즉시 실패
for _net, _members in NETS.items():
    for _ref, _pin in _members:
        assert (_ref, _pin) in PADS, f"NET {_net}: unknown pad {_ref}.{_pin}"
for _ref, _pin in NO_CONNECT:
    assert (_ref, _pin) in PADS, f"NO_CONNECT: unknown pad {_ref}.{_pin}"
_assigned = {k for k, v in PADS.items() if v["net"]} | set(NO_CONNECT)
_unassigned = [k for k in PADS if k not in _assigned]
assert not _unassigned, f"pads without net/NC: {_unassigned}"

# ----------------------------------------------------------------------------
# 손배선 스텁: USB-C 0.5 mm 피치 패드는 자동배선기의 보수적 클리어런스(0.23)로는
# 진입할 수 없다. 각 패드에서 위로 빠져나오는 짧은 스텁을 직접 그려 두면 라우터가
# 스텁 끝에 이어 붙인다 (autoroute.py 가 PRE_TRACES 를 기존 동박으로 읽는다).
# ----------------------------------------------------------------------------
PRE_TRACES = [
    ("VBUS", TOP, 0.45, [(30.6, 6.545), (30.6, 8.0)]),
    ("VBUS", TOP, 0.45, [(35.4, 6.545), (35.4, 8.9)]),
    ("GND",  TOP, 0.45, [(29.8, 6.545), (29.8, 8.0)]),
    ("GND",  TOP, 0.45, [(36.2, 6.545), (36.2, 8.0)]),
    ("CC1",  TOP, 0.30, [(31.75, 6.545), (31.75, 8.547)]),
    ("CC2",  TOP, 0.30, [(34.75, 6.545), (34.75, 7.6), (34.2, 8.15), (34.2, 8.547)]),
]

# ----------------------------------------------------------------------------
# 배선: autoroute.py 가 생성한 routes.py (PRE_TRACES 포함)
# ----------------------------------------------------------------------------
try:
    from routes import TRACES, VIAS   # noqa: E402
except ImportError:
    TRACES, VIAS = list(PRE_TRACES), []


def split_traces(traces=None, eps=1e-6):
    if traces is None:
        traces = TRACES
    segs = []
    for (net, layer, w, pts) in traces:
        for i in range(len(pts) - 1):
            segs.append([net, layer, w, pts[i], pts[i + 1]])
    verts = {}
    for (net, layer, w, pts) in traces:
        verts.setdefault((net, layer), set()).update(pts)
    for (net, x, y) in VIAS:
        for layer in (TOP, BOT):
            verts.setdefault((net, layer), set()).add((x, y))
    for (ref, pin), p in PADS.items():
        if p["net"] is None:
            continue
        layers = (TOP, BOT) if p["kind"] == "tht" else (TOP,)
        for layer in layers:
            verts.setdefault((p["net"], layer), set()).add((p["x"], p["y"]))
    out = []
    for (net, layer, w, a, b) in segs:
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        cuts = []
        if L2 > eps:
            for (px, py) in verts.get((net, layer), ()):
                t = ((px - ax) * dx + (py - ay) * dy) / L2
                if eps < t < 1 - eps:
                    qx, qy = ax + t * dx, ay + t * dy
                    if math.hypot(px - qx, py - qy) < 1e-6:
                        cuts.append(t)
        cuts = sorted(set(cuts))
        prev = a
        for t in cuts:
            pt = (ax + t * dx, ay + t * dy)
            out.append((net, layer, w, prev, pt))
            prev = pt
        out.append((net, layer, w, prev, b))
    return out
