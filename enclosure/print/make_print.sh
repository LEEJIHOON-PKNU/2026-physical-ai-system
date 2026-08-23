#!/usr/bin/env bash
# Rebuild the v2.5 print files for the Bambu Lab A1 mini (0.4 nozzle, Bambu PETG Basic black):
#   exports/*.stl -> plate A (cover + stand) and plate B (tray + coupon) single-plate projects
#                 -> CSI-NODE-PWR_v25_2plates.3mf (ONE project, plate 1 = B low parts, plate 2 = A tall parts)
#                 -> *_SLICED.3mf (same + G-code, for the microSD card)
# Coupon is printed roof-down (flipped: no supports at all); cover roof-up with a grid support block inside.
# Steps per plate: (1) CLI bundles the STLs into a 3mf with supports OFF (auto-arrange only works that way),
#   (2) tools/layout3mf.py writes the fixed plate layout, (3) tools/objsettings.py turns support off for
#   tray + stand + coupon, (4) tools/paint_blockers.py paints support blockers on the cover's window lintels,
#   (5) CLI slices with the real process (supports ON) and no auto-arrange.
# Then tools/merge_plates.py joins the plates (plate stride = bed width x 1.2 = 216 mm, as Bambu Studio does)
# and tools/gcode_check.py refuses to ship a file whose extrusion leaves the bed or whose start G-code is not
# the real A1 mini one.
#
# Two lessons baked in here (2026-08-22, after plate 2 printed badly):
#   * every preset given to the CLI must be FULLY RESOLVED (tools/resolve_preset.py): `--load-settings` applies
#     only the keys written in the file, it does not follow `inherits` chains or `include`d G-code templates,
#     so the sliced G-code carried the PrusaSlicer default start ("G1 Z5" -- no bed levelling, no purge line)
#     and, depending on the input, PrusaSlicer default speeds/line widths instead of the A1 mini ones;
#   * merge_plates.py must use Bambu's real plate stride (216 mm for a 180 mm bed, not 250), otherwise every
#     plate-2 object lands 34 mm to the right and the stand sits on the bed edge (X 129..179.4).
set -euo pipefail
cd "$(dirname "$0")"
B="/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
E=../exports
W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT
# Fully resolved presets for the CLI (see tools/resolve_preset.py): machine, process, filament.
M="$W/machine.json"; PR="$W/process.json"; FL="$W/filament.json"
python3 tools/resolve_preset.py "Bambu Lab A1 mini 0.4 nozzle" "$M" --type machine
python3 tools/resolve_preset.py petg_overrides.json "$PR"
python3 tools/resolve_preset.py petg_filament.json "$FL"

# build_plate <basename> <layout-json> <stl...>  -> <basename>.3mf (project) + <basename>_SLICED.3mf (G-code)
build_plate() {
  local name="$1" layout="$2"; shift 2
  echo "== $name"
  sed 's/"enable_support": "1"/"enable_support": "0"/' "$PR" > "$W/proc_nosupport.json"
  "$B" --debug 1 --load-settings "$M;$W/proc_nosupport.json" --load-filaments "$FL" \
       --arrange 1 --orient 0 --slice 0 --export-3mf base.3mf --outputdir "$W" "$@" 2>&1 | grep -E "error" || true
  python3 tools/layout3mf.py "$W/base.3mf" "$W/a.3mf" "$layout" | grep -v "^objects"
  python3 tools/objsettings.py "$W/a.3mf" "$W/b.3mf" | grep -v "^wrote"
  python3 tools/paint_blockers.py "$W/b.3mf" "$name.3mf" 8 | tail -1
  "$B" --debug 2 --load-settings "$M;$PR" --load-filaments "$FL" \
       --arrange 0 --orient 0 --slice 0 --export-3mf "${name}_SLICED.3mf" --outputdir "$W" "$name.3mf" 2>&1 | grep -E "NON_CRITICAL|error|conflict" | sed 's/.*\] //' || true
  mv "$W/${name}_SLICED.3mf" .
  python3 tools/sync_settings.py "${name}_SLICED.3mf" "$name.3mf" --ref "$M" "$PR" "$FL" --user petg_overrides.json petg_filament.json > /dev/null
  unzip -p "${name}_SLICED.3mf" Metadata/slice_info.config | grep -oE 'key="(prediction|weight|support_used)" value="[^"]*"' | tr '\n' ' '; echo
}
# Plate A (tall, ~30-34 mm): cover + stand.   Plate B (low, ~11-16 mm): tray + coupon (roof-down).
# Layout = ROT/ID + item translation; resulting plate positions (mm): tray & cover X 30-74 Y 6.5-173.5,
# stand X 95-145 Y 60-117, coupon X 100-144 Y 40-98 (gaps >= 20 mm, >= 6.5 mm from the bed edges).
build_plate CSI-NODE-PWR_v25_plateA_cover_stand '{"CSI-NODE-PWR_Enclosure_Cover.stl":["ROT",64.5,18.5],"CSI-NODE-PWR_Desk_Stand.stl":["ID",120.2,218.3]}' \
  "$E/CSI-NODE-PWR_Enclosure_Cover.stl" "$E/CSI-NODE-PWR_Desk_Stand.stl"
build_plate CSI-NODE-PWR_v25_plateB_tray_coupon '{"CSI-NODE-PWR_Enclosure_Tray.stl":["ROT",64.5,18.5],"CSI-NODE-PWR_Clearance_Coupon.stl":["MAT","0 1 0 1 0 0 0 0 -1",169.5,52.0,13.1]}' \
  "$E/CSI-NODE-PWR_Enclosure_Tray.stl" "$E/CSI-NODE-PWR_Clearance_Coupon.stl"

echo "== merge into ONE project with two plates (plate 1 = low parts, plate 2 = tall parts)"
python3 tools/merge_plates.py CSI-NODE-PWR_v25_2plates.3mf CSI-NODE-PWR_v25_plateB_tray_coupon.3mf CSI-NODE-PWR_v25_plateA_cover_stand.3mf
"$B" --debug 2 --load-settings "$M;$PR" --load-filaments "$FL" \
     --arrange 0 --orient 0 --slice 0 --export-3mf CSI-NODE-PWR_v25_2plates_SLICED.3mf --outputdir "$W" \
     CSI-NODE-PWR_v25_2plates.3mf 2>&1 | grep -E "NON_CRITICAL|error|conflict" | sed 's/.*\] //' || true
mv "$W/CSI-NODE-PWR_v25_2plates_SLICED.3mf" .
python3 tools/sync_settings.py CSI-NODE-PWR_v25_2plates_SLICED.3mf CSI-NODE-PWR_v25_2plates.3mf --ref "$M" "$PR" "$FL" --user petg_overrides.json petg_filament.json

echo "== check every sliced file (settings GUI-identical, extrusion inside the bed, real A1 mini start G-code)"
for f in CSI-NODE-PWR_v25_2plates_SLICED.3mf CSI-NODE-PWR_v25_plateA_cover_stand_SLICED.3mf CSI-NODE-PWR_v25_plateB_tray_coupon_SLICED.3mf; do
  python3 tools/gcode_check.py "$f" --margin 3 --ref "$M" "$PR" "$FL"
done
python3 tools/gcode_check.py CSI-NODE-PWR_v25_2plates_SLICED.3mf --margin 3 --png ../../docs/figures/print_layout > /dev/null
rm -f CSI-NODE-PWR_v25_plateA_cover_stand_SLICED.3mf CSI-NODE-PWR_v25_plateB_tray_coupon_SLICED.3mf   # the 2plates file carries both plates' G-code
echo "done -> CSI-NODE-PWR_v25_2plates.3mf (열어서 플레이트 1 -> 2 순서로 출력), *_SLICED.3mf (G-code 포함, microSD용)"
