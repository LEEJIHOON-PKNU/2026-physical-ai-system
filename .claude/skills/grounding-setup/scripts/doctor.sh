#!/usr/bin/env bash
# PC 상태 점검: 무엇이 있고 무엇이 없는지 한 번에.   bash scripts/doctor.sh
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
step "GroundingSense doctor  (repo: $REPO, os: $OS)"
have git && ok "git $(git --version | awk '{print $3}')" || fail "git 없음 → https://git-scm.com"
if have python3; then v=$(python3 -c 'import sys;print("%d.%d"%sys.version_info[:2])'); python3 -c 'import sys;sys.exit(0 if sys.version_info>=(3,11) else 1)' && ok "python3 $v" || warn "python3 $v (3.11 이상 권장)"; else fail "python3 없음 → https://python.org (3.12)"; fi
have uv && ok "uv $(uv --version | awk '{print $2}')" || warn "uv 없음 (없어도 됨, venv+pip 사용)"
have node && ok "node $(node --version) (대시보드용, 선택)" || warn "node 없음 (대시보드 web/ 에만 필요)"
if have arduino-cli; then
  ok "arduino-cli $(arduino-cli version 2>/dev/null | awk '{print $3}')"
  if arduino-cli core list 2>/dev/null | grep -q "esp32:esp32"; then
    cv=$(arduino-cli core list 2>/dev/null | awk '/esp32:esp32/{print $2}'); [ "$cv" = "$ESP32_CORE_VERSION" ] && ok "esp32 core $cv" || warn "esp32 core $cv (검증된 버전: $ESP32_CORE_VERSION)"
  else fail "esp32 core 없음 → scripts/firmware_setup.sh"; fi
  for lib in ArduinoJson PubSubClient "Adafruit SSD1306" "Adafruit NeoPixel"; do arduino-cli lib list 2>/dev/null | grep -q "^$lib " && ok "lib $lib" || warn "lib $lib 없음 → scripts/firmware_setup.sh"; done
  step "USB 보드 (arduino-cli board list)"; arduino-cli board list 2>/dev/null | sed 's/^/  /' | head -8
else fail "arduino-cli 없음 → scripts/firmware_setup.sh"; fi
step "펌웨어 설정 파일"
[ -f "$REPO/firmware/csi-node/secrets.h" ] && ok "firmware/csi-node/secrets.h 있음 (NODE_ID $(grep -E '^#define NODE_ID' "$REPO/firmware/csi-node/secrets.h" | awk '{print $3}'))" || warn "secrets.h 없음 (flash_node.sh가 만든다)"
step "랩 스테이션"
[ -x "$REPO/hub/.venv/bin/python" ] && ok "hub/.venv" || warn "hub/.venv 없음 → scripts/lab_setup.sh"
[ -x "$REPO/ml/.venv/bin/python" ] && ok "ml/.venv" || warn "ml/.venv 없음 → scripts/lab_setup.sh (학습용)"
[ -f "$REPO/hub/data/gsense.db" ] && ok "DB $(du -h "$REPO/hub/data/gsense.db" | cut -f1) (hub/data/gsense.db)" || warn "DB 아직 없음 (첫 세션 때 생성)"
step "네트워크"
case "$OS" in
  mac) ssid=$(ipconfig getsummary en0 2>/dev/null | awk -F': ' '/ SSID/{print $2}' | head -1); ip=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null);;
  linux) ssid=$(iwgetid -r 2>/dev/null); ip=$(hostname -I 2>/dev/null | awk '{print $1}');;
  *) ssid=$(netsh wlan show interfaces 2>/dev/null | awk -F': ' '/^ *SSID/{print $2}' | head -1); ip=$(ipconfig 2>/dev/null | awk '/IPv4/{print $NF}' | head -1);;
esac
[ -n "$ssid" ] && ok "Wi-Fi: $ssid  (노드도 같은 2.4 GHz SSID에 붙어야 함)" || warn "Wi-Fi SSID를 읽지 못함"
[ -n "$ip" ] && ok "이 PC IP: $ip  → 랩 스테이션 주소 http://$ip:8000  https://$ip:8443/collect" || warn "IP를 읽지 못함"
if have curl; then curl -s -m 2 http://groundingsense.local/api/health >/dev/null 2>&1 && ok "허브 노드 응답: http://groundingsense.local/" || warn "허브 노드(groundingsense.local) 응답 없음 (노드가 아직 꺼져 있으면 정상)"; fi
echo
