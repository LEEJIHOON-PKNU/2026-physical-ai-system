#!/usr/bin/env bash
# 발표 한 줄. 슬라이드를 바깥에서 열리는 주소 하나로 내보낸다.
#
#     ./scripts/deck_up.sh
#
# 하는 일
#   1) 웹을 굽고 띄운다 (127.0.0.1:3000)
#   2) 바깥에서 열리는 https 주소를 받는다 (cloudflared)
#   3) 발표 화면과 대본 주소를 찍어 준다
#
# 시연은 실물로 한다. 시연 장은 "시연 화면입니다" 한 장이고, 아이패드로
# 방 안을 비추던 /stage 스트리밍은 쓰지 않는다 (ReviewDeck 의 SHOW_SCREENS).
set -uo pipefail
cd "$(dirname "$0")/.."
PORT="${GS_WEB_PORT:-3000}"
LOG="${TMPDIR:-/tmp}/groundingsense"; mkdir -p "$LOG"

line() { printf '%s\n' "────────────────────────────────────────────────────────────"; }
up() { curl -sf --max-time 1 "http://127.0.0.1:$PORT/deck" >/dev/null 2>&1; }

cleanup() {
  [ -n "${TUN_PID:-}" ] && kill "$TUN_PID" 2>/dev/null
  [ -n "${WEB_PID:-}" ] && kill "$WEB_PID" 2>/dev/null
}
trap cleanup EXIT INT TERM

if ! up; then
  echo "웹을 굽는 중…"
  ( cd web && npx next build ) > "$LOG/deck-build.log" 2>&1 || { echo "빌드 실패: $LOG/deck-build.log"; exit 1; }
  ( cd web && npx next start -H 0.0.0.0 -p "$PORT" > "$LOG/deck-web.log" 2>&1 & echo $! > "$LOG/deck-web.pid" )
  WEB_PID=$(cat "$LOG/deck-web.pid")
  for _ in $(seq 1 60); do up && break; sleep 0.5; done
  up || { echo "웹이 안 뜹니다: $LOG/deck-web.log"; exit 1; }
fi
echo "웹 준비됨 (127.0.0.1:$PORT)"

echo "바깥 주소를 받는 중…"
: > "$LOG/deck-tunnel.log"
cloudflared tunnel --url "http://127.0.0.1:$PORT" --no-autoupdate > "$LOG/deck-tunnel.log" 2>&1 &
TUN_PID=$!

URL=""
for _ in $(seq 1 60); do
  URL=$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' "$LOG/deck-tunnel.log" 2>/dev/null | head -1)
  [ -n "$URL" ] && break
  sleep 1
done
[ -z "$URL" ] && { echo "바깥 주소를 못 받았습니다. 인터넷을 확인해 주세요."; exit 1; }
for _ in $(seq 1 40); do grep -q 'Registered tunnel connection' "$LOG/deck-tunnel.log" && break; sleep 1; done

line
echo "  발표 화면 (공용 노트북에서 열기)"
echo "  $URL/deck"
line
echo "  발표 대본 (여기서 넘기면 발표 화면도 같이 넘어갑니다)"
echo "  $URL/script"
line
"$PWD/hub/.venv/bin/python" -c "import segno; segno.make('$URL/deck').terminal(compact=True)" 2>/dev/null
echo
echo "  이 창을 닫으면 주소가 사라집니다. 발표가 끝날 때까지 열어 두세요."
wait "$TUN_PID"
