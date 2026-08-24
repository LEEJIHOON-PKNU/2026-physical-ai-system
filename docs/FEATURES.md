# 기능 목록 (fw 0.7)

Wi-Fi CSI 와 24 GHz 레이더로 지금 뽑아내고 있는 것들이다.

| # | 기능 | 근거 신호 | 어디서 | 확인 |
|---|---|---|---|---|
| 1 | **재실** (absent / present_still / moving) | CSI 모션 지수(링크 12개 max) + 레이더 정지·이동 에너지 | 허브 `fusion.cpp` | `/api/state.state` |
| 2 | **낙상 의심** (임펄스 → 정지 + 레이더 확인, 낙상 후 호흡 확인) | CSI jerk, 레이더 | 허브 | 이벤트 `fall_suspect`, 푸시 |
| 3 | **활동 분류** (empty/stand/sit/lie/walk/fall) | 10개 특징 → 보드 안 결정 트리 (`model_params.h`) | 허브 | `activity`, `/api/config.model` |
| 4 | **호흡수** (8–26 rpm, 정지 시) | CSI 0.1–0.6 Hz 스펙트럼, 32 s | 각 노드 `dsp.h` | `/api/vitals`, 이상 호흡 경고 |
| 5 | **걸음 리듬** (케이던스 Hz, 주기성) | CSI 모션 포락선 0.5–4 Hz | 각 노드 | `cadence_hz` |
| 6 | **구역** (어느 노드 근처) · **인원** (0/1/2+) | 노드별 활동 점수, 링크 간 상관, 레이더 거리 차 | 허브 | `/api/zones`, `people` |
| 7 | **수면** (휴식/수면/뒤척임/기상/침대 이탈) 밤 자동 | 정지 시간 + 호흡 | 허브 | `/api/sleep` |
| 8 | **무활동 경고** (낮에 N분 움직임 없음), 일일 요약 | 상태 타임라인 24 h | 허브 | `/api/summary`, `/api/timeline` |
| 9 | **경계 모드 / 침입** | 재실 감지 | 허브 | `/api/arm` |
| 10 | **레이더 거리·게이트** (정지한 사람까지 거리, 9 게이트 에너지) | LD2410C 엔지니어링 모드 | 각 노드 | `/api/nodes.radar` |
| 11 | **링크 품질** (HE20 256톤, 속도, RSSI, 동의 링크 수) | CSI 헤더 | 허브 | `/api/links`, `n_links_moving` |
| 12 | **자동 보정** (레이더가 30 s 빈 방이라 할 때 CSI 기준선) | 둘의 교차 검증 | 허브 | `calibration.source=2` |
| 13 | **센서 번호 자동 배정 · 서버 자동 발견 · 폰/웹 Wi-Fi 설정 · 공유기 끊겨도 감지** | 없음 | 허브 | `[id]`, `[lab]`, `/setup` |
| 14 | **알림** (GroundingCare 앱 로컬 알림 + Live Activity, 웹 대시보드), Home Assistant 자동 검색 | 이벤트 | 허브 | `/api/events`, `/api/config.notify` |
| 15 | **원본 CSI 기록 + 카메라 자동 라벨 → 학습 → 보드 OTA** | 서버 | `hub/` `ml/` | 수집 페이지 |

다음 단계(설계 완료): [DL_MODEL_DESIGN.md](DL_MODEL_DESIGN.md) 로. 1D-CNN+BiGRU 멀티헤드(활동·재실·인원·호흡), 서버에서 추론.
