# (보류) CSI-NODE-PWR v3.0 — 차기 리비전 설계

2026-08-20 밤에 만든 **통합 보드(160 × 30 mm)** 설계. 이번 주에는 시간상 **구매한 v2.2 기판 + 만능기판 레이더 어댑터**로 가기로 해서 보류한다.

- 포함: LD2410C-P 직결(J3), MT3608 5.1 V 승압, TP4056 0.58 A 충전(XIAO USB-C 급전), 배터리 분압, EXP 헤더(PIR/부저/I2C), 3색 LED
- 상태: DRC 통과, JLCPCB 거버(`out/`), EAGLE 파일, LCSC 부품번호 검증(JLCPCB 라이브러리 API)
- 생성: `design_v3.py`(단일 소스) + `autoroute.py`(자작 격자 라우터) → `routes_v3.py`
- 다시 쓰려면: `cp design_v3.py ../design.py && cp autoroute.py routes_v3.py ../ && cd .. && python3 autoroute.py && python3 build.py`
- 케이스 짝: `enclosure/fusion/` 의 v3.0 스크립트 백업(`*.v30.bak`)
