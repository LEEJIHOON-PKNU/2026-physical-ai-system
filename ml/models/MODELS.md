# GroundingSun 모델 라인업

수집 데이터가 같아도 쓰임새가 다른 네 모델을 함께 관리한다. 수치는 전부
"사람 한 명 빼고 학습"(그 사람 데이터가 학습에 전혀 없는, 정직한 기준)이다.

| 파일 | 구성 | 4분류 | 낙상 재현율 | 크기 | 용도 |
|---|---|---|---|---|---|
| `GroundingSun.pkl` | RF + 시간 맥락 + 증강 | **0.813** | **0.815** | 12 MB | **기본 배포본** (= latest.pkl) |
| `GroundingSun-HGB.pkl` | HGB 계열 | 0.802 | 0.802 | 3.6 MB | 7클래스 세부가 중요할 때 (7클래스 0.650로 최고), 저용량 |
| `GroundingSun-4State.pkl` | 4분류 직접 학습 | 0.810 | 0.778 | 3.5 MB | 데모 판정만 필요할 때. 병합 방식과 동률임을 증명하는 대조군 |
| `GroundingSun-Radar.pkl` | 레이더 특징만 | 0.706 | 0.263 | 16 MB | CSI 스트림 없이도 도는 안전판. CSI의 기여(4분류 +11%p, 낙상 +55%p)를 보여주는 대조군 |

4분류 = 부재·재실·움직임·낙상. 7클래스 모델은 확률 병합(meta.merge4)으로 4분류 판정을 함께 낸다.

무신호 계약: CSI 기반 모델은 링크가 죽은 창을 학습하지 않았고, 허브 추론도
그때는 모델 대신 규칙 엔진으로 후퇴한다(옛 데이터의 "무신호 = 낙상" 오학습과
그로 인한 오경보를 막는 장치. inference.py의 needs_csi 가드).

## 차례대로 테스트하는 법 (팀원·다른 AI 세션용)

저장소를 받은 상태에서 아래 순서대로 실행하면 된다. 전부 읽기 전용이라
데이터를 건드리지 않는다.

```bash
# 0. 준비 (가상환경이 없으면 hub/start_lab.sh 가 만들어 준다)
cd ml

# 1. 코드 테스트
.venv/bin/python -m pytest tests -q                 # ml 쪽
(cd ../hub && .venv/bin/python -m pytest tests -q --ignore=tests/smoke_e2e.py)

# 2. 모델 전 종 로드 검증 + 수치 비교표
.venv/bin/python -m gsense_ml.compare

# 3. 실데이터 세션을 배포 추론 스택 그대로 재생 (라이브에서 뜰 라벨을 채점)
.venv/bin/python -m gsense_ml.compare --list-sessions      # 세션 고르기
.venv/bin/python -m gsense_ml.compare --replay <세션id>

# 4. 하드웨어 없이 전체 파이프라인 (서버+시뮬레이터+학습+추론, 1분)
(cd ../hub && .venv/bin/python tests/smoke_e2e.py)
```

## 다른 모델을 배포하려면

```bash
cp models/GroundingSun-HGB.pkl models/latest.pkl    # 원하는 것으로 교체
# 랩 스테이션 재시작 -> 화면의 모델 이름으로 확인
```

## 재학습 (데이터가 늘었을 때)

```bash
.venv/bin/python -m gsense_ml.train --db ../hub/data/gsense.db \
    -o models/GroundingSun.pkl --report models/GroundingSun_report.json
# 변형: --model hgb | --states4 | --features radar
# 라벨은 수동 버튼 타임라인에서 재구축되고(절단 2.5초), 무신호 창은 제외된다
```
