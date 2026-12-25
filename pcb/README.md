# 전원 캐리어 보드 CSI-NODE-PWR v2.2 (`pcb/`)

Seeed XIAO ESP32-C6를 18650 Li-ion 배터리로 구동하기 위한 **손납땜용 동글형 전원 캐리어 기판(143.0 × 25.0 mm)**입니다.

> - **현재 시연 구성**: 이번 시연 노드는 이 기판을 쓰지 않고 XIAO와 레이더를 점퍼선으로 직결합니다 ([`../docs/HARDWARE_GUIDE.md`](../docs/HARDWARE_GUIDE.md)).
> - **차기 완성형 보드**: 레이더 5핀 직결·TP4056 충전·JLCPCB PCBA 실장을 통합한 차기 버전은 **[`v4/README.md`](v4/README.md) (v4.0)**에 있습니다. *(v3.0은 v4.0으로 대체됨)*

## 핵심 사양 및 제조 파일 빌드

- **기판 규격**: `143.0 × 25.0 mm`(모서리 R2), 2층 FR-4, 두께 `1.6 mm`, 동박 `1 oz`, `HASL`, 비아 텐팅(`Tented`)
- **레이아웃**: `[왼쪽 USB-C: XIAO (x 0~23)] ── [SW/P-FET/LED (x 23~41)] ── [18650 SMT 홀더 BB521 (x 41~129)] ── [안테나 타이 홀 (x 130~143)]`

```bash
cd pcb
python3 build.py    # design.py(단일 소스) → 자체 DRC 통과 시 out/ 거버·BOM·EAGLE(.sch/.brd) 생성
```

## 필수 안전·회로·펌웨어 주의사항

- **⚠ XIAO 배터리 패드 극성 주의 (역연결 시 XIAO 즉사)**:
  - `J2`에서 뽑은 `28 AWG` 전선 2가닥을 XIAO 뒷면 패드에 납땜할 때 **`D8` 실크 쪽 = `BAT−`, `D5` 실크 쪽 = `BAT+`** 입니다. 보드 리비전마다 다를 수 있으니 **반드시 실물 각인을 눈으로 확인하고 납땜**하세요.
- **전원 스위치 및 USB 충전 규칙**:
  - 토글 스위치(`AT1D-2M3`, 정격 `50 mA / 48 V`)는 배터리 전류를 직접 흘리지 않고 `Q1`(`AO3401A` P-ch MOSFET) 게이트(`37 µA`)만 제어합니다.
  - **배터리 삽입 시에는 스위치 `OFF`**, **USB-C 충전 중에는 반드시 스위치를 `ON`으로 둡니다**(`OFF`에서는 `Q1` 바디다이오드 전압강하로 인해 만충전이 되지 않음).
- **Li-ion 배터리 취급**: 셀 단락 엄금, **보호회로(PCM) 내장 볼록형 18650 셀** 권장 (`F1` PTC `1.1 A`는 단락 보호용이며 과충전/과방전은 차단하지 못함. 장기 보관 시 배터리 분리).
- **외장 U.FL 안테나 활성화 코드 (`setup()` 최상단 필수)**:
  ```cpp
  pinMode(3, OUTPUT);   digitalWrite(3, LOW);    // WIFI_ENABLE     : RF 스위치 ON
  delay(100);
  pinMode(14, OUTPUT);  digitalWrite(14, HIGH);  // WIFI_ANT_CONFIG : 외장 U.FL 안테나 선택
  ```

## 손납땜 조립 순서 (8단계)

1. **SMD 소자**: `Q1`(SOT-23, 점 표시 = 1번 핀 Gate), `F1`(PTC 1812), `C1`(1206), `R1`·`R2`(0805), `D1`(0805 LED, 캐소드 = 실크 세로선 쪽) 납땜
2. **`SW1` 토글 스위치**: 3핀 스루홀 삽입 납땜 (레버가 접점 반대쪽을 가리키므로 기판의 `ON`/`OFF` 실크 방향과 일치)
3. **`BT1` 18650 홀더(`BB521`)**: 양 끝 황동 솔더러그를 `6.0 × 9.0 mm` 대형 랜드 위에 얹고 충분히 가열해 납땜 (`+` 실크 = 양극)
4. **`U1` XIAO ESP32-C6**: 핀헤더 납땜형 XIAO를 2×7 홀에 USB-C가 왼쪽 바깥을 향하도록 꽂아 납땜
5. **`J2` 배터리 배선**: XIAO 아래 `J2` 홀에서 위로 뽑은 `28 AWG` 2가닥을 XIAO 뒷면 `BAT+`(`D5` 쪽) / `BAT−`(`D8` 쪽) 패드에 납땜
6. **외장 안테나(`ANT1`)**: U.FL 커넥터를 XIAO에 끼우고 보드 가장자리를 따라 배선(홀더 아래로 꺾지 말 것, 거리 약 `109 mm`)한 뒤 오른쪽 끝 `ø3.2 mm` 홀 2쌍에 `2.5 mm` 케이블타이 2개로 고정
7. **배터리 장착**: 스위치를 `OFF`에 두고 보호회로 내장 18650 볼록형 셀 삽입
8. **충전 확인**: USB-C 케이블 연결 중에는 스위치를 `ON`으로 유지

## JLCPCB 주문 설정 (PCB 단품, 손납땜 전제)

업로드 파일: `out/CSI-NODE-PWR-v2.2-JLCPCB-gerber.zip` (홀더·스위치·안테나가 JLCPCB 미취급 품목이므로 PCBA 미사용)

| 항목 | 설정값 |
|---|---|
| Base Material / Layers | `FR-4` / `2` |
| Dimensions / Thickness | `143 × 25 mm` (거버 자동 인식) / `1.6 mm` |
| Surface Finish / Copper Weight | `HASL` (Lead-free 무방) / `1 oz` |
| Via Covering / Min Via Hole | **`Tented`** (거버에 텐팅 반영됨, 추가금 $0) / `0.3 mm` (본 설계 `0.4 mm`) |
| Remove Order Number | `Specify a location` 또는 `No` |

- **실측 견적 (5장 / 녹색)**: 기판 $5.90(Engineering $4.00 + Edge rounding $0.10 + Board $1.80) + UPS 배송 $8.91 = **약 $14.81**.

<details>
<summary><b>전원 스위치 회로도 및 기구·실크 설계 상세 보기 (클릭)</b></summary>

### P-ch MOSFET 하이사이드 스위치 회로

```text
 BT1.+ ──[ F1 PTC 1.1A ]──┬── Q1.S ──╢ Q1 (AO3401A, P-ch) ╟── Q1.D ── VSYS
                          │                                            │
                          └──[ R2 100k ]──┬── Q1.G                     ├── C1 22uF
                                          │                            ├── R1 4.7k → D1 → GND
                              SW1.2 ──────┘                            └── J2.1 (B+)
                              SW1.1 ── GND     (ON: Vgs ≈ -3.7V, 0.5A에서 전압강하 약 30mV)
                              SW1.3 ── 미접속  (OFF: R2 풀업으로 Q1 차단)

 BT1.- ── GND ── J2.2 (B-) / U1.GND / C1.2 / D1.K / SW1.1
```

### 홀더 랜드 및 실크스크린 설계 포인트

- **SMT 솔더러그 홀더 대응**: `BB521`(본체 `77.1 × 20.7 × 18.0 mm`, 패드 외곽 `86.0 mm`) 실물에 맞춰 나사단자대 대신 홀더 중심 `±40.0 mm` 위치에 **`6.0 × 9.0 mm` 대형 SMD 랜드** 2개를 배치했습니다(`18.5 × 69 mm` 보호회로 셀 수납 호환). 바닥 나사홀은 셀에 가려 체결 불가하므로 생략했으며, 진동 보강이 필요하면 옆면 핫멜트나 케이블타이를 사용합니다.
- **실크스크린**: 오조립 방지 필수 표기만 남겼습니다 (상면: `+`/`-`, `ON`/`OFF`, `B+`/`B-`, `ANT`, 부품 윤곽선 / 하면: `CSI-NODE-PWR v2.2`).

</details>

<details>
<summary><b>구매 부품 목록(BOM) 및 실장 호환성 대조표 보기 (클릭)</b></summary>

실제 구매 목록 원본은 `out/CSI-NODE-PWR-DeviceMart-Purchase.csv`입니다.

| 지정 | 품목 | 구매처 (디바이스마트) | 비고 |
|---|---|---|---|
| `U1` | Seeed XIAO ESP32-C6 핀헤더 납땜형 | [15782635](https://www.devicemart.co.kr/goods/view?no=15782635) | 2×7 핀헤더 직접 삽입·납땜 |
| `BT1` | Coms **BB521** 18650 홀더 (SMT) | [12766763](https://www.devicemart.co.kr/goods/view?no=12766763) | 전선 없음, 양 끝 SMT 솔더러그 |
| `BAT1` | Samsung SDI 35E 3500 mAh 보호회로 볼록형 | [15669309](https://www.devicemart.co.kr/goods/view?no=15669309) | `ø18.5 × 69 mm`, PCM 내장 |
| `SW1` | **AT1D-2M3** 서브미니어처 토글 | [5444](https://www.devicemart.co.kr/goods/view?no=5444) | SPDT ON-ON, `50 mA / 48 V AC/DC` |
| `ANT1` | **A24-HABUF-P5I** 2.1 dBi U.FL 안테나 | [12043](https://www.devicemart.co.kr/goods/view?no=12043) | 피그테일 5 in (`127 mm`) |
| `W1` / `J2` | 1.25 mm 6핀 하네스 케이블 10 cm (`28 AWG`) | [12228791](https://www.devicemart.co.kr/goods/view?no=12228791) | 2가닥 절단해 `J2` → XIAO BAT 패드 배선 |
| `CT1` | 케이블타이 `100 × 2.5 mm` 흑색 | [15933201](https://www.devicemart.co.kr/goods/view?no=15933201) | 안테나 고정용 2개 사용 |
| `F1` | Bourns `MF-MSMF110-2` PTC 1812 `1.1 A` | [9017109](https://www.devicemart.co.kr/goods/view?no=9017109) | `6 V`, 제조사 권장 랜드 적용 |
| `Q1` | **AO3401A** P-ch MOSFET SOT-23 | [1279215](https://www.devicemart.co.kr/goods/view?no=1279215) | `-30 V / -4 A` (`1=G, 2=S, 3=D`) |
| `C1` | Samsung `CL31B226MPHNNNE` `22 µF / 10 V` X7R 1206 | [7089455](https://www.devicemart.co.kr/goods/view?no=7089455) | 벌크 커패시터 |
| `R1` | Yageo `RC0805FR-074K7L` `4.7 kΩ` 0805 | [8177608](https://www.devicemart.co.kr/goods/view?no=8177608) | LED 전류 제한 |
| `R2` | Vishay `TNPW0805100KBXEN` `100 kΩ` 0805 | [8237691](https://www.devicemart.co.kr/goods/view?no=8237691) | `Q1` 게이트 풀업 |
| `D1` | Lite-On `LTST-C171GKT` 녹색 LED 0805 | [15674245](https://www.devicemart.co.kr/goods/view?no=15674245) | 전원 표시 |

### 구매품 ↔ PCB 풋프린트 치수 검증

- **XIAO Pre-Soldered**: 열 간격 `15.25 mm`, 피치 `2.54 mm`, 드릴 `ø1.00 mm` 일치
- **BB521 + 보호회로 셀**: 랜드 중심 간격 `80.0 mm`(`6.0 × 9.0 mm`), `69 mm` 보호회로 셀 수납 확인
- **AT1D-2M3**: 3핀 일렬 `2.54 mm` 피치, 드릴 `ø1.05 mm` 일치
- **MF-MSMF110-2**: 1812 권장 랜드 `1.5 × 3.2 mm`, 내측 간격 `2.7 mm` 일치
- **W1 / CT1**: `J2` 드릴 `ø1.00 mm`(28 AWG 통과), 안테나 고정 NPTH `ø3.20 mm`(`2.5 mm` 타이 통과)

</details>

<details>
<summary><b>DRC·DFM 검증 기록, 파일 구조 및 Fusion 열기 방법 보기 (클릭)</b></summary>

### 검증 결과

- **자체 자동 검사(`build.py`)**: 동박 클리어런스, 6개 네트 단일 연결성(union-find), 동일 네트 포함 `Smd-Via` 이격, 실크-솔더마스크 침범 `0`, 최소 선폭/드릴/애뉼러링(`0.30 / 0.40 / 0.20 mm`), 거버 재파싱 외형(`gerbercheck.py`, `143.00 × 25.00 mm`), EAGLE 네트리스트 무결성(`eaglecheck.py`) 전원 통과.
- **외부 도구 검증**: **Autodesk Fusion Electronics DRC 오류 0건**, **JLCPCB 온라인 DFM 제조 위험(danger) 0건**(비아 텐팅 `fab.TENT_VIAS` 적용으로 리플로우 솔더 위킹 위험 제거).

### 코드 구조 (`design.py` 단일 소스, `out/` 직접 수정 금지)

- `design.py`(형상·배치·네트·배선·실크 원본) · `geom.py`(도형 거리) · `drc.py`(DRC) · `strokefont.py`(3×5 폰트) · `fab.py`(Gerber/Excellon/BOM/CPL) · `eagle.py`(EAGLE 9.x `.sch`/`.brd`) · `eaglecheck.py` · `gerbercheck.py` · `preview.py` · `build.py` · `out/`(생성물)

### Autodesk Fusion에서 열기

1. Fusion 실행 → **파일 > 열기... > 내 컴퓨터에서 열기...** (`open -a` 명령으로는 열리지 않음)
2. `pcb/out/CSI-NODE-PWR.brd` 선택 후 **규칙 탭 > 디자인 규칙 검사(E)** 실행
   *(macOS 열기 창에서 `Cmd+Shift+G`가 동작하지 않으면 입력기를 영문 `ABC`로 전환 후 입력)*

</details>
