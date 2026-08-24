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
| C. 딥러닝 | 서버 (노트북 → 클라우드) | **1D-CNN + BiGRU** (아래) | 링크 12 × 4 s(200 프레임) × 부반송파 64(다운샘플) 진폭 + 레이더 10 Hz 시퀀스 | 활동 6클래스 + 재실 + 인원(0/1/2+) 멀티헤드 | **설계 완료, 학습 스크립트 골격 `ml/gsense_ml/deep.py`** |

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
3. 딥러닝: `ml/.venv/bin/python -m gsense_ml.deep --db hub/data/gsense.db --epochs 30` (골격; 데이터가 쌓이면 실행).

관련 코드: `ml/gsense_ml/`(features·train·posture), `hub/gsense/features.py`, `firmware/csi-node/dsp.h`.
