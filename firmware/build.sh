#!/usr/bin/env bash
# Build the two node binaries from the one source tree.
#   firmware/build.sh hub | sensor | all        -> firmware/out/hub.bin, firmware/out/sensor.bin
#   firmware/build.sh sensor --upload /dev/cu.usbmodemXXXX    (build, then flash that port)
# The role is a compile flag (config.h GS_ROLE) passed through compiler.cpp.extra_flags, so
# the ESP32 core's own USB-CDC flags are untouched.  Each role has its own build dir.
# out/<role>_merged.bin is the single-file image (offset 0x0) for teammates / web flashers.
set -euo pipefail
cd "$(dirname "$0")"
SKETCH="$PWD/csi-node"
FQBN="esp32:esp32:XIAO_ESP32C6:PartitionScheme=no_ota"      # size-check limit only; partitions.csv (OTA x2) is what gets flashed
MAX_BIN=1966080                                               # one OTA slot (0x1E0000)
ROLES=""; PORT=""
while [ $# -gt 0 ]; do case "$1" in
  hub|sensor) ROLES="$ROLES $1"; shift;; all) ROLES="hub sensor"; shift;;
  --upload) PORT="$2"; shift 2;;
  *) echo "usage: build.sh hub|sensor|all [--upload PORT]"; exit 1;; esac; done
[ -z "$ROLES" ] && ROLES="hub sensor"
mkdir -p out
CORE=$( (ls -d "$HOME/Library/Arduino15/packages/esp32/hardware/esp32/"* "$HOME/.arduino15/packages/esp32/hardware/esp32/"* 2>/dev/null || true) | head -1)
BOOT_APP0="$CORE/tools/partitions/boot_app0.bin"

for ROLE in $ROLES; do
  case "$ROLE" in hub) N=1;; sensor) N=2;; esac
  if [ "$ROLE" = hub ] && [ ! -f "$SKETCH/secrets.h" ]; then
    cp "$SKETCH/secrets.h.example" "$SKETCH/secrets.h"
    echo "!! csi-node/secrets.h was missing -> copied the example (Wi-Fi is left empty on purpose: the hub takes it over Bluetooth)"
  fi
  BUILD="$SKETCH/build-$ROLE"
  echo "== compile $ROLE (GS_ROLE=$N)"
  arduino-cli compile --fqbn "$FQBN" --build-property "compiler.cpp.extra_flags=-DGS_ROLE=$N" \
      --build-path "$BUILD" --warnings default "$SKETCH" 2>&1 | grep -Ev "^\s*$" | tail -6
  BIN="$BUILD/csi-node.ino.bin"
  [ -f "$BIN" ] || { echo "!! $ROLE: compile failed"; exit 1; }
  SIZE=$(stat -f%z "$BIN" 2>/dev/null || stat -c%s "$BIN")
  [ "$SIZE" -lt "$MAX_BIN" ] || { echo "!! $ROLE: $SIZE B does not fit one OTA slot ($MAX_BIN)"; exit 1; }
  cp "$BIN" "out/$ROLE.bin"
  if command -v esptool >/dev/null 2>&1 && [ -f "$BOOT_APP0" ]; then
    SUB=merge_bin; esptool version 2>/dev/null | grep -qE "^v?[5-9]" && SUB=merge-bin
    esptool --chip esp32c6 $SUB -o "out/${ROLE}_merged.bin" --flash-mode dio --flash-size 4MB \
      0x0 "$BUILD/csi-node.ino.bootloader.bin" 0x8000 "$BUILD/csi-node.ino.partitions.bin" 0xe000 "$BOOT_APP0" 0x10000 "$BIN" >/dev/null 2>&1 \
      || esptool --chip esp32c6 $SUB -o "out/${ROLE}_merged.bin" --flash_mode dio --flash_size 4MB \
      0x0 "$BUILD/csi-node.ino.bootloader.bin" 0x8000 "$BUILD/csi-node.ino.partitions.bin" 0xe000 "$BOOT_APP0" 0x10000 "$BIN" >/dev/null 2>&1 \
      || echo "   (merged image skipped: esptool merge failed)"
  fi
  echo "   -> out/$ROLE.bin  $SIZE B  ($(( SIZE * 100 / MAX_BIN ))% of one OTA slot)"
done

if [ -n "$PORT" ]; then
  set -- $ROLES; ROLE="$1"
  [ $# -eq 1 ] || { echo "!! --upload needs exactly one role"; exit 1; }
  echo "== upload $ROLE -> $PORT"
  arduino-cli upload -p "$PORT" --fqbn "$FQBN" --input-dir "$SKETCH/build-$ROLE" "$SKETCH" 2>&1 | tail -3
fi
