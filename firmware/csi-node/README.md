# CSI 노드 펌웨어 v0.7 (`firmware/csi-node/`)

Seeed XIAO ESP32-C6 기반 **무설정(Zero-Config) 허브 1대(`hub.bin`) + 센서 다수(`sensor.bin`)** 통합 펌웨어입니다.

## 빌드 및 플래싱

```bash
# 1) 전체 빌드 -> firmware/out/hub.bin, sensor.bin (+ 0x0 주소 일괄 플래시용 *_merged.bin)
firmware/build.sh all

# 2) 보드 업로드 (허브·센서 모두 Wi-Fi 비밀번호를 코드에 굽지 않음)
firmware/build.sh sensor --upload /dev/cu.usbmodemXXXX
firmware/build.sh hub    --upload /dev/cu.usbmodemYYYY

# 3) 팀원용 원클릭 플래시 스크립트
bash .claude/skills/grounding-setup/scripts/flash_node.sh --role hub|sensor --port /dev/cu.usbmodemXXXX

# 4) 호스트 DSP 단위 테스트
c++ -std=c++17 -O2 -I. hosttest/dsp_test.cpp -o /tmp/dsp_test && /tmp/dsp_test
```

![구조](../../docs/figures/firmware_topology.png)

## 핵심 동작 요약

- **센서 완전 무설정**: 모든 센서에 동일한 `sensor.bin`만 구워 켜면 허브 채널을 자동 탐색하고, 허브가 번호(`2, 3, 4…`)를 부여해 양쪽 NVS에 저장합니다.
- **허브 BLE Wi-Fi 설정**: 공유기 정보가 없거나 틀리면 허브가 **BLE 프로비저닝**(`PROV_GroundingSense`, PoP `grounding`, `hub_prov.cpp`)과 **캡티브 포털**(`GroundingSense-Setup`, `hub_setup.cpp`)을 엽니다. 공유기가 끊겨도 채널 1에 고정되어 로컬 감지를 유지하며 30초마다 재접속을 시도합니다.
- **서버 비콘 자동 발견 & 요약 패킷**: 노트북 서버(`hub/start_lab.sh`)의 `UDP 5006` 비콘을 수신해 IP 입력 없이 스트리밍을 시작하며, 1초마다 전체 노드 요약 패킷(`gp_snapshot_t`, `142 B`)을 전송합니다.
- **자동 보정 및 온디바이스 추론**: 모든 레이더가 30초간 무인 상태면 빈 방 CSI 기준선을 자동 보정(NVS 저장)하며, 호흡수·보행 케이던스(`dsp.h`), 활동 분류(`edge_model.h`), 구역/인원·수면·경계·낙상 후 호흡 확인·알림(`notify.cpp`)·Home Assistant MQTT를 수행합니다.

## 빌드 환경 및 `secrets.h` 규칙

- **컴파일 환경**: Arduino 코어 `esp32:esp32` 3.3.x, 라이브러리 `PubSubClient` · `ArduinoJson 7`. 역할은 `-DGS_ROLE=1|2`(`config.h`, `compiler.cpp.extra_flags`로 전달해 USB-CDC 유지, 빌드 폴더 `build-hub/`·`build-sensor/`).
- **파티션 용량 한계**: `partitions.csv`(OTA 앱 슬롯 `1.9 MB × 2`) 자동 적용, 바이너리는 **`1,966,080 B` 미만 필수** (v0.7 기준 `hub.bin` `1,797,392 B`, `sensor.bin` `1,062,864 B`).
- **`secrets.h` (허브 전용, 센서 미포함)**: 선택 항목(`MQTT_HOST`, `OTA_PASSWORD`, `NTFY_TOPIC`, `TELEGRAM_*`, `WEBHOOK_URL`, `LAB_IP`)만 적습니다. `SECRET_SSID/PASS`는 `flash_node.sh`가 항상 빈 문자열로 구우며, BLE로 입력한 NVS `wifi` 값이 우선 적용되어 재플래시 후에도 유지됩니다.
- **시리얼·업로드 팁**: XIAO C6 USB-CDC 특성상 `arduino-cli monitor` 대신 `pyserial`(DTR/RTS 리셋)로 로그를 읽습니다. 업로드가 안 될 때는 **BOOT 버튼을 누른 채 USB를 연결**하세요.

<details>
<summary><b>부팅 순서 및 정상 시리얼 로그 보기 (클릭)</b></summary>

| 단계 | 허브 (`hub.bin`) | 센서 (`sensor.bin`) |
|---|---|---|
| 1 | 최초 `[wifi] no credentials -> phone setup` + `[prov] … PROV_GroundingSense …` (BLE 대기) / 설정 후 `[wifi] ip=…` | `[wifi] sensor (no router) … hunting the hub's channel` |
| 2 | `[radar] ok (engineering mode) fw=V…` | 동일 |
| 3 | `[net] I am the hub (fixed role)` · `[probe] 50 Hz, phy HE20` | `[net] hub node 1 found on ch N` → `[id] hub assigned node 2 (saved) -- sounding at 50 Hz` |
| 4 | `[id] -> MAC: be node 2` → `[id] node 2 confirmed` | 30초마다 `[net] id=2 ch=N locked=1 hub_age=0s …` |
| 5 | `[web] hub API on http://…/` (Wi-Fi 연결 후) | 웹 서버·IP 없음 |
| 6 | `[lab] server found by beacon 192.168.x.y:5005 -> streaming` | 허브로부터 10초마다 서버 주소·전송 명령 수신 후 원본 CSI를 허브로 중계 |
| 7 | `[fusion] auto calibration: baseline … -> on … / off …` (빈 방 30초) | 없음 |

</details>

<details>
<summary><b>무선 프로토콜(protocol.h) 및 허브 HTTP API 목록 보기 (클릭)</b></summary>

### 무선 메시지 (`protocol.h`)

| 경로 | 매직 / 타입 | 주기 | 내용 |
|---|---|---|---|
| 모두 → 모두 | `GP` (probe) | 50 Hz | CSI 사운딩 패킷 (센서는 번호 배정 완료 후 송신 시작) |
| 모두 → 모두 | `GH` (hello) | 1 Hz | `id`(`0`=미배정), 역할, IP, 레이더 요약, 배터리, 공유기 BSSID·시각, 센서 플래그 |
| 센서 → 허브 | `GF` / `GV` / `GR` | 2 Hz / 0.4 Hz / 스트리밍 중 | 링크 특징+레이더(`GF`) / 호흡·케이던스(`GV`) / 서버용 원본 데이터그램 중계(`GR`) |
| 허브 → 센서 | `GC` (cmd) | 이벤트 시 | **`CMD_SET_ID`(유니캐스트 번호 배정)**, 서버 주소, 스트리밍 on/off, LED, 재부팅 등 |
| 허브 → 모두 | `GT` / `GX` | 1 Hz | 방 융합 상태 공유 (LED 미러, 알림 유닛용) |
| 허브 → 서버 (UDP) | 헤더 type 5 | 1 Hz | **`gp_snapshot_t` (142 B)**: 융합 상태 + 노드별 `{id, online, 레이더, 모션, 호흡, 배터리}` |
| 서버 → 허브 (UDP 5006) | `"GSLAB"` + port | 2초 | 서버 발견 비콘 (허브가 송신자 `IP:port`를 서버 주소로 자동 등록 후 전송 시작) |

### 허브 내장 HTTP API (랩 스테이션과 동일 JSON 스키마)

- **조회 (`GET`)**: `/`, `/api/health`, `/api/state`(+`calibration`, `n_links_moving`, `wifi`), `/api/nodes`(피어 `mac`), `/api/ids`(MAC→번호 매핑), `/api/links`, `/api/events?limit=`, `/api/timeline`, `/api/thresholds`, `/api/vitals`, `/api/sleep`, `/api/summary`, `/api/zones`, `/api/config`
- **제어 (`POST`)**: `/api/ids/reset`(번호표 초기화 후 수신 순 재배정), `/api/lab {addr}`, `/api/record/start {lab}`, `/api/record/stop`, `/api/calibrate`(수동 보정), `/api/thresholds`, `/api/zones {node_id,name}`, `/api/arm`, `/api/sleep_mode`, `/api/events/{id}/ack`, `/api/nodes/{id|all}/cmd {probe_hz|led|buzzer|reboot|record|lab}`

</details>

<details>
<summary><b>문제 해결 (Troubleshooting) 보기 (클릭)</b></summary>

| 증상 | 원인 및 조치 |
|---|---|
| 센서 `hub lost, hunting channels` 반복 | 허브 전원·거리 확인. 허브가 공유기 재접속 중일 때는 수 초간 끊길 수 있으며 15초 내 자동 복구됨 |
| 센서 LED가 1초 켜짐 / 1초 꺼짐 반복 | 아직 번호를 배정받지 못한 상태(허브 미수신). 허브 전원을 먼저 켜기 |
| 허브 화면에 같은 보드가 두 번호로 표시됨 | `POST /api/ids/reset` 호출 후 센서 재부팅 (수신 순서대로 2·3·4 재배정) |
| `[setup] … GroundingSense-Setup` 지속 | BLE 웹 설정 도구 또는 스마트폰 Wi-Fi로 `GroundingSense-Setup`에 접속해 **2.4 GHz** Wi-Fi 입력 (iPhone 핫스팟은 '호환성 최대화' 필수) |
| 노트북 서버에 데이터가 안 들어옴 | 노트북과 허브가 **동일한 Wi-Fi 네트워크**에 있는지 확인(UDP 비콘은 서브넷 내부만 도달). 대역이 다르면 허브 웹 화면에서 서버 주소 직접 입력 |
| `radar NOT responding` | 레이더 UART 배선(`D6`↔`D7`) 교차 확인 또는 전원 부족(USB 전원 연결 확인) |
| 빈 방인데 계속 '재실'로 판정됨 | 레이더 정면의 움직이는 물체(커튼·선풍기) 제거 후 30초간 방 비우기(자동 보정) 또는 `POST /api/calibrate` 호출 |

</details>
