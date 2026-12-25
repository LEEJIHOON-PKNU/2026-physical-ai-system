# 통합 보드 CSI-NODE-PWR v4.0 (`pcb/v4/`, JLCPCB PCBA)

JLCPCB가 SMD 부품 30개를 실장해 보내 주면 **18650 홀더 · XIAO ESP32-C6 · LD2410C-P 레이더만 손납땜해 노드당 10분 만에 완성하는 통합 기판**입니다.

> - **조립 가이드**: 초보자용 클릭 순서와 조립 안내는 [`../../docs/HARDWARE_GUIDE.md`](../../docs/HARDWARE_GUIDE.md)(PART 2·4)를 참고하세요. (납기 약 1주 소요로 이번 시연은 점퍼선 직결 노드 사용, 구형 손납땜 보드는 [`../README.md`](../README.md))

## 핵심 사양 및 빌드 명령어

- **규격·전력**: `168.0 × 30.0 mm`, 2층 FR-4 `1.6 mm` · `TP4056` `0.6 A` USB-C 충전 + `MT3608` `5.1 V` 승압 + 배터리 역삽입 보호 P-FET(`Q2`) · `3500 mAh` 셀 기준 **약 12시간 구동**(`~0.26 A`)
- **펌웨어 호환 핀맵 (전선 0가닥)**: 레이더 `TX → D7(GPIO17)`, `RX → D6(GPIO16)`, `OUT → D5(GPIO23)`, 배터리 분압(`100k/100k`) `→ D0/A0`(`PIN_BAT_SENSE 0`)

```bash
cd pcb/v4 && python3 autoroute.py && python3 build.py     # design.py → 자동배선 → 거버·BOM·CPL·EAGLE(.brd/.sch)
cd pcb/tools && python3 jlc_parts.py C2988620 C431540      # 주문 직전 JLCPCB 부품 재고·단가 조회
```

![조립](../../docs/figures/pcb_v4_assembly.png)

## JLCPCB PCBA 주문 요약 (10분)

1. **거버 업로드**: `out/CSI-NODE-PWR-v4.0-JLCPCB-gerber.zip` (`168 × 30 mm`, 2 layers 자동 인식 확인)
2. **PCB 옵션**: `FR-4` · `1.6 mm` · `1 oz` · 녹색 · **`HASL`**(Lead-free 가능) · 수량 **`5`** · Via Covering **`Tented`**
3. **PCBA 활성화**: **`Economic`** · Assembly Side **`Top`** · 수량 **`5`**(2도 가능) · `Confirm Parts Placement = Yes`
4. **BOM / CPL 업로드**: `out/CSI-NODE-PWR-JLCPCB-BOM.csv` 및 `out/CSI-NODE-PWR-CPL.csv` (`BT1` 홀더는 Standard Only이므로 Economic에서 제외하고 보유 쿠팡 SMT 홀더를 손납땜)
   - **실측 견적 (5장)**: PCB $6.50 + Economic PCBA $37.60 = **$44.10 + DHL Express 배송(470 g)** (개인통관고유부호 입력, 주문 후 약 1주 도착).
5. **배치 미리보기(Component Placement) 극성·방향 대조 (필수)**:

| 부품 | 실크 표시 | 정상 실장 방향 |
|---|---|---|
| `D1`·`D3`·`D4` (LED) | 모서리 깎인 쪽 = 캐소드(`−`) | 캐소드가 **아래쪽(`y` 작은 쪽, `U2` 방향)** |
| `D5`·`D6`·`D7` (SS34) | 세로 띠 = 캐소드 | `D5`·`D6`: 띠가 **왼쪽** / `D7`: 띠가 **오른쪽** |
| `U2` (`TP4056`) · `U3` (`MT3608`) | 1번 핀 점 | 1번 핀 점이 **왼쪽 아래** |
| `Q1`·`Q2` (`AO3401A`) | SOT-23 3핀 | `Q1`: 2핀 쪽이 **오른쪽** / `Q2`: 2핀 쪽이 **왼쪽** (180° 회전) |
| `J4` (충전 USB-C) | 커넥터 전면 | 보드 **아래 변 밖**으로 `0.8 mm` 돌출 |
| `SW1` (슬라이드 스위치) | 슬라이드 노브 | 노브가 보드 **위 변 밖**으로 돌출, 단자는 아래 |
| `BT1` (18650 홀더, 미실장) | `+` 실크 쪽 | 위치결정 핀 구멍(`ø2.4 mm`, `x=70`)이 **왼쪽 위** |

## 수령 후 손납땜 조립 (노드당 10분)

1. **`BT1` 홀더**: 보유한 쿠팡 SMT 클립 홀더의 양 끝 러그를 대형 패드(**왼쪽 `+` 실크 = 양극**)에 충분히 가열해 납땜
2. **`U1` XIAO ESP32-C6**: 2×7 핀헤더를 **USB-C가 왼쪽 끝을 향하게** 꽂고 하면 14핀 납땜 (**뒷면 BAT 패드에는 아무것도 연결하지 않음** — `5V` 핀으로 급전됨)
3. **`J3` 레이더(`HLK-LD2410C-P`)**: 뒷면 `VCC` 각인을 확인하고 오른쪽 끝 5핀 홀(**아래→위 순서: `TX - RX - OUT - GND - VCC`**, 몸체가 실크 사각형 안쪽, 안테나 면 위쪽)에 꽂아 하면 5핀 납땜
4. **안테나**: IPEX 피그테일을 XIAO U.FL에 체결하고 RP-SMA 단자는 케이스 벽에 고정
5. **통전 점검**: 멀티미터로 홀더 `⊕↔⊖` 단락 없음 확인 → 배터리 삽입(**왼쪽 `+` 실크가 양극 `⊕`**) → 스위치 `ON` → **`PWR LED` 점등** 및 시리얼 `[radar] ok` 확인
   *(참고: 첫 보드에서 `PWR LED`가 켜지는 노브 방향이 실제 `ON`입니다. `MSK12C02` 실크와 반대라면 회로 변경 없이 실크만 수정하면 됩니다.)*
6. **충전**: 보드 하단 `CHG` USB-C에 5 V 어댑터 연결 (`CHG` 빨강 점등 → 약 6시간 후 `FULL` 초록 점등, 스위치 `OFF`에서도 충전됨)

<details>
<summary><b>v2.2 → v4.0 변경점 및 전원 경로 회로 보기 (클릭)</b></summary>

### 주요 개선 사항 (`143 × 25 mm` → `168 × 30 mm`, 케이스 별도 설계 필요)

| 항목 | v2.2 (기존 보드) | **v4.0 (PCBA 통합 보드)** |
|---|---|---|
| 손납땜 대상 | SMD 8개 + 홀더 + 스위치 + XIAO + 전선 6가닥 | **홀더 + XIAO + 레이더** (배선 전선 **0가닥**) |
| XIAO·레이더 급전 | XIAO 뒷면 BAT 패드 전선 납땜 | `5.1 V` 승압 → 레이더 `5 V` 직결 & 쇼트키(`D6`) 거쳐 XIAO `5V` 핀(내부 벅 `SGM6029C` 입력) 급전 |
| 배터리 충전 | XIAO 내장 `120 mA` (스위치 ON 필수) | 전용 `CHG` USB-C + **`TP4056` `0.6 A`** (스위치 `OFF` 상태에서도 충전) |
| 스위치·보호·전압감지 | 수동 토글 / PTC만 / 전압 감지 없음 | SMD 슬라이드(`37 µA` 게이트 제어) / PTC + **역삽입 보호 P-FET(`Q2`)** / `100k:100k` 분압 → `A0` |

### 전원 경로 요약

```text
 BT1 ⊕ ─ F1 PTC 1.1A ─ Q2(역삽입 보호 P-FET, G=GND) ─ VBAT_F ─┬─ U2 TP4056 BAT  (J4 USB-C CHG → VBUS → U2 VCC/CE, PROG 2k = 0.6A)
                                                             └─ Q1(로드 P-FET, SW1 ON=G→GND) ─ VSYS ─ U3 MT3608 + L1 22µH + D5 SS34 ─ 5V0 (5.1V, R6 75k / R7 10k)
 5V0  ─ J3.VCC (레이더 5V)  &  5V0 ─ D6 SS34 ─ VUSB(XIAO 5V 핀, 4.75V) ─ R1 2.2k ─ D1 PWR LED
 VUSB ─ D7 SS34 ─ 5V0  (스위치 OFF 상태에서 XIAO USB만 꽂아 디버그할 때 레이더에 4.65V 공급; 배터리 모드에서는 역바이어스)
 VSYS ─ R8 100k ─ SENSE(XIAO D0/A0 = VSYS/2) ─ R9 100k ─ GND (+ C8 100nF)
 J4 USB-C: CC1/CC2 → 5.1k(R11/R12) → GND,  D3 CHG(빨강)=U2 CHRG#,  D4 FULL(초록)=U2 STDBY#
```

- **두 USB-C 포트**: 하단 `CHG`는 충전 전용(데이터 없음), 왼쪽 XIAO USB-C는 펌웨어 업로드·디버그용이며 **동시에 꽂아도 안전**합니다(`D6`가 승압 전압의 USB 호스트 역류를 차단).
- **역삽입 주의**: `Q2` 덕분에 배터리를 거꾸로 넣어도 보드가 타지 않지만, **거꾸로 넣은 채 충전기까지 꽂으면 `TP4056`이 손상될 수 있으므로** 반드시 `+ / -` 실크를 확인하세요.

</details>

<details>
<summary><b>JLCPCB BOM 부품표(31개) 및 품절 시 대체 번호 보기 (클릭)</b></summary>

`Basic`은 로딩비 무료, `Extended`는 품목당 $3(`Preferred`는 면제)입니다.

| 지정 | 부품명 | LCSC | 구분 | 단가($) | 역할 |
|---|---|---|---|---|---|
| `BT1` | MYOUNG `BH-18650-B1BA002` SMD 홀더 | `C2988620` | **Standard Only** | 미실장 | Economic 실장 제외 → 보유 쿠팡 SMT 홀더 손납땜 (`38.8~43.9 mm` 패드 호환) |
| `J4` | SHOU HAN `TYPE-C 16P 2MD(073)` | `C2765186` | Extended | 0.074 | 충전 전용 USB-C |
| `U2` | TOPPOWER `TP4056-42-ESOP8` | `C16581` | Ext·Preferred | 0.180 | Li-ion 충전 IC (`0.6 A`) |
| `U3` | Aerosemi `MT3608` SOT-23-6 | `C84817` | Extended | 0.110 | `5.1 V` 승압 컨버터 |
| `L1` | Sunlord `SWPA4030S220MT` `22 µH` `1.3 A` | `C83472` | Extended | 0.061 | 승압 인덕터 (`4×4 mm`) |
| `SW1` | SHOU HAN `MSK12C02` SMD 슬라이드 | `C431540` | Extended | 0.057 | 전원 스위치 (게이트 제어용) |
| `F1` | Littelfuse `1206L110THYR` PTC `1.1 A` | `C126818` | Extended | 0.055 | 리셋터블 퓨즈 |
| `Q1`, `Q2` | `AO3401A` P-MOSFET SOT-23 | `C15127` | Basic | 0.094 | 하이사이드 스위치 / 역삽입 보호 |
| `D5`, `D6`, `D7` | `SS34` 쇼트키 다이오드 SMA | `C8678` | Basic | 0.035 | 승압 정류 / 역류 차단 / USB 디버그 급전 |
| `C1`, `C4`, `C5` | `22 µF` `25 V` X5R 1206 | `C12891` | Basic | 0.250 | 승압 입·출력 커패시터 |
| `C2`, `C7` | `10 µF` `25 V` 0805 | `C15850` | Basic | 0.097 | 충전기 입·출력 커패시터 |
| `C8` | `100 nF` 0603 | `C14663` | Basic | 0.015 | 배터리 ADC 필터 |
| `R2`, `R8`, `R9` | `100 kΩ` 0603 | `C25803` | Basic | 0.004 | 게이트 풀업 / 배터리 전압 분압 |
| `R6` / `R7` | `75 kΩ` / `10 kΩ` 0603 | `C23242` / `C25804` | Basic | 0.005 | `MT3608` 피드백 분압 (`5.1 V`) |
| `R5` | `2 kΩ` 0603 | `C22975` | Basic | 0.004 | `TP4056` `PROG` (`0.6 A`) |
| `R3`, `R4` | `1 kΩ` 0603 | `C21190` | Basic | 0.007 | 충전/완충 LED 저항 |
| `R1` | `2.2 kΩ` 0603 | `C4190` | Basic | 0.004 | 전원 LED 저항 |
| `R11`, `R12` | `5.1 kΩ` 0603 | `C23186` | Basic | 0.003 | USB-C `CC1`/`CC2` 풀다운 |
| `D1`, `D4` | KENTO `KT-0805G` 녹색 LED | `C2297` | Basic | 0.016 | `PWR` / `FULL` 표시 |
| `D3` | NationStar `NCD0805R1` 빨강 LED | `C84256` | Basic | 0.013 | `CHG` 표시 |

- **직접 장착 부품(미실장)**: `U1` XIAO ESP32-C6, `J3` HLK-LD2410C-P, `BT1` 18650 SMT 클립 홀더, `J7` EXP 헤더(선택).
- **품절 시 대체 LCSC 번호**: 인덕터 `L1` → **`C135264`**(`SMNR4020-22UH`, 동일 4×4 패드 호환) / 퓨즈 `F1` → **`C269119`**(`SMD1206B110TFT`, 동일 1206 호환) / 홀더 `C49118399` 및 스위치 `C2681570`은 패드 치수가 다르므로 `design.py` 수정 필요.

</details>

<details>
<summary><b>DRC·업로드 검증 기록, 파일 구조 및 Fusion 열기 방법 보기 (클릭)</b></summary>

### 검증 완료 항목

- **자동 DRC(`drc.py`)**: 최소 클리어런스 `0.200 mm`(USB-C 0.5 mm 피치), 보드 외곽 `0.3 mm`, 드릴·애뉼러링, 28개 네트 전체 연결성(union-find), 실크 침범 `0` 통과.
- **형상·무결성·매칭**: `gerbercheck.py`(`168.00 × 30.00 mm`), `eaglecheck.py`(35부품·28신호·587배선·18비아, EAGLE DTD 통과), LCSC 원본 패드(`easyeda_fp.py` → `fp_lcsc.py`), **JLCPCB 실제 장바구니 업로드 검증 완료**(2층 `30 × 168 mm` 인식, BOM/CPL 21종 자동 매칭 및 `U2·U3·Q1·Q2` 1번 핀 방향 일치 확인).

### 파일 구조

- `pcb/v4/`: `design.py`(★ 단일 소스) · `fp_lcsc.py`(EasyEDA 생성 풋프린트, 수동 편집 금지) · `autoroute.py`(격자 자동배선) · `routes.py`(생성된 배선) · `make_assembly_fig.py` · 공용 심볼릭 링크(`drc.py`, `fab.py`, `eagle.py` 등) · `out/`
- `pcb/tools/`: `jlc_parts.py`(재고·단가 API) · `easyeda_fp.py`(풋프린트 캐시) · `fp_export.py`

### Autodesk Fusion에서 열기 및 수정 주의사항

1. Fusion → **파일 > 열기… > 내 컴퓨터에서 열기…** → `pcb/v4/out/CSI-NODE-PWR.brd` (클라우드 업로드 대신 로컬 열기 사용; `POPULATE` 예약어 충돌 방지를 위해 `ASSEMBLY=HAND-SOLDER` 속성 적용됨)
2. **규칙 탭 > 디자인 규칙 검사(DRC)** 로 JLCPCB 2층 규칙 검사 가능
3. 회로·배선 수정은 반드시 **`design.py`에서 수정 후 재빌드**하세요(Fusion에서 `.brd`를 직접 고치면 단일 소스와 어긋남).

</details>
