# 랩 스테이션 (hub/)

수집 서버, 추론, 수집 페이지, 학습을 한 곳에 모아 뒀다.

노트북에서 돌아가는 파이썬 서버. 평소 운영에는 필요 없고(허브는 ESP 노드가 맡는다), **학습 데이터를 모을 때**와 발표용 대시보드를 띄울 때 쓴다.

```
UDP 5005  <- 노드들의 원본 CSI(녹화 중에만) · 레이더 10 Hz · 호흡/케이던스 보고 2.5 s
HTTP 8000 -> /api/*  JSON (대시보드·iPhone 앱과 같은 모양), /ws 푸시, /collect 수집 페이지
HTTPS 8443 -> 같은 것 + 자체 서명 인증서 (폰 카메라는 https에서만 열림)
```

## 실행
```bash
./start_lab.sh                       # 가상환경 자동 생성 → 인증서 → 서버 → QR 출력
# 또는
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e .
.venv/bin/python main.py
# 또는 도커
docker compose up --build            # 데이터는 ./data 에 남음
```
환경변수: `GS_MQTT=1`+`MQTT_HOST`(팀 브로커 연동), `GS_HTTPS_PORT=0`(TLS 끄기), `GS_ADVERTISE_IP`(노드가 보낼 IP 강제), `GS_DATA_DIR`, `GS_DB_PATH`.

노드 없이 시험: `.venv/bin/python -m gsense.simulator --scenario mixed` (가짜 노드 4개, 호흡/케이던스 보고 포함).
전체 자동 점검: `.venv/bin/python tests/smoke_e2e.py`. 서버 + 시뮬레이터 + 카메라 포즈 주입 + 프로토콜 라벨 + SQLite + zip/npz 내보내기 + 학습 + C 헤더 컴파일까지 약 1분.

## 구조
| 파일 | 역할 |
|---|---|
| `gsense/protocol.py` | 펌웨어 `protocol.h`와 바이트 단위로 같은 UDP 포맷 (CSI·레이더·통계·**vital**) |
| `gsense/store.py` | 링 버퍼 + 세션 원본 기록 (`data/sessions/<id>/csi_raw.bin`, `radar/stats/vitals/labels.jsonl`) |
| `gsense/features.py` | 2초 창 특징 (노드가 계산하는 것과 같은 정의) |
| `gsense/inference.py` | 규칙 엔진(노드 `fusion.cpp`와 동일) + 학습 모델(`ml/models/latest.pkl`, sklearn 또는 `npnet.py` 의 numpy 신경망) + v0.5 호흡/케이던스/정지시간 |
| `gsense/context.py` · `npnet.py` | 시간 맥락(1·2·4홉 전 + 8홉 평균·최대)과 최근 8홉 시퀀스 버퍼. `npnet.py` 는 토치 없이 도는 작은 신경망 순전파 |
| `gsense/db.py` | **SQLite** `data/gsense.db`: sessions · labels · pose_frames · windows(특징+라벨) · vitals · states · events |
| `gsense/collect.py` | 카메라 포즈(MediaPipe 33점 / YOLO 17점) → 자세·활동 라벨, 프로토콜(기본/낙상/호흡/일상, 신호 끊김 중 일시정지), 창 라벨 우선순위 **수동 > 카메라 > 프로토콜** |
| `gsense/signal_health.py` | 수집 중 신호 검사: 링크·손실·레이더·카메라로 매 홉 등급(좋음/약함/끊김), 끊김 구간 집계, 창 `quality`, 페이지용 2분 띠 |
| `gsense/posture.py` | `ml/gsense_ml/posture.py` 심볼릭 링크 (라벨 규칙 한 벌) |
| `gsense/certs.py` | 자체 서명 인증서, QR (segno) |
| `gsense/api.py` | FastAPI: 기존 API + `/api/pose`, `/api/collect/*`, `/api/vitals`, `/api/db/*`, `/api/sessions/{id}/export.zip`, `/api/dataset.npz`, `/api/train` |
| `static/collect.html` | 팀원용 수집 페이지 (폰 브라우저에서 포즈 인식, 영상은 전송·저장 안 함) |
| `gsense/hub.py` | 이 모든 것을 잇는 오케스트레이터 |
| `db_peek.py` | 허브 없이 `data/gsense.db` 를 **읽기 전용**으로 들여다보는 도구. 표준 라이브러리만 쓴다 |
| `gsense/mqtt_bridge.py`, `gsense/agent.py`, `mcp_server.py` | 선택: 팀 브로커 연동, Claude 에이전트(평가 필수 아님) |

## 수집 → 학습 흐름
1. `./start_lab.sh` → 폰으로 `https://<노트북IP>:8443/collect` (QR).
2. 이름·장소 → **카메라를 쓸지 고르기** → 프로토콜 선택 → **녹화 + 프로토콜 시작**(노드 데이터가 실제로 들어온 뒤 시계가 돈다; 8초 안에 아무것도 안 오면 세션을 만들지 않는다) → 지시대로 움직임 → 중지. (`docs/COLLECT.md`)
   수집 중에는 매 홉 신호를 검사한다(`gsense/signal_health.py`): 링크 수 대 기대치, CSI 시퀀스 번호로 잰 패킷 손실, 느린 링크, 빈 프레임, 레이더, 카메라 포즈 나이. 좋음/약함/끊김 등급이 페이지 알약과 2분 띠로 보이고, 끊김이 2초 넘으면 프로토콜이 멈췄다가 이어진다. 세션 메타 `signal` 에 끊김 횟수·초가, 창마다 `windows.quality`(0~1)가 남는다.
3. 페이지에서 **DB 파일 받기**(`gsense.db`) 또는 세션 zip, `dataset.npz`.
4. **모델 학습 시작** 버튼 → `ml/gsense_ml/train.py --db` 실행 → `ml/models/latest.pkl`(랩 스테이션이 즉시 로드) + `firmware/csi-node/model_params.h`(노드용 결정 트리; 펌웨어 재빌드 후 OTA).

## 모은 데이터 확인하기

학습을 돌리기 전에 DB 안에 뭐가 들어 있는지 본다. 허브를 띄우지 않아도 되고, 가상환경도 필요 없다.
**읽기 전용**으로 열기 때문에 허브가 데이터를 쓰는 중에 실행해도 안전하다.

```bash
python3 hub/db_peek.py                     # 요약 + 라벨 분포 + 점검
python3 hub/db_peek.py --sessions 30       # 세션 목록
python3 hub/db_peek.py --session <id>      # 세션 하나 (누른 라벨 타임라인까지)
python3 hub/db_peek.py --sql "SELECT ..."  # 직접 질의 (SELECT 만 통과시킨다)
python3 hub/db_peek.py --html --open       # 브라우저로 볼 파일 하나
```

점검이 보는 것은 개수가 아니라 **학습이 될 데이터인지**다. 창이 10개 미만이라 통째로 빠질 클래스,
한두 세션에서만 나와서 그 방을 외우게 될 클래스, 한 라벨로 쏠린 분포, 라벨 없는 창의 비율,
끝나지 않은 세션, 특징 블롭의 NaN 을 짚어 준다.

라벨 분포를 **두 개** 보여 준다. 이 둘을 헷갈리면 없는 문제를 고치게 된다.

| | 무엇인가 |
|---|---|
| 저장된 라벨 | `windows.label` 컬럼. 수집할 때 붙은 값 그대로다 |
| **학습이 쓰는 라벨** | `train.py` 가 실제로 넣는 것. 수동으로 누른 세션은 누름 타임라인에서 **다시 만든다** |

`train.py` 의 `load_db` 는 누름 뒤 `TRIM_LEAD` 초를 버리고, 낙상 누름은 `FALL_SPAN` 초만 낙상으로 치고
(그 뒤 누워 있는 구간은 낙상이 아니다), `mask` 가 링크 0개인 창을 뺀다. db_peek 은 같은 규칙을
`train.py` 에서 상수째 읽어와 다시 계산하므로, 두 숫자는 서로 맞아야 한다. 어긋나면 규칙이 바뀐 것이다.

## API 요약 (ESP 허브와 같은 모양 + 랩 전용)
공통: `/api/health state nodes links events timeline thresholds calibrate record/* sessions nodes/{id}/cmd`, `/ws`.
랩 전용: `/api/vitals` · `/api/pose`(POST 포즈 배치) · `/api/collect/start`(카메라 여부 + 프로토콜, 노드 데이터 확인 뒤 시작) · `/api/collect/status|protocols|protocol/start|protocol/stop|quick` · `/api/qr` ·
`/api/db/stats|download` · `/api/sessions/{id}/export.zip|relabel|notes` · `/api/dataset.npz` · `/api/train`, `/api/train/status`, `/api/model`.

## 링크 표가 이상할 때

노드 번호 하나는 보드 하나에서만 와야 한다. 시뮬레이터를 켜 둔 채 실제 보드까지 같은 랩 스테이션으로 보내면 두 출처가 같은 번호로 섞여 들어와 링크 표가 부풀고 특징 벡터가 오염된다.

- 같은 번호가 두 주소에서 오면 로그에 한 번 경고하고 `/api/collect/status` 의 `id_conflicts` 가 올라간다. 둘 중 하나를 끄면 된다.
- 노드는 자기가 쏜 것을 자기가 받을 수 없으므로 `n2->n2` 같은 링크는 실제 데이터가 아니다. 받는 즉시 버리고 `self_links_dropped` 로 센다.
- 보드 4대면 방향성 링크는 12개다. 그보다 많으면 위 두 가지나, 아직 번호가 안 풀린 출처(`00:00->n3` 처럼 MAC 뒷자리로 표시)를 의심한다.

## v0.7 부터 허브가 비콘으로 서버를 스스로 찾는다 (+ 1 Hz 요약 패킷)

- 랩 스테이션은 2초마다 `"GSLAB"+<u16 udp_port>`를 브로드캐스트한다(UDP 5006, `GS_BEACON=0`으로 끔, `GS_BEACON_PORT`). ESP 허브는 이를 듣고 보낸 쪽 IP:port를 서버 주소로 저장한 뒤 원본 스트림을 시작한다. MQTT 브로커도 주소 입력도 필요 없다. 조건: 노트북과 허브가 **같은 네트워크**.
- 허브는 1초마다 UDP 타입 5 `gp_snapshot_t`(142 B: 융합 상태 + 노드별 레이더·모션·호흡·배터리)를 보낸다. `GET /api/hub_snapshot` 으로 최신 값을 본다(`age_s`가 1~2초면 정상). 세션 녹화 중에는 `snapshots.jsonl`에도 쌓인다. 나중에 클라우드로 보낼 때는 이 패킷만 올리면 된다.
