# 자체 설계 전원 캐리어 보드 CSI-NODE-PWR v2.2 (`pcb/`)

Seeed XIAO ESP32-C6를 USB 케이블 없이 **18650 Li-ion 배터리로 독립 구동하기 위해 Python 코드 단일 소스(`design.py`)로 직접 회로·아트워크 설계 및 DRC/DFM 검증을 완료한 손납땜용 동글형 전원 기판(`143.0 × 25.0 mm`)**입니다.

> - **시연 노드 및 후속 통합 기판 안내**: 최종 시연용 초소형 노드는 무납땜 점퍼선 직결 구조([`../docs/HARDWARE_GUIDE.md`](../docs/HARDWARE_GUIDE.md), [`../enclosure/`](../enclosure/README.md))를 채택했으며, 본 v2.2 기판 위에 레이더 5핀 직결·`TP4056` 독립 충전·JLCPCB PCBA 공장 실장까지 모두 통합한 완성형 차세대 보드는 **[`v4/README.md`](v4/README.md) (v4.0)**로 발전시켰습니다.

---

## 왜 이렇게 설계했으며 어떤 공학적 문제를 해결했나요?

1. **초소형 스위치 정격 한계를 극복한 P-MOSFET 하이사이드 게이트 스위치**: 동글형 폭(`25 mm`)에 맞는 서브미니어처 토글 스위치(`AT1D-2M3`)는 접점 정격이 `50 mA`에 불과해 Wi-Fi 송신 피크 전류(`~500 mA`)를 직접 흘리면 접점이 손상됩니다. 이를 해결하기 위해 스위치는 `37 µA`의 미세 게이트 신호만 제어하고 실제 전력은 저저항 P-채널 MOSFET(`AO3401A`, `0.5 A`에서 전압강하 약 `30 mV`)이 담당하도록 설계했습니다.
2. **SMT 솔더러그 홀더 맞춤 대구경 방열·지지 랜드**: 전선 없는 SMT 18650 홀더(`BB521`)와 보호회로(PCM) 내장 `69 mm` 셀이 정확히 안착하도록 중심 `±40.0 mm` 위치에 `6.0 × 9.0 mm` 대형 SMD 랜드 2개를 설계하고, 외장 안테나 동축 케이블이 배터리 홀더와 간섭하지 않도록 끝단 케이블타이 고정 홀(`ø3.2 mm` × 2쌍)을 일체화했습니다.
3. **EDA GUI 없이 단일 Python 소스에서 거버·EAGLE·자체 DRC 일괄 생성**: 모든 부품 좌표·패드·배선·실크를 `design.py` 하나에 정의하고, 자체 기하 DRC(`drc.py`)와 거버 재파싱 검증(`gerbercheck.py`), **Autodesk Fusion Electronics DRC 오류 0건**, **JLCPCB 온라인 DFM 위험(danger) 0건**(비아 텐팅 적용)을 모두 통과했습니다.

## 핵심 물리 사양

- **기판 규격**: `143.0 × 25.0 mm`(모서리 R2 라운딩), 2층 FR-4, 두께 `1.6 mm`, 동박 `1 oz`, 표면처리 `HASL`, 비아 텐팅(`Tented`)
- **공간 배치**: `[왼쪽 USB-C: XIAO (x 0~23)] ── [SW / P-FET / PTC / LED (x 23~41)] ── [18650 SMT 홀더 BB521 (x 41~129)] ── [안테나 타이 홀 (x 130~143)]`

---

## 필수 안전 · 배터리 극성 · 충전 주의사항

- **⚠ XIAO 배터리 패드 극성 엄수 (역연결 시 XIAO 즉사)**:
  - `J2`에서 뽑은 `28 AWG` 전선 2가닥을 XIAO 뒷면 배터리 패드에 납땜할 때 **`D8` 실크 쪽 = `BAT−`, `D5` 실크 쪽 = `BAT+`**입니다. 보드 리비전마다 표기가 다를 수 있으므로 **반드시 실물 뒷면 각인을 눈으로 확인한 뒤 납땜**하세요.
- **전원 스위치 조작 및 USB 충전 규칙**:
  - 토글 스위치(`AT1D-2M3`, 정격 `50 mA / 48 V`)는 배터리 전류를 직접 흘리지 않고 `Q1`(`AO3401A` P-ch MOSFET) 게이트(`37 µA`)만 개폐합니다.
  - **배터리를 끼우거나 뺄 때는 스위치 `OFF`**, **XIAO USB-C로 충전하는 동안에는 반드시 스위치를 `ON`에 둡니다**(`OFF` 상태에서는 `Q1` 바디다이오드 전압강하 때문에 만충전에 도달하지 못함).
- **Li-ion 배터리 취급 안전**: 셀 단락 엄금, 반드시 **보호회로(PCM) 내장 볼록형 18650 셀**을 사용합니다 (`F1` PTC `1.1 A`는 과전류·단락 보호용이며 과충전/과방전 차단 기능은 셀 내부 PCM이 담당함. 장기 보관 시 배터리 분리).
- **외장 U.FL 안테나 전환 코드 (`setup()` 최상단 필수 적용)**:
  ```cpp
  pinMode(3, OUTPUT);   digitalWrite(3, LOW);    // WIFI_ENABLE     : RF 스위치 활성화
  delay(100);
  pinMode(14, OUTPUT);  digitalWrite(14, HIGH);  // WIFI_ANT_CONFIG : 내장 대신 외장 U.FL 안테나 선택
  ```

---

## 손납땜 조립 순서 (8단계)

1. **SMD 수동/능동 소자**: `Q1`(SOT-23, 점 표시 = 1번 핀 Gate), `F1`(PTC 1812), `C1`(1206), `R1`·`R2`(0805), `D1`(0805 LED, 캐소드 = 실크 세로선 쪽) 납땜
2. **`SW1` 토글 스위치**: 3핀 스루홀 삽입 납땜 (레버가 내부 접점 반대 방향으로 꺾이므로 기판의 `ON`/`OFF` 실크 표기와 정확히 일치)
3. **`BT1` 18650 홀더(`BB521`)**: 양 끝 황동 솔더러그를 `6.0 × 9.0 mm` 대형 랜드 위에 올리고 충분히 예열해 납땜 (`+` 실크 = 양극)
4. **`U1` XIAO ESP32-C6**: 핀헤더 납땜형 XIAO를 2×7 홀에 USB-C 포트가 왼쪽 바깥을 향하도록 꽂아 납땜
5. **`J2` 배터리 패드 배선**: XIAO 하부 `J2` 홀에서 위로 뽑은 `28 AWG` 2가닥을 XIAO 뒷면 `BAT+`(`D5` 쪽) / `BAT−`(`D8` 쪽) 패드에 납땜
6. **외장 안테나(`ANT1`) 고정**: U.FL 커넥터를 XIAO에 체결하고 보드 옆면을 따라 배선(홀더 바닥으로 꺾지 말 것, 길이 약 `109 mm`)한 뒤 우측 끝 `ø3.2 mm` 홀 2쌍에 `2.5 mm` 케이블타이 2개로 결속
7. **배터리 장착**: 스위치를 `OFF`로 둔 상태에서 보호회로 내장 18650 볼록형 셀 삽입
8. **충전 확인**: USB-C 충전 중에는 스위치를 `ON` 위치로 유지

## JLCPCB 제작 주문 설정값 (PCB 단품, 손납땜 기준)

업로드 거버 파일: `out/CSI-NODE-PWR-v2.2-JLCPCB-gerber.zip` (홀더·토글스위치·안테나가 로컬 구매 품목이므로 단품 PCB로 발주)

| 주문 항목 | 지정 설정값 |
|---|---|
| Base Material / Layers | `FR-4` / `2` |
| Dimensions / Thickness | `143 × 25 mm` (거버 업로드 시 자동 인식) / `1.6 mm` |
| Surface Finish / Copper Weight | `HASL` (Lead-free 선택 가능) / `1 oz` |
| Via Covering / Min Via Hole | **`Tented`** (거버에 텐팅 반영 완료, 추가 비용 $0) / `0.3 mm` (본 설계 최소 드릴 `0.4 mm`) |
| Remove Order Number | `Specify a location` 또는 `No` |

- **실측 발주 견적 (5장 / 녹색 기준)**: 기판 제작 $5.90(Engineering $4.00 + Edge rounding $0.10 + Board $1.80) + UPS 배송 $8.91 = **총 약 $14.81**.

---

<details>
<summary><b>P-MOSFET 하이사이드 스위치 회로도 및 기구·실크 설계 상세 보기 (클릭)</b></summary>

### 하이사이드 전원 제어 회로

```text
 BT1.+ ──[ F1 PTC 1.1A ]──┬── Q1.S ──╢ Q1 (AO3401A, P-ch) ╟── Q1.D ── VSYS
                          │                                            │
                          └──[ R2 100k ]──┬── Q1.G                     ├── C1 22uF
                                          │                            ├── R1 4.7k → D1 → GND
                              SW1.2 ──────┘                            └── J2.1 (B+)
                              SW1.1 ── GND     (ON: Vgs ≈ -3.7V, 0.5A 부하 시 전압강하 약 30mV)
                              SW1.3 ── 미접속  (OFF: R2 풀업으로 Q1 완전 차단)

 BT1.- ── GND ── J2.2 (B-) / U1.GND / C1.2 / D1.K / SW1.1
```

### 홀더 랜드 및 오조립 방지 실크스크린

- **SMT 솔더러그 치수 정합**: `BB521`(본체 `77.1 × 20.7 × 18.0 mm`, 러그 외곽 `86.0 mm`) 실측 치수에 맞춰 홀더 중심 `±40.0 mm`에 **`6.0 × 9.0 mm` 대형 SMD 랜드** 2개를 배치했습니다(`ø18.5 × 69 mm` 보호회로 셀 수납 확인).
- **실크스크린 최소화**: 현장 오조립을 막는 핵심 극성·방향 표기만 선명하게 남겼습니다 (상면: `+`/`-`, `ON`/`OFF`, `B+`/`B-`, `ANT`, 부품 외곽선 / 하면: `CSI-NODE-PWR v2.2`).

</details>

<details>
<summary><b>국내 구매 부품 명세(BOM) 및 풋프린트 치수 검증표 보기 (클릭)</b></summary>

구매 리스트 CSV 원본: `out/CSI-NODE-PWR-DeviceMart-Purchase.csv`

| 참조 부호 | 부품명 | 구매처 (디바이스마트 상품번호) | 비고 |
|---|---|---|---|
| `U1` | Seeed XIAO ESP32-C6 핀헤더 납땜형 | [15782635](https://www.devicemart.co.kr/goods/view?no=15782635) | 2×7 핀헤더 직접 삽입·납땜 |
| `BT1` | Coms **BB521** 18650 홀더 (SMT) | [12766763](https://www.devicemart.co.kr/goods/view?no=12766763) | 무전선 양 끝 SMT 솔더러그형 |
| `BAT1` | Samsung SDI 35E 3500 mAh 보호회로 볼록형 | [15669309](https://www.devicemart.co.kr/goods/view?no=15669309) | `ø18.5 × 69 mm`, PCM 내장 |
| `SW1` | **AT1D-2M3** 서브미니어처 토글 스위치 | [5444](https://www.devicemart.co.kr/goods/view?no=5444) | SPDT ON-ON, `50 mA / 48 V AC/DC` |
| `ANT1` | **A24-HABUF-P5I** 2.1 dBi U.FL 외장 안테나 | [12043](https://www.devicemart.co.kr/goods/view?no=12043) | 피그테일 5 in (`127 mm`) |
| `W1` / `J2` | 1.25 mm 6핀 하네스 케이블 10 cm (`28 AWG`) | [12228791](https://www.devicemart.co.kr/goods/view?no=12228791) | 2가닥 분리해 `J2` → XIAO BAT 패드 연결 |
| `CT1` | 케이블타이 `100 × 2.5 mm` 흑색 | [15933201](https://www.devicemart.co.kr/goods/view?no=15933201) | 안테나 고정용 2개 사용 |
| `F1` | Bourns `MF-MSMF110-2` PTC 1812 `1.1 A` | [9017109](https://www.devicemart.co.kr/goods/view?no=9017109) | `6 V`, 제조사 권장 랜드 적용 |
| `Q1` | **AO3401A** P-ch MOSFET SOT-23 | [1279215](https://www.devicemart.co.kr/goods/view?no=1279215) | `-30 V / -4 A` (`1=G, 2=S, 3=D`) |
| `C1` | Samsung `CL31B226MPHNNNE` `22 µF / 10 V` X7R 1206 | [7089455](https://www.devicemart.co.kr/goods/view?no=7089455) | 전원 벌크 커패시터 |
| `R1` | Yageo `RC0805FR-074K7L` `4.7 kΩ` 0805 | [8177608](https://www.devicemart.co.kr/goods/view?no=8177608) | 전원 LED 전류 제한 |
| `R2` | Vishay `TNPW0805100KBXEN` `100 kΩ` 0805 | [8237691](https://www.devicemart.co.kr/goods/view?no=8237691) | `Q1` 게이트 풀업 저항 |
| `D1` | Lite-On `LTST-C171GKT` 녹색 LED 0805 | [15674245](https://www.devicemart.co.kr/goods/view?no=15674245) | 전원 상태 표시 |

### 실물 부품 ↔ PCB 풋프린트 정합 검증

- **XIAO Pre-Soldered**: 열 간격 `15.25 mm`, 핀 피치 `2.54 mm`, 드릴 `ø1.00 mm` 일치
- **BB521 + 보호회로 셀**: 랜드 중심 간격 `80.0 mm`(`6.0 × 9.0 mm`), `69 mm` 보호회로 셀 장착 확인
- **AT1D-2M3**: 3핀 일렬 `2.54 mm` 피치, 드릴 `ø1.05 mm` 일치
- **MF-MSMF110-2**: 1812 권장 랜드 `1.5 × 3.2 mm`, 내측 간격 `2.7 mm` 일치
- **W1 / CT1**: `J2` 드릴 `ø1.00 mm`(28 AWG 통과), 안테나 타이 홀 NPTH `ø3.20 mm`(`2.5 mm` 타이 통과)

</details>

<details>
<summary><b>거버·EAGLE 자동 빌드 명령어, DRC 검증 기록 및 Fusion 열기 안내 보기 (클릭)</b></summary>

### 제조 파일 빌드

```bash
cd pcb
python3 build.py    # design.py(단일 소스) → 자체 DRC 통과 시 out/ 거버·BOM·EAGLE(.sch/.brd) 일괄 생성
```

### 검증 결과 및 코드 구성

- **자동 검사(`build.py`)**: 동박 클리어런스, 6개 네트 단일 연결성(union-find), 동일 네트 포함 `Smd-Via` 이격, 실크-솔더마스크 침범 `0`, 최소 선폭/드릴/애뉼러링(`0.30 / 0.40 / 0.20 mm`), 거버 재파싱 외형(`gerbercheck.py`, `143.00 × 25.00 mm`), EAGLE 네트리스트 무결성(`eaglecheck.py`) 전원 통과.
- **외부 상용 도구 검증**: **Autodesk Fusion Electronics DRC 오류 0건**, **JLCPCB 온라인 DFM 제조 위험(danger) 0건**.
- **소스 파일(`out/` 직접 수정 금지)**: `design.py`(단일 원본) · `geom.py` · `drc.py` · `strokefont.py` · `fab.py` · `eagle.py` · `eaglecheck.py` · `gerbercheck.py` · `preview.py` · `build.py`.

### Autodesk Fusion에서 열기

1. Fusion 실행 → **파일 > 열기... > 내 컴퓨터에서 열기...** (`open -a` 명령으로는 열리지 않음)
2. `pcb/out/CSI-NODE-PWR.brd` 선택 후 **규칙 탭 > 디자인 규칙 검사(E)** 실행
   *(macOS 열기 창에서 `Cmd+Shift+G`가 동작하지 않으면 입력기를 영문 `ABC`로 전환 후 입력)*

</details>
