#!/bin/sh
# 아이폰에 GroundingCare 빌드+설치 (명령줄용).
#   1) app/ios/local.env 를 만들어 본인 값 저장 (git에 안 올라감):
#        TEAM_ID=XXXXXXXXXX     # Xcode › Settings › Accounts 에서 본인 Personal Team의 ID
#        DEVICE_ID=00008150-... # xcrun devicectl list devices 로 확인 (케이블 연결 후)
#   2) sh build_install.sh
# Xcode GUI로 하려면: xcodegen generate && open GroundingCare.xcodeproj → Signing에서 팀 선택 → ▶
set -e
cd "$(dirname "$0")"
[ -f local.env ] && . ./local.env
: "${TEAM_ID:?local.env 에 TEAM_ID=본인팀ID 를 넣어 주세요 (Xcode Accounts에서 확인)}"
: "${DEVICE_ID:?local.env 에 DEVICE_ID=아이폰UDID 를 넣어 주세요 (xcrun devicectl list devices)}"
command -v xcodegen >/dev/null || { echo "brew install xcodegen 이 필요해요"; exit 1; }

xcodegen generate
xcodebuild -project GroundingCare.xcodeproj -scheme GroundingCare \
  -destination "platform=iOS,id=$DEVICE_ID" \
  -derivedDataPath build \
  DEVELOPMENT_TEAM="$TEAM_ID" -allowProvisioningUpdates build
xcrun devicectl device install app --device "$DEVICE_ID" \
  build/Build/Products/Debug-iphoneos/GroundingCare.app
echo "설치 완료 — 아이폰에서 GroundingCare 를 여세요 (처음이면 설정 › 일반 › VPN 및 기기 관리에서 개발자 앱 신뢰)"
