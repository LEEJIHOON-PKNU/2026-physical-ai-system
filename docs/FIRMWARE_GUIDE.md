# 보드에 프로그램 넣기

허브 1대와 센서 3대에 v0.7 펌웨어를 굽는다.

> 이 문서 하나만 따라 하면 된다. **보드 4개는 하드웨어가 똑같고, 프로그램(펌웨어)은 두 가지뿐이다.**
> - `hub.bin` → **딱 1대** (집 공유기에 붙는 대표 보드, 서버로 값을 보냄)
> - `sensor.bin` → **나머지 3대 전부, 똑같은 파일** (설정할 것이 하나도 없음)
>
> 보드 4대(허브 1 + 센서 3) 모두 이 펌웨어로 굽고 검증까지 끝냈다. **새 보드를 늘릴 때는 같은 `sensor.bin`을 굽기만 하면 된다.**

![구조](figures/firmware_topology.png)

## 1. 누가 무엇을 하나

| 보드 | 몇 대 | 하는 일 | 사람이 할 일 |
|---|---|---|---|
| **허브** (`hub.bin`) | 1 | 공유기 접속 · 센서에게 번호 나눠주기 · 자기 레이더·CSI + 센서 3대 값 합치기 · 빈 방 기준선 자동 보정 · 폰 페이지 `http://groundingsense.local` · 서버를 찾아 1초마다 값 전송 | 전원 꽂기, (처음 한 번) **블루투스로** 집 Wi-Fi 넣기 |
| **센서** (`sensor.bin`) | 3 | 켜지면 허브를 찾아 붙고 번호(2·3·4)를 받음 · 레이더 + CSI 특징 + 호흡을 허브로 | 전원 꽂기. 끝. |
| **서버** (노트북, 나중엔 클라우드) | 1 | `hub/start_lab.sh` 한 줄 → 허브가 알아서 찾아와 값을 보냄 · 저장 · 판정 · 학습 | 허브와 **같은 Wi-Fi**에 두기 |

왜 이렇게 하나: 사서 쓰는 사람은 Wi-Fi 비밀번호를 보드마다 넣거나 번호를 정하거나 캘리브레이션 버튼을 누를 줄 모른다. 그래서 **센서는 설정 0**, 번호·서버 주소·기준선은 **허브가 알아서** 한다.

## 1-1. 학교(다른 장소)로 가져갈 때 Wi-Fi 바꾸는 법 4가지 (아무거나)

| 방법 | 언제 | 어떻게 |
|---|---|---|
| **노트북 웹 페이지 (기본)** | 학교에서 전원 켠 뒤 | 크롬으로 **https://leejihoon-pknu.github.io/groundingsense-setup/** 열기 → [허브 찾기] → 목록에서 학교 Wi-Fi + 비밀번호. 설치 없음 ([app/web/README.md](../app/web/README.md)) |
| **웹(미리)** | 집에서 출발 전 | 허브 페이지 `http://groundingsense.local/` → "Wi-Fi 설정 열기"(`/setup`) → 학교 Wi-Fi를 목록에서 고르거나 이름 입력 + 비밀번호 → 저장. 허브가 그 Wi-Fi로 옮겨 감(안 보이면 현장에서 아래로) |
| **웹(현장, 폰)** | 학교에서 전원 켠 뒤 | 1분 뒤 폰 Wi-Fi 목록의 **`GroundingSense-Setup`** 연결 → 뜨는 화면(안 뜨면 `http://192.168.4.1`)에서 **목록에서 고르고** 비밀번호 |
| **앱** | 학교에서 | GroundingCare 앱 "허브 연결" (블루투스) → 목록 → 비밀번호 |

목록에서 고르는 이유: 이름 대소문자 하나만 달라도("KT_GIGA" ≠ "KT_GiGA") 실패한다. 노트북(서버)도 같은 Wi-Fi에 붙이면 허브가 알아서 찾는다. 학교 Wi-Fi가 웹 로그인(캡티브)이나 5 GHz 전용이면 **아이폰 핫스팟(호환성 최대화)** 을 쓰는 편이 빠르다.

## 2. 사용자가 하는 일은 전원 꽂고 Wi-Fi 고르는 것뿐

집마다 Wi-Fi가 다르니 **Wi-Fi는 앱/웹 도구로** 넣는다. 주소 입력 없음, 설정 메뉴 없음.
팀원 기본 경로는 **노트북 크롬 웹 도구**(`app/web`, 설치·서명 없음), 폰이 편하면 GroundingCare 앱.

| 순서 | 사용자가 하는 일 | 장치가 하는 일 |
|---|---|---|
| ① | 허브·센서 전원 꽂기 (USB) | 센서는 허브를 찾아 번호를 받음. 허브는 Wi-Fi가 없으면 1분 안에 **블루투스로 "나 설정해 줘"** 광고 |
| ② | **우리 앱 GroundingCare**(app/ios) 열기 → 홈에 뜨는 "허브 연결 시작" 누르기 (앱이 블루투스로 허브를 찾음). *팀 앱을 아직 못 깐 폰은* 무료 앱 "ESP BLE Provisioning"으로 QR(아래)을 찍어도 같은 결과 | 허브가 주변 Wi-Fi 목록을 폰에 보냄 |
| ③ | 목록에서 집 Wi-Fi 고르고 **비밀번호만** 입력 | 허브가 집 Wi-Fi에 붙고, 노트북/서버를 스스로 찾아 전송 시작. 앱에 "성공" 표시 |

![QR 스티커](figures/prov_qr.png)

QR 내용: `{"ver":"v1","name":"PROV_GroundingSense","pop":"grounding","transport":"ble"}`. 케이스에 붙여 두면 앱이 찍고 바로 진행한다(인증 코드 `grounding`은 QR에 들어 있어 손으로 칠 일 없음). 우리 앱의 `ProvisioningView`(`app/ios`)가 이 프로토콜(Espressif `ESPProvision` SDK, BLE)로 허브와 대화한다. Xcode에서 한 번 빌드해 폰에 넣으면 된다(`app/ios/README.md`). 보조 수단: 폰 Wi-Fi 목록의 `GroundingSense-Setup`에 붙으면 뜨는 설정 화면.

## 2-0. 팀 내부용, 보드 다 꽂고 명령 한 줄

```bash
hub/.venv/bin/python firmware/setup_all.py          # 보드 찾기 → 역할 정하기 → 4대 굽기 → 설정 페이지 열기(블루투스) → 번호 확인 → 서버 켜기 → 화면 열기
hub/.venv/bin/python firmware/setup_all.py --wifi-only   # 굽지 않고 허브 Wi-Fi 만 다시 (보드를 꽂을 필요 없음)
```
처음 꽂힌 보드(또는 전에 허브였던 보드)가 허브, 나머지는 센서. **Wi-Fi 는 묻지 않는다.** 굽기가 끝나면 스크립트가 블루투스 설정 페이지를 열어 주고, 거기서 Wi-Fi 를 고르면 허브가 붙는 것을 기다렸다가 나머지를 이어서 한다. 보드 4대로 검증: 허브 1 · 센서 2·3·4 자동 배정 · 레이더 4개 OK.

## 2-1. 한 대씩 굽기 (보드 1대당 2분)

준비: 노트북에 레포 + `claude` → `/grounding-setup` 이 도구를 깔아 둔 상태(이미 됨). 데이터용 USB-C 케이블.

| 순서 | 무엇을 | 명령 (레포 루트에서) | 이렇게 나오면 성공 |
|---|---|---|---|
| ① | **허브 1대**, 아무 정보 없이 (Wi-Fi 는 굽지 않는다) | `bash .claude/skills/grounding-setup/scripts/flash_node.sh --role hub --port /dev/cu.usbmodemXXXX` | `[radar] ok` · `[prov] … PROV_GroundingSense …` (블루투스 설정 대기 = 정상) |
| ② | **센서 3대**, 아무 정보 없이 한 대씩 꽂고 같은 명령 | `bash .claude/skills/grounding-setup/scripts/flash_node.sh --role sensor --port /dev/cu.usbmodemXXXX` | `[radar] ok` · `[net] hub node 1 found on ch N` · `[id] hub assigned node 2 (saved)` |
| ③ | **Wi-Fi 넣기 (블루투스)** | 노트북 크롬으로 <https://leejihoon-pknu.github.io/groundingsense-setup/> → [허브 찾기] | 허브 로그에 `[wifi] ip=…` · `[web] hub API on http://…` |
| ④ | 확인 | 폰/노트북 브라우저 `http://groundingsense.local/` | 노드 카드에 허브 + 센서가 보이고 레이더 막대가 움직임 |

- 포트 이름은 `arduino-cli board list`로 본다. 스크립트가 굽기 전에 보드의 MAC을 읽어 **허브 보드에 센서를 덮어쓰지 않게 막는다.**
- **허브만 다시 굽고 싶을 때**는 `bash firmware/reflash_hub.sh` 한 줄이면 된다. 어느 보드가 허브인지 몰라도 되고(MAC 으로 알아본다), 보드를 꽂기 싫으면 `--ota` 로 무선으로 굽는다. 설정 페이지가 허브 IP 를 자동으로 띄우게 하려면 이 작업이 필요하다.
- **허브 화면(`http://groundingsense.local`)이 안 열리면** 주소를 직접 넣으면 된다. 설정 페이지의 [화면이 안 열려요]를 펼치고 허브 IP 를 넣거나, 브라우저에 `http://<허브IP>` 를 친다. 허브 IP 는 공유기 관리 페이지의 접속 기기 목록에서 `groundingsense` 를 찾으면 나온다. 노트북이 **허브와 같은 Wi-Fi**에 있어야 열린다.
- **허브 Wi-Fi 는 USB 로 넣지 않는다.** USB 는 프로그램을 넣을 때만 쓴다. 자격증명이 없는 허브는 부팅하면서 블루투스(`PROV_GroundingSense`)를 열고, Wi-Fi 는 위 웹 도구나 GroundingCare 앱으로 들어간다. 한 번 넣은 Wi-Fi 는 보드 안(NVS)에 남아 다시 구워도 살아 있다.
- 블루투스가 안 되는 상황이면 예비로: 허브를 켜고 60초 뒤 폰 Wi-Fi 목록의 **`GroundingSense-Setup`** 에 붙으면 설정 페이지가 열린다.
- 도구 없이 파일만 받아 굽는 사람: `firmware/out/hub_merged.bin` / `sensor_merged.bin` 을 주소 `0x0`에 쓰면 된다(`esptool --chip esp32c6 write-flash 0x0 sensor_merged.bin`).

## 3. 켜는 순서 (매일)

1. **허브 먼저** 전원 → LED가 2초에 두 번 깜빡이면 준비됨.
2. 센서들 전원 → 각자 20초 안에 허브를 찾는다. LED가 **1초 켜짐/1초 꺼짐**이면 "아직 번호를 못 받았다"(허브가 안 들림).
3. 노트북에서 `cd hub && ./start_lab.sh` → 허브 시리얼/페이지에 **서버 주소가 자동으로** 잡히고 전송 시작.
4. 방을 30초 비우면 허브가 **빈 방 기준선을 스스로 잡는다**(레이더가 "아무도 없음"이라고 하는 동안의 CSI). 페이지 "빈 방 기준선: 자동".

> 확인: `curl http://groundingsense.local/api/nodes` 에 번호 1·2·3·4가 모두 `online: true`, `curl http://<노트북IP>:8000/api/hub_snapshot` 의 `age_s`가 1~2초.

### 공유기 쪽에서 맞춰야 하는 것

선은 없지만 이것만은 맞아야 한다.

- 보드 4대와 알림 유닛은 **같은 공유기의 같은 2.4 GHz SSID** 에 붙는다. ESP-NOW 는 같은 채널이어야 통하기 때문이다. 메시 공유기라면 한 AP 로 고정한다.
- 접속 주소는 `http://groundingsense.local/` 이다(허브가 mDNS 로 광고). 안 열리면 알림 유닛 OLED 나 시리얼에 뜬 IP 를 직접 친다.
- Wi-Fi 음영 지역에서는 **LTE 라우터** 를 같은 SSID 로 두면 코드를 고치지 않아도 그대로 동작한다. 노드는 SSID 만 본다.

## 4. 자동으로 되는 것 (그래서 팀원이 안 해도 되는 것)

| 자동 | 어떻게 | 확인 |
|---|---|---|
| 센서 번호 배정 | 허브가 센서의 MAC을 보고 2·3·4를 주고 양쪽에 저장. 전원을 껐다 켜도 같은 번호 | 허브 로그 `[id] node 2 confirmed`, `GET /api/ids` |
| 서버 찾기 | 서버가 2초마다 "나 여기 있어"(UDP 5006 비콘) → 허브가 주소를 저장하고 전송 시작 | 허브 로그 `[lab] server found by beacon …` |
| 빈 방 보정 | 모든 레이더가 30초 동안 "아무도 없음" → 그동안의 CSI 흔들림을 기준선으로. 10분마다 갱신, NVS 저장 | `[fusion] auto calibration: baseline …`, 페이지 "빈 방 기준선: 자동" |
| 공유기 장애 | 허브는 공유기가 없어도 채널 1에 고정해 센서와 계속 통신, 30초마다 짧게 재접속 시도 | `[wifi] not yet -- sensing continues on ch 1` |
| Wi-Fi 설정 | 60초간 공유기에 못 붙으면 `GroundingSense-Setup` Wi-Fi + 설정 페이지(캡티브 포털) | 폰 Wi-Fi 목록 |
| 전원 껐다 켜기 | 번호·서버 주소·전송 여부·기준선·구역 이름 모두 NVS에서 복원 | 재부팅 후 로그 `restored` |

## 5. 남의 예제와 무엇이 다른가 (발표용 한 줄)

| 공개 예제 (GitHub) | 거기선 | 우리 v0.7 |
|---|---|---|
| [limengdu/XIAO_esp-csi room_presence_detection](https://github.com/limengdu/XIAO_esp-csi/tree/master/examples/room_presence_detection), XIAO 4대 | 송신 전용 1대 + 수신 3대, **번호를 코드에 직접 적고 굽기**, 채널 고정, 레이더 없음, 2/3 투표 | 4대가 모두 송·수신(방향성 링크 12개), **번호 자동**, 레이더 융합, 공유기·서버 연결 |
| [PeterkoCZ91/esphome-wifi-csi (ESPectre)](https://github.com/PeterkoCZ91/esphome-wifi-csi) | C6는 옛 ESP-NOW 프레임의 CSI를 못 받아 **UDP 우회**, 호흡 0.08–0.6 Hz/30초, 서버에서 MLP 판정 | ESP-NOW를 **Wi-Fi 6 HE20 레이트로** 보내 C6에서 50 Hz·242톤 CSI, 호흡은 **보드 안에서**(0.1–0.6 Hz/32초) |
| [espressif/esp-csi](https://github.com/espressif/esp-csi) | 공유기 핑으로 CSI(보드 1대), 콘솔 도구 | 다중 노드 메시 + 서버 자동 발견 + 요약 패킷(클라우드 준비) |
| [heyfinal/wifi-ghost](https://github.com/heyfinal/wifi-ghost) | 송신 비콘 1대 + 수신 여러 대 → 파이썬 집계 | 허브가 보드 안에서 먼저 판정하고, 서버는 값만 받아 저장·학습 |

공통적으로 **"꽂으면 끝"은 어디에도 없다.** 번호 자동 배정, 서버 자동 발견, 레이더 기반 자동 보정, 폰으로 Wi-Fi 설정, 공유기가 끊겨도 감지 지속. 이 다섯이 우리 차별점이다.

## 6. 막혔을 때

| 증상 | 먼저 볼 것 |
|---|---|
| 센서 LED 1초 켜짐/꺼짐 반복 | 허브가 꺼져 있거나 멀다. 허브 먼저, 3 m 안에서 시험 |
| 페이지가 안 열림 | 폰이 허브와 같은 Wi-Fi인지. 허브 로그에 `[setup]`이면 Wi-Fi 설정부터 |
| 서버(노트북)에 값이 안 옴 | 노트북이 허브와 **같은 Wi-Fi**인지(아이폰 핫스팟이면 노트북도 핫스팟에). 급하면 허브 페이지 "서버 주소 직접 입력"에 `노트북IP:5005` |
| 같은 보드가 번호를 두 개 받음 | `curl -X POST http://groundingsense.local/api/ids/reset` 후 센서들 재부팅 |
| 빈 방인데 "재실" | 레이더 앞 움직이는 물체(선풍기·커튼) 치우고 30초. 또는 페이지 "빈 방 기준선 지금 잡기" |
| `radar NOT responding` | 레이더 선 TX/RX 바뀜(`docs/HARDWARE_GUIDE.md`) |

용어 3개: **허브** = 대표 보드 1대 · **센서** = 나머지 보드 · **서버** = 노트북의 `start_lab.sh`(나중에 클라우드). 자세한 기술 내용은 `firmware/csi-node/README.md`.
