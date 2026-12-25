# 랩 스테이션 서버 (`hub/`)

학습 데이터 수집, 실시간 모델 추론, 발표용 대시보드 연동을 담당하는 노트북용 Python 서버입니다. *(평소 단독 운영은 ESP 허브 보드가 맡습니다.)*

## 빠른 실행

```bash
cd hub
./start_lab.sh                                           # 가상환경·자체 인증서 생성 → 서버 기동 → 수집 QR 출력

# 수동 설치·실행 (uv)
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e .
.venv/bin/python main.py

# Docker 실행 (데이터는 ./data 에 영구 보관)
docker compose up --build

# 보드 없이 가상 노드 4대 시뮬레이션 / E2E 전체 자동 검증(약 1분)
.venv/bin/python -m gsense.simulator --scenario mixed
.venv/bin/python tests/smoke_e2e.py
```

## 네트워크 포트 및 자동 발견

```text
UDP 5005   <- 노드 원본 CSI(녹화 중) · 레이더 10 Hz · 호흡/케이던스 2.5 s · 허브 요약 패킷(142 B, 1 Hz)
UDP 5006   -> 2초마다 "GSLAB"+port 브로드캐스트 비콘 (같은 Wi-Fi의 ESP 허브가 자동 감지해 전송 시작)
HTTP 8000  -> /api/* JSON, /ws 실시간 푸시, /collect 수집 웹페이지
HTTPS 8443 -> HTTP 8000과 동일 + 자체 서명 TLS (모바일 브라우저 카메라 권한은 HTTPS 필수)
```

- 허브 1 Hz 요약 패킷(UDP type 5 `gp_snapshot_t`)은 `GET /api/hub_snapshot`으로 확인하며(`age_s` 1~2초면 정상), 녹화 중에는 `snapshots.jsonl`에 함께 기록됩니다.

## 수집 → DB 점검 → 학습 흐름

1. **데이터 수집**: `./start_lab.sh` 실행 후 출력된 QR(`https://<노트북IP>:8443/collect`)을 스마트폰으로 접속 → 이름·장소·카메라 여부·프로토콜 선택 후 시작 (실제 노드 패킷 수신 확인 후 시계가 돌며 8초 내 무신호 시 세션 미생성; 상세 가이드: [`../docs/COLLECT.md`](../docs/COLLECT.md)).
   - 수집 중 `signal_health.py`가 매 홉 신호 품질(`windows.quality`, 0~1)을 기록하며 2초 이상 끊기면 프로토콜을 자동 일시정지합니다. 라벨 우선순위는 **수동 > 카메라 > 프로토콜**입니다.
2. **수집 DB 사전 점검 (`db_peek.py`)**: 서버 실행 중에도 안전한 **읽기 전용** 점검 도구입니다(표준 라이브러리만 사용, 가상환경 불필요).
   ```bash
   python3 hub/db_peek.py                     # 전체 요약 + 저장 라벨 vs 실제 학습 라벨 분포 + 이상 점검
   python3 hub/db_peek.py --sessions 30       # 세션 목록 (--session <id> 로 개별 타임라인 조회)
   python3 hub/db_peek.py --sql "SELECT ..."  # 읽기 전용 SQL 실행 (SELECT만 허용)
   python3 hub/db_peek.py --html --open       # 브라우저용 단일 HTML 리포트 열기
   ```
3. **내보내기 및 학습**: 수집 페이지에서 `gsense.db`, 세션별 `export.zip`, `dataset.npz`를 내려받거나 **[모델 학습 시작]** 클릭 (`ml/gsense_ml/train.py --db` 실행 → `ml/models/latest.pkl` 즉시 반영 + 노드용 `firmware/csi-node/model_params.h` 갱신).

<details>
<summary><b>환경변수 및 모듈 구조 보기 (클릭)</b></summary>

- **주요 환경변수**: `GS_MQTT=1` + `MQTT_HOST`(외부 브로커 연동), `GS_HTTPS_PORT=0`(TLS 비활성화), `GS_ADVERTISE_IP`(비콘 광고 IP 강제), `GS_BEACON=0`(비콘 끄기), `GS_BEACON_PORT`(기본 5006), `GS_DATA_DIR`, `GS_DB_PATH`.

| 파일 | 역할 |
|---|---|
| `gsense/protocol.py` | 펌웨어 `protocol.h`와 바이트 단위로 동일한 UDP 파서 (CSI·레이더·통계·vital·snapshot) |
| `gsense/store.py` | 메모리 링 버퍼 및 세션 원본 파일 기록 (`data/sessions/<id>/csi_raw.bin`, `*.jsonl`) |
| `gsense/features.py` | 2초 창 특징 계산 (`ml/`과 공유해 학습·실시간 추론 정합성 보장) |
| `gsense/inference.py` | 규칙 엔진(펌웨어 `fusion.cpp` 동일) + 학습 모델(`ml/models/latest.pkl`, sklearn 또는 `npnet.py`) + 호흡/케이던스/정지시간 |
| `gsense/context.py` · `npnet.py` | 시간 맥락(1·2·4홉 전 + 8홉 평균·최대) 및 8홉 시퀀스 버퍼, PyTorch 불필요 순수 NumPy 신경망 순전파 |
| `gsense/db.py` | SQLite(`data/gsense.db`) 관리: `sessions`, `labels`, `pose_frames`, `windows`, `vitals`, `states`, `events` |
| `gsense/collect.py` | MediaPipe(33점) / YOLO(17점) 포즈 → 자세·활동 라벨 변환 및 수집 프로토콜 제어 |
| `gsense/signal_health.py` | 링크 수·CSI 시퀀스 손실·레이더·카메라 지연 기반 신호 등급(좋음/약함/끊김) 판정 및 2분 상태 띠 생성 |
| `gsense/posture.py` | `ml/gsense_ml/posture.py` 심볼릭 링크 (단일 자세 규칙 공유) |
| `gsense/certs.py` · `static/collect.html` | 자체 서명 인증서·QR(`segno`) 생성 및 모바일 브라우저 수집 페이지(영상 자체는 서버로 전송·저장 안 함) |
| `gsense/api.py` · `gsense/hub.py` | FastAPI 라우터 및 전체 파이프라인 오케스트레이터 |
| `db_peek.py` | SQLite 읽기 전용 데이터 품질 진단 도구 |
| `gsense/mqtt_bridge.py` · `agent.py` · `mcp_server.py` | 선택 기능: MQTT 브리지, Claude 에이전트 및 MCP 연동 |

</details>

<details>
<summary><b>HTTP API 목록 및 문제 해결(라벨 분포 차이·링크 충돌) 보기 (클릭)</b></summary>

### HTTP / WebSocket API

- **ESP 허브 공통**: `/api/health`, `/api/state`, `/api/nodes`, `/api/links`, `/api/events`, `/api/timeline`, `/api/thresholds`, `/api/calibrate`, `/api/record/*`, `/api/sessions`, `/api/nodes/{id}/cmd`, `/ws`
- **랩 스테이션 전용**: `/api/hub_snapshot`, `/api/vitals`, `/api/pose`(포즈 배치 수신), `/api/collect/start`, `/api/collect/status|protocols|protocol/start|protocol/stop|quick`, `/api/qr`, `/api/db/stats|download`, `/api/sessions/{id}/export.zip|relabel|notes`, `/api/dataset.npz`, `/api/train`, `/api/train/status`, `/api/model`

### 데이터 점검 및 링크 표 주의사항

- **`db_peek.py`의 두 라벨 분포 차이**:
  - **저장된 라벨**: 수집 당시 `windows.label` 컬럼에 기록된 원본 라벨.
  - **학습이 쓰는 라벨**: `train.py`의 `load_db` 규칙(수동 버튼 입력 직후 `TRIM_LEAD`초 제외, 낙상은 `FALL_SPAN`초만 낙상으로 인정하고 이후 누움 구간 분리, 무신호 링크 0개 창 `mask` 제외)을 그대로 재계산한 실제 학습 투입 분포. 희소 클래스(10개 미만), 특정 방 편중, 미종료 세션, 특징 `NaN`도 함께 경고합니다.
- **링크 표가 비정상적으로 많을 때 (노드 4대 정상 방향성 링크 = 12개)**:
  - **시뮬레이터 + 실제 보드 동시 실행**: 같은 노드 번호가 두 IP에서 들어오면 특징 벡터가 오염됩니다(`/api/collect/status`의 `id_conflicts` 증가 → 둘 중 하나 종료).
  - **자기 자신 링크(`n2->n2`)**: 물리적으로 불가능한 패킷이므로 수신 즉시 폐기하고 `self_links_dropped`로 집계합니다.
  - **미배정 노드(`00:00->n3`)**: 아직 허브로부터 ID를 받지 못한 센서이므로 허브 연결 상태를 확인하세요.

</details>
