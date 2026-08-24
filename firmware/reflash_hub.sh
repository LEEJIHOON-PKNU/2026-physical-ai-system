#!/usr/bin/env bash
# 허브 한 대만 다시 굽는다.  어느 보드가 허브인지 몰라도 된다 (MAC 으로 알아본다).
#
#   bash firmware/reflash_hub.sh                 # USB: 허브가 꽂히기를 기다렸다가 굽는다
#   bash firmware/reflash_hub.sh --ota           # 무선: 허브 주소를 찾아서 굽는다 (꽂을 필요 없음)
#   bash firmware/reflash_hub.sh --ota 192.168.0.42   # 무선, 주소를 아는 경우
#   bash firmware/reflash_hub.sh --wait 30       # USB 대기 시간(분), 기본 60
#
# 왜 필요한가: 허브가 Wi-Fi 에 붙는 즉시 블루투스를 끊어서, 설정 페이지가 허브 IP 를 읽지
# 못하고 groundingsense.local 링크만 내놓는다.  지금 펌웨어는 블루투스를 8초 더 열어 두므로,
# 다시 구우면 설정 페이지가 http://<허브IP> 를 자동으로 띄운다.
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILL="$REPO/.claude/skills/grounding-setup/scripts"
STATE="$REPO/.claude/skills/grounding-setup/state.json"

MODE=usb; OTA_IP=""; WAIT_MIN=60
while [ $# -gt 0 ]; do
  case "$1" in
    --ota) MODE=ota; shift; if [ $# -gt 0 ] && [[ "$1" =~ ^[0-9] ]]; then OTA_IP="$1"; shift; fi;;
    --wait) WAIT_MIN="$2"; shift 2;;
    -h|--help) awk 'NR>1 && /^#/ {sub(/^# ?/,""); print; next} NR>1 {exit}' "$0"; exit 0;;
    *) echo "모르는 인자: $1"; exit 1;;
  esac
done

HUB_MAC=$(python3 -c "import json;print(json.load(open('$STATE')).get('hub_mac',''))" 2>/dev/null)
[ -z "$HUB_MAC" ] && { echo "state.json 에 허브 MAC 이 없습니다. flash_node.sh --role hub 로 한 번 구운 적이 있어야 합니다."; exit 1; }
say(){ printf '%s %s\n' "$(date '+%H:%M:%S')" "$*"; }

# ---------------------------------------------------------------- 무선(OTA)
if [ "$MODE" = ota ]; then
  if [ -z "$OTA_IP" ]; then
    say "허브 주소를 찾는 중..."
    OTA_IP=$(python3 - <<'PY'
import json, urllib.request
def try_url(u, pick):
    try:
        d = json.load(urllib.request.urlopen(u, timeout=3)); return pick(d)
    except Exception: return None
ip = try_url("http://groundingsense.local/api/nodes",
             lambda d: next((n.get("ip") for n in d["nodes"].values()
                             if n.get("role") == "hub" and n.get("ip") not in (None, "0.0.0.0")), None))
if not ip:
    ip = try_url("http://127.0.0.1:8000/api/hub_snapshot",
                 lambda d: d["snapshot"].get("hub_addr") if d.get("ok") else None)
print(ip or "")
PY
)
  fi
  [ -z "$OTA_IP" ] && {
    echo "허브 주소를 못 찾았습니다."
    echo "  이 노트북이 허브와 같은 Wi-Fi 에 있는지 확인하고, 주소를 직접 주세요:"
    echo "    bash firmware/reflash_hub.sh --ota <허브IP>"
    echo "  허브 IP 는 공유기 관리 페이지의 접속 기기 목록에서 groundingsense 를 찾으면 나옵니다."
    exit 1; }
  # 컴파일에 1분을 쓰기 전에 그 주소가 정말 살아 있는지 먼저 두드린다.  탐색이 낡은 주소를
  # 물어오는 일이 있어서(전에 쓰던 IP 가 어딘가에 남아 있으면) 여기서 걸러 낸다.
  say "허브 $OTA_IP 에 닿는지 확인 중..."
  if ! curl -s -m 4 -o /dev/null "http://$OTA_IP/api/health"; then
    echo "  $OTA_IP 가 응답하지 않습니다 (낡은 주소이거나 다른 Wi-Fi 에 있습니다)."
    echo "  허브의 지금 주소를 확인해 다시 주세요:"
    echo "    bash firmware/reflash_hub.sh --ota <허브IP>"
    echo "  주소는 공유기 관리 페이지의 접속 기기 목록에서 groundingsense 를 찾으면 나옵니다."
    exit 1
  fi
  say "허브 $OTA_IP 에 무선으로 굽습니다 (약 1분, 보드를 꽂지 않아도 됩니다)"
  exec bash "$SKILL/ota.sh" --ip "$OTA_IP"
fi

# ---------------------------------------------------------------- USB
say "허브 $HUB_MAC 이 USB 로 꽂히기를 기다립니다 (최대 ${WAIT_MIN}분)"
say "아무 보드나 꽂으세요. 허브가 아니면 어떤 보드인지 알려 드리고 계속 기다립니다."
say "데이터가 통하는 USB-C 케이블이어야 합니다 (충전 전용은 안 보입니다). 멈추려면 Ctrl+C."
seen=""
END=$(( $(date +%s) + WAIT_MIN * 60 ))
while [ "$(date +%s)" -lt "$END" ]; do
  PORT=$(ls /dev/cu.usbmodem* 2>/dev/null | head -1)
  if [ -n "${PORT:-}" ]; then
    MAC=$(esptool --port "$PORT" --chip esp32c6 read-mac 2>/dev/null | awk '/^BASE MAC:/{b=toupper($NF)} /^MAC:/{if(!m)m=toupper($NF)} END{print (b?b:m)}')
    if [ -n "${MAC:-}" ]; then
      if [ "$MAC" = "$HUB_MAC" ]; then
        say "허브를 찾았습니다: $MAC ($PORT)"
        bash "$SKILL/flash_node.sh" --role hub --port "$PORT" --no-monitor
        rc=$?
        [ $rc -eq 0 ] && say "끝났습니다. 허브를 켜고 설정 페이지에서 Wi-Fi 를 넣으면 http://<허브IP> 링크가 자동으로 뜹니다." \
                      || say "굽기 실패 (exit $rc). BOOT 버튼을 누른 채 다시 꽂고 재실행해 보세요."
        exit $rc
      elif [ "$MAC" != "$seen" ]; then
        seen="$MAC"
        ROLE=$(python3 -c "
import json;b=json.load(open('$STATE'))['boards'].get('$MAC')
print(b['role'] if b else '기록에 없는 보드')" 2>/dev/null)
        say "이 보드는 $MAC = $ROLE 입니다. 허브가 아니니 다른 보드로 바꿔 주세요."
      fi
    fi
  else
    seen=""
  fi
  sleep 5
done
say "시간이 다 됐습니다. 다시 실행하거나 --ota 로 무선 업로드를 쓰세요."
exit 2
