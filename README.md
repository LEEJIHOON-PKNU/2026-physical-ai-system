# GroundingSense — Wi-Fi CSI × 24 GHz 레이더 비접촉 생활·건강 모니터링

## 팀원 시작하기 (지식 없어도 됨 — Claude Code가 대신 설치합니다)
```bash
git clone https://github.com/pukyong-Grounding/GroundingSense.git   # 비공개 레포: GitHub 로그인 필요
cd GroundingSense
claude                      # Claude Code 실행 (https://claude.com/claude-code)
/grounding-setup            # → 도구 설치 → 보드에 프로그램 넣기 → 수집 프로그램 → 학습까지 안내
```
다른 폴더에서 쓰려면 `npx github:pukyong-Grounding/GroundingSense` 가 스킬을 설치하고 레포를 클론합니다.
프로젝트 전체 그림은 **[docs/PLAYBOOK.md](docs/PLAYBOOK.md)** (GitHub에서 바로 읽힘). 단계가 끝날 때마다 **팀 공유 채널**에 자동 보고됩니다 — 레포의 GitHub 이슈 "설치 진행 로그"(팀원 모두 열람) + ntfy 푸시(원하는 사람은 누구나 구독, `progress.json`). 누가 어디까지 했는지 서로 볼 수 있습니다.


PKNU 2026 피지컬 AI 시스템 개발 프로젝트 · Team Grounding · **마감 8/26(수) 24:00, 발표 8/27(목)**

> 처음 보는 사람은 **`docs/playbook.html`** (브라우저로 열기)부터. 그림으로 전체를 설명한다.

```
 집 (가정용 공유기)                                   허브 = 노드 중 하나 (자동 선출, 장애 시 승계)
 [node-a HUB] ◀─ESP-NOW 특징 2 Hz─ [node-b] [node-c]   http://groundingsense.local  ─▶ 폰 브라우저 · iPhone 앱(app/ios) · web/ 대시보드
   ▲ 사운딩 50 Hz (Wi-Fi 6 HE20) · 6개 방향성 CSI 링크   1 Hz 상태 방송 ─▶ 알림 유닛(OLED·부저) · 다른 노드 부저
 학습 때만: 노트북 = 랩 스테이션(hub/) ◀─ 원본 CSI UDP ─ 노드들,  ◀─ 카메라 자동 라벨(ml/, YOLO26-pose)
```

| 폴더 | 무엇 | 상태 (2026-08-20) | 시작 문서 |
|---|---|---|---|
| `firmware/csi-node/` | 노드 펌웨어 **v0.5**: CSI 특징 + **호흡수·보행 케이던스(dsp.h)**, 레이더, 허브 자동 선출 + 웹 API, **온디바이스 활동 분류기(결정 트리)**, 구역/인원 추정, 수면 추적, 경계 모드, 낙상 후 호흡 확인, 푸시 알림(ntfy/Telegram/웹훅), Home Assistant 자동 검색, MQTT(선택), OTA | 컴파일 OK 1,336,722 B (OTA 유지) · DSP 호스트 테스트 10/10 | `firmware/csi-node/README.md` |
| `firmware/alert-unit/` | 키트 보드(XIAO ESP32S3) OLED·부저·네오픽셀 알림 유닛 — 허브 ESP-NOW 상태(+호흡·수면·경계) 방송 수신 | 컴파일 OK 941 KB | 스케치 상단 주석 |
| `hub/` | **랩 스테이션**(노트북): 원본 CSI 기록 · 룰/ML 추론 · FastAPI/WS · MQTT · 시뮬레이터 (LLM 에이전트는 선택) | 단위 7 + E2E 스모크 통과 | `hub/README.md` |
| `ml/` | 카메라 자동 라벨링(YOLO26-pose, YOLOE 장면) · 데이터셋 · 학습 | 라벨러 실행 확인, 규칙 테스트 5 통과 | `ml/README.md` |
| `web/` | Next.js 16 대시보드 (워터폴·타임라인·이벤트·수집·발표 모드), ESP 허브/랩 스테이션 모두 지원 | `next build` OK | `web/README.md` |
| `app/ios/` | SwiftUI iPhone 앱 + Live Activity (XcodeGen), 허브 폴링 | 타입검사 OK, Xcode 빌드는 Mac+Xcode 필요 | `app/ios/README.md` |
| `pcb/` | CSI-NODE-PWR v2.2 (구매 완료, 그대로 사용) · `future_v3/` 통합 보드 v3.0 보관 | 레이더는 **만능기판 어댑터** `docs/PERFBOARD.md` | `pcb/README.md` |
| `enclosure/` | Fusion 360 스크립트 **v2.4** (만능기판 레이더 포켓 + 옆면 RP-SMA + 스탠드) | STL 생성·레이캐스트 검증 | `enclosure/README.md` |
| `bom/` | 실제 구매품 기준 BOM (추가 구매 없음) | 확정 | `bom/BOM.md` |
| `docs/` | 플레이북(HTML), **결선 상세(WIRING.md)**, **만능기판 어댑터(PERFBOARD.md)**, 기능 조사, PCB 재활용, 출력 가이드 | | `docs/playbook.html` |

## 데이터 수집 (팀원용, 2026-08-21)
`hub/start_lab.sh` → 폰으로 `https://<노트북IP>:8443/collect` (QR) → 카메라가 자세를 읽어 **자동 라벨** → CSI·레이더·호흡 특징과 함께 **SQLite(`hub/data/gsense.db`)** 저장 → 페이지에서 DB/zip/npz 다운로드, **모델 학습** 버튼 → 노드용 결정 트리(`model_params.h`)까지 생성. 순서와 문제 해결: `docs/COLLECT.md`. 보드 없이 연습: `python -m gsense.simulator`, 전체 점검 `hub/tests/smoke_e2e.py`.

## 오늘 당장 해볼 수 있는 것 (하드웨어 없이)

```bash
cd hub && .venv/bin/python main.py                       # 허브 실행 (없으면 README대로 venv 생성)
cd hub && .venv/bin/python -m gsense.simulator           # 다른 터미널: 가짜 노드 3개 (mixed 시나리오)
cd web && npm run dev                                    # http://localhost:3000 — 상태가 움직이는 대시보드
```
