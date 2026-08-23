# CSI-NODE-PWR v4.0 — JLCPCB PCBA 완성형 보드 (경로 ①: 새 PCB)

> 주문 클릭 순서와 조립은 `docs/HARDWARE_GUIDE.md` PART 2·4 에 쉬운 말로 있다. 이 문서는 설계 상세·검증 기록이다.

> **한 줄:** JLCPCB 가 부품 31개를 전부 실장해서 보내 주고, 우리는 **XIAO ESP32-C6 와 LD2410C-P 두 개만 꽂아 납땜**하면
> 노드가 완성된다. 설계 원본은 `design.py`(단일 소스) → `python3 autoroute.py && python3 build.py` 로
> Fusion Electronics 파일(`out/CSI-NODE-PWR.brd/.sch`)과 JLCPCB 주문 파일(거버 ZIP·BOM·CPL)이 나온다.
>
> **납기:** 주문 → 검토 → 제작(PCB 24 h + SMT 24~48 h) → DHL 2~3일 = **토요일(8/22) 주문 기준 8/29~9/1 도착.**
> 8/26 시연에는 못 쓰므로 시연은 경로 ②(`docs/MINIMAL_BUILD.md`) 또는 ③(`docs/PERFBOARD_NODE.md`)으로 한다.

![조립](../../docs/figures/pcb_v4_assembly.png)

## 1. 무엇이 달라졌나 (v2.2 → v4.0)

| | v2.2 (지금 있는 보드) | **v4.0** |
|---|---|---|
| 손납땜 | 수동소자 8개 + 홀더 + 스위치 + XIAO + BAT 패드 전선 2 + 레이더 전선 4 | **XIAO, 레이더 2개** (전선 0) |
| XIAO 급전 | 뒷면 BAT 패드에 전선 | **5V 핀**으로 급전 — XIAO 5V 핀 = 내부 VBUS 네트 = 벅 컨버터(SGM6029C) 입력 (Seeed 회로도 v1.0 확인), 전선 불필요 |
| 레이더 | 만능기판 어댑터 + 전선 | 보드에 **2.54 mm 5핀 직결**, 규격 5 V 공급 |
| 충전 | XIAO 내장 120 mA | 보드 USB-C(CHG) + **TP4056 0.6 A** (스위치 OFF 여도 충전) |
| 스위치 | 토글(손납땜) | SMD 슬라이드 (JLCPCB 실장), 노브가 보드 위 변 밖으로 |
| 보호 | PTC | PTC + **셀 역삽입 보호 P-FET(Q2)** |
| 배터리 전압 | 없음 | 100k/100k 분압 → A0 (펌웨어 `PIN_BAT_SENSE 0` 그대로) |
| 크기 | 143 × 25 | **168 × 30 mm** (케이스 재설계 필요 — `enclosure/` v2.5 는 v2.2 전용) |

핀맵은 펌웨어와 동일하게 유지했다: 레이더 TX→**D7(GPIO17)**, RX→**D6(GPIO16)**, OUT→**D5(GPIO23)**, 배터리 분압→**D0/A0**.

## 2. 회로 (전원 경로)

```
 BT1 ⊕ ─ F1 PTC 1.1A ─ Q2 (역삽입 보호 P-FET, G=GND) ─ VBAT_F ─┬─ U2 TP4056 BAT  (충전: J4 USB-C CHG → VBUS → U2 VCC/CE, PROG 2k = 0.6 A)
                                                              └─ Q1 (P-FET, SW1 ON 이면 게이트 GND) ─ VSYS ─ U3 MT3608 + L1 22µH + D5 SS34 ─ 5V0 (5.1 V, R6 75k / R7 10k)
 5V0 ─ J3.VCC (레이더, 규격 5 V)
 5V0 ─ D6 SS34 ─ VUSB = XIAO 5V 핀 (4.75 V → XIAO 내부 벅 → 3.3 V) ─ R1 2.2k ─ D1 PWR LED
 VUSB ─ D7 SS34 ─ 5V0   (XIAO USB 만 꽂았을 때 레이더에 4.65 V — 책상 위 디버그 모드. 배터리 모드에선 역바이어스)
 VSYS ─ R8 100k ─ SENSE ─ R9 100k ─ GND, C8 100n   SENSE → XIAO D0 (A0 = VSYS/2)
 J4: VBUS×2, GND×2, CC1/CC2 → 5.1k (R11/R12) → GND.  D3 CHG(빨강) = U2 CHRG#, D4 FULL(초록) = U2 STDBY#
```

- **두 USB-C 의 역할:** 보드의 `CHG` 포트 = 충전 전용(데이터 없음). XIAO 의 USB-C = 프로그래밍·USB 급전. 둘 다 꽂아도 된다.
- **스위치 OFF:** Q1 이 끊겨 레이더·승압·XIAO 모두 꺼진다. 충전은 된다. XIAO USB 를 꽂으면 OFF 여도 XIAO+레이더는 USB 로 동다 (D7).
- **D6 가 있는 이유:** 승압 출력(5.1 V)이 XIAO 의 VBUS 네트로 들어가 USB 호스트로 역류하는 것을 막는다.
- **Q2 가 있는 이유:** 스프링 홀더에 셀을 거꾸로 넣어도 보드가 타지 않는다. (단, 거꾸로 넣은 채 충전기까지 꽂으면 TP4056 은 손상될 수 있다 — 극성 실크 `+ / -` 확인)
- 전력: XIAO ~110 mA + 레이더 ~80 mA, 승압 효율 ~88 % → 셀 기준 약 0.26 A → **3500 mAh 로 약 12시간**.

## 3. 부품표 (JLCPCB 실장 31개, `out/CSI-NODE-PWR-JLCPCB-BOM.csv`)

Basic = 로딩비 없음, Extended = 부품 종류당 $3 (Preferred Extended 는 면제). 가격은 2026-08-22 JLCPCB 조회 단가(USD, 1개).

| 지정 | 부품 | LCSC | 구분 | 단가 | 역할 |
|---|---|---|---|---|---|
| BT1 | MYOUNG BH-18650-B1BA002 SMD 홀더 | C2988620 | **Standard Only** | (미실장) | JLCPCB Economic 에서 실장 불가 → **보유한 쿠팡 SMT 클립 홀더를 같은 패드에 손납땜** (패드 38.8~43.9 mm 가 러그 위치를 덮음) |
| J4 | SHOU HAN TYPE-C 16P 2MD(073) | C2765186 | Extended | 0.074 | 충전 USB-C |
| U2 | TOPPOWER TP4056-42-ESOP8 | C16581 | Ext·Preferred | 0.18 | 충전 IC 0.6 A |
| U3 | Aerosemi MT3608 SOT-23-6 | C84817 | Extended | 0.11 | 승압 5.1 V |
| L1 | Sunlord SWPA4030S220MT 22 µH 1.3 A | C83472 | Extended | 0.061 | 승압 인덕터 |
| SW1 | SHOU HAN MSK12C02 슬라이드 | C431540 | Extended | 0.057 | 전원 스위치 (게이트 전용, 37 µA) |
| F1 | Littelfuse 1206L110THYR PTC 1.1 A | C126818 | Extended | 0.055 | 리셋터블 퓨즈 |
| Q1, Q2 | AO3401A P-MOSFET SOT-23 | C15127 | Basic | 0.094 | 로드스위치 / 역삽입 보호 |
| D5, D6, D7 | SS34 쇼트키 SMA | C8678 | Basic | 0.035 | 승압 정류 / 역류 차단 / USB 모드 |
| C1, C4, C5 | 22 µF 25 V X5R 1206 | C12891 | Basic | 0.25 | 승압 입·출력 |
| C2, C7 | 10 µF 25 V 0805 | C15850 | Basic | 0.097 | 충전기 입·출력 |
| C8 | 100 nF 0603 | C14663 | Basic | 0.015 | ADC 필터 |
| R2, R8, R9 | 100 kΩ 0603 | C25803 | Basic | 0.004 | 풀업 / 분압 |
| R6 / R7 | 75 kΩ / 10 kΩ 0603 | C23242 / C25804 | Basic | 0.005 | FB 분압 (5.1 V) |
| R5 | 2 kΩ 0603 | C22975 | Basic | 0.004 | PROG 0.6 A |
| R3, R4 | 1 kΩ 0603 | C21190 | Basic | 0.007 | LED |
| R1 | 2.2 kΩ 0603 | C4190 | Basic | 0.004 | PWR LED |
| R11, R12 | 5.1 kΩ 0603 | C23186 | Basic | 0.003 | USB-C CC |
| D1, D4 | KENTO KT-0805G 녹색 | C2297 | Basic | 0.016 | PWR / FULL |
| D3 | NationStar NCD0805R1 빨강 | C84256 | Basic | 0.013 | CHG |

**우리가 꽂는 것(미실장):** U1 XIAO ESP32-C6(보유 3), J3 HLK-LD2410C-P(보유 3), **BT1 18650 홀더(보유 쿠팡 홀더, 러그 2곳)**, J7 EXP 헤더(선택).

**JLCPCB 실제 견적 (2026-08-22, PCB 5장 + Economic PCBA 5장):** PCB $6.50 + PCBA $37.60(셋업 $8.18·스텐실 $1.53·부품 20종 $10.33·Extended 5종 $15.35·SMT $0.86·배치확인 $0.45·질소 리플로우 $0.90) = **$44.10 + 배송(DHL, 470 g)**. 제작 PCB 24 h + 조립 1~2일. 견적은 JLCPCB 계정 **Projects > Quotes** 에 `CSI-NODE-PWR-v4.0-JLCPCB-gerber` 로 저장돼 있고 장바구니에도 들어 있다.

## 4. JLCPCB 주문 순서 (10분)

1. https://jlcpcb.com → **Order now** → `out/CSI-NODE-PWR-v4.0-JLCPCB-gerber.zip` 업로드. 168 × 30 mm / 2 layers 로 자동 인식되는지 확인.
2. PCB 옵션: FR-4, 1.6 mm, 1 oz, 녹색, **HASL(lead-free 도 가능)**, 수량 **5**. Via covering = Tented (거버에 이미 적용). 나머지 기본값.
3. **PCB Assembly** 를 켠다 → **Economic**, Assembly side **Top**, 수량 5 (2 도 가능). Confirm Parts Placement = Yes.
4. **BOM** = `out/CSI-NODE-PWR-JLCPCB-BOM.csv`, **CPL** = `out/CSI-NODE-PWR-CPL.csv` 업로드 → 부품 매칭 화면에서 31개 전부 LCSC 번호로 자동 매칭되는지, 재고(Stock)가 수량 이상인지 확인.
   - 재고가 없는 부품이 있으면: 홀더 → C49118399(BH-18650-4, 패드 위치 다름 → 설계 변경 필요, 연락) / 인덕터 → C135264(SMNR4020-22UH, 같은 4×4) / PTC → C269119(SMD1206B110TFT) / 스위치 → C2681570 (5×2.8 소형, 패드 다름 → 연락).
5. **부품 배치 미리보기(Component Placement)** 에서 아래 극성 부품의 방향을 실크와 대조한다. 틀리면 화면에서 해당 부품을 클릭해 회전시킨다(JLCPCB 엔지니어도 확인하지만 우리가 먼저 본다).

   | 부품 | 실크 표시 | 맞는 방향 |
   |---|---|---|
   | D1·D3·D4 LED | 모서리가 깎인 쪽 = 캐소드(−) | 캐소드가 **아래(y 작은 쪽)**, 즉 U2 쪽 |
   | D5·D6·D7 SS34 | 세로 띠 = 캐소드 | D5·D6: 띠가 **왼쪽** / D7: 띠가 **오른쪽** |
   | U2 TP4056 | 1번핀 점 | 점이 **왼쪽 아래** |
   | U3 MT3608 | 1번핀 점 | 점이 **왼쪽 아래** |
   | Q1·Q2 AO3401A | 3핀 | Q1: 2핀이 **오른쪽** / Q2: 2핀이 **왼쪽** (180° 회전) |
   | J4 USB-C | 앞면 | 보드 **아래 변 밖**으로 0.8 mm 튀어나옴 |
   | SW1 | 노브 | 노브가 보드 **위 변 밖**으로, 단자는 아래 |
   | BT1 홀더 | `+` 실크 쪽 | 위치결정 핀 구멍(ø2.4, x 70) 이 **왼쪽 위** |

6. 저장 → 결제 → 배송은 **DHL Express**. 개인통관고유부호 입력.
7. 주문 후 JLCPCB 가 "부품 방향 확인" 메일을 보내면 위 표를 기준으로 답한다. 보통 1~2일 내 제작 시작.

## 5. 받은 뒤 조립 (노드당 10분)

0. **홀더**: 보유한 쿠팡 SMT 클립 홀더의 러그를 양 끝 큰 패드(`+` 실크 = 왼쪽)에 얹고 넉넉히 납땜. (JLCPCB Economic 이 홀더를 실장하지 못해 이 한 가지가 추가됐다.)
1. **XIAO**: 핀헤더 납땜형 XIAO 를 2×7 홀에 **USB-C 가 보드 왼쪽 끝을 향하게** 꽂고 아랫면에서 14핀 납땜. 뒷면 BAT 패드에는 **아무것도 연결하지 않는다.**
2. **레이더**: 모듈 뒷면 글자로 VCC 위치 확인 → 핀 5개를 보드 오른쪽 끝 홀에 꽂는다. 실크 `PIN: TX RX OUT GND VCC` 는 **아래→위** 순서. 몸체가 실크 사각형 안(핀 줄의 오른쪽)에 들어오고 안테나 면이 위. 아랫면에서 5핀 납땜.
3. 안테나: IPEX 피그테일을 XIAO 윗면 U.FL 에 '딸깍', RP-SMA 는 케이스 벽.
4. 멀티미터: 홀더 ⊕↔⊖ 단락 없음 → 셀 삽입(`+` 실크 = 왼쪽이 ⊕) → 스위치 ON → **PWR LED** 켜짐 → 시리얼 `[radar] ok`.
5. 충전: `CHG` USB-C 에 5 V 어댑터. 빨강(CHG) → 초록(FULL). 약 6시간.

> **스위치 방향 주의:** 실크 `ON/OFF` 는 "노브를 움직인 쪽의 단자가 접속된다"는 일반 규약으로 표시했다(MSK12C02 데이터시트 원문을 받지 못함).
> 첫 보드에서 PWR LED 가 켜지는 쪽이 ON 이다. 반대면 알려 달라 — 실크만 바꾼다(회로 변경 없음).

## 6. 검증

| 검사 | 도구 | 결과 |
|---|---|---|
| 클리어런스 0.2 / 외곽 0.3 / 드릴·애뉼러링 | `drc.py` (빌드 시 자동) | 통과, 최소 0.200 mm (USB-C 0.5 mm 피치) |
| 네트 연결성 28 네트 | `drc.py` union-find | 통과 |
| 실크↔마스크 / 실크 보드 밖 | `drc.py` | 통과 |
| 거버 재파싱 외형 | `gerbercheck.py` | 168.00 × 30.00 mm 일치 |
| EAGLE 파일 무결성 / 네트리스트 대조 | `eaglecheck.py` | 통과 (35 부품, 28 신호, 587 선, 18 비아) |
| 부품 재고·Basic/Extended | `tools/jlc_parts.py` (JLCPCB API) | 31개 전부 재고 있음 (2026-08-22) |
| 풋프린트 | `tools/easyeda_fp.py` → `fp_lcsc.py` | LCSC/EasyEDA 원본 패드 좌표 그대로 (CPL 회전 규약 일치) |
| **JLCPCB 업로드 (2026-08-22)** | cart.jlcpcb.com | 거버 **2층 / 30 × 168 mm 정상 인식**, 상·하면 렌더 정상, BOM/CPL **21종 전부 자동 매칭**, 배치 미리보기에서 U2·U3·Q1·Q2 1번핀 = 실크 일치, 홀더만 Standard Only 로 제외. 온라인 DFM 뷰어는 7분간 초기화만 하고 결과를 못 냄(제작 전 JLCPCB 엔지니어 DFM 검토는 별도로 진행됨) |
| Fusion Electronics DRC | Fusion | **아직 안 돌림** — 8/22 시도 때 Fusion 이 오프라인(로그: DNS resolution failed)이라 허브 업로드가 실패. 파일 자체는 EAGLE DTD 검증 통과. 7절 순서로 열면 된다 |

## 7. Fusion 에서 열기·수정

> 8/22 에 겪은 일: `POPULATE` 는 EAGLE 예약 속성이라 부품 속성 이름으로 쓰면 파일이 안 열린다(→ `ASSEMBLY=HAND-SOLDER` 로 바꿈). 또 Fusion 이 인터넷 끊김 상태면 **업로드** 경로는 "파일에 오류" 라는 엉뚱한 메시지를 낸다 — 로컬 열기(아래 1번)를 쓴다.

1. Fusion → **파일 → 열기… → 내 컴퓨터에서 열기…** → `pcb/v4/out/CSI-NODE-PWR.brd` (회로도는 `.sch`). `open -a` 로는 안 열린다.
2. **규칙 탭 → 디자인 규칙 검사(DRC)**. 설계 규칙(JLCPCB 2층)은 파일에 들어 있다.
3. 수정은 **`design.py` 에서** 하고 다시 빌드한다. Fusion 에서 직접 고친 .brd 는 단일 소스와 어긋나므로 거버도 Fusion CAM 으로 뽑아야 한다.
4. 부품마다 `LCSC` 속성이 들어 있어 Fusion/EAGLE 의 BOM ULP 로도 JLCPCB BOM 을 만들 수 있다.

## 8. 파일

```
pcb/v4/
├── design.py        ★ 단일 소스 (배치·네트·실크·손배선 스텁)
├── fp_lcsc.py       LCSC/EasyEDA 풋프린트 (tools/fp_export.py 생성, 손대지 말 것)
├── autoroute.py     격자 자동배선 → routes.py
├── routes.py        생성된 배선 (재생성 가능)
├── make_assembly_fig.py  조립 그림
├── *.py (symlink)   ../drc.py ../fab.py ../eagle.py … 공용 툴
└── out/             거버 ZIP, JLCPCB-BOM.csv, CPL.csv, .brd/.sch, 미리보기 PNG, netlist
pcb/tools/
├── jlc_parts.py     JLCPCB 부품 재고/가격/Basic 조회
├── easyeda_fp.py    EasyEDA 풋프린트·핀이름 받기 (cache/)
└── fp_export.py     캐시 → FOOTPRINTS 파이썬 소스
```

```bash
cd pcb/v4 && python3 autoroute.py && python3 build.py      # 배선부터 다시
cd pcb/tools && python3 jlc_parts.py C2988620 C431540       # 주문 직전 재고 재확인
```
