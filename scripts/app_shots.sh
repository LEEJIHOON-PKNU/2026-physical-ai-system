#!/usr/bin/env bash
# 발표 자료에 쓸 앱 화면을 전부 다시 찍는다.
#
#     ./scripts/app_shots.sh
#
# 시뮬레이터를 띄우고, 그럴듯한 하루치를 심고, 장면을 바꿔 가며 찍는다.
# 손으로 누르지 않는다. 어느 화면을 열지는 실행 인자로 정한다(app/ios/GroundingCare/Dev.swift).
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"
SIM="${GS_SIM:-iPhone 17 Pro}"
B=kr.ac.pknu.grounding.care
SHOT="$ROOT/docs/figures/app"
LOG="${TMPDIR:-/tmp}/groundingsense"; mkdir -p "$LOG" "$SHOT"
LINK_FILE="$LOG/link.txt"

[ -f "$LINK_FILE" ] || { echo "먼저 ./scripts/demo_up.sh 로 서비스를 띄워 주세요"; exit 1; }
LINK=$(cat "$LINK_FILE")

echo "시뮬레이터를 켭니다 ($SIM)…"
xcrun simctl boot "$SIM" >/dev/null 2>&1
open -a Simulator; sleep 8

echo "앱을 굽는 중…"
( cd app/ios && xcodegen generate >/dev/null 2>&1 \
  && xcodebuild -project GroundingCare.xcodeproj -scheme GroundingCare -sdk iphonesimulator \
       -destination "platform=iOS Simulator,name=$SIM" -derivedDataPath build-sim build ) > "$LOG/shots.log" 2>&1 \
  || { echo "빌드 실패: $LOG/shots.log"; exit 1; }

xcrun simctl uninstall booted "$B" >/dev/null 2>&1
xcrun simctl install booted app/ios/build-sim/Build/Products/Debug-iphonesimulator/GroundingCare.app >/dev/null
xcrun simctl status_bar booted override --time "9:41" --cellularMode active --cellularBars 4 \
  --wifiMode active --wifiBars 3 --batteryState charged --batteryLevel 100 >/dev/null 2>&1

# 화면 시계가 9:41 이니 하루도 그 앞에 놓는다.
python3 scripts/seed_day.py --span 9 --ago 14.6
./scripts/fake_sensors.sh 걷기 >/dev/null 2>&1
sleep 8

cap() { xcrun simctl terminate booted "$B" >/dev/null 2>&1
        xcrun simctl launch booted "$B" -gsNoPrompt YES "${@:2}" >/dev/null
        sleep 6
        xcrun simctl io booted screenshot "$SHOT/$1" >/dev/null 2>&1 && echo "  $1"; }

echo "찍는 중…"
xcrun simctl terminate booted "$B" >/dev/null 2>&1
xcrun simctl launch booted "$B" -gsNoPrompt YES >/dev/null
sleep 2; xcrun simctl io booted screenshot "$SHOT/01_처음열면_연결중.png" >/dev/null 2>&1 && echo "  01"
sleep 5; xcrun simctl io booted screenshot "$SHOT/02_연결완료.png" >/dev/null 2>&1 && echo "  02"

cap "03_홈_잘계십니다.png"      -gsSkipConnect YES
cap "06_오늘하루.png"           -gsSkipConnect YES -gsScreen day
cap "07_설정.png"               -gsSkipConnect YES -gsTab 1
cap "08_설정_설치화면.png"       -gsSkipConnect YES -gsTab 1 -gsAdmin YES
cap "09_센서_자세히.png"         -gsSkipConnect YES -gsTab 1 -gsScreen device -hubURL "http://127.0.0.1:8000"
cap "10_잠금화면.png"           -gsSkipConnect YES -gsTab 1 -gsScreen live

# 서비스의 시연 기능으로 낙상·외출 화면을 만든다.
U="${LINK%%/api/room*}"
JAR="$LOG/cookies.txt"
curl -s -b "$JAR" --max-time 15 -X POST "$U/api/demo" -H 'Content-Type: application/json' -d '{"action":"on"}' >/dev/null
curl -s -b "$JAR" --max-time 15 -X POST "$U/api/demo" -H 'Content-Type: application/json' -d '{"action":"fall"}' >/dev/null
sleep 4; cap "04_홈_확인이필요합니다.png" -gsSkipConnect YES
curl -s -b "$JAR" --max-time 15 -X POST "$U/api/demo" -H 'Content-Type: application/json' -d '{"action":"state","state":"absent"}' >/dev/null
sleep 4; cap "05_홈_집에안계십니다.png" -gsSkipConnect YES
curl -s -b "$JAR" --max-time 15 -X POST "$U/api/demo" -H 'Content-Type: application/json' -d '{"action":"off"}' >/dev/null

echo
echo "다 찍었습니다: $SHOT"
