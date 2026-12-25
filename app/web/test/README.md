# BLE 프로비저닝 암호화 프로토콜 교차 검증 (`app/web/test/`)

무설치 웹 설정 도구의 순수 JavaScript 암호화·프로토콜 엔진([`gsprov.js`](../gsprov.js))이 실제 XIAO ESP32-C6 허브 펌웨어(Espressif `protocomm` Security1)와 **바이트 단위로 100% 호환되는지 보증하는 자동 검증 모듈**입니다.

---

## 왜 교차 언어 자동 검증을 구축했나요?

브라우저에서 외부 암호화 라이브러리 없이 `X25519` 키 교환, `SHA-256` 소유 증명(PoP), `AES-CTR` 스트림 암호화, Protocol Buffers 직렬화를 직접 구현하면 단 1바이트의 엔디언이나 패딩 오차만 있어도 실제 보드와 연결이 끊어집니다.

매번 실물 보드에 펌웨어를 플래싱하며 디버깅하는 대신, **Espressif 공식 `esp-idf` Python 프로토콜 스택이 가상 허브(`device_sim.py`) 역할을 맡고 Node.js가 브라우저 측 `gsprov.js`를 구동**하여 핸드셰이크부터 한글 Wi-Fi 스캔·연결 오류 파싱까지 전 과정을 자동 검증하도록 설계했습니다.

## 핵심 검증 범위 (15개 항목 전수 통과)

- **표준 암호화 무결성**: RFC 7748 표준 테스트 벡터(2건) 검증 및 양방향 공개키 암호화 교환·검증(Security1 핸드셰이크) 통과로 `X25519` · `SHA256(PoP)` · `AES-CTR` 키 스트림 호환성 입증.
- **실전 Wi-Fi 스캔 엣지 케이스**: 한글(UTF-8) SSID 디코딩, 음수 RSSI 부호 처리, 다수 AP 분할 페이징 수신, 중복 SSID 제거, 신호 강도순 정렬 등 5개 시나리오 검증.
- **상태 전이 및 예외 복구**: `proto-ver` 확인, 자격증명 저장·적용, 연결 상태 폴링 3단계(`연결 중` → `연결됨 + IP 할당`), 세션 재핸드셰이크, 비밀번호 불일치 사유 파싱 검증.

---

<details>
<summary><b>프로토콜 검증 테스트 실행 방법 보기 (클릭)</b></summary>

로컬 환경에 `esp-idf`의 `protocomm` 및 `network_provisioning` Python 모듈이 설치되어 있을 때 아래 명령으로 15개 항목을 즉시 재검증할 수 있습니다.

```bash
PROTOCOMM_PY=<esp-idf>/components/protocomm/python \
NETPROV_PY=<network_provisioning>/python \
node app/web/test/run_test.mjs
```

</details>
