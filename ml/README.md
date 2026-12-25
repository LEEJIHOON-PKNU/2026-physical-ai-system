# 카메라 자동 라벨링 및 모델 학습 (`ml/`)

**학습 데이터 수집 시에만** 카메라(YOLO26-pose)로 행동 정답 라벨을 자동 생성해 CSI·레이더 신호와 시간 동기화하여 학습하고, 실제 배포 시에는 카메라 없이 Wi-Fi·레이더만으로 추론하는 파이프라인입니다.

```text
웹캠/iPhone ─▶ YOLO26-pose ─▶ 자세·속도 기반 활동 라벨 ─▶ POST /api/labels ─┐
                                                                          ├─▶ SQLite / sessions → 모델 학습
ESP 노드 ×4 ─▶ CSI·레이더 UDP ─────────────────────────▶ 허브 세션 기록 ───┘
```

## 핵심 파이프라인 (검증 → 편향 보정 → 배포본 학습)

```bash
cd ml

# 1) DB 무결성 및 사람×클래스 분포 진단 (-> models/DATA_REPORT.md)
.venv/bin/python -m gsense_ml.validate --report models/DATA_REPORT.md

# 2) 특정 인물 편향 보정 데이터셋 재편 (-> data/curated.npz, models/CURATION.md)
.venv/bin/python -m gsense_ml.curate --db ../hub/data/gsense.db --eval

# 3) 현재 배포 모델(rf-lite) 학습 + 허브용(latest.pkl) 및 노드용(model_params.h) 동시 내보내기
.venv/bin/python -m gsense_ml.train data/curated.npz -o models/latest.pkl --model rf-lite \
    --report models/latest_report.json --export-c ../firmware/csi-node/model_params.h
```

- **DB 직접 학습**: `data/curated.npz` 대신 `--db ../hub/data/gsense.db`를 줄 수 있으며, 수집 웹페이지의 **[모델 학습 시작]** 버튼이 이 명령을 실행합니다.
- **노드 반영**: `firmware/csi-node/model_params.h`(온디바이스 결정 트리)가 갱신되면 펌웨어를 재빌드해 업로드/OTA해야 노드에 반영됩니다.

## 단독 카메라 수집 및 세션 폴더 학습

```bash
# 카메라 단독 수집 (0 = 웹캠, 1 = Mac 연속성 카메라, 또는 rtsp://<폰IP>:8554/live)
# --scene 추가 시 YOLOE로 침대/소파/의자를 인식해 lying_bed / lying_floor 구분
.venv/bin/python record_session.py --name walk-lab --source 0 --minutes 5 --show

# 세션 디렉터리에서 직접 npz 생성 후 학습
.venv/bin/python -m gsense_ml.dataset ../hub/data/sessions/20260821-* -o data/dataset.npz
.venv/bin/python -m gsense_ml.train data/dataset.npz -o models/latest.pkl
```

- **권장 수집 시나리오** (1인 기준 각 3~5분, 교차검증용 최소 2세션 이상): 빈 방 · 서서 제자리 · 걷기 · 앉기 · 눕기(침대) · **낙상 연기(매트 위 5회 이상)**.

## 배포 모델 성능 요약 (`rf-lite`, 사람 교차검증 기준)

같은 사람이 학습·평가에 섞이는 세션 CV보다 **처음 보는 사람에 대한 성능(사람 한 명 빼기, Leave-One-Person-Out CV)**이 실제 배포 성능입니다.

| 지표 (동일 모델·특징 기준) | 재편 전 | **재편 후 (현재 배포본)** |
|---|---|---|
| 학습 창 수 | 1,909 | **1,516** |
| **사람 CV · 낙상 Recall** | 0.56 | **0.70** |
| **사람 CV · 4상태 정확도** | 0.710 | **0.765** |
| 사람 CV · 7클래스 정확도 | 0.534 | **0.545** |
| 노드 온디바이스 결정 트리 CV | 0.472 | **0.490** |
| 세션 CV · 정확도 (참고용) | 0.805 | 0.765 |

상세 분석 리포트: [`models/DATA_REPORT.md`](models/DATA_REPORT.md) · [`models/CURATION.md`](models/CURATION.md) · [`models/BENCHMARK.md`](models/BENCHMARK.md) · [`models/MODELS.md`](models/MODELS.md)

<details>
<summary><b>데이터셋 재편(curate.py) 원리 및 모델 선택 이유 보기 (클릭)</b></summary>

- **인물 독점 완화**: 원본 데이터에서 낙상 창의 66%가 특정 1명에게 집중되어 모델이 행동 대신 인물 특성을 외우는 문제가 있었습니다. 클래스별 인당 최대 창 수를 중앙값 배수(`--cap-ratio 1.0`, 0.75/1.0/1.25 비교 후 선정)로 제한해 학습 창은 약 20% 줄었지만 미학습 인물 낙상 Recall이 `0.56 → 0.70`으로 향상되었습니다.
- **타임라인 연속성 유지**: 시간 맥락 특징(1·2·4홉 전 및 최근 8홉 평균·최대)이 실시간 추론과 똑같이 계산되도록, 제외된 창은 행을 삭제하지 않고 라벨만 비운 채 전체 타임라인과 인물 메타데이터를 `curated.npz`에 보존합니다.
- **`rf-lite` 채택 이유**: 전체 후보 탐색(`--model auto`)에서 `rf`(23.6 MB, macro-F1 `0.513`)가 macro-F1은 소폭 높으나, `rf-lite`(9.3 MB, macro-F1 `0.500`)가 전체 정확도와 낙상 Recall이 더 높고 용량이 작아 배포본으로 확정했습니다. (`empty` 클래스는 녹화 세션이 2개뿐이라 추가 수집이 필요합니다.)

</details>

<details>
<summary><b>모델 동물원(zoo.py) 및 벤치마크 실행법 보기 (클릭)</b></summary>

```bash
.venv/bin/python -m gsense_ml.bench --save                        # 전 후보를 사람 CV 기준으로 비교 후 models/zoo/ 저장
.venv/bin/python -m gsense_ml.bench --models rf,et,tcn --quick    # 지정 모델만 빠르게 검증 (세션 CV 생략)
.venv/bin/python -m gsense_ml.train --db ../hub/data/gsense.db --model et -o models/latest.pkl
```

| 모델 이름 | 입력 형태 | 설명 |
|---|---|---|
| `rf` / `rf-lite` | 맥락 벡터 | 랜덤 포레스트 (기본 / 경량 배포본) |
| `et` | 맥락 벡터 | 엑스트라 트리 (Extra Trees) |
| `hgb` | 맥락 벡터 | 히스토그램 그래디언트 부스팅 |
| `logreg` / `svm` / `mlp` | 맥락 벡터 | 로지스틱 회귀(선형 기준선) / RBF SVM / sklearn 다층 퍼셉트론 |
| `dnn` | 맥락 벡터 | PyTorch MLP 학습 후 순수 NumPy(`hub/gsense/npnet.py`) 가중치로 변환해 허브에서 PyTorch 없이 추론 |
| `tcn` | 최근 8홉 시퀀스 | 최근 4초(8홉) 원본 특징 행렬을 보는 PyTorch 1D-CNN (역시 NumPy 순전파로 내보냄) |

- **입력 정합성**: 맥락 벡터와 8홉 시퀀스 모두 `hub/gsense/context.py`(`ContextBuffer.push` / `.sequence`) 및 공유 `hub/gsense/features.py`를 그대로 사용해 학습과 실시간 추론 간 불일치가 없습니다.
- **노드용 C 헤더(`--export-c`)**: 노드가 자체 계산하는 10개 특징(모션·저크·케이던스·주기성·레이더 상태/에너지/거리·호흡 신뢰도·정지 시간)으로 단일 결정 트리를 학습해 C 배열로 출력합니다.

</details>

<details>
<summary><b>자동 자세·낙상 라벨 규칙(posture.py) 및 파일 목록 보기 (클릭)</b></summary>

### 포즈 기반 라벨 규칙 (`gsense_ml/posture.py`, 단위 테스트 포함)

- **자세 각도**: 어깨 중점→엉덩이 중점 벡터 기울기 `0~35°` 서기, `35~60°` 숙임, `60° 이상` 눕기 / 무릎 각도 `130° 미만` 앉기.
- **걷기**: 1초 동안 엉덩이 이동 속도 `> 화면 높이의 6 %/s`.
- **낙상(`fall`)**: `1.2초` 이내에 엉덩이가 화면 높이의 `18% 이상` 급하강하고 몸통 기울기가 수평(`55° 이상`)이 되면 `fall`을 부여하고 **10초간 유지**.
- **다인 감지**: 화면에 2명 이상 잡히면 포즈 신뢰도가 가장 높은 1명을 추적합니다(데이터 수집은 1인 권장).

### 주요 파일

- `gsense_ml/labeler.py`(카메라 추론·전송) · `posture.py`(자세/낙상 규칙) · `dataset.py`(창 특징·라벨 생성) · `validate.py`(DB 품질 진단) · `curate.py`(인물 편향 보정) · `zoo.py`(모델 레지스트리) · `train.py`(학습·C 헤더 추출) · `bench.py`(모델 벤치마크) · `compare.py`(모델 로드 검증·세션 재생) · `record_session.py`(단독 수집 CLI) · `tests/`

</details>
