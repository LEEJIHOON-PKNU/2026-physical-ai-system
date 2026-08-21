"""
CSI-NODE-PWR v3.0  --  Wi-Fi CSI + 24 GHz 레이더 노드 메인보드 (스틱형, 160 x 30 mm)

v2.2(전원 캐리어)에서 "소자만 납땜하면 완성되는" 보드로 확장했다:
  * LD2410C-P 레이더가 보드에 직접 꽂힌다 (J3, 1.27 mm 5핀)  -> 배선 0
  * MT3608 승압으로 레이더에 규격 5 V 공급 (배터리 3.0~4.2 V 전 구간)
  * TP4056 1 A 급 충전기 내장: XIAO의 USB-C(VBUS)에서 급전, Rprog 2k = 0.58 A
    (XIAO 내장 충전기 100 mA의 6배, 스위치 OFF 상태에서도 충전)
  * 배터리 전압 분압 -> XIAO A0
  * 키트 부품용 EXP 헤더 (3V3/D1/D2/GND/D4/D5/5V0): PIR, 부저, I2C OLED
  * 안테나는 케이스 끝벽의 RP-SMA 벌크헤드 -> 보드에는 U.FL 피그테일만 지나간다

이 파일이 단일 소스다. 배선(TRACES/VIAS)은 autoroute.py 가 생성해 routes_v3.py 에
쓰고, 여기서 import 한다.  치수 mm, 원점 보드 좌하단.

전원 경로
    BT1.+ ──┬── U2.BAT (TP4056 충전, 스위치와 무관)
            └── F1(PTC 1.1A) ── Q1.S ─╢P-FET╟─ Q1.D ── VSYS ──┬── J2.1 → XIAO BAT+
                                                              ├── C1 22u
                                                              ├── R8/R9 분압 → U1.D0 (A0)
                                                              └── U3 MT3608 + L1/D5/C4 → 5V0 ── J3.VCC(레이더), EXP
    SW1 은 Q1 게이트만 당긴다 (R2 100k 풀업, 37 µA).  VBUS(U1.5V) → U2.VCC/CE, R3/R4(LED).
"""
import math
import os

# ----------------------------------------------------------------------------
# 보드 / 제조 파라미터 (JLCPCB 2-layer 표준)
# ----------------------------------------------------------------------------
BOARD_W, BOARD_H = 160.0, 30.0
BOARD_CORNER_R = 2.0
BOARD_THICKNESS = 1.6
COPPER_OZ = 1

DRC_MIN_CLEARANCE = 0.20
DRC_MIN_TRACE = 0.127
DRC_MIN_DRILL = 0.30
DRC_MIN_ANNULAR = 0.13
DRC_MIN_EDGE_CLEARANCE = 0.30

TITLE = "CSI-NODE-PWR"
REV = "v3.0"
CY = BOARD_H / 2.0            # 15.0

W_PWR = 0.60
W_GND = 0.60
W_BUS = 1.00
W_SIG = 0.30
TOP, BOT = 1, 16
VIA_DRILL, VIA_DIA = 0.40, 0.80

# ----------------------------------------------------------------------------
# 풋프린트  (pads_tht: name,x,y,drill,dia,shape / pads_smd: name,x,y,w,h)
#   실크는 패드 마스크(+0.05) 바깥 0.3 mm 이상.
# ----------------------------------------------------------------------------
def _rect(x1, y1, x2, y2):
    return [("line", x1, y1, x2, y1), ("line", x2, y1, x2, y2),
            ("line", x2, y2, x1, y2), ("line", x1, y2, x1, y1)]


FOOTPRINTS = {}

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
    courtyard=(-8.9, -11.8, 8.9, 12.0))

_H_BODY_L, _H_BODY_W, _H_HALF, _H_PADX = 77.1, 20.7, 38.55, 40.0
FOOTPRINTS["HOLDER-18650-SMT-BB521"] = dict(
    pads_tht=[], pads_smd=[("+", -_H_PADX, 0.0, 6.0, 9.0), ("-", +_H_PADX, 0.0, 6.0, 9.0)],
    silk=[("line", -37.5, +_H_BODY_W / 2, +37.5, +_H_BODY_W / 2),
          ("line", -37.5, -_H_BODY_W / 2, +37.5, -_H_BODY_W / 2),
          ("line", -_H_HALF, +5.2, -_H_HALF, +_H_BODY_W / 2), ("line", -_H_HALF, -5.2, -_H_HALF, -_H_BODY_W / 2),
          ("line", +_H_HALF, +5.2, +_H_HALF, +_H_BODY_W / 2), ("line", +_H_HALF, -5.2, +_H_HALF, -_H_BODY_W / 2)],
    courtyard=(-44.1, -_H_BODY_W / 2, 44.1, _H_BODY_W / 2))

FOOTPRINTS["HDR-1X2-254"] = dict(
    pads_tht=[("1", 0.0, +1.27, 1.00, 1.70, "square"), ("2", 0.0, -1.27, 1.00, 1.70, "round")],
    pads_smd=[], silk=[], courtyard=(-1.27, -2.54, 1.27, 2.54))


def _hdr_row(n, pitch, drill, dia, names=None):
    """1xN 헤더, x 방향 배열, 1번이 -x."""
    pads = []
    for i in range(n):
        x = (i - (n - 1) / 2.0) * pitch
        nm = names[i] if names else str(i + 1)
        pads.append((nm, x, 0.0, drill, dia, "square" if i == 0 else "round"))
    return pads


FOOTPRINTS["HDR-1X7-254"] = dict(pads_tht=_hdr_row(7, 2.54, 1.00, 1.70), pads_smd=[], silk=[], courtyard=(-9.0, -1.3, 9.0, 1.3))

# LD2410C-P: 1.27 mm 5핀 (TX RX OUT GND VCC), 핀은 모듈의 긴 변 쪽. 모듈 22 x 16,
# 핀 열이 +y 변에서 1.2 mm 안쪽이라 본체 윤곽은 y -14.8 .. +1.2 에 그린다.
FOOTPRINTS["LD2410C-P"] = dict(
    pads_tht=_hdr_row(5, 1.27, 0.70, 1.05, ["TX", "RX", "OUT", "GND", "VCC"]), pads_smd=[],
    silk=_rect(-11.0, -14.8, 11.0, 1.2) + [("line", -11.0, -14.8, -9.0, -14.8)],
    courtyard=(-11.0, -14.8, 11.0, 1.2))

FOOTPRINTS["SW-TOGGLE-AT1D-2M3"] = dict(
    pads_tht=[("1", 0.0, +2.54, 1.05, 1.90, "square"), ("2", 0.0, 0.0, 1.05, 1.90, "round"), ("3", 0.0, -2.54, 1.05, 1.90, "round")],
    pads_smd=[], silk=[("line", -2.9, -4.2, -2.9, 4.2), ("line", 2.9, -4.2, 2.9, 4.2)], courtyard=(-2.9, -4.2, 2.9, 4.2))

FOOTPRINTS["SOT23"] = dict(          # Q1: 1=G 2=S 3=D
    pads_tht=[], pads_smd=[("G", -0.95, -1.10, 1.10, 1.50), ("S", +0.95, -1.10, 1.10, 1.50), ("D", 0.0, +1.10, 1.10, 1.50)],
    silk=[("line", 2.0, -1.6, 2.0, 1.6), ("circle", -2.5, -2.4, 0.22)], courtyard=(-2.5, -2.4, 2.0, 1.9))

FOOTPRINTS["SOT23-6"] = dict(        # U3 MT3608: 1 SW 2 GND 3 FB 4 EN 5 VIN 6 NC
    pads_tht=[], pads_smd=[("SW", -0.95, -1.25, 0.65, 1.20), ("GND", 0.0, -1.25, 0.65, 1.20), ("FB", 0.95, -1.25, 0.65, 1.20),
                           ("EN", 0.95, 1.25, 0.65, 1.20), ("VIN", 0.0, 1.25, 0.65, 1.20), ("NC", -0.95, 1.25, 0.65, 1.20)],
    silk=[("circle", -1.9, -1.9, 0.2)],
    courtyard=(-1.8, -2.5, 1.8, 2.0))

_sop8 = []
for _i in range(4):
    _x = -1.905 + _i * 1.27
    _sop8.append((str(_i + 1), _x, -2.70, 0.60, 1.50))
for _i in range(4):
    _x = 1.905 - _i * 1.27
    _sop8.append((str(_i + 5), _x, +2.70, 0.60, 1.50))
FOOTPRINTS["SOP8"] = dict(           # U2 TP4056 ESOP-8: 1 TEMP 2 PROG 3 GND 4 VCC 5 BAT 6 STDBY 7 CHRG 8 CE + EP(GND)
    pads_tht=[], pads_smd=_sop8 + [("EP", 0.0, 0.0, 3.0, 2.3)],
    silk=[("line", -2.8, -1.5, -2.8, 1.5), ("line", 2.8, -1.5, 2.8, 1.5), ("circle", -3.4, -1.2, 0.22)],
    courtyard=(-3.0, -3.6, 3.0, 3.6))

FOOTPRINTS["SMA"] = dict(            # D5 SS34: A -x, K +x (캐소드 띠 +x)
    pads_tht=[], pads_smd=[("A", -2.2, 0.0, 2.0, 1.8), ("K", 2.2, 0.0, 2.0, 1.8)],
    silk=[("line", 3.5, -1.0, 3.5, 1.0)],
    courtyard=(-3.6, -1.35, 3.6, 1.35))

FOOTPRINTS["L5050"] = dict(          # 5x5 실드 인덕터 (Sunlord SWPA5040S 등)
    pads_tht=[], pads_smd=[("1", -2.0, 0.0, 1.8, 4.6), ("2", 2.0, 0.0, 1.8, 4.6)],
    silk=[("line", -3.3, 2.75, 3.3, 2.75), ("line", -3.3, -2.75, 3.3, -2.75)], courtyard=(-3.3, -2.75, 3.3, 2.75))

FOOTPRINTS["R0805"] = dict(pads_tht=[], pads_smd=[("1", -0.95, 0, 1.20, 1.40), ("2", +0.95, 0, 1.20, 1.40)],
                           silk=[], courtyard=(-1.9, -1.05, 1.9, 1.05))
FOOTPRINTS["LED0805"] = dict(pads_tht=[], pads_smd=[("A", -0.95, 0, 1.20, 1.40), ("K", +0.95, 0, 1.20, 1.40)],
                             silk=[("line", 1.9, 0.9, 1.9, -0.9)],
                             courtyard=(-1.9, -1.05, 1.9, 1.05))
FOOTPRINTS["C1206"] = dict(pads_tht=[], pads_smd=[("1", -1.55, 0, 1.50, 1.80), ("2", +1.55, 0, 1.50, 1.80)],
                           silk=[], courtyard=(-2.4, -1.25, 2.4, 1.25))
FOOTPRINTS["F1812"] = dict(pads_tht=[], pads_smd=[("1", -2.10, 0, 1.50, 3.20), ("2", +2.10, 0, 1.50, 3.20)],
                           silk=[], courtyard=(-3.1, -2.05, 3.1, 2.05))

# ----------------------------------------------------------------------------
# 부품 배치  (ref, fp, x, y, rot, value, desc, lcsc, populate)
#   0~23  U1 XIAO (USB-C 가 x=0 쪽), EXP 헤더 보드 아래변
#   23~49 전원: SW1 / Q1,F1,R2,C1 / TP4056 충전 / MT3608 승압 / LED 3개
#   49.5~135.5 BT1 홀더 (랜드 52.5 / 132.5)
#   136.5~158.5 J3 레이더 모듈, 위변에 EXP 헤더와 GND 배선
# ----------------------------------------------------------------------------
COMPONENTS = [
    dict(ref="U1", fp="XIAO-THT-2X7", x=12.50, y=CY, rot=90, value="XIAO ESP32-C6",
         desc="핀헤더 납땜형 XIAO 직접 실장. USB-C 가 보드 왼쪽 끝", lcsc="", populate=True),
    dict(ref="J2", fp="HDR-1X2-254", x=12.50, y=CY, rot=0, value="B+/B-",
         desc="XIAO 뒷면 배터리 패드로 가는 2 가닥 (1=B+, 2=B-)", lcsc="", populate=True),
    dict(ref="J7", fp="HDR-1X7-254", x=12.50, y=2.50, rot=0, value="EXP",
         desc="키트 확장: 3V3 D1(PIR) D2(BUZ) GND D4(SDA) D5(SCL) 5V0", lcsc="", populate=True),
    # --- 스위치 / FET ---
    dict(ref="SW1", fp="SW-TOGGLE-AT1D-2M3", x=31.00, y=CY, rot=0, value="AT1D-2M3",
         desc="서브미니어처 토글 SPDT. 게이트 전용(37uA). 3번 방향=ON", lcsc="", populate=True),
    dict(ref="Q1", fp="SOT23", x=44.50, y=13.50, rot=180, value="AO3401A",
         desc="P-ch MOSFET -30V/-4A 하이사이드 로드스위치", lcsc="C15127", populate=True),
    dict(ref="R2", fp="R0805", x=41.00, y=19.90, rot=180, value="100k",
         desc="Q1 게이트 풀업 (OFF 보장)", lcsc="C149504", populate=True),
    dict(ref="F1", fp="F1812", x=44.50, y=22.00, rot=90, value="PTC 1.1A",
         desc="Bourns MF-MSMF110-2 리셋터블 퓨즈 1812 hold 1.1A", lcsc="C89647", populate=True),
    dict(ref="C1", fp="C1206", x=47.00, y=9.50, rot=90, value="22uF/10V",
         desc="VSYS 벌크", lcsc="C12891", populate=True),
    # --- 전원 표시 LED ---
    dict(ref="R1", fp="R0805", x=25.00, y=20.50, rot=0, value="4.7k", desc="전원 LED 전류제한", lcsc="C17673", populate=True),
    dict(ref="D1", fp="LED0805", x=29.00, y=20.50, rot=0, value="GREEN", desc="전원 표시 (NCD0805G1)", lcsc="C84260", populate=True),
    # --- TP4056 충전기 (VBUS = XIAO USB-C) ---
    dict(ref="U2", fp="SOP8", x=33.50, y=23.50, rot=0, value="TP4056",
         desc="Li-ion 충전기 ESOP-8 (바닥 패드 GND). VBUS(USB) 입력, Rprog 2k = 0.58A", lcsc="C725790", populate=True),
    dict(ref="C2", fp="R0805", x=39.00, y=23.50, rot=90, value="10uF/10V",
         desc="충전기 입력 커패시터 0805 (CL21A106KOQNNNE)", lcsc="C1713", populate=True),
    dict(ref="R5", fp="R0805", x=32.87, y=18.20, rot=90, value="2.0k", desc="TP4056 PROG: 0.58 A", lcsc="C17604", populate=True),
    dict(ref="R3", fp="R0805", x=27.40, y=28.30, rot=0, value="1k", desc="CHRG LED", lcsc="C17513", populate=True),
    dict(ref="D3", fp="LED0805", x=31.40, y=28.30, rot=0, value="RED", desc="충전 중 (NCD0805R1)", lcsc="C84256", populate=True),
    dict(ref="R4", fp="R0805", x=40.20, y=28.30, rot=180, value="1k", desc="STDBY LED", lcsc="C17513", populate=True),
    dict(ref="D4", fp="LED0805", x=36.20, y=28.30, rot=180, value="YELLOW", desc="충전 완료 (NCD0805Y1)", lcsc="C84261", populate=True),
    # --- MT3608 승압 5.1 V (레이더 / EXP 5V0) ---
    dict(ref="C3", fp="C1206", x=26.00, y=4.25, rot=0, value="22uF/10V", desc="승압 입력 커패시터", lcsc="C12891", populate=True),
    dict(ref="U3", fp="SOT23-6", x=30.00, y=5.50, rot=180, value="MT3608",
         desc="스텝업 컨버터 SOT23-6, 1.2 MHz", lcsc="C84817", populate=True),
    dict(ref="R7", fp="R0805", x=27.50, y=7.90, rot=90, value="10k", desc="FB 하단 (Vout = 0.6*(1+R6/R7))", lcsc="C17414", populate=True),
    dict(ref="R6", fp="R0805", x=30.30, y=9.40, rot=90, value="75k", desc="FB 상단 -> 5.1 V", lcsc="C17819", populate=True),
    dict(ref="L1", fp="L5050", x=35.50, y=5.00, rot=0, value="22uH",
         desc="Sunlord SWPA5040S220MT 5x5 실드 22uH 1.3A", lcsc="C68434", populate=True),
    dict(ref="D5", fp="SMA", x=35.00, y=9.00, rot=0, value="SS34", desc="쇼트키 3A 40V SMA", lcsc="C8678", populate=True),
    dict(ref="C4", fp="C1206", x=41.60, y=9.00, rot=0, value="22uF/10V", desc="5V0 출력 커패시터", lcsc="C12891", populate=True),
    # --- 배터리 전압 분압 ---
    dict(ref="R8", fp="R0805", x=17.00, y=11.50, rot=0, value="100k", desc="VSYS -> SENSE", lcsc="C149504", populate=True),
    dict(ref="R9", fp="R0805", x=7.00, y=11.50, rot=0, value="100k", desc="SENSE -> GND (A0 = VSYS/2)", lcsc="C149504", populate=True),
    # --- 홀더 / 레이더 ---
    dict(ref="BT1", fp="HOLDER-18650-SMT-BB521", x=92.50, y=CY, rot=0, value="18650 SMT",
         desc="쿠팡 18650 SMT 클립 홀더 (BB521 호환). 양 끝 러그를 랜드에 납땜", lcsc="", populate=True),
    dict(ref="J3", fp="LD2410C-P", x=147.50, y=21.50, rot=0, value="LD2410C-P",
         desc="24 GHz 레이더 모듈 핀 5개를 직접 납땜. 안테나 면 = 위", lcsc="", populate=True),
]
COMP = {c["ref"]: c for c in COMPONENTS}

EXTRA_BOM = [
    dict(ref="BAT1", value="18650 3500mAh 보호회로", desc="메가캐논 (쿠팡 5578995934)", lcsc=""),
    dict(ref="ANT1", value="5dBi RP-SMA + IPEX 피그테일", desc="협신전자 3157197712. 케이스 끝벽 벌크헤드", lcsc=""),
    dict(ref="W1", value="28AWG 2가닥", desc="J2 -> XIAO 뒷면 BAT 패드", lcsc=""),
]
PURCHASE_ITEMS = []   # v3 는 JLCPCB BOM(LCSC) 기준, docs/BOM_v3 참조

# ----------------------------------------------------------------------------
# 네트
# ----------------------------------------------------------------------------
EXP = {"1": "3V3", "2": "D1", "3": "D2", "4": "GND", "5": "D4", "6": "D5", "7": "5V0"}
NETS = {
    "VBAT+":  [("BT1", "+"), ("F1", "2"), ("U2", "5")],
    "VBAT_F": [("F1", "1"), ("Q1", "S"), ("R2", "1")],
    "GATE":   [("R2", "2"), ("Q1", "G"), ("SW1", "2")],
    "VSYS":   [("Q1", "D"), ("C1", "2"), ("J2", "1"), ("R8", "1"), ("C3", "2"), ("U3", "VIN"), ("U3", "EN"), ("L1", "2"), ("R1", "1")],
    "LED_A":  [("R1", "2"), ("D1", "A")],
    "SW":     [("U3", "SW"), ("L1", "1"), ("D5", "A")],
    "5V0":    [("D5", "K"), ("C4", "1"), ("R6", "2"), ("J3", "VCC"), ("J7", "7")],
    "FB":     [("U3", "FB"), ("R6", "1"), ("R7", "1")],
    "SENSE":  [("R8", "2"), ("R9", "1"), ("U1", "D0")],
    "VBUS":   [("U1", "5V"), ("U2", "4"), ("U2", "8"), ("C2", "1"), ("R3", "1"), ("R4", "1")],
    "PROG":   [("U2", "2"), ("R5", "2")],
    "CHRG":   [("U2", "7"), ("D3", "K")],
    "LED_C":  [("R3", "2"), ("D3", "A")],
    "STDBY":  [("U2", "6"), ("D4", "K")],
    "LED_S":  [("R4", "2"), ("D4", "A")],
    "RTX":    [("J3", "TX"), ("U1", "D7")],
    "RRX":    [("J3", "RX"), ("U1", "D6")],
    "ROUT":   [("J3", "OUT"), ("U1", "D3")],
    "3V3":    [("U1", "3V3"), ("J7", "1")],
    "PIR":    [("U1", "D1"), ("J7", "2")],
    "BUZ":    [("U1", "D2"), ("J7", "3")],
    "SDA":    [("U1", "D4"), ("J7", "5")],
    "SCL":    [("U1", "D5"), ("J7", "6")],
    "GND":    [("BT1", "-"), ("C1", "1"), ("D1", "K"), ("SW1", "1"), ("J2", "2"), ("U1", "GND"),
               ("U2", "1"), ("U2", "3"), ("U2", "EP"), ("C2", "2"), ("R5", "1"), ("U3", "GND"), ("C3", "1"), ("C4", "2"),
               ("R7", "2"), ("R9", "2"), ("J3", "GND"), ("J7", "4")],
}
NO_CONNECT = [("SW1", "3"), ("U1", "D8"), ("U1", "D9"), ("U1", "D10"), ("U3", "NC")]
NET_WIDTH = {"VBAT+": W_PWR, "VBAT_F": W_PWR, "VSYS": W_PWR, "5V0": W_PWR, "GND": W_GND, "VBUS": W_PWR, "SW": W_PWR}

# ----------------------------------------------------------------------------
# 기구 구멍: 피그테일/하네스 고정용 케이블타이 구멍 (레이더 옆 빈 띠)
# ----------------------------------------------------------------------------
HOLES = [
    dict(x=3.0, y=27.0, d=2.2, tag="타이/나사 M2"),
    dict(x=157.0, y=3.0, d=2.2, tag="타이/나사 M2"),
]

# ----------------------------------------------------------------------------
# 실크 (틀리면 부품이 죽는 표시 위주)
# ----------------------------------------------------------------------------
SILK_TOP = [
    ("text", 50.3, 7.5, 2.4, "+"), ("text", 132.3, 7.5, 2.4, "-"),
    ("text", 34.6, 17.0, 1.0, "OFF"), ("text", 34.6, 11.8, 1.0, "ON"),
    ("text", 14.3, 16.8, 1.0, "B+"), ("text", 14.3, 12.2, 1.0, "B-"),
    ("text", 26.2, 18.4, 0.9, "PWR"), ("text", 27.6, 26.2, 0.8, "CHG"), ("text", 36.2, 26.2, 0.8, "FULL"),
    ("text", 136.8, 24.2, 1.0, "TX RX OUT GND VCC"),
    ("text", 139.5, 9.6, 1.2, "LD2410C-P  ANT UP"),
    ("text", 1.4, 5.0, 0.8, "3V3 D1  D2  GND D4  D5  5V"),
    ("text", 56.5, 26.2, 1.2, f"{TITLE} {REV}"),
]
SILK_BOT = [("text", 100.0, 26.0, 1.5, f"{TITLE} {REV}  PKNU GROUNDING")]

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

# ----------------------------------------------------------------------------
# 배선: autoroute.py 가 생성한 routes_v3.py
# ----------------------------------------------------------------------------
try:
    from routes_v3 import TRACES, VIAS   # noqa: E402
except ImportError:
    TRACES, VIAS = [], []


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
