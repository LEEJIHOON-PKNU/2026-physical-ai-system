#!/usr/bin/env bash
# Build the v2.7 print files for the Bambu Lab A1 mini (0.4 nozzle, Bambu PETG Basic black).
#
#   stl/*.stl  ->  CSI-NODE_v27_coupon.3mf   the clearance coupon: print this ONE first
#              ->  CSI-NODE_v27_node.3mf     one node: tray + cover + desk stand
#              ->  *_SLICED.3mf              the same plus G-code, for the microSD card
#
# No supports anywhere.  v2.6 needed grid support inside the cover, a support blocker painted on
# every window lintel, and two plates to keep tall parts apart.  v2.7 has no windows, no stepped
# roof, and a cover that prints roof-down, so every overhang in the family is either
# self-supporting or a bridge under 12 mm.  That is why layout3mf / objsettings / paint_blockers /
# merge_plates are gone: with support off the CLI's own arrange places the parts, and
# tools/gcode_check.py proves where they landed.
#
# Two v2.6 lessons are kept, because they still bite:
#   * every preset handed to the CLI must be FULLY RESOLVED (tools/resolve_preset.py).
#     `--load-settings` applies only the keys written in the file; it does not follow `inherits`
#     chains or `include`d G-code templates, so an unresolved machine preset ships the
#     PrusaSlicer default start G-code ("G1 Z5" -- no bed levelling, no purge line).
#   * slicing has to happen in two passes.  Slicing straight from STLs leaves the machine's
#     acceleration limits at the CLI's defaults (6000 instead of 20000); exporting a project
#     first and slicing THAT gets the printer profile applied.  gcode_check catches it either way.
set -euo pipefail
cd "$(dirname "$0")"
B="/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT

M="$W/machine.json"; PR="$W/process.json"; FL="$W/filament.json"
python3 tools/resolve_preset.py "Bambu Lab A1 mini 0.4 nozzle" "$M" --type machine
python3 tools/resolve_preset.py petg_process.json "$PR"
python3 tools/resolve_preset.py petg_filament.json "$FL"

# build_plate <basename> <stl...>
build_plate() {
  local name="$1"; shift
  echo "== $name"
  "$B" --debug 1 --load-settings "$M;$PR" --load-filaments "$FL" \
       --arrange 1 --orient 0 --slice 0 --export-3mf "$name.3mf" --outputdir "$W" "$@" \
       2>&1 | grep -E "error" || true
  mv "$W/$name.3mf" .
  "$B" --debug 2 --load-settings "$M;$PR" --load-filaments "$FL" \
       --arrange 0 --orient 0 --slice 0 --export-3mf "${name}_SLICED.3mf" --outputdir "$W" \
       "$name.3mf" 2>&1 | grep -E "NON_CRITICAL|error|conflict" | sed 's/.*\] //' || true
  mv "$W/${name}_SLICED.3mf" .
  python3 tools/sync_settings.py "${name}_SLICED.3mf" "$name.3mf" \
          --ref "$M" "$PR" "$FL" --user petg_process.json petg_filament.json > /dev/null
  python3 tools/gcode_check.py "${name}_SLICED.3mf" --margin 3 --ref "$M" "$PR" "$FL"
  unzip -p "${name}_SLICED.3mf" Metadata/slice_info.config \
    | grep -oE 'key="(prediction|weight|support_used)" value="[^"]*"' | tr '\n' ' '; echo
}

build_plate CSI-NODE_v27_coupon stl/CSI-NODE_Clearance_Coupon.stl
build_plate CSI-NODE_v27_node   stl/CSI-NODE_Enclosure_Tray.stl \
                                stl/CSI-NODE_Enclosure_Cover.stl \
                                stl/CSI-NODE_Desk_Stand.stl

python3 tools/gcode_check.py CSI-NODE_v27_node_SLICED.3mf --margin 3 \
        --png ../../docs/figures/print_layout > /dev/null
echo "done -> 쿠폰 먼저 한 번, 그다음 노드 판을 노드 수만큼"
