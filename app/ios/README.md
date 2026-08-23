# GroundingCare — iPhone 앱 (SwiftUI)

Mac + Xcode 15 이상이 필요하다 (이 저장소는 Xcode 없이 작성·타입검사됨).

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
