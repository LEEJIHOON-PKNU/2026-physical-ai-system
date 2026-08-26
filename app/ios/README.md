# GroundingCare (iPhone 앱, SwiftUI)

> **팀원 안내: 허브 Wi-Fi 설정만 필요하면 이 앱을 깔 필요가 없다.** 노트북 크롬으로 되는
> [웹 설정 도구](../web/README.md)가 기본이고, 이 앱은 대시보드·알림·Live Activity까지 원할 때 설치한다.
> (무료 Apple ID 서명은 7일마다 다시 설치해야 하는 제약이 있다.)

| 탭 | 내용 |
|---|---|
| 홈 | 케어 사이트에 로그인해 상태 세 가지(활동 중 · 부재 중 · 낙상 위험)를 보여 준다. 낙상이면 남은 시간과 함께 붉은 카드가 뜨고, 119 전화와 괜찮습니다 버튼이 그 자리에 있다. 아래에 **긴급 신고** 버튼 |
| 기록 | 24시간 상태 띠, 알림 기록, 신고 기록. 신고서를 열면 본문을 그대로 읽을 수 있다 |
| 장비 | 예전 화면. 같은 Wi-Fi 안에서 허브에 직접 붙어 노드와 레이더 게이트를 본다 |
| 설정 | **새 허브 연결**(블루투스로 허브 찾기 → Wi-Fi 목록 → 비밀번호만), **Wi-Fi 바꾸기**, 허브 주소, 잠금화면 Live Activity, 수집용 라벨 버튼 |
| 허브 연결 (`ProvisioningView`) | Espressif `ESPProvision` SDK(SPM, BLE·Security1, PoP `grounding`)로 펌웨어 `hub_prov.cpp` 와 대화. 주소·코드 입력 없음 |

홈과 기록은 케어 사이트(`CareClient.swift`)를 부르므로 집 Wi-Fi 밖에서도 열린다.
기본 주소는 `https://groundingsense.vercel.app` 이고 설정에서 바꾼다.

### 앱이 완전히 꺼져 있을 때의 경보는 웹 앱이 맡는다

무료 Apple ID 서명으로는 푸시 알림 권한을 켤 수 없다. 그래서 이 앱은 열려 있거나 백그라운드일 때만
소리로 알린다. 앱을 닫아 두어도 오는 경보는 **사파리에서 케어 사이트를 열고 홈 화면에 추가한 웹 앱**이
받는다. 홈 화면에 추가한 웹 앱은 iOS 16.4 부터 웹 푸시를 받을 수 있고, 개발자 계정이 필요 없다.
앱 홈 화면에도 그 안내 카드를 띄워 둔다.

통신은 URLSession(1초 폴링 + 랩 스테이션이면 WebSocket). 외부 라이브러리는 허브 온보딩용 `ESPProvision`(SPM, `project.yml`의 packages)뿐이고, Xcode가 처음 열 때 자동으로 받는다. 기본 허브 주소 `http://groundingsense.local`.
`Info.plist`는 XcodeGen이 `project.yml`에서 만든다 (LAN http 허용, Live Activity 지원).

## 빌드해서 아이폰에 넣기

Mac + Xcode 15 이상 + `brew install xcodegen`. **팀 ID는 저장소에 없다.** 각자 본인 것을 쓴다.

**방법 A. Xcode (처음 하는 사람용)**
```bash
cd app/ios && xcodegen generate && open GroundingCare.xcodeproj
```
Xcode › Settings › Accounts에 본인 Apple ID 추가(무료 OK) → 프로젝트의 Signing & Capabilities에서 **본인 Team 선택**(두 타깃 모두) → 아이폰을 케이블로 연결 → ▶. 아이폰에서 설정 › 일반 › VPN 및 기기 관리 › 개발자 앱 **신뢰**.

**방법 B. 명령줄 (반복 설치용)**
```bash
cd app/ios
cp local.env.example local.env   # TEAM_ID(본인 팀)·DEVICE_ID(본인 아이폰) 채우기 (git에 안 올라감)
sh build_install.sh
```

| 서명 방식 | 제약 |
|---|---|
| 무료 Apple ID (Personal Team) | 앱 유효 **7일**(지나면 다시 ▶/스크립트), 기기 몇 대 제한 |
| 유료 개발자 계정(연 $99) + TestFlight | 90일 유효, 기기 제한 없음. 장기 운영용 |
