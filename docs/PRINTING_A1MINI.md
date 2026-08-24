# 인클로저 출력 가이드

Bambu Lab A1 mini 에 PETG 로 뽑는다.

## 0. 바로 출력하려면 (프로젝트 하나, 플레이트 2장, 케이스 v2.6)

`enclosure/print/CSI-NODE-PWR_v26_2plates.3mf` 를 Bambu Studio에서 열면 **플레이트 1(트레이+쿠폰)**, **플레이트 2(커버+스탠드)** 가
검정 **Bambu PETG Basic** 설정으로 올라와 있다(서포트·배치·객체별 설정 포함, 경고 0건). 왼쪽 위 플레이트 탭에서 1 → 2 순서로
「플레이트 슬라이스」→「플레이트 출력하기」. microSD로 출력하려면 G-code가 든 `CSI-NODE-PWR_v26_2plates_SLICED.3mf` 를 복사한다.

| 항목 | 값 |
|---|---|
| 예상 시간 / 필라멘트 | 플레이트 1 **1 h 16 m / 26.5 g**, 플레이트 2 **2 h 43 m / 61.8 g**(모델 + 서포트). 노드 1대분 합계 약 4시간 · 88 g |
| 필라멘트 · 베드 | Bambu PETG Basic 검정 · Textured PEI 70 °C · 노즐 245 °C |
| 서포트 | 일반(자동) **격자**, 빌드 플레이트 위에만. **커버 안쪽에만** 생긴다. 트레이·스탠드·쿠폰은 객체별로 OFF(쿠폰은 뒤집어 출력), 커버 스냅 창은 블로커 페인팅 |
| 프리셋 | 프로세스 `0.20mm PETG GroundingSense v25d @BBL A1M`, 필라멘트 `PETG Basic Black GS v25d @BBL A1M` (앱에 설치됨, 프로젝트가 자동 선택) |

**v2.5에서 고친 것**: 플레이트 2의 부품이 오른쪽으로 34 mm 밀려 스탠드가 베드 끝(X 179 mm)에 붙어 있었고(플레이트 병합 스크립트의 간격 오류),
microSD용 파일에는 A1 mini 시작 G-code(베드 레벨링·퍼지)가 빠져 있었다. 둘 다 고치고 자동 검사를 넣었다. 그림과 자세한 설명은 `enclosure/print/README.md`,
첫 층 배치 그림은 `docs/figures/print_layout_plate1.png` · `print_layout_plate2.png` 이고, 슬라이스할 때마다 G-code 에서 다시 그려진다. (v2.5 때의 수정 전/후 비교는 `print_plate2_fix.png` 에 이력으로 남아 있다.)

## 0-b. 만드는 순서 (Fusion → STL → Bambu Studio)

1. **Fusion 스크립트 실행**: Fusion 360 → 유틸리티 → 스크립트 및 애드인 → `CsiNodeEnclosure` → 실행.
   (스크립트 위치: `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/Scripts/CsiNodeEnclosure/`,
   저장소 사본: `enclosure/fusion/`.) 실행하면 `enclosure/exports/`에 STL 4개가 생긴다.
   - `CSI-NODE-PWR_Enclosure_Tray.stl` (바닥)
   - `CSI-NODE-PWR_Enclosure_Cover.stl` (뚜껑, 레이더 창 포함)
   - `CSI-NODE-PWR_Clearance_Coupon.stl` (치수 확인용 작은 조각, 20분)
   - `CSI-NODE-PWR_Desk_Stand.stl` (세워 두는 스탠드)
2. 치수 바꾸고 싶으면 `enclosure_spec.py` 숫자만 고치고 다시 실행. 스크립트가 먼저 **간섭 검사**를 하고 실패하면 만들지 않는다.
   터미널에서 미리 확인: `python3 enclosure_spec.py` → `clearance check: PASS`.
3. Bambu Studio에서 STL 열기 → 아래 설정 → 슬라이스 → 출력.

## 1. 출력 방향 (서포트는 커버 안쪽만, 자동)

| 부품 | 놓는 방향 | 이유 |
|---|---|---|
| Tray | 바닥면이 베드 | 스냅 암이 수직으로 서야 강하다 |
| Cover | **열린 테두리가 베드** (모델 기본 자세) | v2.5 스커트가 바깥 면과 같은 면이라 바닥부터 그대로 올라간다. 지붕(38 mm)과 레이더 포켓 리브는 **안쪽 격자 서포트**가 받친다(트리는 PETG에서 노즐에 맞아 실패). 레이더 창(1.0 mm)은 지붕 윗면의 얕은 홈 |
| Coupon | **지붕이 베드**(뒤집음) | 서포트 없이 찍힌다(버리는 부품이라 윗면 거칠어도 됨) |
| Stand | 바닥이 베드 | 포켓은 위로 열림 |

A1 mini 베드 180 × 180 mm. Cover는 길이 167 mm라 **대각선 말고 그냥 가로로** 놓으면 들어간다.

## 2. PETG 설정 (Bambu Studio "Bambu PETG Basic" 순정 + 프로세스 수정. 실제 적용값은 `enclosure/print/README.md`)

| 항목 | 값 | 메모 |
|---|---|---|
| 노즐 온도 | **245 °C** (첫 층 250) | 필라멘트별 235–255 |
| 베드 온도 | **70 °C** (텍스처 PEI) | 모서리 들리면 75–80 |
| 레이어 높이 | 0.2 mm | 스냅 램프가 4단 계단이라 0.2가 맞다 |
| 벽 | 3 라인 (1.2 mm) | 스냅 암 두께 2.0 mm → 속이 꽉 찬다 |
| 인필 | 30 % 자이로이드 | |
| 팬 | **40 %** (최대 60) | 100 %면 층간 접착 약해져 스냅 암이 부러진다 |
| 속도 | 외벽 40 mm/s, 브리지 25 mm/s | A1 mini 개방형이라 천천히 |
| 브리지 팬 | 80 % | 지붕 33 mm 브리징용 |
| Z 홉 | 0.4 mm | PETG 끌림 자국 방지 |
| 건조 | 65 °C 6–8 h | 줄 늘어짐(stringing)의 90 %는 습기 |

예상 시간/무게는 위 0절의 플레이트 단위 값을 쓴다(슬라이서가 플레이트로만 계산한다). 노드 1대분 합계 약 4시간 · 88 g.

## 3. 출력 후 확인 (5분)

1. **Coupon**에 XIAO가 꽂힌 보드 끝을 대 본다. USB-C 케이블이 도어웨이에 들어가고 토글 레버가 슬롯 위로 4 mm 올라오면 OK.
   안 맞으면 `HEADER_STANDOFF_MM`, `USB_C_SHELL_HEIGHT_MM`, `SWITCH_LEVER_HEIGHT_MM`을 실측값으로.
2. 레이더 모듈을 Cover 천장의 **네 모서리 리브** 안에 끼운다 (안테나 면 = 패치 2개 있는 면이 **창 쪽**). 빡빡하면 리브 안쪽을 칼로 한 번.
3. 보드를 Tray에 내리고 Cover를 덮어 양옆을 누르면 스냅 4개가 "딸깍". 열 때는 옆면 창에 손톱을 넣어 밀어낸다.
4. RP-SMA 벌크헤드: Cover 오른쪽 끝벽 구멍에 안쪽→바깥으로 끼우고 너트를 손으로 조인 뒤 안테나를 돌려 끼운다.
5. 책상에 둘 때는 **Stand에 USB 쪽을 아래로** 세운다 → 레이더 창이 방을 향하고 안테나가 위를 향한다. 충전 케이블은 스탠드 바닥 구멍으로.

## 4. 실측 게이트 (출력 전에 꼭)

`enclosure_spec.py`의 세 값은 보드 도면에서 알 수 없어 **가정값**이다. 조립된 보드에서 자로 재서 고친다.

| 변수 | 가정 | 재는 곳 |
|---|---|---|
| `HEADER_STANDOFF_MM` | 2.5 | 캐리어 윗면 ↔ XIAO 기판 아랫면 |
| `USB_C_SHELL_HEIGHT_MM` | 3.2 | XIAO 기판 윗면 ↔ USB-C 금속 껍데기 위 |
| `SWITCH_LEVER_HEIGHT_MM` | 13.0 | 캐리어 윗면 ↔ 레버 끝 |
| `HOLDER_BODY_HEIGHT_MM` | 18.0 | 쿠팡 홀더 본체 높이 (셀 뺀 상태) |
