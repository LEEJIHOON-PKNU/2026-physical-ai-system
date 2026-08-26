#!/usr/bin/env bash
# 케어 서버를 노트북에서 띄우고, 인터넷 어디서나 열리는 https 주소를 하나 받아 온다.
#
#   sh web/scripts/serve_care.sh
#
# 왜 이렇게 하나. 잠금화면 알림(웹 푸시)은 https 주소에서만 켜지고, 회원 정보는
# 사라지지 않는 곳에 있어야 한다. 이 스크립트는 노트북에서 서버를 돌리고
# cloudflared 가 만든 공개 https 주소로 그 서버를 밖에 내놓는다.
# 데이터베이스 파일은 ~/.groundingsense/care.db 에 남는다.
set -euo pipefail
cd "$(dirname "$0")/.."

PORT="${PORT:-3939}"
export GS_DATA_DIR="${GS_DATA_DIR:-$HOME/.groundingsense}"
mkdir -p "$GS_DATA_DIR"

# 푸시 키. 한 번 만들어 두면 이미 알림을 켠 기기가 서버를 다시 띄워도 그대로 산다.
if [ ! -f .env.local ] || ! grep -q VAPID_PUBLIC_KEY .env.local 2>/dev/null; then
  echo "== 푸시 키 만들기 (.env.local)"
  node -e 'const w=require("web-push"),k=w.generateVAPIDKeys();console.log("VAPID_PUBLIC_KEY="+k.publicKey);console.log("VAPID_PRIVATE_KEY="+k.privateKey)' >> .env.local
fi

echo "== 빌드"
npm run build >/dev/null

echo "== 서버 시작 (:$PORT, 데이터 $GS_DATA_DIR/care.db)"
npx next start -p "$PORT" > /tmp/gs-care-server.log 2>&1 &
SERVER=$!
trap 'kill $SERVER $TUNNEL 2>/dev/null || true' EXIT INT TERM
for _ in $(seq 1 40); do curl -sf "http://127.0.0.1:$PORT/api/ingest" >/dev/null && break; sleep 0.5; done

if ! command -v cloudflared >/dev/null 2>&1; then
  echo
  echo "cloudflared 가 없습니다.  brew install cloudflared  를 한 번 하면 공개 주소가 생깁니다."
  echo "지금은 같은 Wi-Fi 안에서만 열립니다:  http://$(ipconfig getifaddr en0 2>/dev/null || echo 127.0.0.1):$PORT"
  wait $SERVER
fi

echo "== 공개 주소 여는 중"
cloudflared tunnel --url "http://127.0.0.1:$PORT" --no-autoupdate > /tmp/gs-tunnel.log 2>&1 &
TUNNEL=$!
URL=""
for _ in $(seq 1 60); do
  URL=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' /tmp/gs-tunnel.log | head -1 || true)
  [ -n "$URL" ] && break
  sleep 1
done
[ -n "$URL" ] || { echo "!! 공개 주소를 받지 못했습니다. /tmp/gs-tunnel.log 를 보세요"; wait $SERVER; }

echo "$URL" > "$GS_DATA_DIR/public_url.txt"
cat <<EOF

────────────────────────────────────────────────
 케어 사이트   $URL
 허브에 넣을 주소   $URL/api/ingest
 허브 연결 키   사이트 로그인 후 내 정보 > 허브 연결에서 복사
────────────────────────────────────────────────
 폰에서 위 주소를 사파리로 열고 공유 > 홈 화면에 추가.
 그렇게 설치한 앱에서 알림 켜기를 누르면 앱을 닫아도 경보가 옵니다.
 이 창을 닫으면 주소가 사라집니다. 시연이 끝날 때까지 열어 두세요.
────────────────────────────────────────────────

EOF
python3 - "$URL" <<'PY' 2>/dev/null || true
import sys
try:
    import segno
    segno.make(sys.argv[1]).terminal(compact=True)
except ImportError:
    pass
PY
wait $SERVER
