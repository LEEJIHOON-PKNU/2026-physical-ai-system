# 무설정 메시 & 온디바이스 엣지 추론 펌웨어 v0.7 (`firmware/csi-node/`)

Seeed XIAO ESP32-C6 마이크로컨트롤러 4대를 **전원만 꽂으면 스스로 망을 구성하는 Wi-Fi 6 CSI(242개 부반송파) + 24 GHz 레이더 센서 네트워크**로 동작시키는 통합 펌웨어(`hub.bin` 1대 + `sensor.bin` 다수)입니다.

![구조](../../docs/figures/firmware_topology.png)

---

## 무엇을 담당하며 어떤 기술적 문제를 해결했나요?

1. **Wi-Fi 4(64개)를 넘어선 Wi-Fi 6 HE20 242-부반송파 고해상도 사운딩**: 기존 ESP32 CSI 프로젝트들이 주로 쓰는 HT20(64개 부반송파, 단일 링크) 대신 ESP32-C6의 **Wi-Fi 6 `HE20` 242개 부반송파**를 초당 50회(`50 Hz`) 교환해 4대 노드 간 **12개 방향성 전파 링크**를 동시에 감시합니다.
2. **펌웨어 하드코딩을 완전히 없앤 완전 무설정(Zero-Config) 구조**:
   - **센서 노드(`sensor.bin`)**: 모든 센서에 100% 동일한 바이너리 하나만 넣습니다. 켜지면 전 채널을 순회해 허브를 찾고, 허브가 MAC 주소 기준으로 고유 번호(`2, 3, 4…`)를 자동 부여해 양쪽 NVS에 영구 저장합니다.
   - **허브 노드(`hub.bin`)**: Wi-Fi 자격증명이 없으면 암호화된 **BLE 프로비저닝(`PROV_GroundingSense`, Security1)**과 캡티브 포털을 자동으로 엽니다. 집 공유기가 도중에 끊어져도 채널 1로 고정해 로컬 낙상 감지를 멈추지 않으면서 30초마다 재접속을 시도합니다.
3. **30초 빈 방 자동 보정 & 비콘 기반 서버 자동 발견**: 모든 레이더가 30초 동안 무인 상태를 확인하면 그 방의 전파 반사 기준선을 스스로 보정해 NVS에 저장합니다. 또한 연구용 노트북 서버([`hub/`](../../hub/README.md))가 켜지면 `UDP 5006` 비콘을 감지해 IP 입력 없이 즉시 스트리밍과 1초 주기 요약 패킷(`gp_snapshot_t`, `142 B`) 전송을 시작합니다.
4. **서버 없이 보드 안에서 끝나는 온디바이스 DSP & 결정트리 추론**: 각 노드가 원시 CSI 폭주 대신 특징값과 호흡수·보행 케이던스(`dsp.h`), 온디바이스 결정트리 활동 분류(`edge_model.h`, `model_params.h`)를 직접 계산합니다. 허브는 이를 레이더 정지 에너지와 융합해 **다단계 낙상 판정 및 낙상 후 45초 호흡 생존 확인**, 원격 케어 서버 업로드·푸시 알림(`notify.cpp`), Home Assistant MQTT 연동까지 `1.9 MB` OTA 파티션 안에서 단독 수행합니다.

---

## 컴파일 규격 및 `secrets.h` 운영 원칙

- **빌드 환경**: Arduino 코어 `esp32:esp32` 3.3.x, 외부 라이브러리 `PubSubClient` · `ArduinoJson 7`. 단일 소스에서 컴파일 플래그 `-DGS_ROLE=1|2`(`config.h`, USB-CDC 유지를 위해 `compiler.cpp.extra_flags`로 주입)만으로 허브(`build-hub/`)와 센서(`build-sensor/`)를 분리 생성합니다.
- **OTA 파티션 용량 계약**: `partitions.csv`(OTA 앱 슬롯 `1.9 MB × 2`)가 적용되므로 바이너리 크기는 반드시 **`1,966,080 B` 미만**을 유지해야 합니다 (v0.7 실측: `hub.bin` `1,797,392 B`, `sensor.bin` `1,062,864 B`).
- **`secrets.h` 무비밀번호 원칙 (허브 전용, 센서 미포함)**: 선택 연동 항목(`MQTT_HOST`, `OTA_PASSWORD`, `NTFY_TOPIC`, `TELEGRAM_*`, `WEBHOOK_URL`, `LAB_IP`)만 기록합니다. `SECRET_SSID/PASS`는 항상 빈 문자열로 빌드하며, BLE 웹 도구로 입력한 NVS `wifi` 영역이 우선 적용되어 펌웨어를 재플래싱해도 공유기 설정이 그대로 유지됩니다.
- **USB-CDC 업로드 팁**: XIAO ESP32-C6 특성상 로그 확인에는 `arduino-cli monitor` 대신 `pyserial`(DTR/RTS 제어)을 권장하며, 포트가 잡히지 않을 때는 **BOOT 버튼을 누른 채 USB-C 케이블을 연결**합니다.

---

<details>
<summary><b>부팅 단계별 자동 연결 및 시리얼 로그 보기 (클릭)</b></summary>

| 단계 | 허브 (`hub.bin`) | 센서 (`sensor.bin`) |
|---|---|---|
| 1 | 최초 `[wifi] no credentials -> phone setup` + `[prov] … PROV_GroundingSense …` (BLE 대기) / 개통 후 `[wifi] ip=…` | `[wifi] sensor (no router) … hunting the hub's channel` |
| 2 | `[radar] ok (engineering mode) fw=V…` | 동일 |
| 3 | `[net] I am the hub (fixed role)` · `[probe] 50 Hz, phy HE20` | `[net] hub node 1 found on ch N` → `[id] hub assigned node 2 (saved) -- sounding at 50 Hz` |
| 4 | `[id] -> MAC: be node 2` → `[id] node 2 confirmed` | 30초마다 `[net] id=2 ch=N locked=1 hub_age=0s …` |
| 5 | `[web] hub API on http://…/` (Wi-Fi 연결 후) | 웹 서버·IP 없음 (완전 로컬 ESP-NOW 동작) |
| 6 | `[lab] server found by beacon 192.168.x.y:5005 -> streaming` | 허브로부터 10초마다 서버 주소·전송 명령 수신 후 원본 CSI를 허브로 중계 |
| 7 | `[fusion] auto calibration: baseline … -> on … / off …` (빈 방 30초) | 없음 |

</details>

<details>
<summary><b>무선 패킷 규격(protocol.h) 및 허브 내장 HTTP API 보기 (클릭)</b></summary>

### 무선 프레임 구조 (`protocol.h`)

| 경로 | 매직 / 타입 | 주기 | 역할 및 페이로드 |
|---|---|---|---|
| 모두 → 모두 | `GP` (probe) | 50 Hz | Wi-Fi 6 HE20 CSI 사운딩 패킷 (센서는 번호 배정 완료 후 송신 시작) |
| 모두 → 모두 | `GH` (hello) | 1 Hz | `id`(`0`=미배정), 역할, IP, 레이더 요약, 배터리, 공유기 BSSID·시각, 센서 상태 플래그 |
| 센서 → 허브 | `GF` / `GV` / `GR` | 2 Hz / 0.4 Hz / 녹화 중 | 링크 특징+레이더(`GF`) / 호흡·케이던스(`GV`) / 랩 서버용 원본 CSI 데이터그램 중계(`GR`) |
| 허브 → 센서 | `GC` (cmd) | 이벤트 시 | **`CMD_SET_ID`(유니캐스트 번호 배정)**, 서버 주소, 스트리밍 on/off, LED, 재부팅 명령 |
| 허브 → 모두 | `GT` / `GX` | 1 Hz | 방 융합 판정 상태 브로드캐스트 (노드 LED 미러링 및 외장 알림 유닛 연동) |
| 허브 → 서버 (UDP) | 헤더 type 5 | 1 Hz | **`gp_snapshot_t` (142 B)**: 방 융합 상태 + 전 노드 `{id, online, 레이더, 모션, 호흡, 배터리}` |
| 서버 → 허브 (UDP 5006) | `"GSLAB"` + port | 2초 | 랩 서버 발견 비콘 (허브가 송신자 `IP:port`를 자동 등록 후 스트리밍 개시) |

### 허브 내장 HTTP API (랩 스테이션과 동일 JSON 스키마)

- **조회 (`GET`)**: `/`, `/api/health`, `/api/state`(+`calibration`, `n_links_moving`, `wifi`), `/api/nodes`(피어 `mac`), `/api/ids`(MAC→번호 매핑), `/api/links`, `/api/events?limit=`, `/api/timeline`, `/api/thresholds`, `/api/vitals`, `/api/sleep`, `/api/summary`, `/api/zones`, `/api/config`
- **제어 (`POST`)**: `/api/ids/reset`(번호표 초기화 후 수신 순 재배정), `/api/lab {addr}`, `/api/record/start {lab}`, `/api/record/stop`, `/api/calibrate`(수동 보정), `/api/thresholds`, `/api/zones {node_id,name}`, `/api/arm`, `/api/sleep_mode`, `/api/events/{id}/ack`, `/api/nodes/{id|all}/cmd {probe_hz|led|buzzer|reboot|record|lab}`

</details>

<details>
<summary><b>현장 문제 해결 (Troubleshooting) 보기 (클릭)</b></summary>

| 증상 | 원인 및 조치 |
|---|---|
| 센서 `hub lost, hunting channels` 반복 | 허브 전원·거리 확인. 허브가 공유기 재접속 중일 때는 수 초간 끊길 수 있으며 15초 내 자동 복구됨 |
| 센서 LED가 1초 켜짐 / 1초 꺼짐 반복 | 아직 번호를 배정받지 못한 상태(허브 미수신). 허브 전원을 먼저 켜기 |
| 허브 화면에 같은 보드가 두 번호로 표시됨 | `POST /api/ids/reset` 호출 후 센서 재부팅 (수신 순서대로 2·3·4 재배정) |
| `[setup] … GroundingSense-Setup` 지속 | [블루투스 웹 설정 도구](../../app/web/README.md) 또는 스마트폰 Wi-Fi로 `GroundingSense-Setup`에 접속해 **2.4 GHz** Wi-Fi 입력 (iPhone 핫스팟은 '호환성 최대화' 필수) |
| 노트북 서버에 데이터가 안 들어옴 | 노트북과 허브가 **동일한 Wi-Fi 서브넷**에 있는지 확인(UDP 비콘은 서브넷 내부 도달). 대역이 다르면 허브 웹 화면에서 서버 주소 직접 입력 |
| `radar NOT responding` | 레이더 UART 배선(`D6`↔`D7`) 교차 확인 또는 전원 부족(USB 전원 연결 확인) |
| 빈 방인데 계속 '재실'로 판정됨 | 레이더 정면의 흔들리는 물체(커튼·선풍기) 제거 후 30초간 방 비우기(자동 보정) 또는 `POST /api/calibrate` 호출 |

</details>

<details>
<summary><b>펌웨어 빌드 · 보드 플래싱 · DSP 단위 테스트 명령어 보기 (클릭)</b></summary>

```bash
# 1) 허브·센서 전체 빌드 -> firmware/out/hub.bin, sensor.bin (+ 0x0 일괄 플래시용 *_merged.bin)
firmware/build.sh all

# 2) 보드 업로드 (Wi-Fi 비밀번호를 코드에 굽지 않음)
firmware/build.sh sensor --upload /dev/cu.usbmodemXXXX
firmware/build.sh hub    --upload /dev/cu.usbmodemYYYY

# 3) 팀원용 원클릭 플래시 스크립트
bash .claude/skills/grounding-setup/scripts/flash_node.sh --role hub|sensor --port /dev/cu.usbmodemXXXX

# 4) 호스트 C++17 DSP 단위 테스트 실행
c++ -std=c++17 -O2 -I. hosttest/dsp_test.cpp -o /tmp/dsp_test && /tmp/dsp_test
```

</details>
