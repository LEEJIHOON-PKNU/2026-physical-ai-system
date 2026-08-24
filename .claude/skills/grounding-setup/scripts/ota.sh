#!/usr/bin/env bash
# 재컴파일 후 Wi-Fi OTA 업로드 (USB 없이). v0.7 에서는 허브(IP 있는 보드)만 가능. 센서는 USB 로 flash_node.sh --role sensor.
#   bash scripts/ota.sh --ip 192.168.0.23 [--pass grounding] [--alert]
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
IP=""; OTA_PASS="grounding"; ALERT=0
while [ $# -gt 0 ]; do case "$1" in --ip) IP="$2"; shift 2;; --pass) OTA_PASS="$2"; shift 2;; --alert) ALERT=1; shift;; *) echo "unknown $1"; exit 1;; esac; done
[ -z "$IP" ] && { fail "--ip <노드 IP> (허브 페이지 /api/nodes 에서 확인)"; exit 1; }
if [ "$ALERT" = 1 ]; then DIR="$REPO/firmware/alert-unit"; FQBN="$ALERT_FQBN"; else DIR="$REPO/firmware/csi-node"; FQBN="$NODE_FQBN"; fi
[ -f "$DIR/secrets.h" ] || { fail "$DIR/secrets.h 없음 → 먼저 flash_node.sh"; exit 1; }
step "compile"
if [ "$ALERT" = 1 ]; then
  arduino-cli compile --fqbn "$FQBN" --build-path "$DIR/build" "$DIR" 2>&1 | tail -3
  BIN=$(ls "$DIR/build"/*.ino.bin | head -1)
else
  bash "$REPO/firmware/build.sh" hub 2>&1 | tail -2
  BIN="$REPO/firmware/out/hub.bin"
fi
[ -f "$BIN" ] || { fail "compile failed"; exit 1; }
step "OTA -> $IP"
ESPOTA=$(ls "$HOME/Library/Arduino15/packages/esp32/hardware/esp32/"*/tools/espota.py 2>/dev/null | head -1)
[ -z "$ESPOTA" ] && ESPOTA=$(ls "$HOME/.arduino15/packages/esp32/hardware/esp32/"*/tools/espota.py 2>/dev/null | head -1)
[ -z "$ESPOTA" ] && ESPOTA=$(ls "$LOCALAPPDATA/Arduino15/packages/esp32/hardware/esp32/"*/tools/espota.py 2>/dev/null | head -1)
if [ -n "$ESPOTA" ]; then
  if python3 "$ESPOTA" -i "$IP" -p 3232 -a "$OTA_PASS" -f "$BIN"; then ok "OTA done. 노드가 재부팅합니다 (약 10초)"; report "OTA $IP" ok "새 펌웨어/모델 전송 완료"; else report "OTA $IP" fail "espota 실패"; exit 1; fi
else
  arduino-cli upload -p "$IP" --fqbn "$FQBN" --input-dir "$DIR/build" --upload-field password="$OTA_PASS" "$DIR" && ok "OTA done"
fi
