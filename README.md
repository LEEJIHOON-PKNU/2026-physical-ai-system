# GroundingSense

Wi-Fi CSI 와 24 GHz 레이더로, 몸에 아무것도 붙이지 않고 집 안의 생활과 건강을 살피는 장치.
PKNU 피지컬 AI 시스템 개발 프로젝트 · Team Grounding

## 어디부터 읽나

필요한 것만 골라 링크를 따라가면 된다.

| 알고 싶은 것 | 문서 | 한 줄 |
|---|---|---|
| **처음이라면 여기부터 (그림 위주)** | [docs/start_here.html](docs/start_here.html) | 원리 → 조립 → 전원 → Wi-Fi → 케이스 → 데이터, 한 장에 |
| 전체 그림 · 역할 · 일정 | [docs/PLAYBOOK.md](docs/PLAYBOOK.md) | 무엇을 왜 만드는지, 남의 팀과 다른 점 |
| **보드에 프로그램 넣기 · Wi-Fi 바꾸기(학교)** | [docs/FIRMWARE_GUIDE.md](docs/FIRMWARE_GUIDE.md) | 허브 1대 + 센서 3대, 설정 0, 명령 한 줄(`firmware/setup_all.py`). 허브만 다시 굽기는 `firmware/reflash_hub.sh` |
| **허브를 Wi-Fi에 연결 (팀원 기본, 설치 없음)** | **[pknu-leejihoon.github.io/groundingsense-setup](https://pknu-leejihoon.github.io/groundingsense-setup/)** | 노트북 크롬으로 링크만 열면 됨 (블루투스) · 설명 [app/web/README.md](app/web/README.md) |
| 하드웨어 조립 | [docs/HARDWARE_GUIDE.md](docs/HARDWARE_GUIDE.md) | 인두 없이 점퍼선 5가닥, 케이스에 넣고 끝 (노드당 10분) |
| 데이터 수집 (폰 카메라 자동 라벨) | [docs/COLLECT.md](docs/COLLECT.md) | `hub/start_lab.sh` → 폰 QR → 프로토콜 |
| **낙상 판정 (앉기 오경보 수정)** | **[docs/FALL.md](docs/FALL.md)** | 왜 앉아 있는데 낙상이 떴는지, 무엇을 고쳤는지, 아직 남은 것. 점검은 `gsense_ml.fallcheck` · `gsense_ml.audit` |
| 모델 설계 · 후보 비교 | [docs/DL_MODEL_DESIGN.md](docs/DL_MODEL_DESIGN.md) · [ml/models/MODELS.md](ml/models/MODELS.md) | 데이터 → 규칙 → 결정 트리 → 서버 모델 동물원 8종(트리·SVM·MLP·PyTorch) 같은 기준으로 벤치마크 |
| 펌웨어 기술 상세 (API·무선 메시지) | [firmware/csi-node/README.md](firmware/csi-node/README.md) | v0.7 구조, 로그 읽는 법, 문제 해결 |
| 서버(랩 스테이션) | [hub/README.md](hub/README.md) | 비콘·요약 패킷·API·DB |
| iPhone 앱 (선택) | [app/ios/README.md](app/ios/README.md) | 케어 사이트에 붙는 앱. 잠금화면 경보는 홈 화면에 추가한 웹 앱이 맡는다 |
| **케어 서비스 (회원·경보·신고)** | **[docs/CARE.md](docs/CARE.md)** | 허브가 공유기로 상태를 올리고, 낙상이면 잠금화면까지 경보가 간다. 주소가 담긴 신고서 자동 작성 |
| 웹 화면 구조 | [web/README.md](web/README.md) | 케어 화면 + 장비 화면, API 목록 |
| 케이스 출력 | [enclosure/print/README.md](enclosure/print/README.md) | Bambu A1 mini, PETG |
| 완성형 기판 v4 · 부품 | [pcb/v4/README.md](pcb/v4/README.md) · [bom/BOM.md](bom/BOM.md) | JLCPCB PCBA |
| 기능 목록 (CSI·레이더로 뽑아내는 것) | [docs/FEATURES.md](docs/FEATURES.md) | 재실·활동·낙상·호흡·수면·구역·인원·자동 보정… |

**현재 상태**: 보드 4대 모두 fw 0.7 (허브 1 + 센서 3, 번호 자동), 허브→서버 자동 연결·4대 값 수신 검증 완료. 학교에서는 [Wi-Fi 바꾸기](docs/FIRMWARE_GUIDE.md#1-1-학교다른-장소로-가져갈-때-wi-fi-바꾸는-법-4가지-아무거나) 절차대로.

## 팀원 시작하기

전자·코딩 지식은 없어도 된다. Claude Code 가 대신 설치한다.

```bash
git clone https://github.com/pukyong-Grounding/GroundingSense.git   # 비공개 레포: GitHub 로그인 필요
cd GroundingSense
claude                      # Claude Code 실행 (https://claude.com/claude-code)
/grounding-setup            # → 도구 설치 → 보드에 프로그램 넣기 → 수집 프로그램 → 학습까지 안내
```
다른 폴더에서 쓰려면 `npx github:pukyong-Grounding/GroundingSense` 가 스킬을 설치하고 레포를 클론한다.
프로젝트 전체 그림은 **[docs/PLAYBOOK.md](docs/PLAYBOOK.md)** (GitHub에서 바로 읽힘). 보드에 프로그램 넣기는 **[docs/FIRMWARE_GUIDE.md](docs/FIRMWARE_GUIDE.md)** (허브 1대 + 센서 3대, 센서는 설정 없음). 단계가 끝날 때마다 **팀 공유 채널**로 자동 보고된다. 보고처는 두 곳, 레포의 GitHub 이슈 "설치 진행 로그"(팀원 모두 열람)와 ntfy 푸시(원하는 사람은 누구나 구독, `progress.json`)다. 누가 어디까지 했는지 서로 볼 수 있다.

> 처음 보는 사람은 **`docs/start_here.html`** (브라우저로 열기)부터. 전자공학을 몰라도 그림만 따라가면 노드 한 대를 만들 수 있다.
> 발표·기획까지 포함한 전체 그림은 **`docs/playbook.html`**.

```
 집 공유기 ── Wi-Fi ── [허브 · hub.bin · 1대] ◀─ ESP-NOW(특징 2 Hz·호흡·원본 CSI) ─ [센서 2] [센서 3] [센서 4]  ← sensor.bin 3대 똑같이, 설정 0
                          │  번호 자동 배정 · 빈 방 자동 보정 · http://groundingsense.local · Wi-Fi 는 블루투스로 설정(PROV_GroundingSense)
                          ▼  요약 1 Hz(142 B) + 원본 CSI (UDP)   ▲ 비콘 2초마다 "나 여기 있어" (서버 자동 발견)
 서버 = 노트북 hub/start_lab.sh (나중에 클라우드): 저장 · 판정 · 학습(카메라 자동 라벨, ml/)      4대 모두 송·수신 → 방향성 CSI 링크 12개 (Wi-Fi 6 HE20, 50 Hz)
```

| 폴더 | 무엇 | 상태 | 시작 문서 |
|---|---|---|---|
| `firmware/csi-node/` | 노드 펌웨어 **v0.7**: 한 소스 → **`hub.bin`(1대) + `sensor.bin`(3대 동일, 설정 0)**. 허브가 센서 번호 자동 배정, 서버 자동 발견(비콘) + 1 Hz 요약 패킷, **레이더 기반 빈 방 자동 보정**, Wi-Fi 는 블루투스로 설정(USB 아님), 공유기 끊겨도 감지 지속 · CSI 특징 + **호흡수·보행 케이던스(dsp.h)**, 레이더, 웹 API, 온디바이스 활동 분류기, 구역/인원, 수면, 경계, 낙상 후 호흡 확인, 앱·웹 알림, HA MQTT, OTA(허브) | 컴파일 OK hub 1,797,392 B · sensor 1,062,864 B (OTA 슬롯 1,966,080 안) · DSP 호스트 테스트 OK · **보드 4대에서 검증** | **`docs/FIRMWARE_GUIDE.md`** → `firmware/csi-node/README.md` |
| `firmware/alert-unit/` | **(선택)** 키트 보드(XIAO ESP32S3) OLED·부저·네오픽셀 알림 유닛. 허브가 ESP-NOW 로 뿌리는 상태(+호흡·수면·경계)를 받는다 | 컴파일 OK 941 KB | 스케치 상단 주석 |
| `hub/` | **랩 스테이션**(노트북): 원본 CSI 기록 · 룰/ML 추론 · FastAPI/WS · MQTT · 시뮬레이터 (LLM 에이전트는 선택) | 단위 7 + E2E 스모크 통과 | `hub/README.md` |
| `ml/` | 카메라 자동 라벨링(YOLO26-pose, YOLOE 장면) · DB 검증(`validate.py`) · 모델 동물원 8종(`zoo.py`) · 벤치마크(`bench.py`) · 학습(`train.py`) | 실데이터로 후보 8종 사람 빼기 검증 완료(`ml/models/BENCHMARK.md`), 테스트 통과 | `ml/README.md` |
| `web/` | Next.js 16 대시보드 (워터폴·타임라인·이벤트·수집·발표 모드), ESP 허브/랩 스테이션 모두 지원 | `next build` OK | `web/README.md` |
| `app/web/` | **허브 Wi-Fi 설정 웹 도구**. 크롬 Web Bluetooth 로 허브 BLE 프로비저닝(Security1)을 직접 한다. 앱도 서명도 필요 없고 오프라인에서도 돈다 | 프로토콜 자동 검증 15/15 통과 (`app/web/test/`) | `app/web/README.md` |
| `app/ios/` | SwiftUI iPhone 앱 + Live Activity (XcodeGen), 허브 폴링 · BLE 온보딩 | 실기기 빌드·설치 확인 (팀 ID는 각자) | `app/ios/README.md` |
| `pcb/` | CSI-NODE-PWR v2.2 (구매 완료, **이번엔 미사용**) · **`v4/` JLCPCB PCBA 완성형 v4.0 (발표 뒤 도착)** | 노드 센서는 **CSI + 레이더뿐**. 지금은 기판 없이 **점퍼선 직결**(`docs/HARDWARE_GUIDE.md`) | `pcb/v4/README.md` |
| `enclosure/` | 케이스 **v2.7** (58 × 32 × 29 mm, 점퍼선 직결 노드용). `spec.py` + `build.py` 로 STL 까지 한 번에, CAD 프로그램 없이 | 치수 검사·메시 검사·부품 간섭 검사 통과 · 서포트 0 | `enclosure/print/README.md` |
| `bom/` | 실제 구매품 기준 BOM (추가 구매 없음) | 확정 | `bom/BOM.md` |
| `docs/` | **하드웨어 가이드(HARDWARE_GUIDE.md, 이것만 따라 하면 됨)**, 플레이북(HTML), 펌웨어·수집·모델 문서, 기능 조사 | 안 쓰기로 한 경로(만능기판·v2.2 기판·배터리) 문서는 지웠다. 필요하면 git 이력에 있다 | `docs/playbook.html` |

## 데이터 수집 (팀원용)
`hub/start_lab.sh` → 폰으로 `https://<노트북IP>:8443/collect` (QR) → 카메라가 자세를 읽어 **자동 라벨** → CSI·레이더·호흡 특징과 함께 **SQLite(`hub/data/gsense.db`)** 저장 → 페이지에서 DB/zip/npz 다운로드, **모델 학습** 버튼 → 노드용 결정 트리(`model_params.h`)까지 생성. 순서와 문제 해결: `docs/COLLECT.md`. 보드 없이 연습: `python -m gsense.simulator`, 전체 점검 `hub/tests/smoke_e2e.py`.

## 하드웨어 없이 지금 해볼 수 있는 것

```bash
cd hub && .venv/bin/python main.py                       # 허브 실행 (없으면 README대로 venv 생성)
cd hub && .venv/bin/python -m gsense.simulator           # 다른 터미널: 가짜 노드 4개 (mixed 시나리오)
cd web && npm run dev                                    # http://localhost:3000 (상태가 움직이는 대시보드)
```
