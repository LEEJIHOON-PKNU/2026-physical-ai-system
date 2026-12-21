#!/usr/bin/env bash
# Shared helpers: locate the repo, pretty output, OS detection.
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
find_repo() {
  local c
  for c in "$SKILL_DIR/../../.." "$(cat "$SKILL_DIR/repo_path.txt" 2>/dev/null)" "$PWD/GroundingSense" "$PWD" "$PWD/.."; do
    [ -n "$c" ] && [ -f "$c/firmware/csi-node/csi-node.ino" ] && { cd "$c" && pwd; return 0; }
  done
  return 1
}
REPO="$(find_repo)" || { echo "!! GroundingSense 레포를 찾지 못했습니다. git clone https://github.com/pukyong-Grounding/2026-physical-ai-system.git 후 그 폴더에서 실행하세요."; exit 2; }
OS="$(uname -s 2>/dev/null || echo unknown)"
case "$OS" in Darwin) OS=mac;; Linux) OS=linux;; MINGW*|MSYS*|CYGWIN*) OS=windows;; esac
ok()   { printf '  \033[32m✔\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }
fail() { printf '  \033[31m✘\033[0m %s\n' "$*"; }
step() { printf '\n\033[1m== %s\033[0m\n' "$*"; }
have() { command -v "$1" >/dev/null 2>&1; }
ARDUINO_URL="https://espressif.github.io/arduino-esp32/package_esp32_index.json"
ESP32_CORE_VERSION="3.3.8"
NODE_FQBN="esp32:esp32:XIAO_ESP32C6:PartitionScheme=no_ota"
ALERT_FQBN="esp32:esp32:XIAO_ESP32S3"

LOGDIR="$SKILL_DIR/logs"; mkdir -p "$LOGDIR"
# run_logged <name> <cmd...> : run a command, tee to a log file, return its status; sets LAST_LOG
run_logged() { local name="$1"; shift; LAST_LOG="$LOGDIR/$name-$(date +%Y%m%d-%H%M%S).log"; "$@" 2>&1 | tee "$LAST_LOG"; return "${PIPESTATUS[0]}"; }
report() { bash "$SKILL_DIR/scripts/report.sh" "$@" || true; }
