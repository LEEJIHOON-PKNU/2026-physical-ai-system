# ml — 카메라 자동 라벨링 · 데이터셋 · 학습

핵심 아이디어: **학습할 때만** 카메라가 "지금 사람이 뭘 하는지"를 보고 정답(라벨)을 만든다. 같은 시각에 ESP 노드들은 CSI·레이더를 허브에 저장한다. 나중에 둘을 시간으로 맞춰 학습하면, 배포 때는 카메라 없이 Wi-Fi만으로 같은 판단을 한다.

```
웹캠/iPhone ─▶ YOLO26-pose ─▶ 자세(서기/앉기/눕기) + 속도 ─▶ 활동 라벨 ─▶ POST /api/labels ─┐
                                                                                          ├─▶ data/sessions/<id>/
ESP 노드 ×3 ─▶ CSI·레이더 UDP ─▶ 허브 세션 기록 ───────────────────────────────────────────┘
```

## 수집 (한 줄)

```bash
cd ml
.venv/bin/python record_session.py --name walk-lab --source 0 --minutes 5 --show      # 0 = 웹캠
#   iPhone: Mac 연속성 카메라면 --source 1 (카메라 번호), 또는 RTSP 앱이면 --source rtsp://<폰IP>:8554/live
#   --scene 추가 = YOLOE로 침대/소파/의자 인식 → 눕기를 lying_bed / lying_floor 로 구분
```
시나리오 추천 (각 3~5분, 사람 1명): 빈 방 / 서서 제자리 / 걷기 / 앉기 / 눕기(침대) / **낙상 연기(매트 위, 5회 이상)**. 세션은 최소 2개 이상(검증용).

## 학습 (두 줄)

```bash
.venv/bin/python -m gsense_ml.dataset ../hub/data/sessions/20260821-* -o data/dataset.npz
.venv/bin/python -m gsense_ml.train data/dataset.npz -o models/latest.pkl     # 허브가 자동으로 읽음 (GS_MODEL)
```
세션을 단위로 교차검증(leave-session-out)한 정밀도/재현율 표가 출력된다. 발표 자료에 그대로 쓴다.

## 라벨 규칙 (`gsense_ml/posture.py`, 단위 테스트 있음)

- 어깨 중점→엉덩이 중점 벡터의 기울기: 0~35° 서기, 35~60° 숙임, 60°↑ 눕기. 무릎 각 <130° 앉기.
- 1초 동안 엉덩이 이동 속도 > 화면의 6 %/s → 걷기.
- **낙상**: 1.2초 안에 엉덩이가 화면 높이의 18 % 이상 내려가고 몸통이 수평으로(55°↑) → `fall`, 10초 유지.
- 두 사람 이상이면 가장 확신도 높은 사람을 따른다 (수집은 1명으로).

## 파일

`gsense_ml/labeler.py` 카메라 라벨러 · `posture.py` 자세/활동 규칙 · `dataset.py` 창 단위 특징+라벨 · `train.py` HGB/RF 학습 · `record_session.py` 수집 CLI · `tests/` 규칙 테스트.
모델/특징 코드는 허브와 **같은 파일**(`hub/gsense/features.py`)을 쓰므로 학습과 실시간 추론이 어긋나지 않는다.

## 2026-08-21: DB에서 바로 학습 + 노드용 결정 트리 내보내기
```bash
.venv/bin/python -m gsense_ml.train --db ../hub/data/gsense.db -o models/latest.pkl \
    --export-c ../firmware/csi-node/model_params.h --report models/latest_report.json
```
`--db`는 랩 스테이션 SQLite의 `windows` 테이블(라벨 있는 창)을 읽는다. `--export-c`는 노드가 스스로 계산하는 10개 특징
(모션·저크·케이던스·주기성·레이더 상태/에너지/거리·호흡 신뢰도·정지 시간)으로 학습한 결정 트리를 C 배열로 쓴다 →
`firmware/csi-node`를 다시 빌드하면 노드가 그 트리로 활동(서기/앉기/눕기/걷기/낙상/빈방)을 분류한다. 수집 페이지의 **모델 학습 시작** 버튼이 같은 명령을 실행한다.
