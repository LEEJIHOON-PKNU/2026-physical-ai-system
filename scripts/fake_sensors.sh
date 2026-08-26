#!/usr/bin/env bash
# 진짜 노드 없이 앱을 시험한다. 가짜 노드 4대가 진짜와 같은 형식으로 값을 쏜다.
#
#     ./scripts/fake_sensors.sh            지금 무엇이 돌고 있는지
#     ./scripts/fake_sensors.sh 걷기        방 안에서 걷는 상황
#     ./scripts/fake_sensors.sh 낙상        쓰러지는 상황 (앱이 붉어진다)
#     ./scripts/fake_sensors.sh 쉬는중      가만히 있는 상황
#     ./scripts/fake_sensors.sh 빈방        아무도 없는 상황
#     ./scripts/fake_sensors.sh 섞기        위를 번갈아 (기본)
#     ./scripts/fake_sensors.sh 끄기        가짜 노드만 멈춤
set -u
cd "$(dirname "$0")/.."
ROOT="$PWD"
LOG="${TMPDIR:-/tmp}/groundingsense"
mkdir -p "$LOG"

case "${1:-}" in
  빈방|empty)   S=empty ;;
  쉬는중|still) S=still ;;
  걷기|walk)    S=walk ;;
  낙상|fall)    S=fall ;;
  섞기|mixed)   S=mixed ;;
  끄기|off)     S=off ;;
  "")           S=status ;;
  *)            echo "모르는 장면: $1  (빈방·쉬는중·걷기·낙상·섞기·끄기)"; exit 1 ;;
esac

ip() { ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo 127.0.0.1; }
# 프로세스 이름으로 찾으면 어떻게 띄웠느냐에 따라 놓친다. 실제로 답하는지로 본다.
up() { curl -sf --max-time 1 http://127.0.0.1:8000/api/state >/dev/null 2>&1; }

if [ "$S" = "status" ]; then
  pgrep -f "gsense.simulator" >/dev/null && echo "가짜 노드: 돌고 있음" || echo "가짜 노드: 꺼짐"
  up && echo "센서 서버: 돌고 있음" || echo "센서 서버: 꺼짐"
  curl -s --max-time 3 "http://127.0.0.1:8000/api/state" \
    | "$ROOT/hub/.venv/bin/python" -c "import json,sys; d=json.load(sys.stdin); print('지금 상태:', d['state'], '· 노드', d.get('nodes_online'), '대')" 2>/dev/null \
    || echo "센서 서버에 닿지 않습니다"
  echo "앱에 넣을 주소: http://$(ip):8000"
  exit 0
fi

pkill -f "gsense.simulator" 2>/dev/null
if [ "$S" = "off" ]; then echo "가짜 노드를 멈췄습니다."; exit 0; fi

# 센서 서버(랩 스테이션)가 꺼져 있으면 같이 띄운다.
if ! up; then
  echo "센서 서버를 띄웁니다…"
  ( cd hub && GS_MQTT=0 GS_HTTPS_PORT=0 nohup .venv/bin/python main.py > "$LOG/lab.log" 2>&1 & )
  for _ in $(seq 1 20); do
    up && break
    sleep 0.5
  done
fi

( cd hub && nohup .venv/bin/python -m gsense.simulator --nodes 4 --hz 50 --scenario "$S" > "$LOG/sim.log" 2>&1 & )
sleep 3

echo "가짜 노드 4대가 '$S' 장면으로 값을 쏘고 있습니다."
echo "앱에 넣을 주소: http://$(ip):8000"
echo "(앱에서 설정 > 우리 집 센서 찾기 를 누르면 알아서 찾습니다)"
