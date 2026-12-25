# 무설치 허브 Wi-Fi 블루투스 웹 설정 도구 (`app/web/`)

별도 앱 설치나 시리얼 케이블 연결, 복잡한 공유기 IP 탐색 없이 **노트북 브라우저 링크 하나로 30초 만에 GroundingSense 허브 보드의 Wi-Fi를 개통**하는 통합 Web Bluetooth 온보딩 서비스입니다. 본 저장소의 `app/web/`에 통합 관리되며 GitHub Pages로 바로 서비스됩니다.

- **통합 설정 페이지 열기**: **[https://leejihoon-pknu.github.io/2026-physical-ai-system/](https://leejihoon-pknu.github.io/2026-physical-ai-system/)**
- **소스 위치**: 본 저장소 `app/web/` (`index.html`, `app.js`, `gsprov.js`)

---

## 왜 웹 블루투스 설정 도구를 직접 만들었나요? (설계 배경과 해결 과제)

GroundingSense 센서망에서 센서 노드 3대는 전원만 꽂으면 자동 설정되지만, 집 공유기와 통신하는 **허브 보드 1대**에는 설치 공간의 Wi-Fi 정보를 한 번 입력해야 합니다.

1. **앱 설치·캡티브 포털 진입장벽 제거**: 단 한 번의 초기 설정을 위해 전용 스마트폰 앱을 설치하게 하거나, 사용 중인 인터넷 Wi-Fi를 끊고 임시 AP(`192.168.4.1`)에 접속하게 하는 기존 IoT 방식의 번거로움을 없앴습니다.
2. **순수 브라우저 기반 BLE Security1 암호화 자체 구현 (`gsprov.js`)**: 외부 번들러나 백엔드 서버 없이 정적 파일 3개만으로 **Espressif BLE 프로비저닝 Security1 규격(`X25519` 키 교환 + `SHA-256` PoP 검증 + `AES-CTR` 스트림 암호화 + Protobuf)**을 순수 JavaScript로 직접 구현했습니다. 입력한 비밀번호는 외부 서버로 절대 전송되지 않고 허브 보드로만 암호화 전달됩니다.
3. **현장 이동 시 자동 복구**: 집에서 시연장으로 장소를 옮겨 기존 공유기를 약 1분간 찾지 못하면 허브가 자동으로 BLE 설정 모드를 다시 열기 때문에, 코드 재업로드 없이 언제든 위 링크에서 새 Wi-Fi를 연결할 수 있습니다.

> **안내:** 모바일 브라우저는 Web Bluetooth 표준을 지원하지 않으므로 노트북 **Chrome**(macOS/Windows) 또는 **Edge**(Windows)에서 사용합니다. iPhone에서 직접 설정할 때는 네이티브 [GroundingCare 앱](../ios/README.md)을 사용합니다.

---

## 3단계 개통 흐름

| 단계 | 진행 동작 |
| :---: | --- |
| **1단계** | 허브 보드를 USB 충전기에 꽂고 BLE 설정 모드가 켜질 때까지 **약 1분** 대기합니다. |
| **2단계** | 노트북 **Chrome**(macOS/Windows) 또는 **Edge**(Windows)로 **[통합 설정 페이지](https://leejihoon-pknu.github.io/2026-physical-ai-system/)**에 접속합니다. |
| **3단계** | **[허브 찾기]** 클릭 → `PROV_GroundingSense` 선택 → 사용할 **2.4 GHz Wi-Fi** 선택 및 비밀번호 입력으로 개통을 마칩니다. |

- **macOS 블루투스 권한**: Chrome이 블루투스 장치를 찾지 못하면 **시스템 설정 > 개인정보 보호 및 보안 > Bluetooth**에서 Chrome 권한을 켭니다(최초 1회).

## Wi-Fi 변경 및 재연결 시나리오

| 상황 | 동작 및 조치 |
|---|---|
| **장소 이동** (집 → 학교·전시장 등 기존 Wi-Fi가 없는 곳) | 허브가 기존 Wi-Fi를 약 1분간 못 찾으면 **자동으로 BLE 설정 모드로 복귀**합니다 → 설정 웹 링크에서 **[허브 찾기]**로 새 Wi-Fi 입력 |
| **연결된 상태에서 다른 Wi-Fi로 변경** | 같은 Wi-Fi의 노트북에서 `http://groundingsense.local` 접속 → **Wi-Fi 바꾸기** 클릭 → BLE 모드 복귀 후 설정 웹 링크에서 새 Wi-Fi 입력 |
| **비밀번호 오입력 / 공유기 교체** | 접속 실패 후 허브가 자동으로 BLE 설정 모드를 다시 엽니다 → 설정 웹 링크에서 즉시 재시도 |

---

<details>
<summary><b>내부 파일 구성 및 암호화 프로토콜 구조 보기 (클릭)</b></summary>

| 파일 | 역할 |
|---|---|
| `index.html` | 외부 프레임워크 없는 3단계 설정 UI 화면 |
| `app.js` | Web Bluetooth 연결 및 `0x2901` 디스크립터 이름 기반 BLE 특성(characteristic) 읽기·쓰기 제어 |
| `gsprov.js` | Espressif BLE 프로비저닝(Security1) 순수 JS 구현 (`X25519` 키 교환 + `SHA256` PoP + `AES-CTR` 암호화 + Protobuf) |
| [`test/`](test/README.md) | `esp-idf` 공식 파이썬 프로토콜 구현과 바이트 단위 대조 자동 검증 스위트 (15/15 통과) |

- **펌웨어 대응 코드**: [`firmware/csi-node/hub_prov.cpp`](../../firmware/csi-node/hub_prov.cpp) (서비스 UUID `021a9004-…`, 광고 이름 `PROV_GroundingSense`, 공개 PoP `grounding`).
- **정적 페이지 배포**: 본 폴더(`index.html`, `app.js`, `gsprov.js`)가 본 저장소의 GitHub Pages(`gh-pages` 브랜치, `https://leejihoon-pknu.github.io/2026-physical-ai-system/`)로 정적 호스팅됩니다.

</details>

<details>
<summary><b>현장 문제 해결 (Troubleshooting) 보기 (클릭)</b></summary>

| 증상 | 해결 방법 |
|---|---|
| 블루투스 목록에 허브가 안 보임 | 허브 전원을 뺐다 꽂고 1분 뒤 재시도. 이미 Wi-Fi에 연결된 허브는 보안을 위해 목록에 뜨지 않음(위 '연결된 상태에서 변경' 참고) |
| "비밀번호가 틀렸어요" | 대소문자 확인 및 이름이 비슷한 **5 GHz 대역(`…_5G`)**을 잘못 골랐는지 확인 |
| "그 이름의 Wi-Fi를 못 찾았어요" | 공유기의 **2.4 GHz** 대역 활성화 여부 확인 (허브는 2.4 GHz 전용) |
| iPhone 핫스팟이 목록에 없음 | iPhone 핫스팟 설정에서 **호환성 최대화 ON** + 핫스팟 설정 화면을 열어 둔 채 **[목록 다시 찾기]** |
| 시연장 인터넷이 불안정함 | 도착 전에 설정 페이지를 미리 열어 두면 브라우저 탭이 살아 있는 동안 오프라인에서도 블루투스 개통 동작 |

</details>
