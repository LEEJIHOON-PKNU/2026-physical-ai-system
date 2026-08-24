# 프로토콜 자동 검증

`gsprov.js`(우리 웹 도구의 프로토콜 구현)가 **실제 허브 펌웨어와 바이트 단위로 호환**인지 확인하는 테스트.
`device_sim.py`가 Espressif **공식** protobuf 정의(pb2)와 `cryptography` 라이브러리로 허브 쪽을 그대로 연기하고,
Node가 `gsprov.js`로 전체 절차(버전 → Security1 핸드셰이크 → 스캔 → Wi-Fi 저장/적용 → 상태)를 밟는다.

핸드셰이크가 통과한다는 것 자체가 X25519·SHA256(PoP)·AES-CTR 스트림이 서로 맞다는 증명이다
(양쪽이 서로의 공개키를 암호화해 교환·검증하므로). 추가로 X25519는 RFC 7748 공개 시험 벡터로도 확인한다.

```bash
# Espressif 코드가 필요하다 (저장소엔 없음):
#   esp-idf 의 components/protocomm/python  +  network_provisioning 컴포넌트의 python/
PROTOCOMM_PY=<esp-idf>/components/protocomm/python \
NETPROV_PY=<network_provisioning>/python \
node app/web/test/run_test.mjs
```

15개 항목: RFC7748 벡터 2 · proto-ver · 핸드셰이크 · 스캔 5(한글 SSID, 음수 RSSI, 페이징, 중복 제거, 정렬)
· 저장/적용 · 상태 3(연결 중→연결됨+IP) · 재핸드셰이크 · 틀린 비밀번호 이유 파싱.
