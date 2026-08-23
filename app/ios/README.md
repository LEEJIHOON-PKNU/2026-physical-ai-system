# GroundingCare — iPhone 앱 (SwiftUI)

Mac + Xcode 15 이상이 필요하다. **2026-08-24: 이 Mac에 Xcode 26.6 + iOS 26.5 플랫폼 설치 완료, `xcodebuild … -sdk iphoneos` 빌드 성공(BUILD SUCCEEDED).** 아이폰에 넣으려면 Xcode › Settings › Accounts에 Apple ID 한 번 추가 → Signing에서 Team 선택 → ▶ 뿐이다.

```bash
brew install xcodegen            # 이미 설치돼 있음
cd app/ios && xcodegen generate  # GroundingCare.xcodeproj 생성
open GroundingCare.xcodeproj     # Signing & Capabilities → Team 선택 → iPhone 연결 → ▶
```

| 탭 | 내용 |
|---|---|
| 홈 | 상태 카드(색으로 부재/재실/활동/낙상), 5분 모션 차트, 노드별 레이더 게이트 |
| 기록 | 3/12/24시간 활동 비율 차트 |
| 알림 | 이벤트 목록 + 확인 버튼. 낙상 의심 시 **로컬 알림 + 진동** |
| 설정 | **새 허브 연결**(블루투스로 허브 찾기 → Wi-Fi 목록 → 비밀번호만), 허브 주소, 잠금화면 **Live Activity**(Dynamic Island), 수집용 라벨 버튼 |
| 허브 연결 (`ProvisioningView`) | 홈에서 허브가 안 보이면 바로 뜸. Espressif `ESPProvision` SDK(SPM, BLE·Security1, PoP `grounding`)로 펌웨어 `hub_prov.cpp`와 대화. 주소·코드 입력 없음 |

통신은 URLSession(1초 폴링 + 랩 스테이션이면 WebSocket). 외부 라이브러리는 허브 온보딩용 `ESPProvision`(SPM, `project.yml`의 packages)뿐 — Xcode가 처음 열 때 자동으로 받는다. 기본 주소 `http://groundingsense.local` (ESP 허브).
`Info.plist`는 XcodeGen이 `project.yml`에서 만든다 (LAN http 허용, Live Activity 지원).


## 팀원 아이폰에 설치하기

| 방법 | 필요한 것 | 절차 |
|---|---|---|
| Xcode로 직접 (무료 Apple ID) | Mac + Xcode, 아이폰을 케이블로 | `cd app/ios && xcodegen generate && open GroundingCare.xcodeproj` → Signing & Capabilities에서 **본인 Apple ID 팀** 선택 → 아이폰 선택 → ▶. 아이폰에서 설정 › 일반 › VPN 및 기기 관리 › 개발자 앱 **신뢰**. 무료 계정은 7일마다 다시 ▶ (최대 3대). |
| TestFlight | 유료 개발자 계정(연 $99) 1개 | Archive → App Store Connect 업로드 → TestFlight에 팀원 이메일 초대 → 팀원은 TestFlight 앱에서 설치. 90일 유효, 기기 제한 없음. 발표·시연용으로 가장 편함. |

앱이 하는 일: 허브 연결(블루투스로 Wi-Fi 넣기) · 홈(상태·모션·노드 레이더) · 기록 · 알림(낙상 푸시) · 설정(서버 주소, Live Activity, 수집 라벨). 허브 주소는 `http://groundingsense.local`(자동), 서버(노트북)는 `http://<IP>:8000`.
첫 빌드 때 Xcode가 `ESPProvision` 패키지를 자동으로 받는다(인터넷 필요).
