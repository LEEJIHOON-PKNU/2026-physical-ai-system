# GroundingCare (iPhone 앱, SwiftUI)

케어 상태 확인, 낙상 경보, 잠금화면 Live Activity, BLE 허브 Wi-Fi 설정을 지원하는 iPhone 네이티브 앱입니다.

> **안내:** 허브 Wi-Fi 설정만 필요하면 이 앱을 설치할 필요가 없습니다. 노트북 크롬에서 바로 열리는 [웹 설정 도구](../web/README.md)가 기본입니다.

## 빌드 및 설치

사전 요구사항: macOS + Xcode 15 이상 + `brew install xcodegen` (`TEAM_ID`는 저장소에 포함되지 않으며 개인 계정을 사용합니다).

```bash
# 방법 A: Xcode GUI로 빌드·설치 (최초 1회 권장)
cd app/ios && xcodegen generate && open GroundingCare.xcodeproj

# 방법 B: 명령줄 반복 설치 (local.env에 본인 TEAM_ID·DEVICE_ID 입력, git 미추적)
cd app/ios
cp local.env.example local.env
sh build_install.sh
```

## 화면 구성

| 탭 / 화면 | 주요 기능 |
|---|---|
| **홈** | 케어 서버 로그인 기반 3상태(활동 중 · 부재 중 · 낙상 위험) 표시. 낙상 시 카운트다운 붉은 카드 + **119 전화 / 괜찮습니다** 버튼 및 하단 **긴급 신고** 버튼 |
| **기록** | 24시간 상태 띠, 알림 기록, 신고서 본문 열람 |
| **장비** | 같은 Wi-Fi 내 로컬 허브(`http://groundingsense.local`)에 직접 붙어 노드·레이더 게이트 점검 |
| **설정** | **새 허브 연결**(BLE 탐색 → Wi-Fi 선택 → 비밀번호 입력), **Wi-Fi 바꾸기**, 허브 주소 설정, Live Activity, 수집용 라벨 버튼 |
| **`ProvisioningView`** | Espressif `ESPProvision` SDK(SPM, BLE Security1, PoP `grounding`)로 펌웨어 `hub_prov.cpp`와 직접 통신 (IP·코드 입력 불필요) |

## 핵심 동작 및 푸시 알림 구조

- **원격 + 로컬 통신**: 홈·기록 탭은 케어 사이트(`CareClient.swift`, 기본값 `https://groundingsense.vercel.app`)를 호출해 집 밖에서도 열립니다. 로컬 장비 통신은 `URLSession`(1초 폴링 + 랩 스테이션 WebSocket)을 사용합니다.
- **앱 종료 시 푸시 경보**: 무료 Apple ID 서명으로는 APNs 푸시 권한을 켤 수 없어, 이 앱은 실행 중이거나 백그라운드일 때만 소리로 알립니다. **앱이 완전히 꺼져 있을 때의 경보는 Safari에서 케어 사이트를 열고 '홈 화면에 추가'한 웹 앱(iOS 16.4+ 웹 푸시, 유료 계정 불필요)**이 담당합니다.
- **프로젝트 생성**: 유일한 외부 패키지인 `ESPProvision`(SPM)은 Xcode 첫 실행 시 자동 다운로드되며, `Info.plist`는 XcodeGen이 `project.yml`에서 생성합니다(LAN HTTP 허용, Live Activity 지원).

<details>
<summary><b>Xcode 최초 서명 절차 및 계정별 제약 보기 (클릭)</b></summary>

1. `Xcode > Settings > Accounts`에서 본인 Apple ID 추가 (무료 계정 가능)
2. 프로젝트 **Signing & Capabilities**에서 두 타깃 모두 본인 **Team** 선택
3. iPhone을 케이블로 연결하고 실행(`▶`)
4. iPhone **설정 > 일반 > VPN 및 기기 관리 > 개발자 앱 > 신뢰** 승인

| 서명 방식 | 제약 및 특징 |
|---|---|
| 무료 Apple ID (Personal Team) | 앱 유효기간 **7일** (만료 시 재설치 필요), 등록 기기 수 제한 |
| 유료 개발자 계정 (연 $99) + TestFlight | 유효기간 **90일**, 기기 제한 없음, APNs 푸시 및 장기 운영 가능 |

</details>
