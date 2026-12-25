# 카메라 교사 자동 라벨링 및 전파 AI 학습 파이프라인 (`ml/`)

**"학습 데이터를 모을 때만 카메라가 행동 정답을 가르치고, 실제 가정에 설치할 때는 카메라 없이 Wi-Fi CSI와 레이더 전파만으로 추론한다"**는 GroundingSense의 핵심 프라이버시 AI 파이프라인입니다.

```text
웹캠 / iPhone ─▶ YOLO26-pose · MediaPipe ─▶ 관절 자세·하강 속도 라벨 ─▶ POST /api/labels ─┐
                                                                                        ├─▶ SQLite / 정제 → 허브·노드 모델 동시 생성
ESP 노드 ×4  ─▶ Wi-Fi 6 CSI · 레이더 UDP ──────────────────────────▶ 허브 세션 동기 기록 ─┘
```

---

## 어떤 기술적 난관을 해결했나요?

1. **수작업 타임스탬프 오차를 없앤 포즈 기반 자동 라벨링 (`posture.py`, `labeler.py`)**: 사람이 초시계를 보며 낙상 순간을 수동 기록하면 수 초의 오차가 발생해 전파 충격 파형과 라벨이 어긋납니다. 관절 키포인트의 몸통 기울기, 무릎 각도, 엉덩이 급하강 속도(`1.2초` 내 화면 높이 `18%` 이상 하강 + 수평 자세 전환)를 실시간 분석해 밀리초 단위로 동기화된 행동 라벨을 자동 생성했습니다.
2. **특정 인물 데이터 독점 편향 해소로 미학습 인물 일반화 달성 (`validate.py`, `curate.py`)**: 초기 수집 데이터를 감사한 결과, 전체 낙상 창의 66%가 특정 피험자 1명에게 집중되어 모델이 '낙상 파형' 대신 '특정 사람의 체형과 반사 특성'을 암기하고 있음을 발견했습니다. 시간 맥락 특징(1·2·4홉 전 및 최근 8홉 통계)의 연속성을 깨뜨리지 않도록 타임라인 행은 유지한 채 인당 클래스 상한(`--cap-ratio 1.0`)으로 라벨 마스크만 정제한 결과, 학습 창 수는 20% 줄었음에도 **처음 보는 사람 대상 교차검증(Leave-One-Person-Out CV) 낙상 탐지 재현율(Recall)이 `56% → 70%`로 크게 상승**했습니다.
3. **허브용 앙상블 모델과 마이크로컨트롤러용 C 헤더 동시 추출 (`train.py`)**: 단일 학습 명령으로 랩 스테이션·서버용 경량 모델(`rf-lite`, `models/latest.pkl`)과 XIAO ESP32-C6 보드가 10개 로컬 특징만으로 즉시 실행하는 **온디바이스 C 결정트리(`firmware/csi-node/model_params.h`)**를 동시에 내보냅니다.

---

## 배포 모델 실전 성능 (`rf-lite`, 미학습 인물 교차검증 기준)

같은 사람이 학습과 평가에 동시에 섞이는 일반 세션 교차검증(Session CV)은 실제 가정 설치 성능을 과대평가하므로, **학습에 전혀 포함되지 않은 새로운 사람에 대한 평가(Leave-One-Person-Out CV)**를 배포 기준으로 삼았습니다.

| 평가 지표 (동일 모델·특징 기준) | 편향 보정 전 | **편향 보정 후 (현재 배포본)** |
|---|---|---|
| 학습 투입 창 수 | 1,909 | **1,516** |
| **미학습 인물 CV · 낙상 탐지 재현율 (Recall)** | 0.56 (56%) | **0.70 (70%)** |
| **미학습 인물 CV · 4상태 분류 정확도** | 0.710 (71.0%) | **0.765 (76.5%)** |
| 미학습 인물 CV · 7세부 행동 정확도 | 0.534 | **0.545** |
| 센서 노드 온디바이스 결정트리 CV | 0.472 | **0.490** |
| 세션 CV · 정확도 (동일 인물 포함 참고치) | 0.805 | 0.765 |

상세 실험 및 데이터 감사 리포트: [`models/DATA_REPORT.md`](models/DATA_REPORT.md) · [`models/CURATION.md`](models/CURATION.md) · [`models/BENCHMARK.md`](models/BENCHMARK.md) · [`models/MODELS.md`](models/MODELS.md) · [`models/FALLCHECK.md`](models/FALLCHECK.md)

---

<details>
<summary><b>데이터셋 큐레이션 원리 및 모델 동물원(zoo.py) 비교 구조 보기 (클릭)</b></summary>

### 데이터 큐레이션 및 `rf-lite` 선정 이유

- **타임라인 연속성 보존**: 시간 맥락 특징(`hub/gsense/context.py`)이 실시간 추론과 100% 동일하게 계산되도록, 제외된 창은 배열에서 삭제하지 않고 라벨만 비운 채 전체 타임라인과 인물 메타데이터를 `curated.npz`에 유지합니다.
- **경량 모델 채택**: 전체 후보 벤치마크에서 표준 `rf`(23.6 MB) 대비 경량화한 **`rf-lite`(9.3 MB)**가 전체 정확도와 미학습 인물 낙상 Recall에서 모두 우위를 보여 최종 배포 모델로 채택했습니다.

### 지원 모델 레지스트리 (`gsense_ml/zoo.py`)

| 모델 키 | 입력 표현 | 아키텍처 및 배포 특징 |
|---|---|---|
| `rf` / **`rf-lite`** | 시간 맥락 벡터 | 랜덤 포레스트 (기본형 / **현재 배포 경량형**) |
| `et` | 시간 맥락 벡터 | 엑스트라 트리 (Extra Trees) |
| `hgb` | 시간 맥락 벡터 | 히스토그램 기반 그래디언트 부스팅 |
| `logreg` / `svm` / `mlp` | 시간 맥락 벡터 | 로지스틱 회귀(선형 기준선) / RBF SVM / 다층 퍼셉트론 |
| `dnn` | 시간 맥락 벡터 | PyTorch MLP 학습 후 순수 NumPy(`hub/gsense/npnet.py`) 가중치로 변환해 PyTorch 없이 허브 추론 |
| `tcn` | 최근 8홉 시퀀스 | 최근 4초(8홉) 원본 특징 행렬을 입력받는 PyTorch 1D-CNN (순수 NumPy 순전파 가중치로 변환) |

- **온디바이스 C 결정트리(`--export-c`)**: 노드가 자체 산출하는 10개 핵심 특징(모션·저크·케이던스·주기성·레이더 상태/에너지/거리·호흡 신뢰도·정지 지속시간)만으로 단일 결정트리를 학습해 C 상수 배열 헤더로 내보냅니다.

</details>

<details>
<summary><b>포즈 기반 자동 자세·낙상 라벨 규칙(posture.py) 및 모듈 목록 보기 (클릭)</b></summary>

### 관절 기하학 기반 자동 라벨 규칙 (`gsense_ml/posture.py`)

- **정적 자세 각도**: 어깨 중점→엉덩이 중점 벡터의 수직 대비 기울기 `0~35°` 서기, `35~60°` 숙임, `60° 이상` 눕기 / 무릎 내각 `130° 미만` 앉기.
- **보행(`walk`)**: 1초 구간 동안 엉덩이 중심 이동 속도 `> 화면 높이의 6 %/s`.
- **낙상(`fall`)**: `1.2초` 이내에 엉덩이 높이가 화면 높이의 `18% 이상` 급하강하면서 몸통 기울기가 수평(`55° 이상`)으로 전환되면 낙상으로 판정합니다.
- **다인 환경 보호**: 카메라 화각에 2명 이상이 잡힐 경우 포즈 신뢰도가 가장 높은 1명을 주 피험자로 추적합니다(정밀 학습 수집 시에는 1인 단독 촬영 권장).
- **권장 수집 시나리오** (1인당 항목별 3~5분, 최소 2세션 이상): 빈 방 · 서서 정지 · 걷기 · 의자 앉기 · 침대 눕기 · **매트 위 낙상 연기(5회 이상)**.

### 주요 소스 파일

- `gsense_ml/labeler.py`(카메라 포즈 추론·전송) · `posture.py`(자세/낙상 기하 규칙) · `dataset.py`(창 특징·라벨 동기화) · `validate.py`(DB 무결성·분포 감사) · `curate.py`(인물 편향 보정) · `zoo.py`(모델 레지스트리) · `train.py`(학습 및 C 헤더 추출) · `bench.py`(전 후보 교차검증 벤치마크) · `compare.py`(세션 리플레이 검증) · `fallcheck.py` · `audit.py` · `record_session.py`(단독 수집 CLI) · `tests/`

</details>

<details>
<summary><b>데이터 감사 · 편향 보정 · 모델 학습 및 벤치마크 명령어 보기 (클릭)</b></summary>

```bash
cd ml

# 1) 수집 DB 무결성 및 피험자×클래스 분포 진단 (-> models/DATA_REPORT.md)
.venv/bin/python -m gsense_ml.validate --report models/DATA_REPORT.md

# 2) 특정 인물 편향 보정 데이터셋 생성 (-> data/curated.npz, models/CURATION.md)
.venv/bin/python -m gsense_ml.curate --db ../hub/data/gsense.db --eval

# 3) 배포 모델(rf-lite) 학습 + 허브용(latest.pkl) 및 센서 노드용(model_params.h) 동시 내보내기
.venv/bin/python -m gsense_ml.train data/curated.npz -o models/latest.pkl --model rf-lite \
    --report models/latest_report.json --export-c ../firmware/csi-node/model_params.h

# 4) 모델 동물원 전체 후보를 미학습 인물 CV 기준으로 일괄 벤치마크
.venv/bin/python -m gsense_ml.bench --save
.venv/bin/python -m gsense_ml.bench --models rf,et,tcn --quick

# 5) 카메라 단독 수집 CLI (0=웹캠, 1=Mac 연속성 카메라, --scene 추가 시 침대/바닥 구분)
.venv/bin/python record_session.py --name walk-lab --source 0 --minutes 5 --show
```

</details>
