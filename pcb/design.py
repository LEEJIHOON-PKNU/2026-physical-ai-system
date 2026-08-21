"""
CSI-NODE-PWR v2.2  --  Wi-Fi CSI 노드 전원 캐리어 보드 (스틱형)

  Seeed XIAO ESP32-C6
  + Coms BB521  18650 홀더 (SMT 솔더러그형, 전선 없음)   devicemart 12766763
  + Samsung SDI 18650 볼록형(button-top) 셀              devicemart 15669309
  + AT1D-2M3   서브미니어처 토글 스위치 (SPDT, 50mA)     devicemart 5444
  + A24-HABUF-P5I  2.1dBi U.FL 피그테일 안테나(5in)      devicemart 12043

이 파일이 단일 소스(single source of truth)다.
여기 정의된 형상에서 Eagle(.sch/.brd), Gerber/Excellon, BOM/CPL, DRC, 미리보기가
전부 파생된다.  치수 단위는 전부 mm, 원점은 보드 좌하단 (0,0).

--- v1.0 대비 바뀐 점과 그 이유 ------------------------------------------------
1) 배터리 홀더가 BB521 로 변경됨.  실물 사진 확인 결과 **전선이 없고** 양 끝에
   납작한 황동 솔더러그가 밖으로 뻗어 있는 SMT 실장형이다 (본체 77.1 x 20.7 x 18).
   -> 나사단자대(J1) 를 없애고, 러그가 얹히는 대형 SMD 랜드(6.0 x 9.0) 2 개로
      바꿨다.  러그가 본체 끝에서 얼마나 나오는지 개체차가 있어(약 2~5mm)
      랜드를 본체 끝 안쪽 0.55mm ~ 바깥 5.45mm 까지 길게 잡아 흡수한다.

2) 스위치가 AT1D-2M3 로 변경됨.  제조 도면상 **정격 50mA / 48V AC/DC 인
   신호용**이다.  XIAO 는 Wi-Fi 송신 피크에서 수백 mA 를 요구하므로 스위치를
   전원 경로에 직접 넣으면 접점 정격을 넘는다.
   -> 스위치는 P-ch MOSFET(Q1) 의 **게이트만** 흔든다.  스위치에 흐르는 전류는
      R2(100k) 를 통한 약 37uA 뿐이다 (정격의 0.07%).
      Q1 의 바디다이오드는 D->S 방향이라 OFF 일 때 배터리->부하는 차단된다.
      반대 방향은 바디다이오드를 거치므로 정상 충전 전압을 보장하지 않는다.
      따라서 USB 충전 중에는 반드시 스위치를 ON 으로 둔다.

3) 폼팩터를 143 x 25mm 스틱형으로 바꿨다 ("USB 랜카드" 형태).
   왼쪽 끝 = XIAO 의 USB-C, 오른쪽 끝 = 안테나.
   U.FL 피그테일은 Digi 공식 사양 5in(127mm), 디바이스마트 상세 표기는 약
   120mm 이다. XIAO 의 U.FL 소켓(x 약 23) 에서 안테나 고정위치(x 약 132)
   까지 약 109mm 이므로 짧은 표기값 기준으로도 닿는다.

4) 실크스크린에서 설명문/안내문을 전부 제거했다.  극성(+/-), ON/OFF,
   B+/B-, ANT 같이 **잘못 조립하면 부품이 죽는 표시만** 남겼다.

전원 경로
    BT1.+ -> F1 (PTC 1.1A) -> Q1.S
    Q1.D  -> VSYS -> C1(22uF) / R1+D1(전원LED) / J2.1(B+)
    Q1.G  -> R2(100k) -> Q1.S  (풀업 = OFF)
    Q1.G  -> SW1.2(common);  SW1.1 -> GND (ON),  SW1.3 -> 미접속 (OFF)
    BT1.- -> GND -> J2.2(B-) / U1.GND / D1.K / C1.2 / SW1.1

    J2 (B+/B-) 에서 XIAO 뒷면 배터리 패드로 가는 2 가닥이 실제 급전선이다.
    J2 는 XIAO 풋프린트 안쪽(핀열 사이)에 있어 보드 길이를 잡아먹지 않는다.
"""

# ----------------------------------------------------------------------------
# 보드 / 제조 파라미터 (JLCPCB 2-layer 표준 공정)
# ----------------------------------------------------------------------------
BOARD_W, BOARD_H = 143.0, 25.0
BOARD_CORNER_R = 2.0
BOARD_THICKNESS = 1.6
COPPER_OZ = 1

# JLCPCB 표준 공정 한계 (2층, 1oz)
DRC_MIN_CLEARANCE = 0.20      # copper-copper
DRC_MIN_TRACE = 0.127         # 5 mil
DRC_MIN_DRILL = 0.30
DRC_MIN_ANNULAR = 0.13
DRC_MIN_EDGE_CLEARANCE = 0.30  # copper -> board outline

TITLE = "CSI-NODE-PWR"
REV = "v2.2"

CY = BOARD_H / 2.0            # 보드 중심선 y = 12.5

# ----------------------------------------------------------------------------
# 배선 폭
# ----------------------------------------------------------------------------
W_PWR = 0.80    # 배터리 주 전원 경로
W_GND = 1.00    # GND
W_BUS = 1.50    # GND 간선 (홀더 밑을 가로지르는 100mm 구간)
W_SIG = 0.30    # 신호

TOP, BOT = 1, 16

VIA_DRILL, VIA_DIA = 0.40, 0.80

# ----------------------------------------------------------------------------
# 풋프린트 정의
#   pads_tht : (name, x, y, drill, dia, shape)      shape: 'round' | 'square'
#   pads_smd : (name, x, y, w, h)
#   silk     : ('line', x1,y1,x2,y2) | ('circle', x,y,r) | ('text', x,y,size,str)
#   좌표는 부품 원점 기준(회전 전)
#
#   실크는 반드시 패드 솔더마스크(패드 + 0.05) 바깥으로 0.3mm 이상 띄운다.
#   (Fusion Electronics 의 Soldermask-Silkscreen DRC 를 통과시키기 위함)
# ----------------------------------------------------------------------------

def _rect(x1, y1, x2, y2):
    return [("line", x1, y1, x2, y1), ("line", x2, y1, x2, y2),
            ("line", x2, y2, x1, y2), ("line", x1, y2, x1, y1)]


FOOTPRINTS = {}

# --- Seeed XIAO 시리즈 공식 through-hole 랜드패턴 -----------------------------
#     보드 외형 21.0 x 17.8, 2x7, 피치 2.54, 열간격 15.25, 드릴 ø1.0
#     (Seeed "XIAO Series Package and PCB Design" p.7)
#     로컬 좌표: USB-C 가 +Y 방향.  좌열 D0..D6, 우열 5V,GND,3V3,D10,D9,D8,D7
#     U.FL 소켓은 USB-C 반대쪽 끝(-Y) 상면에 있다.
_XIAO_PINS_L = ["D0", "D1", "D2", "D3", "D4", "D5", "D6"]
_XIAO_PINS_R = ["5V", "GND", "3V3", "D10", "D9", "D8", "D7"]
_xiao_pads = []
for _i, _n in enumerate(_XIAO_PINS_L):
    _xiao_pads.append((_n, -7.625, 7.62 - _i * 2.54, 1.00, 1.70,
                       "square" if _i == 0 else "round"))
for _i, _n in enumerate(_XIAO_PINS_R):
    _xiao_pads.append((_n, +7.625, 7.62 - _i * 2.54, 1.00, 1.70, "round"))

FOOTPRINTS["XIAO-THT-2X7"] = dict(
    pads_tht=_xiao_pads,
    pads_smd=[],
    silk=_rect(-8.9, -10.5, 8.9, 10.5) + [
        # USB-C 커넥터 위치 표시 (+Y 끝단)
        ("line", -3.5, 10.5, -3.5, 12.0), ("line", 3.5, 10.5, 3.5, 12.0),
        ("line", -3.5, 12.0, 3.5, 12.0),
        # U.FL 소켓 위치 표시 (-Y 끝단)
        ("line", -2.0, -10.5, -2.0, -11.8), ("line", 2.0, -10.5, 2.0, -11.8),
        ("line", -2.0, -11.8, 2.0, -11.8),
    ],
    courtyard=(-8.9, -11.8, 8.9, 12.0),
)

# --- Coms BB521 / BeiLaMoo PA18650*1-SMT  18650 홀더 --------------------------
#     본체 77.1(L) x 20.7(W) x 18.0(H).  양 끝에 납작한 황동 솔더러그가
#     바깥으로 뻗어 있고 그 러그를 PCB 랜드에 그대로 납땜한다 (전선 없음).
#     러그 돌출량이 개체차가 크므로(약 2~5mm) 랜드를 넉넉히 잡는다:
#     동형 홀더 제조 도면의 권장 패드 외곽 길이는 86.0mm 이다:
#       랜드 6.0(X) x 9.0(Y), 중심 x = ±40.0 (외곽 -43~+43 = 86mm)
#       -> 본체 끝(±38.55) 기준 안쪽 1.55mm ~ 바깥 4.45mm 를 덮는다.
_H_BODY_L, _H_BODY_W = 77.1, 20.7
_H_HALF = _H_BODY_L / 2.0          # 38.55
_H_PADX = 40.0
FOOTPRINTS["HOLDER-18650-SMT-BB521"] = dict(
    pads_tht=[],
    pads_smd=[("+", -_H_PADX, 0.0, 6.0, 9.0),
              ("-", +_H_PADX, 0.0, 6.0, 9.0)],
    # 본체 윤곽: 긴 변 2 줄 + 끝단 짧은 눈금.  랜드 마스크(±4.55, x 37.95~44.05)
    # 를 절대 건드리지 않도록 눈금은 y 5.2~10.35 구간에만 그린다.
    silk=[("line", -37.5, +_H_BODY_W / 2, +37.5, +_H_BODY_W / 2),
          ("line", -37.5, -_H_BODY_W / 2, +37.5, -_H_BODY_W / 2),
          ("line", -_H_HALF, +5.2, -_H_HALF, +_H_BODY_W / 2),
          ("line", -_H_HALF, -5.2, -_H_HALF, -_H_BODY_W / 2),
          ("line", +_H_HALF, +5.2, +_H_HALF, +_H_BODY_W / 2),
          ("line", +_H_HALF, -5.2, +_H_HALF, -_H_BODY_W / 2)],
    courtyard=(-44.1, -_H_BODY_W / 2, 44.1, _H_BODY_W / 2),
)

# --- 1x2 2.54mm 핀헤더 (XIAO 뒷면 배터리패드로 나가는 2 가닥) ------------------
FOOTPRINTS["HDR-1X2-254"] = dict(
    pads_tht=[("1", 0.0, +1.27, 1.00, 1.70, "square"),
              ("2", 0.0, -1.27, 1.00, 1.70, "round")],
    pads_smd=[],
    silk=[],          # XIAO 밑에 깔리므로 윤곽선은 의미가 없다
    courtyard=(-1.27, -2.54, 1.27, 2.54),
)

# --- AT1D-2M3 서브미니어처 토글 스위치 ---------------------------------------
#     SPDT ON-ON, PC 스트레이트 단자 3 개 일렬, 피치 2.54, 권장 홀 ø1.0.
#     본체 약 6.5(단자열 방향) x 5.5, 레버 포함 높이 약 13mm.
#     정격 50mA/48V AC/DC -> 게이트 제어 전용 (본 설계에서는 약 37uA).
#     제조 도면의 형명표시측 기준 레버를 3번핀 쪽으로 기울이면 1-2가 접속된다.
FOOTPRINTS["SW-TOGGLE-AT1D-2M3"] = dict(
    pads_tht=[("1", 0.0, +2.54, 1.05, 1.90, "square"),
              ("2", 0.0, +0.00, 1.05, 1.90, "round"),
              ("3", 0.0, -2.54, 1.05, 1.90, "round")],
    pads_smd=[],
    # 단자 마스크가 y ±3.54 까지 오므로 가로선은 못 긋는다. 세로선 2 줄만.
    silk=[("line", -2.9, -4.2, -2.9, +4.2),
          ("line", +2.9, -4.2, +2.9, +4.2)],
    courtyard=(-2.9, -4.2, 2.9, 4.2),
)

# --- SOT-23 (P-ch MOSFET AO3401A: 1=G, 2=S, 3=D) ------------------------------
FOOTPRINTS["SOT23"] = dict(
    pads_tht=[],
    pads_smd=[("G", -0.95, -1.10, 1.10, 1.50),
              ("S", +0.95, -1.10, 1.10, 1.50),
              ("D", +0.00, +1.10, 1.10, 1.50)],
    # 왼쪽 세로선은 GATE 비아 마스크와 겹쳐서 뺐다. 1 번핀 점 + 오른쪽 선만.
    # 점은 1 번핀(G, 좌하단) 바깥 모서리에 둔다.
    silk=[("line", +2.0, -1.6, +2.0, +1.6),
          ("circle", -2.5, -2.4, 0.22)],          # 1 번핀(G) 표시
    courtyard=(-2.5, -2.4, 2.0, 1.9),
)

# --- 0805 (R / LED) ------------------------------------------------------------
FOOTPRINTS["R0805"] = dict(
    pads_tht=[], pads_smd=[("1", -0.95, 0, 1.20, 1.40),
                           ("2", +0.95, 0, 1.20, 1.40)],
    silk=[("line", -1.9, 1.05, 1.9, 1.05), ("line", -1.9, -1.05, 1.9, -1.05)],
    courtyard=(-1.9, -1.05, 1.9, 1.05),
)
FOOTPRINTS["LED0805"] = dict(
    pads_tht=[], pads_smd=[("A", -0.95, 0, 1.20, 1.40),
                           ("K", +0.95, 0, 1.20, 1.40)],
    silk=[("line", -1.9, 1.05, 1.9, 1.05), ("line", -1.9, -1.05, 1.9, -1.05),
          ("line", 1.9, 1.05, 1.9, -1.05)],   # 캐소드 표시
    courtyard=(-1.9, -1.05, 1.9, 1.05),
)

# --- 1206 (벌크 세라믹 22uF) ----------------------------------------------------
FOOTPRINTS["C1206"] = dict(
    pads_tht=[], pads_smd=[("1", -1.55, 0, 1.50, 1.80),
                           ("2", +1.55, 0, 1.50, 1.80)],
    silk=[("line", -2.4, 1.25, 2.4, 1.25), ("line", -2.4, -1.25, 2.4, -1.25)],
    courtyard=(-2.4, -1.25, 2.4, 1.25),
)

# --- 1812 PTC 리셋터블 퓨즈 -----------------------------------------------------
#     Bourns MF-MSMF Style 1 권장 land: 각 1.5 x 3.2, 내측 간격 2.7mm.
FOOTPRINTS["F1812"] = dict(
    pads_tht=[], pads_smd=[("1", -2.10, 0, 1.50, 3.20),
                           ("2", +2.10, 0, 1.50, 3.20)],
    silk=[("line", -3.1, 2.05, 3.1, 2.05), ("line", -3.1, -2.05, 3.1, -2.05)],
    courtyard=(-3.1, -2.05, 3.1, 2.05),
)

# ----------------------------------------------------------------------------
# 부품 배치
#   (ref, footprint, x, y, rot, value, desc, lcsc, populate)
#   rot 은 도(degree), CCW.
#
#   X 배치 개요 (보드 0 ~ 143)
#     0 ~ 23    U1  XIAO (USB-C 가 왼쪽 보드 밖으로, U.FL 은 x=23 쪽)
#     23 ~ 43   전원부 (C1/F1 윗줄, R1/D1/R2/Q1 아랫줄, SW1 가운데)
#     42 ~ 128  BT1  18650 홀더 (랜드 x=45 / x=125, 본체 46.45 ~ 123.55)
#     130 ~ 143 안테나 고정부 (케이블타이 구멍 4)
# ----------------------------------------------------------------------------
COMPONENTS = [
    dict(ref="U1",  fp="XIAO-THT-2X7",   x=12.50, y=CY, rot=90,
         value="XIAO ESP32-C6",
         desc="핀헤더 납땜형 XIAO를 직접 실장. USB-C 가 보드 왼쪽 끝",
         lcsc="", populate=True),
    dict(ref="J2",  fp="HDR-1X2-254",    x=12.50, y=CY, rot=0,
         value="B+/B-",
         desc="XIAO 뒷면 배터리패드로 가는 2 가닥 (1=B+, 2=B-). XIAO 밑에 위치",
         lcsc="", populate=True),
    dict(ref="C1",  fp="C1206",          x=26.50, y=20.50, rot=0,
         value="22uF/10V",
         desc="1206 X5R 벌크. 홀더 접촉저항 + Wi-Fi 송신 피크 대응",
         lcsc="", populate=True),
    dict(ref="R1",  fp="R0805",          x=25.00, y=4.50, rot=0,
         value="4.7k",
         desc="전원 LED 전류제한 (약 0.36mA). 빼면 LED OFF",
         lcsc="C17673", populate=True),
    dict(ref="D1",  fp="LED0805",        x=29.00, y=4.50, rot=0,
         value="GREEN", desc="0805 전원표시 LED", lcsc="C72043", populate=True),
    dict(ref="SW1", fp="SW-TOGGLE-AT1D-2M3", x=30.00, y=CY, rot=0,
         value="AT1D-2M3",
         desc="서브미니어처 토글 SPDT. 게이트 전용(약 37uA). 레버 3번 방향=ON",
         lcsc="", populate=True),
    dict(ref="R2",  fp="R0805",          x=33.00, y=4.50, rot=0,
         value="100k", desc="Q1 게이트 풀업. 스위치 OFF 시 Q1 차단",
         lcsc="C17407", populate=True),
    dict(ref="Q1",  fp="SOT23",          x=37.50, y=4.50, rot=0,
         value="AO3401A",
         desc="P-ch MOSFET -30V/-4A, Rds(on) 60mR. 하이사이드 로드스위치",
         lcsc="C15127", populate=True),
    dict(ref="F1",  fp="F1812",          x=39.50, y=20.50, rot=0,
         value="PTC 1.1A", desc="리셋터블 퓨즈 1812, hold 1.1A / trip 2.2A",
         lcsc="C70058", populate=True),
    dict(ref="BT1", fp="HOLDER-18650-SMT-BB521", x=85.00, y=CY, rot=0,
         value="18650 SMT",
         desc="Coms BB521 (BeiLaMoo PA18650*1-SMT). 양 끝 솔더러그를 랜드에 납땜",
         lcsc="", populate=True),
]

COMP = {c["ref"]: c for c in COMPONENTS}

# PCB 에 실장되지 않지만 조립에 필요한 품목 (BOM 에만 나온다)
EXTRA_BOM = [
    dict(ref="BAT1", value="18650 3500mAh",
         desc="Samsung SDI 18650 볼록형(button-top). devicemart 15669309",
         lcsc=""),
    dict(ref="ANT1", value="A24-HABUF-P5I",
         desc="2.1dBi U.FL 피그테일 안테나(공식 5in). devicemart 12043. "
              "보드 오른쪽 끝 케이블타이 구멍 2 쌍으로 고정",
         lcsc=""),
    dict(ref="W1", value="28AWG 2가닥",
         desc="10cm 28AWG 6선 하네스에서 2가닥을 잘라 J2와 XIAO BAT 패드에 직납땜. "
              "devicemart 12228791",
         lcsc=""),
    dict(ref="CT1", value="100x2.5mm 케이블타이 2개",
         desc="A24-HABUF-P5I 안테나 고정용. devicemart 15933201",
         lcsc=""),
]

# 디바이스마트에서 한 번에 구매할 실제 품목. JLCPCB PCBA용 BOM이 아니다.
PURCHASE_ITEMS = [
    dict(ref="U1", qty=1, item="Seeed XIAO ESP32-C6 (Pre-Soldered) [102010636]",
         no="15782635", url="https://www.devicemart.co.kr/goods/view?no=15782635",
         price_vat=12760, lead="[해외] 1주일",
         note="핀헤더 납땜형; 캐리어에 직접 삽입/납땜"),
    dict(ref="BT1", qty=1, item="Coms BB521 18650 SMT 홀더",
         no="12766763", url="https://www.devicemart.co.kr/goods/view?no=12766763",
         price_vat=2090, lead="3~4일",
         note="77.1x20.7mm 계열, 양 끝 SMT 솔더러그"),
    dict(ref="BAT1", qty=1, item="Samsung SDI 35E 3500mAh 보호회로 볼록형",
         no="15669309", url="https://www.devicemart.co.kr/goods/view?no=15669309",
         price_vat=9350, lead="3~4일",
         note="18.5x69mm, PCM 내장, button-top"),
    dict(ref="SW1", qty=1, item="AT1D-2M3 SPDT 토글 스위치",
         no="5444", url="https://www.devicemart.co.kr/goods/view?no=5444",
         price_vat=2090, lead="1~2일",
         note="2.54mm pitch, 3핀, 50mA/48V AC/DC"),
    dict(ref="ANT1", qty=1, item="A24-HABUF-P5I 2.4GHz U.FL 안테나",
         no="12043", url="https://www.devicemart.co.kr/goods/view?no=12043",
         price_vat=11000, lead="3~4일",
         note="2.1dBi, articulated bulkhead, 5in pigtail"),
    dict(ref="W1", qty=1, item="1.25mm 6핀-6핀 하네스 케이블 10cm [SZH-CAB13]",
         no="12228791", url="https://www.devicemart.co.kr/goods/view?no=12228791",
         price_vat=660, lead="1주일",
         note="28AWG 6가닥 중 2가닥을 잘라 J2-XIAO BAT 배선으로 사용"),
    dict(ref="CT1", qty=1, item="케이블타이 100x2.5mm 100개 흑",
         no="15933201", url="https://www.devicemart.co.kr/goods/view?no=15933201",
         price_vat=550, lead="2~3일",
         note="안테나 고정에 2개 사용; PCB NPTH 3.2mm"),
    dict(ref="F1", qty=1, item="Bourns MF-MSMF110-2 PTC 1812",
         no="9017109", url="https://www.devicemart.co.kr/goods/view?no=9017109",
         price_vat=836, lead="4~5일",
         note="6V, hold 1.1A, 1개 단위 컷테이프"),
    dict(ref="Q1", qty=1, item="Alpha & Omega AO3401A SOT-23",
         no="1279215", url="https://www.devicemart.co.kr/goods/view?no=1279215",
         price_vat=165, lead="1~2일",
         note="P-channel 30V 4A"),
    dict(ref="C1", qty=1, item="Samsung CL31B226MPHNNNE 22uF 10V X7R 1206",
         no="7089455", url="https://www.devicemart.co.kr/goods/view?no=7089455",
         price_vat=803, lead="4~5일",
         note="1개 단위 컷테이프"),
    dict(ref="R1", qty=1, item="Yageo RC0805FR-074K7L 4.7k 1% 0805",
         no="8177608", url="https://www.devicemart.co.kr/goods/view?no=8177608",
         price_vat=187, lead="4~5일",
         note="LED 전류 제한"),
    dict(ref="R2", qty=1, item="Vishay TNPW0805100KBXEN 100k 0.1% 0805",
         no="8237691", url="https://www.devicemart.co.kr/goods/view?no=8237691",
         price_vat=1210, lead="4~5일",
         note="MOSFET 게이트 풀업, 1개 단위 컷테이프"),
    dict(ref="D1", qty=1, item="Lite-On LTST-C171GKT 녹색 LED 0805",
         no="15674245", url="https://www.devicemart.co.kr/goods/view?no=15674245",
         price_vat=297, lead="4~5일",
         note="캐소드 방향 주의"),
]

# ----------------------------------------------------------------------------
# 네트 (부품핀 소속)
# ----------------------------------------------------------------------------
NETS = {
    "VBAT+":  [("BT1", "+"), ("F1", "2")],
    "VBAT_F": [("F1", "1"), ("Q1", "S"), ("R2", "1")],
    "GATE":   [("R2", "2"), ("Q1", "G"), ("SW1", "2")],
    "VSYS":   [("Q1", "D"), ("C1", "1"), ("R1", "1"), ("J2", "1")],
    "LED_A":  [("R1", "2"), ("D1", "A")],
    "GND":    [("BT1", "-"), ("C1", "2"), ("D1", "K"), ("SW1", "1"),
               ("J2", "2"), ("U1", "GND")],
}

# SW1.3 (OFF 쪽 throw) 및 U1 의 5V/3V3/D0..D10 은 의도적 미접속.
NO_CONNECT = [("SW1", "3"), ("U1", "5V"), ("U1", "3V3"),
              ("U1", "D0"), ("U1", "D1"), ("U1", "D2"), ("U1", "D3"),
              ("U1", "D4"), ("U1", "D5"), ("U1", "D6"), ("U1", "D7"),
              ("U1", "D8"), ("U1", "D9"), ("U1", "D10")]

# ----------------------------------------------------------------------------
# 배선 (수동 라우팅).  각 항목: (net, layer, width, [(x,y), ...])
# ----------------------------------------------------------------------------
TRACES = [
    # --- VBAT+ : 홀더 (+) 러그 -> F1.2 (TOP) ---
    ("VBAT+",  TOP, W_PWR, [(45.00, 12.50), (45.00, 20.50), (41.60, 20.50)]),

    # --- VBAT_F : F1.1 -> Q1.S, R2.1 (TOP) ---
    #     Q1.D 가 x=37.5 바로 밑에 있어 오른쪽(x=40)으로 우회해서 내려간다.
    ("VBAT_F", TOP, W_PWR, [(37.40, 20.50), (37.40, 9.80), (40.00, 9.80),
                            (40.00, 1.20), (38.45, 1.20), (38.45, 3.40)]),
    ("VBAT_F", TOP, W_PWR, [(40.00, 1.20), (32.05, 1.20), (32.05, 4.50)]),

    # --- GATE : SW1.2 -> Q1.G / R2.2 ---
    #     VSYS 간선(y=7.0, TOP)을 가로질러야 하므로 세로 구간만 하면으로 내린다.
    #     아래쪽 비아는 SMD 패드(Q1.G / R2.2)에서 0.7mm 이상 떨어진 (35.5, 5.9)
    #     빈 자리에 둔다.  EAGLE/Fusion 의 Smd-Via 규칙은 같은 네트라도 적용된다.
    ("GATE", TOP, W_SIG, [(30.00, 12.50), (35.50, 12.50)]),
    ("GATE", BOT, W_SIG, [(35.50, 12.50), (35.50, 6.60)]),
    ("GATE", TOP, W_SIG, [(35.50, 6.60), (35.50, 3.40), (36.55, 3.40)]),
    ("GATE", TOP, W_SIG, [(33.95, 4.50), (35.50, 4.50)]),

    # --- VSYS : Q1.D -> C1.1 / R1.1 / J2.1 (TOP) ---
    ("VSYS", TOP, W_PWR, [(37.50, 5.60), (37.50, 8.20), (22.00, 8.20),
                          (22.00, 20.50), (24.95, 20.50)]),
    ("VSYS", TOP, W_PWR, [(24.05, 8.20), (24.05, 4.50)]),
    ("VSYS", TOP, W_PWR, [(22.00, 16.50), (12.50, 16.50), (12.50, 13.77)]),

    # --- LED ---
    ("LED_A", TOP, W_SIG, [(25.95, 4.50), (28.05, 4.50)]),

    # --- GND ---
    #     홀더 (-) 러그에서 비아로 내려가 하면 y=18.0 간선을 타고 왼쪽으로 간다.
    ("GND", TOP, W_GND, [(125.00, 12.50), (125.00, 18.00)]),
    ("GND", BOT, W_BUS, [(125.00, 18.00), (34.00, 18.00)]),
    ("GND", BOT, W_GND, [(34.00, 18.00), (22.00, 18.00)]),
    ("GND", BOT, W_GND, [(30.00, 18.00), (30.00, 15.04)]),          # SW1.1
    ("GND", BOT, W_GND, [(22.00, 1.50), (22.00, 22.30)]),
    ("GND", BOT, W_GND, [(22.00, 22.30), (7.42, 22.30),
                         (7.42, 20.125)]),                          # U1.GND
    ("GND", BOT, W_GND, [(22.00, 11.23), (12.50, 11.23)]),          # J2.2
    ("GND", BOT, W_GND, [(29.95, 1.50), (22.00, 1.50)]),
    ("GND", TOP, W_SIG, [(29.95, 4.50), (29.95, 1.50)]),            # D1.K
    ("GND", TOP, W_SIG, [(28.05, 20.50), (28.05, 18.00)]),          # C1.2
]

# 비아: (net, x, y)
VIAS = [
    ("GND", 125.00, 18.00),
    ("GND", 28.05, 18.00),
    ("GND", 29.95, 1.50),
    ("GATE", 35.50, 12.50),
    ("GATE", 35.50, 6.60),
]

# ----------------------------------------------------------------------------
# 기구 구멍 (전부 NPTH)
#   안테나(A24-HABUF-P5I) 몸통을 보드 오른쪽 끝에 케이블타이 2 줄로 묶는다.
#   홀더는 솔더러그 2 곳 납땜만으로 고정한다 (BB521 의 바닥 나사구멍은 셀 밑에
#   깔려서 실제로 체결이 불가능하므로 대응 구멍을 두지 않았다).
# ----------------------------------------------------------------------------
HOLES = [
    # 2.5mm 폭 타이의 모서리/제조공차까지 여유 있게 통과하도록 ø3.2mm.
    dict(x=132.0, y=3.0,  d=3.2, tag="안테나 케이블타이"),
    dict(x=132.0, y=22.0, d=3.2, tag="안테나 케이블타이"),
    dict(x=138.5, y=3.0,  d=3.2, tag="안테나 케이블타이"),
    dict(x=138.5, y=22.0, d=3.2, tag="안테나 케이블타이"),
]

# ----------------------------------------------------------------------------
# 실크스크린 (부품 풋프린트 실크 외 추가분)
#   설명문은 전부 뺐다.  "틀리면 부품이 죽는" 표시만 남긴다.
# ----------------------------------------------------------------------------
SILK_TOP = [
    # 홀더 극성 (랜드 아래쪽 여백. 랜드 마스크는 y 7.95 부터)
    ("text", 42.8, 5.0, 2.4, "+"),
    ("text", 124.8, 5.0, 2.4, "-"),

    # 스위치 (SW1 실크 세로선이 x=32.9 이므로 그 오른쪽에 쓴다)
    # AT1D 도면상 레버는 실제 접점 반대쪽을 가리킨다. 3번핀 방향이 1-2 접속(ON).
    ("text", 33.6, 14.6, 1.0, "OFF"),
    ("text", 33.6, 9.2, 1.0, "ON"),

    # XIAO 배터리패드 인출선 (조립 시 반대로 꽂으면 XIAO 가 죽는다)
    ("text", 14.3, 13.3, 1.0, "B+"),
    ("text", 14.3, 10.7, 1.0, "B-"),

    # 안테나 고정부
    ("text", 133.0, 11.6, 1.8, "ANT"),
]

# 하면 실크는 좌우 반전되어 인쇄되므로 x 를 "글자가 끝나는 오른쪽 끝" 으로 준다.
SILK_BOT = [
    ("text", 95.0, 8.0, 1.5, f"{TITLE} {REV}"),
]

# ----------------------------------------------------------------------------
# 보드 외형 (모서리 R2 라운드) -> Edge.Cuts 용 선분/원호 리스트
#   ('line', x1,y1,x2,y2) | ('arc', cx,cy,r, a_start_deg, a_end_deg)  CCW
# ----------------------------------------------------------------------------
def board_outline(w=BOARD_W, h=BOARD_H, r=BOARD_CORNER_R):
    return [
        ("line", r, 0.0, w - r, 0.0),
        ("arc", w - r, r, r, -90.0, 0.0),
        ("line", w, r, w, h - r),
        ("arc", w - r, h - r, r, 0.0, 90.0),
        ("line", w - r, h, r, h),
        ("arc", r, h - r, r, 90.0, 180.0),
        ("line", 0.0, h - r, 0.0, r),
        ("arc", r, r, r, 180.0, 270.0),
    ]


OUTLINE = board_outline()


# ----------------------------------------------------------------------------
# 배치 헬퍼: 풋프린트 로컬 좌표 -> 보드 좌표
# ----------------------------------------------------------------------------
import math


def xf(comp, lx, ly):
    """부품 로컬좌표 (lx,ly) 를 보드 절대좌표로."""
    a = math.radians(comp["rot"])
    ca, sa = math.cos(a), math.sin(a)
    return (comp["x"] + lx * ca - ly * sa,
            comp["y"] + lx * sa + ly * ca)


def split_traces(traces=None, eps=1e-6):
    """T자 접합에서 선분을 쪼갠다.

    EAGLE / Fusion Electronics 는 "어떤 선의 끝점이 다른 선의 중간에 닿는" T자
    접합을 전기적 연결로 보지 않는다 (에어와이어로 표시된다). Gerber 상으로는
    동박이 겹쳐 있어 실물은 붙지만, .brd 를 깨끗하게 만들려면 접합점에서
    선분을 나눠 두 선이 '끝점을 공유' 하도록 해야 한다.

    -> [(net, layer, width, (x1,y1), (x2,y2)), ...] 형태의 선분 목록을 돌려준다.
    """
    if traces is None:
        traces = TRACES

    segs = []
    for (net, layer, w, pts) in traces:
        for i in range(len(pts) - 1):
            segs.append([net, layer, w, pts[i], pts[i + 1]])

    # 같은 네트/같은 층의 모든 꼭짓점을 접합 후보로 모은다.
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
                    # 선의 중심선 위에 있는가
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


def pad_positions():
    """{(ref, padname): dict(x,y,drill,dia,shape,kind,w,h,rot,net)}"""
    out = {}
    net_of = {}
    for net, members in NETS.items():
        for ref, pin in members:
            net_of[(ref, pin)] = net

    for c in COMPONENTS:
        fp = FOOTPRINTS[c["fp"]]
        for (name, lx, ly, drill, dia, shape) in fp["pads_tht"]:
            x, y = xf(c, lx, ly)
            out[(c["ref"], name)] = dict(
                x=x, y=y, drill=drill, dia=dia, shape=shape, kind="tht",
                w=dia, h=dia, rot=c["rot"],
                net=net_of.get((c["ref"], name)))
        for (name, lx, ly, pw, ph) in fp["pads_smd"]:
            x, y = xf(c, lx, ly)
            w, h = (pw, ph) if c["rot"] % 180 == 0 else (ph, pw)
            out[(c["ref"], name)] = dict(
                x=x, y=y, drill=0.0, dia=0.0, shape="rect", kind="smd",
                w=w, h=h, rot=c["rot"],
                net=net_of.get((c["ref"], name)))
    return out


PADS = pad_positions()
