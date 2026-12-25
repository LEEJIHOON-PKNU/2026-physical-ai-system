# 3D 프린터 출력 파일 (`enclosure/print/`, v2.7)

Bambu Lab A1 mini + Bambu PETG Basic(검정) 기준 **무서포트** 출력용 3MF·G-code 생성 스크립트와 판 구성 안내입니다.

## 출력 파일 생성 및 자동 검증

```bash
cd enclosure/print
./make_print.sh            # 3MF + SLICED.3mf 생성 후 gcode_check.py 검증 (RESULT: PASS 필수)
GAP=10 ./make_print.sh     # 부품 간 목표 최소 간격(mm) 변경 시
PACK= ./make_print.sh      # 직접 줄 배치 대신 기본 자동 배치 확장 방식 사용 시
```

## 권장 출력 순서

1. **쿠폰 1회 먼저 출력 (`CSI-NODE_v27_coupon.3mf`, 44분 · 10.7 g)**:
   - 실제 XIAO에 점퍼선을 끝까지 꽂아 레일 위에 덜컹거리지 않고 앉는지 확인합니다. (상세: [`../README.md`](../README.md))
   - 쿠폰에 달린 **스냅 팔 2개를 손톱으로 안쪽으로 밀어 탄성 있게 돌아오는지** 확인합니다(`0.45 mm` 틈이 융착되면 뚜껑이 닫히지 않음).
2. **노드 본품 출력**:
   - **4대 제작 시 `CSI-NODE_v27_node_x2.3mf` 2회 출력 권장** (총 8시간 39분, 1대분 4회 대비 베드 회수 횟수 절반).
   - 여분 받침까지 한 판에 묶을 때는 `CSI-NODE_v27_node_x2_stand_x4.3mf`(부품 10개, A1 mini 베드 최대치, 7시간 5분)를 쓰되, 실패 시 155 g 손실이므로 **반드시 첫 층 안착을 확인한 뒤 자리를 비웁니다.**
3. **치수 보정이 필요할 때**:
   - 쿠폰을 건너뛰고 본품부터 다량 출력하지 마세요. 커넥터 높이가 안 맞으면 `enclosure/spec.py`의 `DUPONT_SHELL_LEN_MM`을 실측값으로 고친 뒤 `python3 enclosure/build.py && ./enclosure/print/make_print.sh`를 실행합니다.

## 파일 목록

| 파일 | 구성 및 용도 | 부품 간격 | 시간 · 무게 |
|---|---|---|---|
| **`CSI-NODE_v27_coupon.3mf`** | **최초 1회 필수** 치수·스냅 확인용 쿠폰 | 단일 부품 | 44분 · 10.7 g |
| **`CSI-NODE_v27_node.3mf`** | 노드 1대분 (트레이 + 뚜껑 + 스탠드) | `8.10 mm` | 2시간 14~15분 · 46.0 g |
| **`CSI-NODE_v27_node_x2.3mf`** | 노드 **2대분** (4대 제작 시 2회 반복) | **`18.20 mm`** | 4시간 19분 · 91.4 g |
| **`CSI-NODE_v27_node_x2_stand_x4.3mf`** | 노드 **2대분 + 여분 받침 4개** (총 10부품) | **`8.13 mm`** | 7시간 5분 · 155.4 g |
| `CSI-NODE_v27_stand.3mf` | 받침 1개 단독 출력 | 단일 부품 | 51분 · 16.1 g |
| `CSI-NODE_v27_stand_x4.3mf` | 받침 4개 묶음 출력 | `20.00 mm` | 2시간 55분 · 64.1 g |
| `*_SLICED.3mf` | 동일 판 구성 + 슬라이싱 G-code 포함 (microSD / 바로 출력용) | 위와 동일 | 위와 동일 |
| `petg_process.json` · `petg_filament.json` | 프로세스(`0.20mm PETG GroundingSense v27 @BBL A1M`) · 필라멘트(`PETG Basic Black GS v25d @BBL A1M`) | - | - |
| `stl/` · `tools/` | 출력 자세로 눕힌 STL(`enclosure/build.py` 생성) · 프리셋 평탄화/간격 배치/설정 동기화/G-code 검사 스크립트 | - | - |

![플레이트 첫 층](../../docs/figures/print_layout_plate1.png)

<details>
<summary><b>10부품 합본 플레이트 배치도 보기 (클릭)</b></summary>

위쪽 두 줄에 받침 6개, 아래쪽 두 줄에 트레이·뚜껑 4개가 배치됩니다.

![10개 판 첫 층](../../docs/figures/print_layout_full_plate1.png)

</details>

<details>
<summary><b>슬라이서 프리셋 상세 수치 및 Bambu Studio 열람 주의사항 보기 (클릭)</b></summary>

### 적용된 슬라이싱 파라미터

- **필라멘트 (`Bambu PETG Basic`)**: 노즐 `245 °C`, Textured PEI 베드 `70 °C`, 팬 `30~50%`(오버행 `50%`, 첫 층 팬 꺼짐), 유량 `0.94`, 최대 체적유량 `13 mm³/s`, `Z-hop 0.8 mm`(나선).
- **프로세스 (`0.20mm Standard @BBL A1M` 기반)**: 층고 `0.20 mm`, **벽 3라인**, 인필 `30%` 자이로이드, 상/하판 `5/4층`, 심 정렬, 엘리펀트풋 보정 `0.1 mm`(스커트 결합 보호), 외벽 `60` / 내벽 `120` / 브리지 `25 mm/s`, 브림·스커트 없음, **서포트 꺼짐**.

### Bambu Studio에서 열었을 때 정상 여부 확인법

프로세스 이름이 **`* 0.20mm Standard @BBL A1M`**으로 표시되어도 정상입니다(`tools/sync_settings.py`가 프로젝트 내부에 모든 커스텀 값을 기록함). 아래 3가지만 확인하세요.

| 위치 | 정상 표시값 | 의미 |
|---|---|---|
| 필라멘트 | `PETG Basic Black GS v25d @BBL A1M` | 전용 필라멘트 프리셋 적용됨 |
| 프로세스 > 강도 > 벽 수 | **`3`** (주황색 강조 + `↺` 아이콘) | 기본값(2) 위에 프로젝트 설정이 정상 덮어씌워진 증거 |
| 프로세스 > 서포트 > 서포트 활성화 | **꺼짐** (하위 항목 비활성화) | 무서포트 출력 상태 (1대분 슬라이스 시 **45.7 g · 2시간 15분 · 135층**) |

> **주의:** 프로세스 이름 옆의 **되돌리기(`↺`) 화살표를 절대 누르지 마세요.** 클릭 시 프로젝트 내장 설정이 초기화되어 서포트가 켜진 채 슬라이스됩니다. 프리셋 이름까지 등록하려면 **파일 > 가져오기 > 설정 가져오기**에서 `petg_process.json`, `petg_filament.json`을 불러오면 됩니다(선택).

</details>

<details>
<summary><b>PETG 충돌 방지 간격 배치 및 Bambu CLI 우회 내역 보기 (클릭)</b></summary>

- **직접 줄 배치(`tools/layout.py`)**: Bambu 기본 자동 배치는 간격이 `2.42 mm`뿐이라 PETG 모서리가 `1 mm`만 들떠도 노즐 실리콘 양말·팬 덕트가 부품을 쳐서 실패할 수 있습니다. `layout.py`가 슬라이스 전 직접 줄 단위 좌표를 계산해 `--arrange 0`으로 고정하며(10부품 판 기준 기존 확장 방식 `3.7 mm` → 직접 배치 **`8.13 mm`**, 베드 가장자리 최소 `44 mm` 이격), 겹침(`conflict`)이나 베드 이탈 시 `gcode_check.py`가 빌드를 중단합니다.
- **무서포트 구조(v2.6 → v2.7)**: 뚜껑을 지붕이 바닥으로 가도록 뒤집어 출력해 긴 브리지를 없앴고, 스냅 창 제거(내부 홈 결합), 레이더 창 내부 음각, 벽걸이 키홀 대신 폼 테이프 적용으로 서포트·블로커 스크립트를 완전히 제거했습니다.
- **Bambu CLI 버그 우회 2가지(`make_print.sh` 내장)**:
  1. CLI가 프리셋의 `inherits`/`include`를 따라가지 않아 A1 mini 시작 G-code(베드 레벨링·퍼지 라인)가 빠지는 문제 → `tools/resolve_preset.py`로 머신·프로세스·필라멘트 키를 완전 평탄화해 전달.
  2. STL 직접 슬라이스 시 머신 가속도 한계가 CLI 기본값(`6000` vs 프리셋 `20000`)으로 남는 문제 → 3MF 프로젝트를 먼저 내보낸 뒤 그 프로젝트를 슬라이스하는 2패스 적용(`gcode_check.py`에서 415/427 키 대조 검증).

</details>
