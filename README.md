# GroundingSense

몸에 아무것도 붙이지 않고 Wi-Fi 신호(CSI)와 24 GHz 레이더로 낙상·호흡·활동을 감지하는 비접촉 케어 시스템입니다.  
*(2026 피지컬 AI 시스템 개발 프로젝트 · 국립부경대학교 Team Grounding)*

## 빠른 시작

```bash
# 1) 저장소 클론 및 통합 안내 스킬 실행
git clone https://github.com/LEEJIHOON-PKNU/2026-physical-ai-system.git
cd 2026-physical-ai-system
claude    # 실행 후 /grounding-setup 입력
```

보드 없이 대시보드 화면만 바로 시험하려면 터미널 3개에서 각각 실행합니다. (`hub/.venv` 생성은 [hub/README.md](hub/README.md) 참고)

```bash
cd hub && .venv/bin/python main.py
cd hub && .venv/bin/python -m gsense.simulator
cd web && npm run dev    # http://localhost:3000
```

## 시스템 구성

```text
[센서 3대] --ESP-NOW--> [허브 1대] --Wi-Fi/UDP--> [노트북 서버 / 케어 웹] --> 화면·경보
```

- **센서 노드**: 설정 없이 전원만 켜면 허브가 번호(2·3·4…)를 자동 배정합니다.
- **허브 노드**: [웹 설정 페이지](https://leejihoon-pknu.github.io/groundingsense-setup/)에서 블루투스(BLE)로 Wi-Fi만 연결합니다.
- **서버·학습**: 데이터를 저장·판정하며, 학습용 정답 라벨은 스마트폰 카메라 포즈 인식으로 자동 생성합니다.

## 폴더 안내

| 폴더 | 설명 |
|---|---|
| [`firmware/csi-node/`](firmware/csi-node/README.md) | XIAO ESP32-C6 펌웨어 (`hub.bin`, `sensor.bin`) |
| [`hub/`](hub/README.md) | 노트북 수집·추론 서버 (랩 스테이션) |
| [`ml/`](ml/README.md) | 카메라 자동 라벨링 및 활동·낙상 모델 학습 |
| [`web/`](web/README.md) | 보호자용 케어 웹 & 장비 대시보드 (Next.js 16) |
| [`app/web/`](app/web/README.md) · [`app/ios/`](app/ios/README.md) | BLE Wi-Fi 웹 설정 도구 · iPhone 앱 (SwiftUI) |
| [`enclosure/`](enclosure/README.md) · [`pcb/`](pcb/README.md) · [`bom/`](bom/BOM.md) | 3D 출력 케이스([출력 파일](enclosure/print/README.md)) · 전원 기판([v4.0 PCBA](pcb/v4/README.md)) · 부품 목록 |

## 문서

- [처음 보는 사람용 그림 설명](docs/start_here.html) (내려받아 브라우저로 열기)
- [전체 계획과 역할](docs/PLAYBOOK.md)
- [조립 가이드](docs/HARDWARE_GUIDE.md) · [펌웨어 가이드](docs/FIRMWARE_GUIDE.md) · [데이터 수집](docs/COLLECT.md)
- [낙상 판정](docs/FALL.md) · [모델 설계](docs/DL_MODEL_DESIGN.md) · [케어 서비스](docs/CARE.md)
