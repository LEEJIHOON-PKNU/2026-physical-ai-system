# csi-node 펌웨어 v0.7 (XIAO ESP32-C6, 허브 1대 + 센서 3대)

> **v0.7 부터 프로그램은 두 가지, 설정은 0.** 소스는 이 폴더 하나지만 `firmware/build.sh`가 **`hub.bin`**(1대)과 **`sensor.bin`**(나머지 전부, 바이트 단위로 같은 파일)을 만든다.
> 센서는 Wi-Fi 비밀번호도 번호도 넣지 않는다. 켜면 허브 채널을 찾고 **허브가 번호(2·3·4…)를 배정**해 양쪽 NVS에 저장한다. 허브는 서버(노트북 `hub/start_lab.sh`)가 2초마다 보내는 **비콘**으로 주소를 알아내 바로 전송을 시작하고, 1초마다 **요약 패킷(142 B, 모든 노드의 값)**을 보낸다. **빈 방 기준선은 자동**(모든 레이더가 30초 동안 "아무도 없음" → 그동안의 CSI가 기준선, NVS 저장). 공유기가 없거나 틀리면 허브가 **블루투스 프로비저닝**(`PROV_GroundingSense`, Espressif 프로토콜 → 폰 앱 "ESP BLE Provisioning" 또는 ESPProvision SDK를 넣은 우리 앱, `hub_prov.cpp`)과 **`GroundingSense-Setup`** Wi-Fi 설정 화면(캡티브 포털, `hub_setup.cpp`)을 함께 연다. 폰에서 Wi-Fi 목록 고르고 비밀번호만 넣으면 된다. 공유기가 끊겨도 감지는 계속된다(허브는 채널 1에 고정, 30초마다 짧게 재시도).
>
> v0.6: 허브만 공유기, 센서는 ESP-NOW 전용·채널 탐색·녹화 중계. v0.5: 호흡수·보행 케이던스(`dsp.h`), 온디바이스 활동 분류기(`edge_model.h`), 구역/인원, 수면, 경계, 낙상 후 호흡 확인, 푸시 알림(`notify.cpp`), HA MQTT.

![구조](../../docs/figures/firmware_topology.png)

## 빌드 & 업로드

```bash
firmware/build.sh all                 # -> firmware/out/hub.bin, sensor.bin (+ *_merged.bin: 주소 0x0에 한 번에 굽는 파일)
firmware/build.sh sensor --upload /dev/cu.usbmodemXXXX
firmware/build.sh hub    --upload /dev/cu.usbmodemYYYY    # 허브도 Wi-Fi 는 굽지 않는다 (켜지면 블루투스로 넣는다)
```
- 역할은 컴파일 플래그 `-DGS_ROLE=1|2`(`config.h`)로 정해진다. `compiler.cpp.extra_flags`로 넘기므로 ESP32 코어의 USB-CDC 플래그는 그대로다. 빌드 폴더는 `build-hub/`, `build-sensor/`.
- 코어 `esp32:esp32` 3.3.x. 라이브러리: PubSubClient, ArduinoJson 7. `partitions.csv`(앱 1.9 MB × 2, OTA 유지)가 자동 적용되고 **바이너리는 1,966,080 B 미만**이어야 한다 (v0.7: hub 1,797,392 B, BLE 포함 · sensor 1,062,864 B).
- 팀원용 한 줄: `bash .claude/skills/grounding-setup/scripts/flash_node.sh --role hub|sensor --port …` (허브도 센서도 아무 정보가 필요 없다. 허브 Wi-Fi 는 구운 뒤 블루투스로 넣는다).
- 시리얼 로그는 `arduino-cli monitor` 대신 pyserial로 DTR/RTS 리셋 후 읽는다(XIAO C6 USB-CDC). 업로드가 안 되면 BOOT 버튼 누른 채 USB 연결.
- 호스트 DSP 테스트: `c++ -std=c++17 -O2 -I. hosttest/dsp_test.cpp -o /tmp/dsp_test && /tmp/dsp_test`.

## 부팅 순서와 확인 로그

| 단계 | 허브 (`hub.bin`) | 센서 (`sensor.bin`) |
|---|---|---|
| 1 | 처음이면 `[wifi] no credentials -> phone setup` + `[prov] … PROV_GroundingSense …` (블루투스 대기 = 정상) / Wi-Fi 를 넣은 뒤엔 `[wifi] ip=…` (NVS에 블루투스로 넣은 값) | `[wifi] sensor (no router) … hunting the hub's channel` |
| 2 | `[radar] ok (engineering mode) fw=V…` | 같음 |
| 3 | `[net] I am the hub (fixed role)` · `[probe] 50 Hz, phy HE20` | `[net] hub node 1 found on ch N` → `[id] hub assigned node 2 (saved) -- sounding at 50 Hz` |
| 4 | `[id] -> MAC: be node 2` → `[id] node 2 confirmed` | 30초마다 `[net] id=2 ch=N locked=1 hub_age=0s …` |
| 5 | `[web] hub API on http://…/` (Wi-Fi 붙은 뒤) | (웹 없음, IP 없음) |
| 6 | `[lab] server found by beacon 192.168.x.y:5005 -> streaming` (노트북에서 `start_lab.sh`) | 허브가 10초마다 보내는 서버 주소·전송 명령을 받아 원본을 허브로 중계 |
| 7 | `[fusion] auto calibration: baseline … -> on … / off …` (빈 방 30초) | 없음 |

## secrets.h (허브 빌드만)

선택 항목만 담는다: `MQTT_HOST`, `OTA_PASSWORD`, `NTFY_TOPIC`, `TELEGRAM_*`, `WEBHOOK_URL`, `LAB_IP`(보통 비움, 비콘이 찾아 준다). **센서 빌드는 이 파일을 include하지 않는다.**

`SECRET_SSID/PASS` 자리는 `flash_node.sh` 가 항상 **빈 문자열**로 굽는다. Wi-Fi 를 USB 로 넣지 않기 위해서다. 비어 있으면 허브가 부팅하면서 블루투스 프로비저닝(`PROV_GroundingSense`, PoP `grounding`)을 연다(`csi-node.ino` 의 `wifiStart()`). 블루투스로 넣은 Wi-Fi 는 NVS `wifi` 네임스페이스에 저장되고 `secrets.h` 보다 우선하므로, 다시 구워도 살아 있다.

## 허브 API (랩 스테이션과 같은 JSON 모양)

`GET /api/health` `/api/state`(+`calibration`, `n_links_moving`, `wifi`) `/api/nodes`(모든 피어 `mac`) `/api/ids`(MAC→번호 표) `/api/links` `/api/events?limit=` `/api/timeline` `/api/thresholds` `/api/vitals` `/api/sleep` `/api/summary` `/api/zones` `/api/config` ·
`POST /api/ids/reset`(번호표 비움 → 들리는 순서로 재배정) `/api/lab {addr}`(서버 주소만) `/api/record/start {lab}` `/api/record/stop` `/api/calibrate`(수동) `/api/thresholds` `/api/zones {node_id,name}` `/api/arm` `/api/sleep_mode` `/api/events/{id}/ack` `/api/nodes/{id|all}/cmd {probe_hz|led|buzzer|reboot|record|lab}` · `GET /` 페이지.

## 무선 메시지 (`protocol.h`)

| 경로 | 매직 | 주기 | 내용 |
|---|---|---|---|
| 모두 → 모두 | `GP` probe | 50 Hz | 사운딩 (CSI 원천). 센서는 번호를 받은 뒤부터 |
| 모두 → 모두 | `GH` hello | 1 Hz | id(0 = 미배정), 역할, IP, 레이더 요약, 배터리, 공유기 BSSID·시각, 센서 플래그 |
| 센서 → 허브 | `GF` feat / `GV` vital / `GR` raw | 2 Hz / 0.4 Hz / 전송 중 | 링크 특징 + 레이더 / 호흡·케이던스 / 노트북용 데이터그램(허브가 UDP로 전달) |
| 허브 → 센서 | `GC` cmd | 필요할 때 | **`CMD_SET_ID`(번호, 유니캐스트)**, 서버 주소, 전송 on/off, LED, 재부팅 … |
| 허브 → 모두 | `GT` state / `GX` statex | 1 Hz | 방 상태 (LED 미러, 알림 유닛) |
| 허브 → 서버 (UDP) | 헤더 type 5 | 1 Hz | **`gp_snapshot_t` 142 B**: 융합 상태 + 노드별 {id, online, 레이더, 모션, 호흡, 배터리} |
| 서버 → 허브 (UDP 5006) | `"GSLAB"`+port | 2초 | 비콘. 허브가 보낸 쪽 IP:port를 서버 주소로 저장하고 전송을 시작한다 |

## 문제 해결

| 증상 | 조치 |
|---|---|
| 센서 `hub lost, hunting channels` 반복 | 허브 전원·거리. 허브가 공유기 재접속 중이면 몇 초 끊길 수 있음(정상, 15초 안에 복구) |
| 센서 LED가 1초 켜짐/1초 꺼짐 | 아직 번호를 못 받음 = 허브가 안 들림. 허브를 먼저 켜기 |
| 허브 페이지에 같은 보드가 두 번호 | `POST /api/ids/reset` 후 센서 재부팅 (들리는 순서로 2·3·4) |
| `[setup] … GroundingSense-Setup` 이 계속 떠 있음 | 폰 Wi-Fi에서 그 이름에 붙기 → 설정 페이지에 집 Wi-Fi 입력. 2.4 GHz인지, 아이폰 핫스팟은 호환성 최대화 |
| 서버에 값이 안 옴 | 노트북과 허브가 **같은 Wi-Fi**인지(비콘은 같은 네트워크에서만 닿음). 다르면 허브 페이지 "서버 주소 직접 입력" |
| `radar NOT responding` | D6↔D7 바꿈, 또는 전원 부족 → USB |
| 빈 방인데 "재실" | 레이더 앞에 움직이는 물체(커튼·선풍기)? 30초 비우면 자동 보정. 급하면 `POST /api/calibrate` |
