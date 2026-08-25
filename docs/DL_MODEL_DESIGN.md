# 딥러닝 모델 설계

GroundingSense 의 Wi-Fi CSI 와 24 GHz 레이더를 어떤 모델에 먹일지 정한 문서다.

> 목표: 노드 4대가 보내는 CSI·레이더 값으로 **재실 / 활동(서기·앉기·걷기·눕기·낙상) / 호흡 / 수면**을 맞히는 모델을 **노트북에서 학습**하고, 가벼운 버전은 **허브 보드 안에서**, 큰 버전은 **서버(노트북→클라우드)** 에서 돌린다.
> 지금 펌웨어(v0.7)와 랩 스테이션이 이미 이 설계대로 데이터를 만들고 있어서, 팀원은 "수집 → 학습 버튼"만 누르면 된다.

## 1. 이미 쌓이고 있는 데이터

| 출처 | 주기 | 내용 | 저장 |
|---|---|---|---|
| 노드 → 허브 → 서버 (원본, 세션 중) | 링크당 50 Hz | HE20 CSI 256톤 진폭·위상 (헤더: 송·수신 노드, RSSI, 채널, 포맷) | `hub/data/sessions/<id>/csi_raw.bin` |
| 노드 → 허브 → 서버 | 10 Hz | 레이더: 이동/정지 거리·에너지, 게이트 9개×2 | `radar.jsonl` |
| 노드 (보드 안 DSP) | 0.4 Hz | 호흡수·신뢰도·SNR, 보행 케이던스, 정지 시간 | `vitals.jsonl`, DB `vitals` |
| 허브 (융합) | 1 Hz | 방 상태·활동·구역·인원·수면 + 노드별 요약 (142 B) | `snapshots.jsonl`, `/api/hub_snapshot` |
| 폰 카메라 (수집 페이지) | 10 Hz | 자세 관절 → **자동 라벨** (empty/stand/sit/walk/lie/fall) | DB `labels`, `pose_frames` |
| 서버 특징 창 | 2 s 창 / 0.5 s 홉 | 링크별 CSI 통계 + 레이더 특징 + 라벨 | DB `windows` (학습 테이블) |

방향성 링크: 4노드 → **12개**(송신≠수신) + 공유기 비콘 링크. 각 링크가 독립 관측이라 모델 입력은 "링크 × 시간 × 부반송파" 텐서다.

## 2. 특징 (노드 안에서 계산, `firmware/csi-node/link_engine.cpp` · `dsp.h`)

- `motion`: 선택된 부반송파(NBVI 상위 50 %)의 std/mean, 2 s 지수창. 움직임의 양이다
- `jerk`: 프레임 간 최대 변화. 임펄스(낙상 시작)를 잡는다
- `breath_bpm` (0.1–0.6 Hz 스펙트럼, 32 s, 정지 20 s 후), `cadence_hz` (0.5–4 Hz 포락선)
- 레이더: `mov_e`, `stat_e`, `det_cm`, 게이트 에너지 18개
- 서버 쪽 추가(`hub/gsense/features.py`): 창별 mean/std/max/min/percentile/skew/kurt/IQR/trend, 링크 간 상관(인원 추정), DSER(동적/정적 에너지비)

## 3. 모델 3단계

| 단계 | 어디서 | 모델 | 입력 | 출력 | 상태 |
|---|---|---|---|---|---|
| A. 규칙 | 허브 보드 | 임계값 + 상태기계 (`fusion.cpp`) | motion, jerk, 레이더 에너지 | absent / still / moving / fall | **동작 중** (자동 보정 포함) |
| B. 경량 ML | 허브 보드 | **결정 트리** (`ml/train.py --export-c` → `model_params.h`) | 10개 특징 (motion, jerk, cadence, 주기성, 레이더 4, 호흡 신뢰도, 정지시간) | 활동 6클래스 | **파이프라인 동작** (수집 페이지 "모델 학습" 버튼) |
| C. 서버 모델 동물원 | 서버 (노트북) | 후보 8종 (`ml/gsense_ml/zoo.py`): 트리 3종, 선형, SVM, MLP, **PyTorch MLP(dnn)**, **PyTorch 1D-CNN(tcn)** | 특징 창 86개 + 시간 맥락(맥락 벡터 516개) 또는 최근 8홉 시퀀스 | 활동 7클래스 → 4분류 병합 | **동작 중**. 같은 기준으로 벤치마크(`bench.py`), 고른 것이 `latest.pkl` |
| D. 원본 CSI 딥러닝 | 서버 (노트북 → 클라우드) | **1D-CNN + BiGRU** (아래) | 링크 12 × 4 s(200 프레임) × 부반송파 64(다운샘플) 진폭 + 레이더 10 Hz 시퀀스 | 활동 6클래스 + 재실 + 인원(0/1/2+) 멀티헤드 | 설계 완료, 골격 `ml/gsense_ml/deep.py`. 원본 CSI 가 시간 단위로 쌓이면 시작 |

### 랩 모델 구성 (latest.pkl)

수집 페이지의 학습 버튼(= `ml/gsense_ml/train.py`)이 만드는 서버용 모델은 세 층이다.

1. 시간 맥락. 창 하나(2초)로는 걷다 멈춘 것과 앉아 있는 것을 못 가른다. 그래서 각 창에 1·2·4홉 전 값과 최근 4초 평균·최대를 붙인다 (`hub/gsense/context.py`, 학습·추론 동일 코드).
2. 모델 자동 선발. 그래디언트 부스팅과 랜덤 포레스트를 "사람 한 명 빼고 학습" macro-F1로 겨루게 해 이긴 쪽을 쓴다. 사람 단위 교차검증이 정직한 수치라서다(같은 사람이 학습·평가에 섞이면 낙관적으로 나온다).
3. 연속성 규칙(`hub/gsense/smoother.py`). 동작은 이어진다는 사실을 셋으로 쓴다. 비개연적 전환(빈방에서 걷지 않고 정지, 앉는 동작 중 낙상)은 사전확률로 누르되 금지하지 않고, EMA 평활 + 히스테리시스로 깜빡임을 막고, 낙상은 순간 확률 fast-path(앉기·눕기 중엔 문턱 상승)로 잡는다. 모델의 낙상 의심(0.5+)은 경보를 직접 울리지 않고 규칙 엔진의 확인 장치(충격 후 정지 지속)에 접수되어, 정말 쓰러져 있을 때만 확정된다.
4. 두 분류 체계 동시 산출. 7클래스(활동 세부)로 학습하고, 확률을 합쳐 4분류(부재·재실·움직임·낙상) 판정을 같이 낸다(`meta.merge4`). 추론(`inference.py`)은 확률을 EMA로 평활하고 도전 클래스가 확실히 이길 때만 라벨을 바꿔(히스테리시스) 화면 깜빡임을 없애며, `state4`로 4분류를 함께 내보낸다.

낙상은 모델과 별개로 규칙 엔진(저크 임펄스 후 정지)이 이중으로 감시한다.

### 모델 동물원 (zoo.py)과 고르는 기준

모델 후보는 `ml/gsense_ml/zoo.py` 에만 등록한다. `train.py --model <이름>` 이 그 이름으로 배포본을 만들고,
`bench.py` 가 전 후보를 같은 데이터·같은 기준으로 겨루게 한다.

| 이름 | 입력 | 무엇 | 배포 파일 안 |
|---|---|---|---|
| rf / et / hgb | 맥락 벡터 | 랜덤 포레스트 / 엑스트라 트리 / 그래디언트 부스팅 | sklearn |
| logreg / svm / mlp | 맥락 벡터 | 선형 기준선 / RBF SVM / sklearn MLP | sklearn |
| dnn | 맥락 벡터 | PyTorch MLP 256-128 | numpy 순전파(`hub/gsense/npnet.py`). 토치 없음 |
| tcn | 최근 8홉 시퀀스 | PyTorch 1D-CNN 64-64, 시간축 평균+최대 풀링 | numpy 순전파. 토치 없음 |

- 입력 두 가지. 맥락 벡터(`context.augment_matrix`)는 창 특징에 1·2·4홉 전 값과 최근 8홉 평균·최대를 붙인 516차원.
  시퀀스(`context.sequence_matrix`)는 최근 8홉 원본 행 86 × 8. 허브의 `ContextBuffer` 가 라이브에서 둘 다 같은 규칙으로 만든다.
- 토치 모델은 학습이 끝나면 가중치를 numpy 배열로 내보낸다. 허브 가상환경에는 토치가 없고, 0.5초마다 창 하나를 판정하는 데
  큰 런타임이 필요 없기 때문이다. 내보낸 그물의 출력이 토치 출력과 같은지 테스트가 확인한다(`ml/tests/test_zoo.py`).
- 고르는 기준은 순서대로 ① 사람 한 명 빼기 4분류 macro-F1 ② 낙상 재현율 ③ 배포 스택(smoother 통과 뒤) 4분류 F1 ④ 크기.
  세션 단위 CV 는 같은 사람이 양쪽에 섞여 낙관적이므로 참고만 한다.
- 결과 표는 `ml/models/BENCHMARK.md`, 데이터 쪽 검증은 `ml/models/DATA_REPORT.md`(`validate.py`).


### C. 딥러닝 구조 (PyTorch)

```
입력 CSI  [B, L=12 링크, T=200, F=64]  → 링크별 공유 인코더: Conv1d(F→64,k5) ×3 + BatchNorm + GELU, 시간 풀링 /4
          → 링크 임베딩 [B, L, T/4, 64] → 링크 축 attention-pooling (노드가 꺼져도 동작: 마스크)
입력 레이더 [B, N=4 노드, T=40, 18+4]  → 작은 Conv1d 인코더 → 노드 풀링
결합 → BiGRU(128) → 헤드: activity(6) · presence(2) · people(3) · breathing(회귀, 정지 창만)
손실: CE ×3 + SmoothL1(호흡, 마스크) · 증강: 링크 드롭아웃(노드 빠짐 모사), 시간 이동, 진폭 스케일, 부반송파 마스킹
```
- 왜 이렇게: 링크 수가 바뀌어도(4대 중 3대만 켜짐) 동작해야 하고, 레이더는 "정지한 사람"을 CSI보다 잘 본다 → 두 모달리티를 따로 인코딩 후 결합.
- 데이터 양 기준: 활동당 10분 × 6클래스 × 2장소 ≈ 2시간이면 결정 트리 85 %+, 딥러닝은 5시간 이상부터 유리.
- 평가: 세션 단위 교차검증(같은 세션이 train/test에 섞이지 않게), 혼동행렬, 낙상 재현율 우선.
- 배포: 서버(`hub/gsense/inference.py`가 `.pt` 로드), 보드에는 B단계 트리만(크기·전력).

## 4. 팀원이 할 일 (순서)

1. 수집은 `docs/COLLECT.md` 대로. 폰 카메라 라벨로 6분 프로토콜 → 낙상 5회(매트) → 호흡 3분. 장소를 바꿔 2회 이상.
2. 학습: 수집 페이지 **모델 학습** 버튼(= `ml/train.py`) → 정확도 확인 → 허브 OTA(`scripts/ota.sh`).
3. 검증과 비교: `cd ml && .venv/bin/python -m gsense_ml.validate --report models/DATA_REPORT.md` 로 데이터를 점검하고,
   `.venv/bin/python -m gsense_ml.bench --save` 로 후보 8종을 겨루게 한 뒤 `train.py --model <이름>` 으로 배포본을 만든다.
4. 원본 CSI 딥러닝: `ml/.venv/bin/python -m gsense_ml.deep --db hub/data/gsense.db --epochs 30` (골격; 원본 CSI 가 쌓이면 실행).

관련 코드: `ml/gsense_ml/`(features·train·posture), `hub/gsense/features.py`, `firmware/csi-node/dsp.h`.
