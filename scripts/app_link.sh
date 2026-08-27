#!/usr/bin/env bash
# 앱에 박아 두는 연결 주소를 바꾸고, 다시 구워서 아이폰에 넣는다.
#
#     ./scripts/app_link.sh 'https://xxxx.trycloudflare.com/api/room?k=CODE'
#
# 주소가 바뀌는 동안(터널을 새로 열 때마다) 이걸 한 번 돌리면
# 앱을 열자마자 알아서 붙는다. 사용자가 칠 것이 없다.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
IOS="$ROOT/app/ios"
LINK="${1:-}"
[ -z "$LINK" ] && { echo "쓰는 법: ./scripts/app_link.sh '<연결 링크>'"; exit 1; }
# 링크가 케어 서비스면 그 주소를 케어 주소로도 쓴다. 센서 주소를 넣었다면 GS_CARE_BASE 로 따로 주면 된다.
case "$LINK" in *"/api/room"*) CARE_FALLBACK="${LINK%%/api/room*}" ;; *) CARE_FALLBACK="" ;; esac

[ -f "$IOS/local.env" ] || { echo "app/ios/local.env 에 TEAM_ID·DEVICE_ID 가 있어야 합니다"; exit 1; }
. "$IOS/local.env"
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"

cat > "$IOS/GroundingCare/Config.swift" <<SWIFT
import Foundation

// 앱에 박아 두는 기본 연결 주소.
// scripts/app_link.sh 가 이 파일을 다시 써서 앱에 반영한다. 손으로 고치지 않는다.
let GS_DEFAULT_LINK = "$LINK"

// 안부 묻기·신고서·보호자 초대가 열리는 케어 서비스 주소.
// 위 주소가 센서를 직접 가리켜도 이건 그대로 남아야 한다.
let GS_CARE_BASE = "${GS_CARE_BASE:-$CARE_FALLBACK}"

/// 개발 중에만 켜 둔다. 주소가 자주 바뀌는 동안 열 때마다 연결 화면을 보려는 것이다.
/// 실제로 내보낼 때는 false 로 두면, 연결이 없을 때만 뜬다.
let GS_ALWAYS_SHOW_CONNECT = true
SWIFT
echo "주소를 박았습니다: $LINK"

cd "$IOS"
LOG="${TMPDIR:-/tmp}/groundingsense"; mkdir -p "$LOG"
xcodegen generate >/dev/null
echo "굽는 중…"
xcodebuild -project GroundingCare.xcodeproj -scheme GroundingCare \
  -destination "generic/platform=iOS" -derivedDataPath build \
  DEVELOPMENT_TEAM="$TEAM_ID" -allowProvisioningUpdates build > "$LOG/ios.log" 2>&1 \
  || { echo "빌드 실패: $LOG/ios.log"; tail -20 "$LOG/ios.log"; exit 1; }

echo "아이폰에 넣는 중…"
if xcrun devicectl device install app --device "$DEVICE_ID" \
     build/Build/Products/Debug-iphoneos/GroundingCare.app >/dev/null 2>&1; then
  echo "설치했습니다. 앱을 열면 알아서 붙습니다."
  xcrun devicectl device process launch --device "$DEVICE_ID" kr.ac.pknu.grounding.care >/dev/null 2>&1 \
    && echo "실행했습니다." || echo "폰 잠금을 풀고 직접 열어 주세요."
else
  echo "아이폰이 연결되어 있지 않습니다. 케이블로 꽂고 다시 돌려 주세요."
  echo "(굽는 것까지는 끝났으니 다시 돌리면 금방입니다)"
fi
