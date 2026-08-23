# CSI-NODE-PWR v2.2

> **8/22:** 차기 보드 **v4.0(JLCPCB PCBA 완성형, 손납땜 = XIAO·레이더 2개)** 는 `v4/README.md`. 이 v2.2 보드를 부품 없이 쓰는 방법은 `../docs/MINIMAL_BUILD.md`.

> **이번 주 결정(8/20):** 이 v2.2 기판을 그대로 쓴다. 레이더(LD2410C-P)는 `docs/PERFBOARD.md`의 만능기판 어댑터로 연결.
> 통합 보드 v3.0(레이더 직결·TP4056 충전·MT3608 승압·EXP 헤더)은 DRC까지 끝냈지만 주문 시간이 없어 `future_v3/`에 보관했다.

Wi-Fi CSI 기반 비접촉 생활·건강 모니터링 노드의 **전원 캐리어 보드**.
Seeed XIAO ESP32-C6 를 18650 Li-ion 으로 돌리기 위한 결선용 기판이다.
PKNU Physical AI / Grounding Project

**143.0 × 25.0 mm, 2층, 1.6 mm, HASL** — 왼쪽 끝에 USB-C, 오른쪽 끝에 안테나가
나오는 "USB 랜카드 / 동글" 형태의 스틱 보드.

```
 ┌──────────────────────────────────────────────────────────────────────────┐
◄┤ XIAO ESP32-C6 │ SW/FET/LED │      18650 홀더 (BB521)      │  ANT 고정부   │
 └──────────────────────────────────────────────────────────────────────────┘
  USB-C                                                          안테나 →
  x 0~23        x 23~41        x 41~129                     x 130~143
```

---

## 1. 사용 부품 (실제 구매품 기준)

| 지정 | 품목 | 출처 | 비고 |
|---|---|---|---|
| U1 | Seeed XIAO ESP32-C6 **핀헤더 납땜형** | [devicemart 15782635](https://www.devicemart.co.kr/goods/view?no=15782635) | 캐리어에 직접 삽입·납땜 |
| BT1 | Coms **BB521** 18650 홀더 (SMT) | [devicemart 12766763](https://www.devicemart.co.kr/goods/view?no=12766763) | **전선 없음.** 양 끝 솔더러그 |
| BAT1 | Samsung SDI 35E 3500 mAh 보호회로 볼록형 | [devicemart 15669309](https://www.devicemart.co.kr/goods/view?no=15669309) | 18.5 × 69 mm, PCM 내장 |
| SW1 | **AT1D-2M3** 서브미니어처 토글 | [devicemart 5444](https://www.devicemart.co.kr/goods/view?no=5444) | SPDT ON-ON, **50 mA / 48 V AC/DC** |
| ANT1 | **A24-HABUF-P5I** 2.1 dBi U.FL 안테나 | [devicemart 12043](https://www.devicemart.co.kr/goods/view?no=12043) | 피그테일 5 in ≈ 127 mm |
| W1 | 1.25 mm 6핀 하네스 케이블 10 cm, 28 AWG | [devicemart 12228791](https://www.devicemart.co.kr/goods/view?no=12228791) | 6가닥 중 2가닥을 잘라 BAT 배선으로 사용 |
| CT1 | 케이블타이 100 × 2.5 mm, 흑색 100개 | [devicemart 15933201](https://www.devicemart.co.kr/goods/view?no=15933201) | 안테나 고정에 2개 사용 |
| F1 | Bourns MF-MSMF110-2, PTC 1812 1.1 A | [devicemart 9017109](https://www.devicemart.co.kr/goods/view?no=9017109) | 6 V, 1개 구매, 제조사 권장 land 적용 |
| Q1 | **AO3401A** P-ch MOSFET SOT-23 | [devicemart 1279215](https://www.devicemart.co.kr/goods/view?no=1279215) | −30 V / −4 A |
| C1 | Samsung CL31B226MPHNNNE 22 µF / 10 V X7R 1206 | [devicemart 7089455](https://www.devicemart.co.kr/goods/view?no=7089455) | 1개 구매, 벌크 |
| R1 | Yageo RC0805FR-074K7L 4.7 kΩ 0805 | [devicemart 8177608](https://www.devicemart.co.kr/goods/view?no=8177608) | LED 전류제한 |
| R2 | Vishay TNPW0805100KBXEN 100 kΩ 0805 | [devicemart 8237691](https://www.devicemart.co.kr/goods/view?no=8237691) | 1개 구매, Q1 게이트 풀업 |
| D1 | Lite-On LTST-C171GKT 녹색 LED 0805 | [devicemart 15674245](https://www.devicemart.co.kr/goods/view?no=15674245) | 전원 표시 |
| J2 | W1에서 자른 절연전선 2가닥 직납땜 | 위 W1 | XIAO 뒷면 BAT+/BAT− 패드로 |

> 실제 구매용 파일은 `out/CSI-NODE-PWR-DeviceMart-Purchase.csv`다. 기존 BOM/CPL은
> 설계·좌표 확인용이며 JLCPCB 조립 주문에는 사용하지 않는다.

### 구매품 ↔ PCB 실장 호환성 대조

| 구매품 | 구매품 규격 | PCB 쪽 규격 | 판정 |
|---|---|---|---|
| XIAO ESP32-C6 Pre-Soldered | 2×7, 2.54 mm 피치 핀헤더 | 열 간격 15.25 mm, 피치 2.54 mm, 드릴 ø1.00 mm | 직접 삽입·납땜 가능 |
| BB521 홀더 | 상품 표기 80 mm, 양 끝 SMT 솔더러그 | 랜드 중심 간격 80.0 mm, 각 6.0 × 9.0 mm | 러그 위치·공차 수용 |
| 보호회로 18650 | ø18.5 × 69 mm, 볼록형 | BB521 스프링 접점형 18650 수납부 | 수납 가능(동일 상품 구매후기도 확인) |
| AT1D-2M3 | 3핀 일렬, 2.54 mm 피치 | 드릴 ø1.05 mm, 피치 2.54 mm | 직접 삽입·납땜 가능 |
| MF-MSMF110-2 | Bourns Style 1 / 1812 | 제조사 권장 land 1.5 × 3.2 mm, 내측 간격 2.7 mm | 일치 |
| AO3401A | SOT-23, 1=G / 2=S / 3=D | SOT-23 3패드 및 핀 매핑 동일 | 일치 |
| C1 / R1 / R2 / D1 | 1206 / 0805 / 0805 / 0805 | 각각 동일한 표준 패키지 land | 일치 |
| A24-HABUF-P5I | U.FL, 피그테일 127 mm | XIAO U.FL까지 약 109 mm, 고정홀 2쌍 | 연결·고정 가능 |
| W1 / CT1 | 28 AWG / 폭 2.5 mm | J2 드릴 ø1.00 mm / NPTH ø3.20 mm | 통과·납땜 가능 |

---

## 2. 부품이 바뀌면서 설계가 달라진 두 지점

### 2-1. 홀더에 전선이 없다 → 대형 SMD 랜드

BB521 실물 사진을 확인한 결과 v1.0 에서 가정했던 전선인출형이 아니라
**양 끝에 납작한 황동 솔더러그가 밖으로 뻗어 있는 SMT 실장형**이다
(BeiLaMoo PA18650\*1-SMT 계열, 본체 77.1 × 20.7 × 18.0 mm).

→ 나사단자대를 없애고, 러그를 그대로 얹어 납땜하는 **6.0 × 9.0 mm 랜드** 2 개로
바꿨다. 동형 18650 SMT 홀더 제조 도면의 패드 외곽 86.0 mm에 맞춰 랜드 중심은
홀더 중심에서 **±40.0 mm**로 잡았다. 본체 끝(±38.55) 기준으로 **안쪽 1.55 mm ~
바깥 4.45 mm**를 덮어 러그가 랜드 위에 떨어진다. 이 홀더 계열은 보호회로 내장형
셀도 수용하도록 명시되어 있어 구매 배터리(18.5 × 69 mm)와 호환된다.

### 2-2. 스위치가 50 mA 짜리다 → 배터리 경로에 넣으면 안 된다

AT1D-2M3 제조 도면상 정격은 **50 mA / 48 V AC/DC**다. XIAO의 Wi-Fi 송신 전류는
접점 정격을 넘을 수 있으므로 스위치를 전원 경로에 직렬로 넣지 않는다.

→ 스위치는 **P-ch MOSFET Q1 의 게이트만 흔든다.**

```
 BT1.+ ──[ F1 PTC 1.1A ]──┬── Q1.S ──╢ Q1 (AO3401A, P-ch) ╟── Q1.D ── VSYS
                          │                                            │
                          └──[ R2 100k ]──┬── Q1.G                     ├── C1 22uF
                                          │                            ├── R1 → D1 → GND
                              SW1.2 ──────┘                            └── J2.1 (B+)
                              SW1.1 ── GND     (ON)
                              SW1.3 ── 미접속  (OFF)

 BT1.- ── GND ── J2.2 (B-) / U1.GND / C1.2 / D1.K / SW1.1
```

* 스위치에 흐르는 전류 = 3.7 V / 100 kΩ ≈ **37 µA** (정격의 0.07 %)
* ON: 게이트가 GND 로 당겨져 Vgs ≈ −3.7 V → Q1 도통, 0.5 A 에서 전압강하 약 30 mV
* OFF: R2 가 게이트를 소스로 올려 Q1 차단 → 배터리에서 XIAO 로 가는 경로가 끊긴다
* **USB 충전 중에는 스위치를 ON으로 둔다.** OFF에서는 충전 전류가 Q1의
  바디다이오드를 거쳐 충전기가 실제 셀 전압보다 높게 인식하므로 완전 충전을
  보장할 수 없다. ON에서는 MOSFET 채널을 통해 양방향으로 정상 충전된다.

---

## 3. 폼팩터 / 기구

* 보드 **143 × 25 mm**, 모서리 R2, 두께 1.6 mm
* **왼쪽 끝**: XIAO 의 USB-C 가 보드 왼쪽 모서리로 나온다. 핀헤더 납땜형 XIAO를
  캐리어의 2×7 홀에 직접 삽입·납땜하며 USB-C 커넥터는 캐리어 외곽 쪽을 향한다.
* **오른쪽 끝**: ø3.2 mm 케이블타이 구멍 2 쌍 (x = 132 / 138.5, y = 3 / 22).
  구매품인 2.5 mm 폭 타이가 제조공차까지 포함해 통과한다. 안테나 몸통을 여기에
  묶으면 안테나가 제품 끝에서 밖으로 뻗는다.
* U.FL 배선 거리: XIAO 의 U.FL 소켓(x ≈ 23) → 안테나 고정점(x ≈ 132) = **약 109 mm**.
  Digi 공식 5 in(127 mm) 기준 18 mm, 디바이스마트 상세의 약 120 mm 표기 기준으로도
  약 11 mm가 남는다. 케이블을 홀더 아래로 꺾지 말고 보드 가장자리를 따라 배선한다.
* 홀더는 **솔더러그 2 곳 납땜만으로 고정**한다. BB521 바닥의 나사구멍은 셀 밑에
  깔려서 실제로 체결이 불가능하므로 대응 구멍을 두지 않았다. 진동이 걱정되면
  홀더 옆면에 핫멜트를 조금 흘리거나 스틱 전체를 케이블타이로 한 바퀴 묶으면 된다.

---

## 4. 실크스크린

설명문·안내문은 전부 뺐다. **틀리게 조립하면 부품이 죽는 표시만** 남겼다.

* 상면: `+` / `-` (홀더 극성), `ON` / `OFF` (실제 레버 방향), `B+` / `B-` (XIAO 배터리패드
  인출선), `ANT`, 부품 윤곽선
* 하면: `CSI-NODE-PWR v2.2` 한 줄

---

## 5. 검증 결과

| 검사 | 도구 | 결과 |
|---|---|---|
| 동박 클리어런스 | 자체 DRC (`drc.py`) | 전체 빌드 시 자동 검사 |
| 네트 연결성 (union-find) | 자체 DRC | 6 네트 전부 단일 연결 성분 |
| 비아 ↔ SMD 패드 (Smd-Via) | 자체 DRC | 통과 (같은 네트도 검사) |
| 실크 ↔ 솔더마스크 개구부 | 자체 DRC | 침범 0 |
| 실크 보드 밖 이탈 | 자체 DRC | 없음 |
| 최소 선폭/드릴/애뉼러링 | 자체 DRC | 0.30 / 0.40 / 0.20 mm — JLCPCB 한계 이상 |
| 거버 왕복 재파싱 | `gerbercheck.py` | 외형 **143.00 × 25.00 mm** 일치 |
| EAGLE 파일 참조 무결성 + 네트리스트 대조 | `eaglecheck.py` | 통과 |
| **Autodesk Fusion Electronics DRC** | Fusion | **오류 0건** |
| **JLCPCB 거버 인식/DFM** | JLCPCB 업로드 | v2.2 최종 ZIP: **2층 / 143 × 25 mm 정상 인식**, 제조 위험 0 |

JLCPCB DFM 세부(2026-08-14 재업로드): 라우팅 제조 위험 항목 0, 솔더마스크 4 항목
전부 0, 드릴 8 항목 전부 0,
Annular ring 6/6 Good, Silkscreen to pad 17/17 Good, Silkscreen line width 58/58 Good.
남은 경고 1 건은 `tht to smd`(= 비아↔패드 이격) 로, JLCPCB 기준 danger < 2.03 mm /
warning 2.03~3.05 mm 인 **조립 권고**다. 리플로우 시 납이 비아로 빨려 들어가는 것을
막으려는 항목이라 **비아를 텐팅**(`fab.TENT_VIAS`)해서 danger 2 건을 없앴고,
남은 1 건은 경고 구간이며 손납땜에는 영향이 없다.

> Fusion 이 처음에 잡았던 유일한 오류는 `Smd-Via` (GATE 비아가 Q1.G 패드에서
> 0.10 mm) 였다. 같은 네트라 자체 DRC 가 건너뛰던 항목이라, 비아를 (35.5, 5.9) 로
> 옮기고 **같은 네트라도 비아↔SMD 패드를 검사하도록 `drc.py` 에 규칙을 추가**했다.

---

## 6. 조립 순서

1. **SMD 부품 먼저** — Q1(SOT-23, 점이 1번핀 G), F1, C1, R1, R2, D1(캐소드 = 실크 세로선 쪽)
2. **SW1** — 3핀 스루홀. 제조 도면상 레버는 접점 반대쪽을 가리키므로 PCB의
   인쇄된 `ON/OFF` 방향을 그대로 따른다
3. **BT1 홀더** — 러그를 양 끝 큰 랜드에 얹고 인두로 충분히 가열해 넉넉히 납땜.
   `+` 실크가 있는 쪽이 홀더의 ⊕ 단자다
4. **U1** — 핀헤더 납땜형 XIAO를 캐리어의 2×7 홀에 직접 삽입해 납땜
5. **J2 → XIAO 뒷면 배터리 패드** 28 AWG 두 가닥. XIAO 밑 J2 자리에서 위로 뽑는다
   > ⚠ XIAO ESP32-C6 뒷면 BAT 패드는 **`D8` 실크 쪽이 BAT−, `D5` 실크 쪽이 BAT+** 다.
   > 개체/리비전마다 다를 수 있으니 **실물에서 눈으로 확인하고 납땜할 것.**
   > 반대로 연결하면 XIAO 가 즉사한다.
6. **안테나** — U.FL 을 XIAO 소켓에 딸깍 끼우고, 몸통을 오른쪽 끝 ø3.2 mm 구멍
   2 쌍에 2.5 mm 케이블타이 2개로 고정
7. **셀 삽입** — Samsung SDI 볼록형. 스위치 OFF 상태에서 넣는다
8. **충전** — USB-C를 연결한 동안에는 스위치를 `ON`에 둔다

### 펌웨어 (외장 안테나 활성화)

XIAO ESP32-C6 는 세라믹 안테나 / U.FL 을 RF 스위치로 고른다. `setup()` 맨 앞에:

```cpp
pinMode(3, OUTPUT);   digitalWrite(3, LOW);    // WIFI_ENABLE      : RF 스위치 ON
delay(100);
pinMode(14, OUTPUT);  digitalWrite(14, HIGH);  // WIFI_ANT_CONFIG  : 외장 U.FL 선택
```

---

## 7. JLCPCB 주문 설정

`out/CSI-NODE-PWR-v2.2-JLCPCB-gerber.zip` 을 그대로 업로드.

| 항목 | 값 |
|---|---|
| Base Material / Layers | FR-4 / 2 |
| Dimensions | 143 × 25 mm (거버에서 자동 인식) |
| PCB Thickness | 1.6 mm |
| Surface Finish | HASL (lead-free 도 무방) |
| Outer Copper Weight | 1 oz |
| Via Covering | **Tented** (거버에 이미 텐팅되어 있다. $0.00) |
| Min via hole size | 0.3 mm (본 설계 0.4 mm) |
| Remove Order Number | Specify a location 또는 No |

부품 실장은 하지 않는다(홀더·스위치·안테나가 JLCPCB 취급 부품이 아니다). 손납땜 전제.

**실측 견적 (2026-08-14, 5 pcs / 2 days / FR-4 / 1.6 mm / HASL / 녹색):**
Engineering fee $4.00 + Deburring/Edge rounding $0.10 + Board $1.80 = **$5.90**,
배송 UPS Worldwide Express 2~5 영업일 **$8.91** (0.18 kg) → 합계 약 **$14.81**.

### Li-ion 취급

* 셀을 절대 단락시키지 말 것. 보호회로(PCM) 내장 셀 권장
* F1(PTC 1.1 A) 은 배선 단락에 대한 최소 안전장치일 뿐 과충전/과방전은 막지 못한다
* 과방전 방지는 XIAO 쪽 배터리 관리에 의존한다. 장기 보관 시 셀을 빼 둘 것

---

## 8. 파일 구조

`design.py` 가 **단일 소스**다. 다른 파일은 전부 여기서 파생된다.
`out/` 은 생성물이므로 **직접 고치지 말 것.**

```
pcb/
├── design.py        ★ 여기만 고친다 (형상·배치·네트·배선·실크)
├── geom.py          볼록도형 거리 계산
├── drc.py           클리어런스 / 연결성 / 실크 / Smd-Via / 최소치 검사
├── strokefont.py    3×5 스트로크 폰트
├── fab.py           Gerber(RS-274X) / Excellon / BOM / CPL / 네트리스트
├── eagle.py         EAGLE 9.x .sch / .brd 작성 (DESIGNRULES 포함)
├── eaglecheck.py    .sch/.brd 참조 무결성 + design.py 네트리스트 대조
├── gerbercheck.py   생성한 거버를 독립적으로 재파싱해서 렌더링
├── preview.py       matplotlib 미리보기
├── build.py         전체 빌드 (DRC 실패하면 제조 파일을 만들지 않는다)
└── out/             생성물
```

```bash
cd ~/grounding/pcb
python3 build.py
```

### Fusion 에서 열기

Fusion 은 `.brd` 확장자를 등록하지 않으므로 `open -a` 로는 안 열린다.

1. Fusion → **파일 → 열기...**
2. 대화상자 왼쪽 아래 **내 컴퓨터에서 열기...**
3. `~/grounding/pcb/out/CSI-NODE-PWR.brd` 선택
4. DRC 는 **규칙 탭 → 디자인 규칙 검사(E)**

> macOS 파일 대화상자에서 `Cmd+Shift+G` 가 안 먹으면 한글 입력기가 잡아먹은
> 것이다. `Ctrl+Space` 로 ABC 로 바꾸고 다시 누르면 된다.
