# BLE 프로비저닝 프로토콜 자동 검증 (`app/web/test/`)

웹 설정 도구의 프로토콜 구현체(`gsprov.js`)가 실제 허브 펌웨어(Espressif Security1)와 바이트 단위로 호환되는지 확인하는 테스트(15개 항목)입니다.

## 실행

```bash
# 로컬에 esp-idf의 protocomm 및 network_provisioning Python 모듈 필요 (저장소 미포함)
PROTOCOMM_PY=<esp-idf>/components/protocomm/python \
NETPROV_PY=<network_provisioning>/python \
node app/web/test/run_test.mjs
```

## 검증 내용

- **동작 방식**: `device_sim.py`가 Espressif 공식 protobuf 정의(`pb2`)와 `cryptography` 라이브러리로 허브 역할을 에뮬레이션하고, Node.js가 `gsprov.js`로 전체 절차를 수행합니다.
- **암호화 무결성**: 양쪽이 공개키를 암호화해 교환·검증하는 Security1 핸드셰이크 통과로 `X25519` · `SHA256(PoP)` · `AES-CTR` 스트림 호환성을 입증하며, RFC 7748 표준 벡터 시험을 함께 수행합니다.
- **15개 테스트 항목**: RFC 7748 벡터(2) · `proto-ver` · 핸드셰이크 · Wi-Fi 스캔(5: 한글 SSID, 음수 RSSI, 페이징, 중복 제거, 정렬) · 설정 저장/적용 · 연결 상태(3: 연결 중 → 연결됨+IP) · 재핸드셰이크 · 비밀번호 오류 사유 파싱.
