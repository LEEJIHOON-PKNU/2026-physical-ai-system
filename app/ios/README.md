# GroundingCare — iPhone 앱 (SwiftUI)

> **팀원 안내: 허브 Wi-Fi 설정만 필요하면 이 앱을 깔 필요가 없다** — 노트북 크롬으로 되는
> [웹 설정 도구](../web/README.md)가 기본이고, 이 앱은 대시보드·알림·Live Activity까지 원할 때 설치한다.
> (무료 Apple ID 서명은 7일마다 다시 설치해야 하는 제약이 있다.)

| 탭 | 내용 |
|---|---|
| 홈 | 상태 카드(색으로 부재/재실/활동/낙상), 5분 모션 차트, 노드별 레이더 게이트 |
| 기록 | 3/12/24시간 활동 비율 차트 |
| 알림 | 이벤트 목록 + 확인 버튼. 낙상 의심 시 **로컬 알림 + 진동** |
| 설정 | **새 허브 연결**(블루투스로 허브 찾기 → Wi-Fi 목록 → 비밀번호만), **Wi-Fi 바꾸기**, 허브 주소, 잠금화면 **Live Activity**(Dynamic Island), 수집용 라벨 버튼 |
| 허브 연결 (`ProvisioningView`) | 홈에서 허브가 안 보이면 바로 뜸. Espressif `ESPProvision` SDK(SPM, BLE·Security1, PoP `grounding`)로 펌웨어 `hub_prov.cpp`와 대화. 주소·코드 입력 없음 |

통신은 URLSession(1초 폴링 + 랩 스테이션이면 WebSocket). 외부 라이브러리는 허브 온보딩용 `ESPProvision`(SPM, `project.yml`의 packages)뿐 — Xcode가 처음 열 때 자동으로 받는다. 기본 허브 주소 `http://groundingsense.local`.
`Info.plist`는 XcodeGen이 `project.yml`에서 만든다 (LAN http 허용, Live Activity 지원).

## 빌드해서 아이폰에 넣기

Mac + Xcode 15 이상 + `brew install xcodegen`. **팀 ID는 저장소에 없다** — 각자 본인 것을 쓴다.

**방법 A — Xcode (처음 하는 사람용)**
```bash
cd app/ios && xcodegen generate && open GroundingCare.xcodeproj
```
Xcode › Settings › Accounts에 본인 Apple ID 추가(무료 OK) → 프로젝트의 Signing & Capabilities에서 **본인 Team 선택**(두 타깃 모두) → 아이폰을 케이블로 연결 → ▶. 아이폰에서 설정 › 일반 › VPN 및 기기 관리 › 개발자 앱 **신뢰**.

**방법 B — 명령줄 (반복 설치용)**
```bash
cd app/ios
cp local.env.example local.env   # TEAM_ID(본인 팀)·DEVICE_ID(본인 아이폰) 채우기 — git에 안 올라감
sh build_install.sh
```

| 서명 방식 | 제약 |
|---|---|
| 무료 Apple ID (Personal Team) | 앱 유효 **7일**(지나면 다시 ▶/스크립트), 기기 몇 대 제한 |
| 유료 개발자 계정(연 $99) + TestFlight | 90일 유효, 기기 제한 없음 — 장기 운영 시 |
