#!/usr/bin/env bash
# 발표 화면을 PDF 백업본으로 굽는다.
#
#     ./scripts/deck_pdf.sh
#
# 웹을 한 번 구워서 잠깐 띄우고, 화면을 한 단계씩 넘기며 찍어
# web/public/present/GroundingSense-deck.pdf 를 새로 만든다.
set -uo pipefail
cd "$(dirname "$0")/.."
PORT="${GS_PDF_PORT:-3100}"
LOG="${TMPDIR:-/tmp}/groundingsense"; mkdir -p "$LOG"

cleanup() { [ -n "${WEB_PID:-}" ] && kill "$WEB_PID" 2>/dev/null; }
trap cleanup EXIT INT TERM

python3 -c "import playwright, PIL" 2>/dev/null || {
  echo "먼저 한 번만 깔아 주세요:  python3 -m pip install --user playwright pillow"
  exit 1
}

echo "웹을 굽는 중…"
( cd web && npm run build ) > "$LOG/deck-pdf-build.log" 2>&1 || { echo "빌드 실패: $LOG/deck-pdf-build.log"; exit 1; }
( cd web && npx next start -p "$PORT" > "$LOG/deck-pdf-web.log" 2>&1 & echo $! > "$LOG/deck-pdf-web.pid" )
WEB_PID=$(cat "$LOG/deck-pdf-web.pid")
for _ in $(seq 1 60); do curl -sf --max-time 1 "http://127.0.0.1:$PORT/deck" >/dev/null && break; sleep 0.5; done
curl -sf --max-time 1 "http://127.0.0.1:$PORT/deck" >/dev/null || { echo "웹이 안 뜹니다: $LOG/deck-pdf-web.log"; exit 1; }

echo "화면을 한 장씩 찍는 중…"
python3 scripts/deck_pdf.py "http://127.0.0.1:$PORT" web/public/present/GroundingSense-deck.pdf
