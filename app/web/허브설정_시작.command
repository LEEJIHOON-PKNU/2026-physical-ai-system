#!/bin/sh
# GroundingSense 허브 설정 도구 (맥) — 이 파일을 더블클릭하면 크롬이 열립니다.
# 웹 블루투스는 https 또는 localhost 에서만 동작해서, 조그만 로컬 서버를 하나 띄웁니다.
cd "$(dirname "$0")"
PORT=8642
if ! nc -z 127.0.0.1 $PORT 2>/dev/null; then
  (python3 -m http.server $PORT --bind 127.0.0.1 >/dev/null 2>&1 &)
  sleep 1
fi
open -a "Google Chrome" "http://localhost:$PORT" 2>/dev/null \
  || open -a "Microsoft Edge" "http://localhost:$PORT" 2>/dev/null \
  || { echo "크롬이 없어요 — 아무 브라우저로 열지만, 블루투스는 Chrome/Edge에서만 됩니다."; open "http://localhost:$PORT"; }
