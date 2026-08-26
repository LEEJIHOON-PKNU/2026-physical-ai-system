#!/usr/bin/env bash
# 발표용. 내 노트북이 슬라이드와 실시간 값을 같이 내보낸다.
#
#     ./scripts/present_up.sh
#
# 발표에 쓰는 노트북(내 것이 아니어도 된다)을 같은 핫스팟에 붙이고,
# 아래에 찍히는 주소 하나만 열면 슬라이드와 실시간 값이 같이 나온다.
# 인터넷은 필요 없다. 미러링도 필요 없다.
set -uo pipefail
cd "$(dirname "$0")/.."
PORT="${GS_WEB_PORT:-3000}"
HUB_PORT="${GS_API_PORT:-8000}"
PAGE="${1:-/deck}"
LOGDIR="${TMPDIR:-/tmp}/groundingsense"
mkdir -p "$LOGDIR"

say() { printf '%s\n' "$*"; }
line() { printf '%s\n' "────────────────────────────────────────────────────────────"; }

cleanup() { [ -n "${WEB_PID:-}" ] && kill "$WEB_PID" 2>/dev/null; }
trap cleanup EXIT INT TERM

# ---------------------------------------------------------------- 내 주소 찾기
LAN_IP=""
for IF in en0 en1 en2 en3 bridge100; do
  IP=$(ipconfig getifaddr "$IF" 2>/dev/null)
  [ -n "$IP" ] && { LAN_IP="$IP"; break; }
done
[ -z "$LAN_IP" ] && LAN_IP=$(hostname -I 2>/dev/null | awk '{print $1}')
if [ -z "$LAN_IP" ]; then
  say "네트워크 주소를 못 찾았습니다. 핫스팟이나 Wi-Fi 에 먼저 붙으세요."
  exit 1
fi
HUB_URL="http://$LAN_IP:$HUB_PORT"

# ---------------------------------------------------------------- 랩 스테이션 확인
if curl -sf --max-time 2 "http://127.0.0.1:$HUB_PORT/api/state" >/dev/null 2>&1; then
  say "랩 스테이션이 떠 있습니다. ($HUB_URL)"
else
  say "랩 스테이션이 안 떠 있습니다. 슬라이드는 그대로 되고 실시간 값만 비어 보입니다."
  say "띄우려면 다른 창에서:  cd hub && .venv/bin/python main.py"
fi

# ---------------------------------------------------------------- 웹 띄우기
say "슬라이드를 준비합니다…"
( cd web && npm run build >"$LOGDIR/present-build.log" 2>&1 )
if [ $? -ne 0 ]; then
  say "빌드에 실패했습니다. $LOGDIR/present-build.log 를 보세요."
  tail -20 "$LOGDIR/present-build.log"
  exit 1
fi
( cd web && npx next start -H 0.0.0.0 -p "$PORT" >"$LOGDIR/present-web.log" 2>&1 ) &
WEB_PID=$!

OK=0
for _ in $(seq 1 40); do
  curl -sf --max-time 2 "http://$LAN_IP:$PORT$PAGE" >/dev/null 2>&1 && { OK=1; break; }
  sleep 0.5
done
if [ "$OK" -ne 1 ]; then
  say "웹이 안 떴습니다. $LOGDIR/present-web.log 를 보세요."
  tail -20 "$LOGDIR/present-web.log"
  exit 1
fi

URL="http://$LAN_IP:$PORT$PAGE?hub=$HUB_URL"

line
say "  발표 노트북에서 열 주소"
say "  $URL"
line

if [ -x hub/.venv/bin/python ]; then
  hub/.venv/bin/python - "$URL" <<'PY' 2>/dev/null
import sys
try:
    import segno
    segno.make(sys.argv[1]).terminal(compact=True)
except Exception:
    pass
PY
fi

say ""
say "1. 발표에 쓸 노트북을 이 노트북과 같은 핫스팟에 붙입니다."
say "2. 그 노트북 브라우저에 위 주소를 그대로 칩니다. 주소 뒤 ?hub= 까지 같이 칩니다."
say "3. 한 번 열면 그 노트북이 허브 주소를 기억합니다. 다음부터는 http://$LAN_IP:$PORT$PAGE 만으로 됩니다."
say "4. F 로 전체 화면, 화살표로 넘깁니다."
say ""
say "안 열리면 핫스팟이 서로 다른 것이거나, 핫스팟이 기기끼리 못 보게 막은 것입니다."
say "그때는 발표 노트북 화면 대신 이 노트북을 미러링으로 띄우거나 PDF 백업본으로 갑니다."
line
say "  이 창을 닫으면 주소가 사라집니다. 발표가 끝날 때까지 열어 두세요."
line
wait "$WEB_PID"
