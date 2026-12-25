# 허브 Wi-Fi 웹 설정 도구 (`app/web/`)

설치나 로컬 서버 없이 노트북 브라우저의 Web Bluetooth로 허브 Wi-Fi를 바로 연결하는 설정 페이지입니다.

- **설정 페이지 열기**: **https://leejihoon-pknu.github.io/groundingsense-setup/**
- **수정본 배포 명령**: `sh app/web/deploy.sh` (`LEEJIHOON-PKNU/groundingsense-setup` GitHub Pages 갱신)

> **노트북 전용:** 모바일 브라우저는 Web Bluetooth를 지원하지 않습니다(iPhone은 [GroundingCare 앱](../ios/README.md) 사용). 입력한 비밀번호는 암호화된 BLE 세션으로 허브에만 전달되며 어떤 서버로도 전송되지 않습니다.

## 사용 방법 (3단계)

| 단계 | 할 일 |
|---|---|
| **1** | 허브 보드를 USB 충전기에 꽂고 **1분** 대기 |
| **2** | 노트북 **Chrome**(macOS/Windows) 또는 **Edge**(Windows)로 위 링크 접속 |
| **3** | **[허브 찾기]** 클릭 → `PROV_GroundingSense` 선택 → **2.4 GHz Wi-Fi** 선택 및 비밀번호 입력 |

- **macOS 블루투스 권한**: Chrome이 블루투스를 찾지 못하면 **시스템 설정 > 개인정보 보호 및 보안 > Bluetooth**에서 Chrome을 켭니다(최초 1회).

## Wi-Fi 변경 및 재연결

| 상황 | 조치 |
|---|---|
| **장소 이동** (집 → 학교 등 기존 Wi-Fi가 없는 곳) | 허브가 기존 Wi-Fi를 약 1분간 못 찾으면 **자동으로 BLE 설정 모드로 복귀**합니다 → 위 링크에서 **[허브 찾기]**로 새 Wi-Fi 입력 |
| **연결된 상태에서 다른 Wi-Fi로 변경** | 같은 Wi-Fi의 노트북에서 `http://groundingsense.local` 접속 → **Wi-Fi 바꾸기** 클릭 → BLE 모드 복귀 후 위 링크에서 새 Wi-Fi 입력 |
| **비밀번호 오입력 / 공유기 교체** | 접속 실패 후 허브가 자동으로 BLE 설정 모드를 다시 엽니다 → 위 링크에서 재시도 |

<details>
<summary><b>파일 구성 및 프로토콜 원리 보기 (클릭)</b></summary>

| 파일 | 역할 |
|---|---|
| `index.html` | 3단계 설정 UI 화면 |
| `app.js` | Web Bluetooth 연결 및 `0x2901` 디스크립터 이름 기반 BLE 특성(characteristic) 읽기·쓰기 |
| `gsprov.js` | Espressif BLE 프로비저닝(Security1) 순수 JS 구현 (X25519 키 교환 + SHA256 PoP + AES-CTR 암호화 + protobuf) |
| `deploy.sh` | 정적 파일 3개를 공개 배포 저장소로 푸시해 GitHub Pages 업데이트 |
| [`test/`](test/README.md) | `esp-idf` 공식 파이썬 구현과 바이트 단위 대조 자동 검증 (15/15 통과) |

- **펌웨어 대응 코드**: `firmware/csi-node/hub_prov.cpp` (서비스 UUID `021a9004-…`, 광고 이름 `PROV_GroundingSense`, 공개 PoP `grounding`).

</details>

<details>
<summary><b>문제 해결 (Troubleshooting) 보기 (클릭)</b></summary>

| 증상 | 해결 방법 |
|---|---|
| 블루투스 목록에 허브가 안 보임 | 허브 전원을 뺐다 꽂고 1분 뒤 재시도. 이미 Wi-Fi에 연결된 허브는 목록에 뜨지 않음(위 '연결된 상태에서 변경' 참고) |
| "비밀번호가 틀렸어요" | 대소문자 확인 및 이름이 비슷한 **5 GHz 대역(`…_5G`)**을 잘못 골랐는지 확인 |
| "그 이름의 Wi-Fi를 못 찾았어요" | 공유기의 **2.4 GHz** 대역 활성화 여부 확인 (허브는 2.4 GHz 전용) |
| iPhone 핫스팟이 목록에 없음 | iPhone 핫스팟 설정에서 **호환성 최대화 ON** + 핫스팟 설정 화면을 열어 둔 채 **[목록 다시 찾기]** |
| 시연장 인터넷이 불안정함 | 도착 전에 설정 페이지를 미리 열어 두면 브라우저 탭이 살아 있는 동안 오프라인에서도 동작 |

</details>
