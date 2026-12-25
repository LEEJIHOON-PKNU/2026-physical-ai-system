# 랩 스테이션 수집 · 실시간 추론 서버 (`hub/`)

평상시 가정에서의 24시간 단독 감지는 ESP32-C6 허브 보드가 전담하고, **학습 데이터 수집·스마트폰 포즈 자동 라벨 동기화·다중 AI 모델 실시간 추론·전시용 대시보드 스트리밍**이 필요할 때 노트북에서 기동하는 Python 랩 스테이션(Lab Station) 서버입니다.

---

## 왜 이렇게 설계했으며 어떤 문제를 해결했나요?

1. **IP 입력이 필요 없는 UDP 브로드캐스트 자동 연결 (`UDP 5006`)**: 전시장이나 실험실에서 공유기가 바뀔 때마다 보드에 서버 IP를 다시 입력하지 않도록, 서버가 2초마다 `"GSLAB"` 비콘을 방송하면 같은 Wi-Fi의 허브 보드가 스스로 서버 주소를 감지해 원시 CSI·레이더·1 Hz 요약 패킷(`142 B`) 전송을 시작합니다.
2. **원본 영상을 남기지 않는 프라이버시 자동 수집 페이지 (`/collect`)**: 스마트폰 카메라 권한에 필수적인 자체 서명 HTTPS(`8443`)와 접속용 QR 코드를 자동 생성합니다. 스마트폰 브라우저에서 추출한 **관절 좌표(MediaPipe 33점 / YOLO 17점)만 서버로 전송하고 원본 카메라 영상은 절대 전송·저장하지 않습니다.**
3. **실시간 신호 품질 감시 및 오염 차단 (`signal_health.py`, `db_peek.py`)**: 수집 중 노드 패킷이 2초 이상 끊기면 안내 시계를 자동 일시정지해 빈 신호에 잘못된 행동 라벨이 붙는 데이터 오염을 원천 차단했으며, 서버가 켜진 상태에서도 안전하게 라벨 분포와 결측치를 감사하는 무의존성 읽기 전용 진단 도구(`db_peek.py`)를 구축했습니다.
4. **학습↔실시간 추론 100% 정합성 및 무의존성 신경망 추론 (`npnet.py`)**: 특징 추출(`features.py`)과 시간 맥락 버퍼(`context.py`)를 [`ml/`](../ml/README.md) 학습 파이프라인과 단일 모듈로 공유하며, PyTorch로 학습한 MLP·1D-CNN(TCN) 모델도 순수 NumPy 가중치로 변환해 무거운 딥러닝 런타임 없이 실시간 추론합니다.

---

## 네트워크 포트 및 자동 발견 구조

```text
UDP 5005   <- 노드 원본 CSI(녹화 중) · 레이더 10 Hz · 호흡/케이던스 2.5 s · 허브 요약 패킷(142 B, 1 Hz)
UDP 5006   -> 2초마다 "GSLAB"+port 브로드캐스트 비콘 (같은 Wi-Fi의 ESP 허브가 자동 감지해 전송 시작)
HTTP 8000  -> /api/* JSON, /ws 실시간 푸시, /collect 수집 웹페이지
HTTPS 8443 -> HTTP 8000과 동일 + 자체 서명 TLS (모바일 브라우저 카메라 권한 획득용 HTTPS 필수)
```

- 허브 1 Hz 요약 패킷(UDP type 5 `gp_snapshot_t`)은 `GET /api/hub_snapshot`으로 상태를 점검하며(`age_s` 1~2초 이내 정상), 녹화 중에는 `snapshots.jsonl`로 함께 보관됩니다.

## 데이터 수집 → 품질 감사 → 원클릭 학습 흐름

1. **QR 접속 및 시간 동기화 수집**: 서버 실행 시 화면에 출력되는 QR(`https://<노트북IP>:8443/collect`)을 스마트폰으로 스캔해 피험자·장소·카메라 사용 여부·시나리오 프로토콜을 고르고 시작합니다. 실제 노드 패킷 수신이 확인된 뒤에만 타이머가 돌며, 라벨 우선순위는 **수동 버튼 > 카메라 포즈 > 시나리오 프로토콜**입니다 (상세: [`../docs/COLLECT.md`](../docs/COLLECT.md)).
2. **읽기 전용 DB 사전 감사 (`db_peek.py`)**: 수집 직후 저장된 원본 라벨과 학습 시 정제 규칙이 적용된 실제 투입 라벨 분포, 희소 클래스, 방 편중, 특징 `NaN` 여부를 즉시 대조 점검합니다.
3. **원클릭 재학습 및 펌웨어 헤더 갱신**: 수집 페이지에서 **[모델 학습 시작]**을 누르면 `ml/gsense_ml/train.py --db`가 실행되어 허브 추론용 `ml/models/latest.pkl`과 센서 온디바이스용 `firmware/csi-node/model_params.h`가 동시에 갱신됩니다.

---

<details>
<summary><b>내부 모듈 아키텍처 및 환경변수 보기 (클릭)</b></summary>

- **주요 환경변수**: `GS_MQTT=1` + `MQTT_HOST`(외부 브로커 연동), `GS_HTTPS_PORT=0`(TLS 비활성화), `GS_ADVERTISE_IP`(비콘 광고 IP 고정), `GS_BEACON=0`(비콘 끄기), `GS_BEACON_PORT`(기본 5006), `GS_DATA_DIR`, `GS_DB_PATH`.

| 파일 | 담당 역할 |
|---|---|
| `gsense/protocol.py` | 펌웨어 `protocol.h`와 바이트 단위로 일치하는 UDP 패킷 파서 (CSI·레이더·통계·vital·snapshot) |
| `gsense/store.py` | 메모리 링 버퍼 및 세션 원본 기록 (`data/sessions/<id>/csi_raw.bin`, `*.jsonl`) |
| `gsense/features.py` | 2초 창 전파 특징 계산 (`ml/`과 공유해 학습·실시간 추론 정합성 보장) |
| `gsense/inference.py` | 다단계 낙상 규칙(`fall.py`, 펌웨어 `fusion.cpp` 동일) + 학습 모델(`latest.pkl`, sklearn 또는 `npnet.py`) 융합 추론 |
| `gsense/context.py` · `npnet.py` | 시간 맥락(1·2·4홉 전 + 8홉 평균·최대) 및 8홉 시퀀스 버퍼, PyTorch 불필요 순수 NumPy 신경망 순전파 |
| `gsense/db.py` | SQLite(`data/gsense.db`) 스키마 관리: `sessions`, `labels`, `pose_frames`, `windows`, `vitals`, `states`, `events` |
| `gsense/collect.py` | MediaPipe(33점) / YOLO(17점) 관절 좌표 → 자세·활동 라벨 변환 및 수집 프로토콜 제어 |
| `gsense/signal_health.py` | 링크 수·CSI 시퀀스 손실·레이더·카메라 지연 기반 신호 등급(좋음/약함/끊김) 판정 및 2분 상태 띠 생성 |
| `gsense/posture.py` | `ml/gsense_ml/posture.py` 심볼릭 링크 (단일 자세·낙상 판정 규칙 공유) |
| `gsense/certs.py` · `static/collect.html` | 자체 서명 인증서·QR(`segno`) 생성 및 모바일 브라우저 수집 페이지 (원본 영상 비저장) |
| `gsense/api.py` · `gsense/hub.py` | FastAPI 라우터 및 전체 수집·추론 파이프라인 오케스트레이터 |
| `db_peek.py` | 표준 라이브러리만 사용하는 SQLite 읽기 전용 데이터 품질 진단 도구 |
| `gsense/mqtt_bridge.py` · `agent.py` · `mcp_server.py` | 선택 확장: MQTT 브리지, 에이전트 및 MCP 연동 |

</details>

<details>
<summary><b>HTTP / WebSocket API 및 데이터·링크 이상 진단 가이드 보기 (클릭)</b></summary>

### HTTP / WebSocket API

- **ESP 허브 공통 스키마**: `/api/health`, `/api/state`, `/api/nodes`, `/api/links`, `/api/events`, `/api/timeline`, `/api/thresholds`, `/api/calibrate`, `/api/record/*`, `/api/sessions`, `/api/nodes/{id}/cmd`, `/ws`
- **랩 스테이션 전용 확장**: `/api/hub_snapshot`, `/api/vitals`, `/api/pose`(포즈 배치 수신), `/api/collect/start`, `/api/collect/status|protocols|protocol/start|protocol/stop|quick`, `/api/qr`, `/api/db/stats|download`, `/api/sessions/{id}/export.zip|relabel|notes`, `/api/dataset.npz`, `/api/train`, `/api/train/status`, `/api/model`

### 데이터 점검 및 링크 수 이상 진단

- **`db_peek.py`의 두 라벨 분포가 다른 이유**:
  - **저장된 라벨**: 수집 당시 `windows.label`에 기록된 원본 라벨.
  - **학습이 쓰는 라벨**: `train.py`의 `load_db` 정제 규칙(수동 버튼 직후 `TRIM_LEAD`초 제외, 낙상은 실제 하강 `FALL_SPAN`초만 인정하고 이후 누움 구간 분리, 활성 링크 0개 무신호 창 제외)을 거친 실제 학습 투입 분포입니다.
- **링크 표가 비정상적으로 많을 때 (노드 4대 기준 정상 방향성 링크 = 12개)**:
  - **시뮬레이터 + 실물 보드 동시 실행**: 동일 노드 번호가 두 IP에서 유입되면 특징 벡터가 오염됩니다(`/api/collect/status`의 `id_conflicts` 증가 → 둘 중 하나 종료).
  - **자기 자신 링크(`n2->n2`)**: 물리적으로 불가능한 패킷이므로 수신 즉시 폐기하고 `self_links_dropped`로 집계합니다.
  - **미배정 노드(`00:00->n3`)**: 아직 허브에서 번호를 받지 못한 센서이므로 허브 전원과 거리를 확인합니다.

</details>

<details>
<summary><b>랩 스테이션 서버 · 가상 시뮬레이터 · DB 점검 실행 명령어 보기 (클릭)</b></summary>

```bash
# 1) 원클릭 실행 (가상환경·자체 TLS 인증서 자동 생성 → 서버 기동 → 스마트폰 수집용 QR 출력)
cd hub
./start_lab.sh

# 2) 수동 설치 및 실행 (uv)
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e .
.venv/bin/python main.py

# 3) Docker 컨테이너 실행 (수집 데이터는 ./data 에 영구 보관)
docker compose up --build

# 4) 실물 보드 없이 가상 노드 4대 시뮬레이션 및 E2E 전체 자동 검증(약 1분)
.venv/bin/python -m gsense.simulator --scenario mixed
.venv/bin/python tests/smoke_e2e.py

# 5) 수집 DB 읽기 전용 품질 점검 (서버 실행 중에도 안전하게 조회 가능)
python3 hub/db_peek.py                     # 전체 요약 + 저장 라벨 vs 실제 학습 라벨 분포 + 이상 경고
python3 hub/db_peek.py --sessions 30       # 최근 세션 목록 (--session <id> 로 개별 타임라인 조회)
python3 hub/db_peek.py --sql "SELECT ..."  # 읽기 전용 SQL 실행 (SELECT만 허용)
python3 hub/db_peek.py --html --open       # 브라우저용 단일 HTML 감사 리포트 열기
```

</details>
