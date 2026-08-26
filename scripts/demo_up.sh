#!/usr/bin/env bash
# 시연 한 줄. 켜고, 링크를 뽑고, 앱에 넣을 것만 알려 준다.
#
#     ./scripts/demo_up.sh            켜고 링크 보여 주기
#     ./scripts/demo_up.sh 낙상        장면 바꾸기 (빈방·쉬는중·걷기·낙상·섞기)
#
# 하는 일
#   1) 케어 서비스(웹)를 띄운다
#   2) 바깥에서 열리는 https 주소를 받는다 (cloudflared)
#   3) 가짜 노드 4대 + 센서 서버를 띄운다
#   4) 센서 서버가 서비스로 상태를 올리게 붙인다
#   5) 앱에 붙여 넣을 링크를 찍어 준다
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
LOG="${TMPDIR:-/tmp}/groundingsense"; mkdir -p "$LOG"
PY="$ROOT/hub/.venv/bin/python"
SCENE="${1:-섞기}"

line() { printf '%s\n' "────────────────────────────────────────────────────────────"; }
web_up() { curl -sf --max-time 1 http://127.0.0.1:3000/api/ingest >/dev/null 2>&1; }
lab_up() { curl -sf --max-time 1 http://127.0.0.1:8000/api/state >/dev/null 2>&1; }

# 1. 케어 서비스
if ! web_up; then
  echo "케어 서비스를 띄웁니다…"
  ( cd web && npm run build >"$LOG/build.log" 2>&1 ) || { echo "빌드 실패: $LOG/build.log"; exit 1; }
  ( cd web && nohup npx next start -H 0.0.0.0 -p 3000 >"$LOG/web.log" 2>&1 & )
  for _ in $(seq 1 40); do web_up && break; sleep 0.5; done
fi

# 2. 바깥 주소. 핫스팟은 QUIC 을 막는 곳이 많아 http2 로 고정한다.
if ! pgrep -f "cloudflared tunnel" >/dev/null; then
  echo "바깥 주소를 받는 중…"
  : > "$LOG/tunnel.log"
  nohup cloudflared tunnel --url http://127.0.0.1:3000 --protocol http2 --no-autoupdate >"$LOG/tunnel.log" 2>&1 &
fi
PUBLIC=""
for _ in $(seq 1 45); do
  PUBLIC=$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' "$LOG/tunnel.log" 2>/dev/null | head -1)
  [ -n "$PUBLIC" ] && break
  sleep 1
done
[ -z "$PUBLIC" ] && { echo "바깥 주소를 못 받았습니다. 인터넷을 확인해 주세요."; exit 1; }

# 3. 가짜 노드 + 센서 서버
"$ROOT/scripts/fake_sensors.sh" "$SCENE" >/dev/null 2>&1
for _ in $(seq 1 20); do lab_up && break; sleep 0.5; done

# 4. 계정 확인하고 센서 서버를 서비스에 붙인다
JAR="$LOG/cookies.txt"
curl -s -c "$JAR" -X POST "$PUBLIC/api/auth/login" -H 'Content-Type: application/json' \
  -d '{"phone":"01000001111","password":"grounding"}' >/dev/null 2>&1
if ! curl -s -b "$JAR" --max-time 15 "$PUBLIC/api/link" | grep -q '"code"'; then
  echo "시연용 계정을 만듭니다…"
  curl -s -c "$JAR" -X POST "$PUBLIC/api/auth/signup" -H 'Content-Type: application/json' \
    -d '{"name":"김순자","phone":"01000001111","password":"grounding","birth":"1948-03-11","gender":"여","zip":"48513","addr":"부산광역시 남구 용소로 45","addr_detail":"101동 1203호","health":"고혈압, 와파린 복용","home_name":"어머니 댁"}' >/dev/null 2>&1
fi

LINK=$(curl -s -b "$JAR" --max-time 15 "$PUBLIC/api/link" | "$PY" -c "import json,sys; print(json.load(sys.stdin)['url'])" 2>/dev/null)
KEY=$(curl -s -b "$JAR" --max-time 15 "$PUBLIC/api/hub" | "$PY" -c "import json,sys; print(json.load(sys.stdin)['hubs'][0]['key'])" 2>/dev/null)
[ -n "$KEY" ] && curl -s -X POST http://127.0.0.1:8000/api/cloud -H 'Content-Type: application/json' \
  -d "{\"url\":\"$PUBLIC/api/ingest\",\"key\":\"$KEY\"}" >/dev/null

# 5. 알려 주기
printf '%s' "$LINK" > "$LOG/link.txt"     # app_shots.sh 가 읽는다
line
echo "  앱에 넣을 링크"
echo "  $LINK"
line
echo "  웹으로 볼 주소   $PUBLIC"
echo "  로그인           010-0000-1111 / grounding"
echo "  지금 장면        $SCENE"
line
[ -n "$LINK" ] && "$PY" -c "import segno,sys; segno.make('$LINK').terminal(compact=True)" 2>/dev/null

# 아이폰에 그 주소를 박아 다시 넣는다. 앱을 열면 알아서 붙는다.
if [ -n "$LINK" ] && [ -f "$ROOT/app/ios/local.env" ]; then
  echo
  read -r -p "이 주소를 아이폰 앱에 박아 넣을까요? (엔터 = 예, n = 아니오) " ans
  case "${ans:-y}" in
    n|N) echo "건너뜁니다. 나중에:  ./scripts/app_link.sh '$LINK'" ;;
    *)   "$ROOT/scripts/app_link.sh" "$LINK" ;;
  esac
fi
echo
echo "  장면 바꾸기:  ./scripts/fake_sensors.sh 낙상"
echo "  이 창을 닫으면 바깥 주소가 사라집니다."
