# 카메라 자동 라벨링과 학습 (ml/)

핵심 아이디어: **학습할 때만** 카메라가 "지금 사람이 뭘 하는지"를 보고 정답(라벨)을 만든다. 같은 시각에 ESP 노드들은 CSI·레이더를 허브에 저장한다. 나중에 둘을 시간으로 맞춰 학습하면, 배포 때는 카메라 없이 Wi-Fi만으로 같은 판단을 한다.

```
웹캠/iPhone ─▶ YOLO26-pose ─▶ 자세(서기/앉기/눕기) + 속도 ─▶ 활동 라벨 ─▶ POST /api/labels ─┐
                                                                                          ├─▶ data/sessions/<id>/
ESP 노드 ×4 ─▶ CSI·레이더 UDP ─▶ 허브 세션 기록 ───────────────────────────────────────────┘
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
세션을 단위로 교차검증(leave-session-out)한 정밀도/재현율 표가 출력된다. 사람이 2명 이상이면 "사람 한 명 빼고 학습"
수치가 같이 나오는데, 그쪽이 정직한 수치다(같은 사람이 학습·평가에 섞이면 낙관적으로 나온다).

## DB 검증 (학습 전에 한 번)

```bash
.venv/bin/python -m gsense_ml.validate --report models/DATA_REPORT.md
```
DB 를 읽기만 하고 다음을 보고한다. 파일 무결성, 세션마다 창 수·라벨·링크 수, 무신호(링크 0) 창, 녹화 직후 예열 창,
학습에 실제로 들어가는 사람 × 클래스 표, 특징 값 이상(NaN·상수 열·중복 행), 그리고 "어느 사람의 어느 클래스가 비어서
사람 빼기 검증이 흔들리는지". 결과는 `models/DATA_REPORT.md` 에 남는다.

## 데이터셋 재편 (검증에서 문제가 나왔을 때)

`validate.py` 가 "어느 사람의 어느 클래스가 비어 있는지"를 **알려 주는** 도구라면,
`curate.py` 는 그중 고칠 수 있는 것을 **고치는** 도구다.

```bash
.venv/bin/python -m gsense_ml.curate --db ../hub/data/gsense.db --eval   # -> data/curated.npz + models/CURATION.md
.venv/bin/python -m gsense_ml.train data/curated.npz -o models/latest.pkl --model rf-lite \
    --report models/latest_report.json --export-c ../firmware/csi-node/model_params.h
```

**지금 배포된 `models/latest.pkl` 이 이 명령의 결과다.** 노드용 결정 트리
(`firmware/csi-node/model_params.h`) 도 같은 데이터에서 나왔으니 허브와 노드가 같은 것을 본다.
노드에 반영하려면 펌웨어를 다시 빌드해서 OTA 해야 한다.

고치는 것은 하나다. **한 사람이 한 클래스를 독점하는 것.** 실제 데이터에서 낙상의 66% 가
한 사람에게서 나왔고, 그래서 모델은 낙상이 아니라 그 사람의 신호를 배웠다. 클래스마다
사람별 상한(그 클래스를 가진 사람들의 창 수 중앙값)을 두면 데이터는 20% 줄지만 처음 보는
사람에 대한 성능이 올라간다. 상한 배수는 `--cap-ratio` 로 바꾼다(0.75 / 1.0 / 1.25 를 재고 1.0 을 골랐다).

| 같은 모델·같은 특징 | 재편 전 | 재편 후 (배포본) |
|---|---|---|
| 학습에 쓴 창 | 1,909 | 1,516 |
| 사람 CV · **낙상 recall** | **0.56** | **0.70** |
| 사람 CV · 4상태 정확도 | 0.710 | 0.765 |
| 사람 CV · 7클래스 정확도 | 0.534 | 0.545 |
| 세션 CV · 정확도 | 0.805 | 0.765 |
| 노드 결정 트리 CV | 0.472 | 0.490 |

세션 CV 만 내려간다. 같은 사람이 학습과 평가에 같이 들어가는 낙관적인 수치라 그렇고,
발표에 쓸 숫자는 **사람 CV** 쪽이다. `--model auto` 로 후보를 훑어 보면 `rf` 가 macro-F1
0.513 으로 rf-lite(0.500)를 이기지만, 정확도·낙상 recall 이 낮고 파일이 23.6 MB 라
9.3 MB 인 rf-lite 를 배포본으로 뒀다.

npz 는 **타임라인 전체**를 담고, 뺄 창은 지우는 대신 라벨만 비운다. 시간 맥락(1·2·4홉 전)이
라이브 추론과 똑같이 계산되려면 중간이 빈 타임라인이 아니라 원래 타임라인이 필요하기 때문이다.
사람 정보도 npz 에 같이 실어서 `--dataset` 으로 학습해도 사람 빼기 검증이 그대로 돈다.

재편으로 **안 고쳐지는 것**도 `models/CURATION.md` 에 적어 둔다. `empty` 는 녹화가 2개뿐이라
어떤 상한에서도 recall 이 0.00 이다. 배치 문제가 아니라 데이터가 없는 것이라, 더 받는 수밖에 없다.

## 모델 동물원과 벤치마크

후보 모델은 `gsense_ml/zoo.py` 한 곳에 등록돼 있고, `train.py --model <이름>` 과 `bench.py` 가 이름으로 꺼내 쓴다.

| 이름 | 입력 | 무엇 |
|---|---|---|
| `rf` | 맥락 벡터 | 랜덤 포레스트 (기본) |
| `et` | 맥락 벡터 | 엑스트라 트리 |
| `hgb` | 맥락 벡터 | 히스토그램 그래디언트 부스팅 |
| `logreg` | 맥락 벡터 | 로지스틱 회귀 (선형 기준선) |
| `svm` | 맥락 벡터 | RBF SVM |
| `mlp` | 맥락 벡터 | sklearn 다층 퍼셉트론 |
| `dnn` | 맥락 벡터 | PyTorch 다층 퍼셉트론. 학습 뒤 numpy 순전파(`hub/gsense/npnet.py`)로 내보내 허브에 토치 없이 돈다 |
| `tcn` | 최근 8홉 시퀀스 | PyTorch 1D-CNN. 최근 4초의 원본 특징 행을 시간축 그대로 본다. 역시 numpy 로 내보냄 |

맥락 벡터 = 창 특징 + 1·2·4홉 전 값 + 최근 8홉 평균·최대(`hub/gsense/context.py`). 시퀀스 = 최근 8홉 원본 행. 둘 다 허브가
라이브에서 똑같이 만들어 넣으므로(`ContextBuffer.push` / `.sequence`) 학습과 추론이 어긋나지 않는다.

```bash
.venv/bin/python -m gsense_ml.bench --save            # 전 후보를 같은 기준(사람 한 명 빼기)으로 학습·검증, models/zoo/ 에 저장
.venv/bin/python -m gsense_ml.bench --models rf,et,tcn --quick    # 일부만, 세션CV 생략
.venv/bin/python -m gsense_ml.train --db ../hub/data/gsense.db --model et -o models/latest.pkl   # 고른 모델로 배포본 학습
```
결과 표는 `models/BENCHMARK.md`, 모델 고르는 기준과 현재 라인업은 `models/MODELS.md`.

## 라벨 규칙 (`gsense_ml/posture.py`, 단위 테스트 있음)

- 어깨 중점→엉덩이 중점 벡터의 기울기: 0~35° 서기, 35~60° 숙임, 60°↑ 눕기. 무릎 각 <130° 앉기.
- 1초 동안 엉덩이 이동 속도 > 화면의 6 %/s → 걷기.
- **낙상**: 1.2초 안에 엉덩이가 화면 높이의 18 % 이상 내려가고 몸통이 수평으로(55°↑) → `fall`, 10초 유지.
- 두 사람 이상이면 가장 확신도 높은 사람을 따른다 (수집은 1명으로).

## 파일

`gsense_ml/labeler.py` 카메라 라벨러 · `posture.py` 자세/활동 규칙 · `dataset.py` 창 단위 특징+라벨 · `validate.py` DB 검증 · `zoo.py` 후보 모델 등록 · `train.py` 학습·배포본 생성 · `bench.py` 후보 비교 · `compare.py` 저장된 모델 로드 검증·세션 재생 · `record_session.py` 수집 CLI · `tests/`.
모델/특징 코드는 허브와 **같은 파일**(`hub/gsense/features.py`)을 쓰므로 학습과 실시간 추론이 어긋나지 않는다.

## DB에서 바로 학습 + 노드용 결정 트리 내보내기
```bash
.venv/bin/python -m gsense_ml.train --db ../hub/data/gsense.db -o models/latest.pkl \
    --export-c ../firmware/csi-node/model_params.h --report models/latest_report.json
```
`--db`는 랩 스테이션 SQLite의 `windows` 테이블(라벨 있는 창)을 읽는다. `--export-c`는 노드가 스스로 계산하는 10개 특징
(모션·저크·케이던스·주기성·레이더 상태/에너지/거리·호흡 신뢰도·정지 시간)으로 학습한 결정 트리를 C 배열로 쓴다 →
`firmware/csi-node`를 다시 빌드하면 노드가 그 트리로 활동(서기/앉기/눕기/걷기/낙상/빈방)을 분류한다. 수집 페이지의 **모델 학습 시작** 버튼이 같은 명령을 실행한다.
