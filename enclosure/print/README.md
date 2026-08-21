# 출력 파일 — Bambu Lab A1 mini · Bambu PETG Basic(검정) · 케이스 v2.5

**한 판(플레이트 1장)에 네 부품 전부**: 트레이 + 커버 + 책상 스탠드 + 치수 확인 쿠폰.
Bambu Studio(02.07)에서 **경고 0건**으로 슬라이스까지 끝난 상태이며, 남은 일은 「플레이트 출력하기」 버튼뿐이다.

![Bambu Studio 최종 화면](bambu_v25_plate.png)

| 파일 | 용도 | 비고 |
|---|---|---|
| **`CSI-NODE-PWR_v25_plateA_cover_stand.3mf`** | **플레이트 A (높은 부품)**: 커버 30 mm + 스탠드 34 mm | 권장 출력 단위 ① |
| **`CSI-NODE-PWR_v25_plateB_tray_coupon.3mf`** | **플레이트 B (낮은 부품)**: 트레이 15.7 mm + 쿠폰(뒤집어 11 mm, 서포트 없음) | 권장 출력 단위 ② — 짧아서 먼저 찍어 치수 확인하기 좋음 |
| `…_plateA_…_SLICED.3mf`, `…_plateB_…_SLICED.3mf` | 위 두 판의 G-code 포함 버전 (microSD / "G-code 로드") | |
| `CSI-NODE-PWR_v25_A1mini_PETG_all.3mf` | 네 부품 한 판 프로젝트 (참고용; 높이가 섞여 있어 권장하지 않음) | 열고 「플레이트 슬라이스」→「플레이트 출력하기」 |
| `CSI-NODE-PWR_v25_A1mini_PETG_all_SLICED.3mf` | **G-code 포함 슬라이스 파일** — Bambu Studio에서 열면 "G-code 로드"로 바로 출력 가능, 또는 microSD | CLI 슬라이스(동일 설정). 프린터 표시 시간은 과대(약 11 h) — 실제는 6~7 h |
| `CSI-NODE-PWR_v25_layout_input.3mf` | 위 두 파일의 원본(배치·블로커·객체설정만 든 입력) | `make_print.sh`가 다시 만든다 |
| `petg_overrides.json` | 프로세스 프리셋 `0.20mm PETG GroundingSense v25 @BBL A1M` | Bambu Studio 「파일 › 가져오기 › 설정 가져오기」로 불러오면 드롭다운에 생김 |
| `petg_filament.json` | 필라멘트: **Bambu PETG Basic @BBL A1M 0.4 nozzle** 상속 체인을 풀어 쓴 것 + 검정(#000000) | 앱에서는 시스템 프리셋 "PETG Basic"으로 자동 매핑 |
| `tools/` | 파이프라인 스크립트(배치·객체설정·서포트 블로커·부유 영역 검사) | 아래 "다시 만들기" |
| `archive_v24/` | 이전 v2.4 파일(혀가 안쪽, 서포트 없음) — 쓰지 말 것 | 기록용 |

높이가 비슷한 부품끼리 한 판에 두는 이유: 노즐이 낮은 부품 위를 지나며 긴 이동을 반복하지 않고, 한 판이 망가져도 다른 판은 살아 있으며, 낮은 판(B)을 먼저 찍어 치수를 확인할 수 있다. 노드 3개면 판 A 세 번 + 판 B 세 번(쿠폰은 첫 번째만).

## 무엇이 v2.4와 다른가 (왜 다시 만들었나)
Bambu Studio가 v2.4 판에서 **"쿠폰 캔틸레버", "커버 부유 영역"** 경고를 냈다. 원인을 전부 찾아 없앴다.

| 문제 | 위치 | 해결 |
|---|---|---|
| 커버 지붕 38 mm 브리지(PETG는 처짐), 레이더 포켓 리브 8개가 공중에서 시작 | 커버 안쪽 | **트리 서포트(자동) ON, 빌드 플레이트 위에만** — 서포트가 커버 안쪽 공동에만 선다 |
| 뚜껑 혀(tongue) 위 1.7 mm 단차가 바닥에서 0.8 mm 떠 있어 둘레 전체에 서포트 자국 | 커버 바깥 분리선 | **모델 v2.5**: 트레이 래빗을 **바깥쪽**으로 옮기고 뚜껑은 1.3 mm **스커트**가 바깥 면과 같은 면에서 바닥부터 올라간다. 남은 단차는 안쪽(내부 서포트가 받침) |
| 스냅 창(13 mm) 상단에 벽 바깥으로 나무가 섬 | 커버 옆면 | 창 천장면 8개 삼각형에 **서포트 블로커 페인팅** (`paint_supports="8"`) — 13 mm는 그냥 브리징 |
| 트레이 키홀·프레임(22 mm 얇은 브리지), 스탠드 케이블 슬롯(10 mm)에 불필요한 나무 | 트레이·스탠드 | **객체별 설정: 서포트 OFF** (자물쇠 아이콘) |
| 쿠폰 지붕(열린 끝 캔틸레버) | 쿠폰 | 서포트 ON (버리는 부품이라 상관없음) |
| 베드 70 °C > PETG 유리전이 60 °C 안내 | 밀폐형 프린터용 경고 | A1 mini는 개방형 → GUI에 표시되지 않음(slice_info에만 level 3) |

## 적용된 설정
- **필라멘트**: Bambu PETG Basic (노즐 245 °C, **Textured PEI 70 °C**, 팬 30–50 %, 오버행 50 %, 유량 0.94, 최대 13 mm³/s, 첫 층 팬 꺼짐) — Bambu 순정값.
- **프로세스** (`0.20mm Standard @BBL A1M` 상속): 0.2 mm · 벽 **3라인** · 인필 **30 % 자이로이드** · 상/하판 **5/4층** · 심 정렬 · **엘리펀트풋 보정 0.1 mm**(스커트 끼움 보호) · 외벽 60 / 내벽 120 / 브리지 25 mm/s · 브림 없음(텍스처 PEI에 PETG는 잘 붙음).
- **서포트 (2026-08-21 저녁 변경)**: ~~트리(자동)~~ → **일반 서포트 · 격자(grid) 스타일 · rectilinear-grid 3 mm** — 첫 출력에서 PETG 트리 기둥 끝이 말려 올라가 노즐이 계속 치면서 망가졌기 때문. 격자 블록은 흔들리지 않고 바닥(0.2 mm)부터 지붕(27 mm)까지 이어지는 것을 G-code로 확인(`docs/figures/print_support_check.png`). 빌드 플레이트 위에만 · XY 간격 0.5 · 상단 Z 간격 0.2 · 인터페이스 3층 · 최대 브리지 25 mm. 이동 시 **Z-hop 0.8 mm**(필라멘트 프리셋 `filament_z_hop`), **벽 횡단 회피 ON**. 프리셋 이름 `…v25b`.
- **배치**: 트레이 x 6–50 · 커버 x 58–102 · 스탠드 x 118–168 · 쿠폰 x 121–165 (mm, 간격 ≥ 8 mm) — 자동 배치는 서포트 켜면 실패해서 `tools/layout3mf.py`가 좌표를 직접 쓴다.

## 프린터에서 할 일
1. **Bambu PETG Basic 검정**을 건조 상태로 장착, 베드는 **Textured PEI** 면, 노즐 청소.
2. Bambu Studio에서 `CSI-NODE-PWR_v25_A1mini_PETG_all.3mf` 열기 → 필요하면 「플레이트 슬라이스」 → **「플레이트 출력하기」**.
   전송 창에서 *베드 레벨링*과 *Flow Dynamics Calibration*은 켜 두는 편이 표면이 고르다.
   (또는 `_SLICED.3mf`를 microSD에 넣고 프린터에서 선택.)
3. 출력 후 **식힌 뒤** 떼어낸다(뜨거울 때 떼면 PEI 코팅이 상함). 커버 안쪽 나무 서포트는 열린 아래쪽으로 손으로 꺾어 빼고, 쿠폰 지붕 밑 서포트도 같은 방법.
4. 쿠폰으로 USB-C 케이블·토글 레버·XIAO 높이 확인 → 안 맞으면 `enclosure_spec.py` 값 수정 → Fusion 재실행 → `./make_print.sh`.

## 다시 만들기 (STL이 바뀌었을 때)
```bash
./make_print.sh      # exports/*.stl → layout_input.3mf → v25 프로젝트/슬라이스 3mf
```
순서: ① Bambu CLI로 STL 4개를 3mf로 묶음(서포트 OFF로 자동배치) → ② `tools/layout3mf.py` 좌표 배치 →
③ `tools/objsettings.py` 트레이·스탠드 서포트 OFF → ④ `tools/paint_blockers.py` 커버 창 천장 블로커 → ⑤ CLI 슬라이스.
Bambu Studio 버전이 바뀌면 두 JSON의 `version`만 맞춘다. 부유 영역 검사: `python3 tools/float_check.py ../exports/*.stl`.
