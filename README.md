# GroundingSense

몸에 아무것도 붙이지 않고 Wi-Fi 신호(CSI)와 24 GHz 레이더로 낙상, 호흡, 활동을 살피는 장치입니다.

2026 피지컬 AI 시스템 개발 프로젝트, 국립부경대학교 Team Grounding

## 구성

```
[센서 3대] --ESP-NOW--> [허브 1대] --Wi-Fi/UDP--> [노트북 서버] --> 웹 화면, 경보
```

- 센서는 설정 없이 켜면 되고, 번호는 허브가 정합니다.
- 허브 Wi-Fi는 [설정 페이지](https://pknu-leejihoon.github.io/groundingsense-setup/)에서 블루투스로 잡습니다.
- 서버는 데이터를 저장하고 판정합니다. 학습 라벨은 폰 카메라가 자동으로 붙입니다.

## 시작하기

```bash
git clone https://github.com/pukyong-Grounding/2026-physical-ai-system.git
cd 2026-physical-ai-system
claude    # 실행 후 /grounding-setup
```

보드 없이 화면만 보려면 터미널 세 개에서 각각 실행합니다. (`hub/.venv`는 [hub/README.md](hub/README.md) 참고)

```bash
cd hub && .venv/bin/python main.py
cd hub && .venv/bin/python -m gsense.simulator
cd web && npm run dev    # http://localhost:3000
```

## 폴더

| 폴더 | 내용 |
|---|---|
| `firmware/` | ESP32 펌웨어 (허브, 센서) |
| `hub/` | 노트북 서버 |
| `ml/` | 자동 라벨링, 모델 학습 |
| `web/` | 대시보드 |
| `app/` | Wi-Fi 설정 웹, iPhone 앱 |
| `enclosure/`, `pcb/`, `bom/` | 케이스, 기판, 부품 |

## 문서

- [처음 보는 사람용 그림 설명](docs/start_here.html) (내려받아 브라우저로 열기)
- [전체 계획과 역할](docs/PLAYBOOK.md)
- [조립](docs/HARDWARE_GUIDE.md) / [펌웨어](docs/FIRMWARE_GUIDE.md) / [데이터 수집](docs/COLLECT.md)
- [낙상 판정](docs/FALL.md) / [모델 설계](docs/DL_MODEL_DESIGN.md) / [케어 서비스](docs/CARE.md)
