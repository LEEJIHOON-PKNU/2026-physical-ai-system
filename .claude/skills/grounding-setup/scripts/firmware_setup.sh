#!/usr/bin/env bash
# arduino-cli + esp32 core 3.3.8 + libraries.   bash scripts/firmware_setup.sh
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
set -e
step "arduino-cli"
if ! have arduino-cli; then
  case "$OS" in
    mac) have brew && brew install arduino-cli || { mkdir -p "$HOME/.local/bin"; curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | BINDIR="$HOME/.local/bin" sh; export PATH="$HOME/.local/bin:$PATH"; };;
    linux) mkdir -p "$HOME/.local/bin"; curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | BINDIR="$HOME/.local/bin" sh; export PATH="$HOME/.local/bin:$PATH";;
    windows) have winget && winget install --id ArduinoSA.CLI -e --accept-source-agreements --accept-package-agreements || { echo "https://arduino.github.io/arduino-cli/latest/installation/ 에서 Windows zip을 받아 PATH에 넣으세요"; exit 1; }; echo "새 Git Bash 창을 열고 다시 실행하세요"; exit 0;;
  esac
fi
ok "arduino-cli $(arduino-cli version | awk '{print $3}')"
step "esp32 core $ESP32_CORE_VERSION"
arduino-cli config init --overwrite >/dev/null 2>&1 || true
arduino-cli config add board_manager.additional_urls "$ARDUINO_URL" >/dev/null 2>&1 || true
arduino-cli core update-index >/dev/null
cur=$(arduino-cli core list 2>/dev/null | awk '/esp32:esp32/{print $2}')
if [ "$cur" != "$ESP32_CORE_VERSION" ]; then arduino-cli core install "esp32:esp32@$ESP32_CORE_VERSION"; fi
ok "esp32 core $(arduino-cli core list | awk '/esp32:esp32/{print $2}')"
step "libraries"
arduino-cli lib install "ArduinoJson@7.4.2" "PubSubClient@2.8" "Adafruit SSD1306" "Adafruit GFX Library" "Adafruit NeoPixel" "Adafruit BusIO" >/dev/null
arduino-cli lib list | grep -E "ArduinoJson|PubSubClient|Adafruit (SSD1306|GFX|NeoPixel)" | sed 's/^/  /'
step "host DSP self-test (no board needed)"
if have c++ || have g++; then (cd "$REPO/firmware/csi-node" && ${CXX:-c++} -std=c++17 -O2 -I. hosttest/dsp_test.cpp -o /tmp/gs_dsp_test && /tmp/gs_dsp_test | tail -1); else warn "C++ 컴파일러 없음 (선택: macOS는 xcode-select --install)"; fi
step "done → 다음: bash scripts/flash_node.sh --role hub --port <PORT>   (허브 Wi-Fi 는 굽지 않고 블루투스로 넣는다. 센서는 --role sensor --port <PORT> 만)"
