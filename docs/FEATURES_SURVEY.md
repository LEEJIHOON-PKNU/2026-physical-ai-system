# 우리 BOM으로 가능한 기능

이미 산 부품만으로 어디까지 되는지, GitHub 프로젝트와 논문을 뒤져 정리했다.

> 기준: XIAO ESP32-C6 ×4 + LD2410C-P ×4 + 안테나 ×4 + 허브 노트북 + 카메라(학습 때만) + 팀 센서 키트. **추가 구매 없음**(3대 분량은 구매, 1대 분량은 기존 보유).
> 상태 칸은 **완료**(이번 주 구현, 이 저장소에 코드 있음), **준비**(코드는 됐고 데이터가 필요), **예정**(다음 단계) 셋으로 적었다.

## 1. Wi-Fi CSI 쪽

| 기능 | 근거 프로젝트 / 자료 | 우리 구현 | 상태 |
|---|---|---|---|
| CSI 수집 (ESP-NOW 송신기 ↔ 수신기) | [espressif/esp-csi](https://github.com/espressif/esp-csi) `get-started/csi_send · csi_recv` | `firmware/csi-node`. 노드끼리 50 Hz 사운딩, 보드 4대 = 방향성 링크 12개 | 완료 |
| **Wi-Fi 6 HE20 CSI (242톤)** | esp-idf `wifi_csi_acquire_config_t` (C6), ESP-IDF ≥ 5.5에서 HE20 532 B 프레임 ([RuView ADR-110](https://github.com/ruvnet/RuView/blob/main/docs/adr/ADR-110-esp32-c6-firmware-extension.md)) | `esp_now_set_peer_rate_config(..., HE20)` → 실패 시 HT20 자동 폴백 | 완료 |
| 공유기 프레임 CSI (추가 링크, 비용 0) | esp-csi `csi_recv_router` | `CSI_FROM_AP=1`: AP 비콘도 수집 (flags SRC_IS_AP) | 완료 |
| 재실/움직임 감지 (캘리브레이션) | [ESPectre](https://github.com/francescopace/espectre). NBVI 부반송파 선택, F1>96% | `hub/gsense/features.py` `select_bins()` (NBVI식), `/api/calibrate` 빈 방 기준선 | 완료 |
| 움직임 지수·스펙트럼(호흡/보행/급격) | esp-csi `esp-radar` (바이너리), ESPectre ML detector | `link_features()` 11개 특징 (0.3–2 / 2–8 / >8 Hz 에너지, 임펄스, 자기상관) | 완료 |
| 활동 분류 (걷기/앉기/서기/눕기) | [SenseFi 벤치마크](https://github.com/xyanchen/WiFi-CSI-Sensing-Benchmark), [ESP32 HAR](https://github.com/arm-x-Dev/Human-Activity-Detection-ESP32) | `ml/gsense_ml/train.py` (HGB/RF, 세션 단위 CV), 허브가 `latest.pkl` 자동 로드 | 준비 (데이터 수집 필요) |
| 낙상 감지 | [Physics-driven attention transformer for WiFi fall detection](https://arxiv.org/abs/2605.00869), ESP32 realtime system | 룰: 임펄스 → 8 s 정지 + 레이더 정지 에너지 → `fall_suspect`; 학습 라벨 `fall` | 룰 완료 / 학습 준비 |
| 카메라 기반 자동 라벨 (Person-in-WiFi 방식) | [Person-in-WiFi / WiFi-DensePose](https://github.com/ruvnet/WiFi-DensePose). 카메라 포즈를 CSI의 정답으로 사용 | `ml/gsense_ml/labeler.py` YOLO26-pose → 자세/활동 → 허브 세션에 동기 저장 | 완료 |
| 사람 수 세기 / 위치 추정 | esp-csi 예제, 다중 링크 삼각측량 | 6링크 모션 지수 비교 → 어느 노드 근처인지 (`links` 필드) | 예정 |
| 호흡수 추정 | esp-csi respiration 데모, 0.2–0.5 Hz 대역 | `csi_spec_lf` 특징으로 준비; 정지 상태 20 s 창 필요 | 예정 |

## 2. 24 GHz 레이더 쪽 (LD2410C)

| 기능 | 근거 | 우리 구현 | 상태 |
|---|---|---|---|
| 이동/정지 목표 거리·에너지 | Hi-Link 프로토콜 V1.07 (`tmp/pdfs/ld2410c/protocol.txt`) | `ld2410c.cpp` 파서, 10 Hz UDP + 2 Hz MQTT | 완료 |
| **엔지니어링 모드 게이트별 에너지 (9×2)** | 프로토콜 2.2.5, ESPHome ld2410 컴포넌트 | 부팅 시 자동 활성화, 대시보드 막대그래프 | 완료 |
| 블루투스 끄기 (2.4 GHz 간섭 제거) | 프로토콜 2.2.12 | 첫 부팅 1회 0xA4 + 재시작, NVS 기록 | 완료 |
| 거리 분해능 0.2 m / 감도 / 무인 지연 | 2.2.3, 2.2.7, 2.2.16 | MQTT 명령 `radar_gates`, `radar_sens`, `radar_res` | 완료 |
| 조도(포토다이오드) | 엔지니어링 프레임 light 바이트 | 텔레메트리 `light` | 완료 |
| CSI + 레이더 융합 | (독자) | `features.fuse()` 링크 max/mean + 레이더 max/mean → 한 벡터 | 완료 |

## 3. 시스템 / 제품 쪽

| 기능 | 근거 | 우리 구현 | 상태 |
|---|---|---|---|
| MQTT 팀 브로커 통합 | `mqtt-grounding` 스킬 | 동일 토픽 규약 + `grounding/hub/*` | 완료 |
| 바이너리 UDP 스트리밍 (손실 없는 100 Hz) | esp-csi issue #249 (바이너리 출력 요구) | 32 B 헤더 + IQ 바이트, `hub/gsense/protocol.py`와 바이트 일치 (정적 assert) | 완료 |
| OTA 업데이트 | ArduinoOTA | 케이스 닫힌 채 업데이트 | 완료 |
| 웹 대시보드 (워터폴·타임라인·이벤트) | esp-csi `wifi_sensing_demo` 브라우저 UI | Next.js 16 `web/` | 완료 |
| iPhone 앱 + 잠금화면 Live Activity | ActivityKit | `app/ios/` SwiftUI, XcodeGen | 완료 (Xcode에서 빌드) |
| LLM 케어 에이전트 + MCP | 프로그램 Day 3 (Claude API + MCP) | `hub/gsense/agent.py` (도구 7개), `hub/mcp_server.py` | 완료 |
| 낙상 알림 (소리/화면) | 없음 | **GroundingCare 앱 알림**(로컬 알림 + 잠금화면 Live Activity) + **웹 대시보드** + 알림 유닛(OLED/부저/네오픽셀, 선택) | 완료 |
| Matter/HomeKit 노출 | Arduino-ESP32 Matter 라이브러리 (C6 지원) | 재실 센서로 Apple Home에 표시. 메모리 여유 적음(4 MB) | 예정 |
| Thread/Zigbee 백홀 | ESP32-C6 802.15.4 | Wi-Fi 없는 집 대비 | 예정 |

## 4. 경쟁 팀 대비 차별점 (발표용 한 줄 요약)

1. **Wi-Fi 6 CSI**. 같은 XIAO ESP32-C6로도 HT20(64톤)이 아니라 **HE20(242톤)**을 쓴다.
2. **4보드 메시**. 송신기 1 + 수신기 1 구조가 아니라 **12개 방향성 링크**를 동시에 본다.
3. **레이더 융합**. CSI가 약한 "정지한 사람"을 레이더 정지 에너지로 보완, 낙상 판정에 거리까지 사용.
4. **카메라는 학습 때만**. YOLO-pose가 정답을 만들고, 배포 시 카메라는 없다 (프라이버시 주장에 근거 제공).
5. **LLM 에이전트**. "오늘 할머니 어땠어?"에 실제 데이터를 조회해 답한다 (평가 항목 3-스택).
6. **완제품 느낌**. PCB·인클로저·스탠드·앱·웹·OTA·문서가 한 저장소에.

## 5. 펌웨어에 반영한 추가 조사 (v0.5에 들어가 지금 v0.7까지 그대로 쓴다)

| 출처 | 거기서 가져온 아이디어 | 우리 구현 (어디) |
|---|---|---|
| [RuView](https://github.com/ruvnet/RuView) (ESP32 메시, HA 엔티티 21개: sleeping/distress/bed-exit/fall-risk, 호흡 0.1–0.5 Hz 밴드패스) | 수면 상태·침대 이탈·거주자 이상 징후를 **엔티티로** 내보내기, 다중 링크 융합 | `fusion.cpp` 수면 상태머신(휴식/수면/뒤척임/기상/침대 이탈), `/api/sleep`, MQTT HA 자동 검색 12개 엔티티 |
| [esphome-wifi-csi](https://github.com/PeterkoCZ91/esphome-wifi-csi) (movement_score, breathing DFT 0.08–0.6 Hz, 30 s 워밍업, 정지 조건) | 호흡은 **정지 상태에서만**, 30 s 이상 데이터 후 DFT 피크 | `dsp.h` `BreathEstimator` (10 Hz×32 s, 0.1–0.6 Hz, SNR 기반 신뢰도), 링크가 `BREATH_MOTION_MAX`보다 움직이면 무효화 |
| [ESP_NOW-CSI-Respiratory-Rate](https://github.com/MMMAKYEEE/ESP_NOW-CSI-Respiratory-Rate-Detection) (Hampel → 부반송파 선택 → 밴드패스 → 자기상관 → **수신기 동적 선택**) | 여러 수신기 중 주기성이 가장 강한 것을 고른다 | 노드별·링크별 추정 후 허브가 **신뢰도 최고 링크** 채택 (`fusion.cpp` vitals) |
| [espectre](https://github.com/francescopace/espectre) (HA 통합, 노인 돌봄: 낙상·장시간 무활동) | 무활동 경고, HA 연동 | `EV_INACTIVITY`(낮 시간 `inactivity_min`), `EV_NO_DAY_ACTIVITY`, MQTT discovery |
| [esp-csi wifi_sensing_demo](https://github.com/espressif/esp-csi/tree/master/examples/esp-radar/wifi_sensing_demo) (RESET_BASELINE, motion_sensitivity, Web Serial JSON) | 현장 재보정 명령, 파라미터 런타임 조정 | `/api/calibrate`, `/api/thresholds` (breath_low/high, inactivity_min 추가) |
| [stride_wifi4_csi](https://github.com/jspark9703/stride_wifi4_csi) (CSI로 보행 보폭 분류, 우리 기획서 참고자료) | 보행 **리듬**이 CSI에 주기 성분으로 나타난다 | `dsp.h` `CadenceEstimator` (25 Hz 포락선, 0.5–4 Hz 피크 → 걸음 주파수·주기성), 활동 분류 특징으로 사용 |
| [ESP32-Realtime-System](https://github.com/RS2002/ESP32-Realtime-System), [wifisense-pi](https://github.com/The-Masked-Bear/wifisense-pi) | 실시간 대시보드, 호흡 감지 | 대시보드·수집 페이지에 호흡/케이던스 표시 |
| [Awesome-WiFi-CSI-Sensing](https://github.com/NTUMARS/Awesome-WiFi-CSI-Sensing) | 인원 추정은 링크 간 **비상관 활동**으로 | `people` 0/1/2+ (노드별 활동 시계열 상관 < 0.35 또는 레이더 거리 차 > 1.5 m) |

**의도적으로 넣지 않은 것**: 심박수(CSI로는 1–2 m 정지 조건에서도 연구 수준, 발표에서 과장이 됨), 카메라 없는 정밀 포즈 추정(RuView도 PCK 3 %의 초기 모델). 대신 **노드 위에서 도는 결정 트리**(`edge_model.h`)를 카메라 라벨로 학습해 올리는 쪽을 택했다.
