import Foundation

// 앱에 박아 두는 기본 연결 주소.
// scripts/app_link.sh 가 이 파일을 다시 써서 앱에 반영한다. 손으로 고치지 않는다.
let GS_DEFAULT_LINK = "https://prostate-respiratory-eric-radiation.trycloudflare.com/api/room?k=Uwr69bo"

/// 개발 중에만 켜 둔다. 주소가 자주 바뀌는 동안 열 때마다 연결 화면을 보려는 것이다.
/// 실제로 내보낼 때는 false 로 두면, 연결이 없을 때만 뜬다.
let GS_ALWAYS_SHOW_CONNECT = true
