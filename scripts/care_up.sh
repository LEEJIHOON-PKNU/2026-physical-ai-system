#!/usr/bin/env bash
# 케어 앱을 띄우고 폰에서 열 수 있는 https 주소를 받아 온다.
#
#     ./scripts/care_up.sh
#
# 핫스팟에 노트북과 폰이 같이 붙어 있는 상태를 전제로 한다.
# 잠금화면 알림은 https 에서만 켜지기 때문에 cloudflared 로 주소를 하나 받는다.
# 인터넷이 없으면 같은 핫스팟 안의 http 주소로 물러난다(알림은 못 쓰고 화면은 된다).
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
PORT="${GS_WEB_PORT:-3000}"
LOGDIR="${TMPDIR:-/tmp}/groundingsense"
mkdir -p "$LOGDIR"

say() { printf '%s\n' "$*"; }
line() { printf '%s\n' "────────────────────────────────────────────────────────────"; }

cleanup() {
  [ -n "${WEB_PID:-}" ] && kill "$WEB_PID" 2>/dev/null
  [ -n "${TUN_PID:-}" ] && kill "$TUN_PID" 2>/dev/null
}
trap cleanup EXIT INT TERM

# ---------------------------------------------------------------- 케어 앱
say "케어 앱을 준비합니다…"
( cd web && npm run build >"$LOGDIR/build.log" 2>&1 )
if [ $? -ne 0 ]; then
  say "빌드에 실패했습니다. $LOGDIR/build.log 를 보세요."
  tail -20 "$LOGDIR/build.log"
  exit 1
fi
( cd web && npx next start -H 0.0.0.0 -p "$PORT" >"$LOGDIR/web.log" 2>&1 ) &
WEB_PID=$!

for _ in $(seq 1 40); do
  curl -sf "http://127.0.0.1:$PORT/api/ingest" >/dev/null 2>&1 && break
  sleep 0.5
done

LAN_IP=$(ipconfig getifaddr en0 2>/dev/null || hostname -I 2>/dev/null | awk '{print $1}')
LAN_URL="http://${LAN_IP:-127.0.0.1}:$PORT"

# ---------------------------------------------------------------- 바깥 주소
PUBLIC=""
if command -v cloudflared >/dev/null 2>&1; then
  say "바깥에서 열 수 있는 주소를 받는 중…"
  # 핫스팟은 QUIC(UDP)을 막는 곳이 많다. 실제로 아이폰 핫스팟에서 quic 이 계속 끊겼다.
  # http2 는 TCP 라 그런 망에서도 붙는다.
  cloudflared tunnel --url "http://127.0.0.1:$PORT" --protocol http2 --no-autoupdate >"$LOGDIR/tunnel.log" 2>&1 &
  TUN_PID=$!
  for _ in $(seq 1 40); do
    PUBLIC=$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' "$LOGDIR/tunnel.log" 2>/dev/null | head -1)
    [ -n "$PUBLIC" ] && break
    sleep 1
  done
fi

BASE="${PUBLIC:-$LAN_URL}"

line
if [ -n "$PUBLIC" ]; then
  say "  폰에서 열 주소   $PUBLIC"
  say "  (같은 핫스팟 안에서는 $LAN_URL 도 됩니다)"
  say "  잠금화면 알림이 켜집니다."
else
  say "  폰에서 열 주소   $LAN_URL"
  say "  인터넷이 없어 https 주소를 못 받았습니다."
  say "  화면 경보와 사이렌은 되지만 잠금화면 알림은 안 켜집니다."
fi
line

# 폰으로 찍어서 열 수 있게
if [ -x hub/.venv/bin/python ]; then
  hub/.venv/bin/python - "$BASE" <<'PY' 2>/dev/null
import sys
try:
    import segno
    segno.make(sys.argv[1]).terminal(compact=True)
except Exception:
    pass
PY
fi

say ""
say "1. 폰이나 노트북에서 위 주소를 열고 가입합니다."
say "2. 내 정보 > 허브 연결에서 hub_ 로 시작하는 키를 복사합니다."
say "3. 아래에 붙여 넣으면 랩 스테이션이 이 앱으로 상태를 올리기 시작합니다."
say ""

# ---------------------------------------------------------------- 랩 스테이션 붙이기
while true; do
  printf '허브 연결 키 (그냥 엔터 = 건너뛰기): '
  read -r KEY || break
  [ -z "$KEY" ] && break
  RES=$(curl -s -X POST http://127.0.0.1:8000/api/cloud \
        -H 'Content-Type: application/json' \
        -d "{\"url\":\"$BASE/api/ingest\",\"key\":\"$KEY\"}" 2>/dev/null)
  if printf '%s' "$RES" | grep -q '"enabled": *true'; then
    say "붙었습니다. 랩 스테이션이 $BASE 로 상태를 올립니다."
    break
  fi
  say "랩 스테이션(http://127.0.0.1:8000)이 안 떠 있거나 키가 틀렸습니다."
  say "먼저 다른 창에서 hub 를 띄우세요:  cd hub && .venv/bin/python main.py"
done

line
say "  이 창을 닫으면 주소가 사라집니다. 시연이 끝날 때까지 열어 두세요."
line
wait "$WEB_PID"
