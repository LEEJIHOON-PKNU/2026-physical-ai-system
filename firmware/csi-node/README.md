# csi-node 펌웨어 v0.6 (XIAO ESP32-C6) — 센서 + 허브 역할 내장

> **v0.6 (2026-08-22) — 공유기는 허브만.** `SENSOR_ONLY 1`로 구운 노드는 공유기 이름/비밀번호 없이 부팅해 채널 1~13을 돌며 허브의 HELLO를 찾고, 찾으면 그 채널에 고정돼 **ESP-NOW만으로** 동작한다(허브가 될 수 없음). 녹화 중 원본 CSI·레이더·호흡 패킷은 `'G','R'` 메시지로 허브에 보내고 허브가 노트북으로 UDP 전달한다. 허브 HELLO에 공유기 BSSID·시각이 실려 센서도 공유기 프레임 CSI를 받고 시계를 맞춘다. 센서 노드는 IP가 없으므로 **OTA 불가(USB로 업로드)**. `flash_node.sh`는 `--id 1`을 허브(우선순위 200, SSID 필요), 나머지를 센서 전용으로 굽는다.
>
> **v0.5 (2026-08-21)** — 호흡수·보행 케이던스(`dsp.h`), 온디바이스 활동 분류기(`edge_model.h` + `model_params.h`), 구역/인원 추정, 수면 추적, 경계 모드, 낙상 후 호흡 확인, 푸시 알림(ntfy/Telegram/웹훅, `notify.cpp`), Home Assistant MQTT 자동 검색. 빌드: `arduino-cli compile --fqbn esp32:esp32:XIAO_ESP32C6:PartitionScheme=no_ota --build-path build .` — `PartitionScheme=no_ota`는 크기 검사 한도(2 MB)만 바꾸고, 실제 파티션은 이 폴더의 `partitions.csv`(OTA 슬롯 2개 × 0x1E0000 = 1,966,080 B)가 쓰인다. **바이너리는 1,966,080 B 미만이어야 OTA가 유지된다** (v0.5: 1,336,722 B). 호스트 DSP 테스트: `c++ -std=c++17 -O2 -I. hosttest/dsp_test.cpp -o /tmp/dsp_test && /tmp/dsp_test`.

세 노드 모두 **같은 펌웨어**를 올린다. **허브(1번)만 공유기에 붙고**, 센서 노드는 공유기 없이 허브의 채널을 찾아 ESP-NOW로만 붙는다. (`SENSOR_ONLY 0`인 노드가 여럿이면 예전처럼 허브를 자동 선출한다.)

| 단계 | 무엇을 | 어떻게 확인 |
|---|---|---|
| 1 | 외장 안테나 선택 → 허브: 집 Wi-Fi(2.4 GHz) 접속 → NTP 시각 / 센서 전용: 공유기 없이 채널 탐색 | 허브 `[wifi] ip=…` / 센서 `[net] hub node 1 found on ch 6` |
| 2 | 레이더 초기화 (엔지니어링 모드, BT 끔) | `[radar] ok (engineering mode) fw=V…` |
| 3 | 50 Hz ESP-NOW 사운딩 (HE20 시도 → HT20 폴백) + 1 Hz HELLO | `[probe] 50 Hz, phy HE20` |
| 4 | 이웃/공유기 프레임의 CSI → **노드 안에서 특징(모션·임펄스) 계산** | 텔레메트리 `links`, `motion` |
| 5 | 6초 듣고 허브 선출. 센서는 0.5 s마다 특징을 허브에, 허브는 1 s마다 상태 방송 | `[net] I am the hub` / `[net] demoted: node 2 is hub` |
| 6 | 허브: `http://groundingsense.local/` JSON API + 페이지, mDNS, 이벤트·타임라인 | 폰 브라우저로 접속 |
| 7 | 녹화 명령이 오면 원본 CSI를 랩 스테이션(노트북)으로 UDP 스트리밍 | 랩 스테이션 대시보드 링크 표 |

## 빌드 & 업로드

```bash
cp secrets.h.example secrets.h      # SSID/PASS, DEVICE_NAME(node-a/b/c), NODE_ID(1/2/3). 나머진 기본값이면 됨
arduino-cli compile --fqbn esp32:esp32:XIAO_ESP32C6:PartitionScheme=no_ota --build-property upload.maximum_size=1966080 .
arduino-cli upload  --fqbn esp32:esp32:XIAO_ESP32C6 -p /dev/cu.usbmodem* .
arduino-cli monitor -p /dev/cu.usbmodem* -c baudrate=115200
```
- 코어 `esp32:esp32` 3.3.x. 라이브러리: PubSubClient, ArduinoJson 7 (설치됨).
- 폴더의 `partitions.csv`(앱 1.9 MB ×2, OTA 유지)가 자동 적용된다. `upload.maximum_size`는 표시용.
- 현재 크기 1.17 MB. 업로드가 안 되면 BOOT 버튼 누른 채 USB 연결.

## secrets.h 값

| 값 | 기본 | 의미 |
|---|---|---|
| `SECRET_SSID/PASS` | — | **가정용 공유기** 2.4 GHz. 허브(+알림 유닛)만 필요. 센서 전용 노드는 비워도 된다 |
| `SENSOR_ONLY` | 0 | 1 = 공유기에 안 붙고 허브를 ESP-NOW로 따라감(허브 불가, OTA 불가). 노드 2·3에 1 |
| `DEVICE_NAME`, `NODE_ID` | node-a, 1 | 노드마다 다르게 |
| `HUB_PRIORITY` | 0 | 클수록 허브 우선. 허브 노드(1번)에 200. 센서 전용 노드는 무시됨 |
| `LAB_IP`, `LAB_UDP_PORT` | "", 5005 | 랩 스테이션(노트북). 비워도 됨 — 허브 페이지/MQTT로 나중에 지정 가능 |
| `MQTT_HOST` | "" | 비우면 MQTT 끔(집). 팀 브로커를 쓰면 IP |

## 허브 API (허브 노드가 직접 서비스, 랩 스테이션과 같은 JSON 모양)

`GET /api/health` `/api/state` `/api/nodes` `/api/links` `/api/events?limit=` `/api/timeline?minutes=&step_s=` `/api/thresholds` ·
`POST /api/thresholds {name,value}` `/api/calibrate` `/api/record/start {lab:"ip:5005"}` `/api/record/stop` `/api/events/{id}/ack` `/api/nodes/{id|all}/cmd {probe_hz|led|buzzer|reboot|record|lab}` · `GET /` 페이지.

## ESP-NOW 메시지 (`protocol.h`)

| 매직 | 주기 | 내용 |
|---|---|---|
| `GP` probe | 50 Hz 브로드캐스트 | 사운딩 (CSI 원천) |
| `GH` hello | 1 Hz 브로드캐스트 | id, 역할, 우선순위, IP, 레이더 요약, 배터리, (v0.6) 공유기 BSSID·시각, 센서 전용 플래그 |
| `GR` raw | 녹화 중 센서→허브 유니캐스트 | 노트북용 데이터그램 1개(헤더+CSI/레이더/호흡). 허브가 UDP로 전달 |
| `GF` feat | 2 Hz 센서→허브 | 링크 특징 ≤6개 + 레이더 전체(게이트 18개) |
| `GC` cmd | 허브→노드 | probe_hz, lab 주소, 녹화 on/off, LED, 부저, 재부팅 |
| `GT` state | 1 Hz 허브 브로드캐스트 | 상태·모션·링크 수·허브 IP·시각 (알림 유닛이 수신) |

## MQTT (선택)

`grounding/<name>/status|radar|telemetry|cmd|led/*` (팀 규약 그대로) + 허브가 `grounding/hub/state`, `grounding/hub/event`. 랩 스테이션은 `grounding/lab/addr`(retained)와 `grounding/lab/cmd` `{"record":true}`로 녹화를 켠다.

## 선택 기능

노드 센서는 **Wi-Fi CSI + LD2410C 레이더 두 가지뿐**이다. 배터리 전압 표시가 필요하면 `config.h`의 `PIN_BAT_SENSE 0`만 쓰면 된다 (결선은 `docs/WIRING.md`).

## 문제 해결

| 증상 | 조치 |
|---|---|
| `peers 0` | 허브가 꺼져 있거나 다른 채널. 센서는 허브 HELLO를 들을 때까지 1.3 s마다 채널을 바꾼다(최대 ~17 s). 허브끼리는 같은 SSID의 같은 AP에 |
| 센서 `hub lost, hunting channels` | 허브가 15 s 동안 안 들림 → 허브 전원·거리 확인. 공유기가 채널을 바꾸면 허브가 따라가고 센서는 자동 재탐색 |
| 허브가 둘 | 부팅 경합, 10초 후 정리됨. 지속되면 한 노드에 HUB_PRIORITY 10 |
| `groundingsense.local` 안 열림 | 시리얼/알림 유닛의 IP로 접속, 공유기 AP 격리 끄기 |
| `phy HT20` | HE20 거부됨. 정상 동작(64톤) |
| `radar NOT responding` | D6↔D7 바꿈, 또는 VSYS 전압 부족 → USB |
