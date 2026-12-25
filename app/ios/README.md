# GroundingCare — 어르신·보호자용 iPhone 앱 (`app/ios/`, SwiftUI)

집 밖에서도 어르신의 안부를 한눈에 살피고, 낙상 의심 경보 시 잠금화면 확인부터 119 긴급 신고까지 즉시 대응할 수 있도록 제작한 **iPhone 네이티브 케어 앱(SwiftUI)**입니다. 실제 구동 화면 10장은 [`docs/figures/app/`](../../docs/figures/app/README.md)에서 확인할 수 있습니다.

> **참고:** 허브 초기 Wi-Fi 개통만 필요한 경우에는 이 앱을 설치하지 않고도 노트북 브라우저의 [무설치 웹 블루투스 설정 도구](../web/README.md)로 30초 만에 연결할 수 있습니다.

---

## 무엇을 담당하며 왜 이렇게 설계했나요?

1. **공학 수치를 걷어낸 눈높이 돌봄 UX**: `dBm`·`Hz` 같은 센서 지표 대신 **활동 중 · 부재 중 · 낙상 위험** 3가지 상태만 직관적인 색상과 큰 한글 문장으로 보여 줍니다. 위급 순간에는 당황하지 않도록 **119 전화**와 **괜찮습니다** 두 가지 핵심 행동 버튼만 전면에 띄웁니다.
2. **잠금화면 Live Activity 상시 노출**: 앱을 매번 열지 않아도 iPhone 잠금화면과 다이내믹 아일랜드에서 현재 안부 상태를 즉시 확인할 수 있도록 WidgetKit 기반 Live Activity를 구현했습니다.
3. **원격 케어 서버 + 로컬 허브 하이브리드 통신**: 외출 중에는 원격 케어 서버(`CareClient.swift`)와 통신하고, 집 안 같은 Wi-Fi에서는 로컬 허브(`http://groundingsense.local`) 및 BLE Security1(`ESPProvision` SDK, PoP `grounding`)에 직접 연결되어 공유기 설정 변경과 레이더 게이트 점검까지 하나의 앱에서 처리합니다.
4. **무료 개발자 계정 제약을 넘어선 이중 푸시 설계**: 무료 Apple ID 서명 환경에서는 유료 APNs 권한을 켤 수 없는 현실적 제약을 해결하기 위해, 앱 실행·백그라운드 중에는 네이티브 경보음이 울리고 **앱이 완전히 종료된 상태에서는 iOS 16.4+ Safari 홈 화면 웹 앱(VAPID 웹 푸시)이 잠금화면 경보를 깨우는 상호보완 구조**를 적용했습니다.

---

## 주요 화면 구성

| 탭 / 화면 | 주요 역할 |
|---|---|
| **홈** | 케어 서버 연동 3상태(활동 중 · 부재 중 · 낙상 위험) 카드 표시. 낙상 시 카운트다운 붉은 경고 카드 + **119 전화 / 괜찮습니다** 버튼 및 상시 **긴급 신고** 버튼 제공 |
| **기록** | 24시간 일일 상태 흐름 띠("평소처럼 지내셨어요" 요약 문장 우선 제시), 알림 이력, 자동 작성된 119 신고서 본문 열람 |
| **장비** | 동일 Wi-Fi 내 로컬 허브(`http://groundingsense.local`) 직접 연결 기반 노드 온라인 상태·레이더 거리/게이트 점검 |
| **설정** | 평소에는 연결 상태와 잠금화면 위젯 토글만 간결하게 노출하며, 설치 토글 활성화 시 **새 허브 연결**(BLE) · **Wi-Fi 바꾸기** · 수집용 라벨 버튼 표시 |
| **`ProvisioningView`** | Espressif `ESPProvision` SDK(SPM, BLE Security1)로 펌웨어 `hub_prov.cpp`와 암호화 통신하여 IP·코드 입력 없이 Wi-Fi 개통 |

---

<details>
<summary><b>Xcode 빌드·설치 명령어 및 서명 안내 보기 (클릭)</b></summary>

### 빌드 및 실기기 설치

사전 요구사항: macOS + Xcode 15 이상 + `brew install xcodegen` (`TEAM_ID`는 저장소에 포함하지 않으며 개인 Apple 계정을 사용합니다. 유일한 외부 패키지인 `ESPProvision`은 SPM으로 자동 설치되며 `Info.plist`는 `project.yml`에서 자동 생성됩니다).

```bash
# 방법 A: Xcode GUI로 프로젝트 생성 및 설치 (최초 1회 권장)
cd app/ios && xcodegen generate && open GroundingCare.xcodeproj

# 방법 B: 명령줄 반복 빌드·설치 (local.env에 본인 TEAM_ID·DEVICE_ID 입력, git 미추적)
cd app/ios
cp local.env.example local.env
sh build_install.sh
```

### 최초 서명 절차 및 계정별 특징

1. `Xcode > Settings > Accounts`에서 본인 Apple ID 추가 (무료 계정 사용 가능)
2. 프로젝트 **Signing & Capabilities**에서 앱과 위젯 두 타깃 모두 본인 **Team** 선택
3. iPhone을 케이블로 연결하고 실행(`▶`)
4. iPhone **설정 > 일반 > VPN 및 기기 관리 > 개발자 앱 > 신뢰** 승인

| 서명 방식 | 특징 및 제약 |
|---|---|
| 무료 Apple ID (Personal Team) | 비용 무료, 앱 유효기간 **7일** (만료 시 재설치), 등록 기기 수 제한 |
| 유료 개발자 계정 (연 $99) + TestFlight | 유효기간 **90일**, 기기 제한 없음, 네이티브 APNs 푸시 및 장기 배포 가능 |

</details>
