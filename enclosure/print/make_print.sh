#!/usr/bin/env bash
# Rebuild the v2.5 one-plate print for the Bambu Lab A1 mini (0.4 nozzle, Bambu PETG Basic black).
#   exports/*.stl  ->  CSI-NODE-PWR_v25_layout_input.3mf  ->  CSI-NODE-PWR_v25_A1mini_PETG_all.3mf (project)
#                                                          ->  CSI-NODE-PWR_v25_A1mini_PETG_all_SLICED.3mf (G-code inside)
# Coupon is printed roof-down (flipped: no supports at all); cover roof-up with a grid support block inside.
# Steps: (1) CLI bundles the STLs into a 3mf with supports OFF (auto-arrange only works that way),
#        (2) tools/layout3mf.py writes the fixed plate layout, (3) tools/objsettings.py turns support off
#        for tray + stand, (4) tools/paint_blockers.py paints support blockers on the cover's window
#        lintels, (5) CLI slices with the real process (supports ON) and no auto-arrange.
set -euo pipefail
cd "$(dirname "$0")"
B="/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
P="/Applications/BambuStudio.app/Contents/Resources/profiles/BBL"
M="$P/machine/Bambu Lab A1 mini 0.4 nozzle.json"
E=../exports
STL=("$E/CSI-NODE-PWR_Enclosure_Tray.stl" "$E/CSI-NODE-PWR_Enclosure_Cover.stl" "$E/CSI-NODE-PWR_Desk_Stand.stl" "$E/CSI-NODE-PWR_Clearance_Coupon.stl")
LAYOUT='{"CSI-NODE-PWR_Enclosure_Tray.stl":["ROT",40.5,18.5],"CSI-NODE-PWR_Enclosure_Cover.stl":["ROT",92.5,18.5],"CSI-NODE-PWR_Desk_Stand.stl":["ID",143.2,266.3],"CSI-NODE-PWR_Clearance_Coupon.stl":["MAT","0 1 0 1 0 0 0 0 -1",190.5,32.0,13.1]}'
W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT

# build_plate <basename> <layout-json> <stl...>  -> <basename>.3mf (project) + <basename>_SLICED.3mf (G-code)
build_plate() {
  local name="$1" layout="$2"; shift 2
  echo "== $name"
  sed 's/"enable_support": "1"/"enable_support": "0"/' petg_overrides.json > "$W/proc_nosupport.json"
  "$B" --debug 1 --load-settings "$M;$W/proc_nosupport.json" --load-filaments "$PWD/petg_filament.json" \
       --arrange 1 --orient 0 --slice 0 --export-3mf base.3mf --outputdir "$W" "$@" 2>&1 | grep -E "error" || true
  python3 tools/layout3mf.py "$W/base.3mf" "$W/a.3mf" "$layout" | grep -v "^objects"
  python3 tools/objsettings.py "$W/a.3mf" "$W/b.3mf" | grep -v "^wrote"
  python3 tools/paint_blockers.py "$W/b.3mf" "$name.3mf" 8 | tail -1
  "$B" --debug 2 --load-settings "$M;$PWD/petg_overrides.json" --load-filaments "$PWD/petg_filament.json" \
       --arrange 0 --orient 0 --slice 0 --export-3mf "${name}_SLICED.3mf" --outputdir "$W" "$name.3mf" 2>&1 | grep -E "NON_CRITICAL|error|conflict" | sed 's/.*\] //' || true
  mv "$W/${name}_SLICED.3mf" .
  unzip -p "${name}_SLICED.3mf" Metadata/slice_info.config | grep -oE 'key="(prediction|weight|support_used)" value="[^"]*"' | tr '\n' ' '; echo
}
# Plate A (tall, ~30-34 mm): cover + stand.   Plate B (low, ~11-16 mm): tray + coupon (roof-down).
build_plate CSI-NODE-PWR_v25_plateA_cover_stand '{"CSI-NODE-PWR_Enclosure_Cover.stl":["ROT",64.5,18.5],"CSI-NODE-PWR_Desk_Stand.stl":["ID",120.2,218.3]}' \
  "$E/CSI-NODE-PWR_Enclosure_Cover.stl" "$E/CSI-NODE-PWR_Desk_Stand.stl"
build_plate CSI-NODE-PWR_v25_plateB_tray_coupon '{"CSI-NODE-PWR_Enclosure_Tray.stl":["ROT",64.5,18.5],"CSI-NODE-PWR_Clearance_Coupon.stl":["MAT","0 1 0 1 0 0 0 0 -1",169.5,52.0,13.1]}' \
  "$E/CSI-NODE-PWR_Enclosure_Tray.stl" "$E/CSI-NODE-PWR_Clearance_Coupon.stl"

echo "1) bundle STLs (supports off, auto-arrange)  [all-in-one plate, kept for reference]"
sed 's/"enable_support": "1"/"enable_support": "0"/' petg_overrides.json > "$W/proc_nosupport.json"
"$B" --debug 1 --load-settings "$M;$W/proc_nosupport.json" --load-filaments "$PWD/petg_filament.json" \
     --arrange 1 --orient 0 --slice 0 --export-3mf base.3mf --outputdir "$W" "${STL[@]}" 2>&1 | grep -E "error" || true
echo "2-4) layout, per-object support off (tray, stand), window-lintel blockers (cover)"
python3 tools/layout3mf.py "$W/base.3mf" "$W/a.3mf" "$LAYOUT" | grep -v "^objects"
python3 tools/objsettings.py "$W/a.3mf" "$W/b.3mf"
python3 tools/paint_blockers.py "$W/b.3mf" CSI-NODE-PWR_v25_layout_input.3mf 8
echo "5) slice (supports on, fixed layout)"
"$B" --debug 2 --load-settings "$M;$PWD/petg_overrides.json" --load-filaments "$PWD/petg_filament.json" \
     --arrange 0 --orient 0 --slice 0 --export-3mf CSI-NODE-PWR_v25_A1mini_PETG_all_SLICED.3mf --outputdir "$W" \
     CSI-NODE-PWR_v25_layout_input.3mf 2>&1 | grep -E "NON_CRITICAL|error|conflict" | sed 's/.*\] //' || true
mv "$W/CSI-NODE-PWR_v25_A1mini_PETG_all_SLICED.3mf" .
# The project file the team opens in Bambu Studio: same content, the GUI re-slices it on demand.
cp CSI-NODE-PWR_v25_layout_input.3mf CSI-NODE-PWR_v25_A1mini_PETG_all.3mf
unzip -p CSI-NODE-PWR_v25_A1mini_PETG_all_SLICED.3mf Metadata/slice_info.config | grep -oE 'key="(prediction|weight|support_used)" value="[^"]*"' | tr '\n' ' '; echo
echo "done -> CSI-NODE-PWR_v25_A1mini_PETG_all.3mf (project), CSI-NODE-PWR_v25_A1mini_PETG_all_SLICED.3mf (SD card)"
echo "In Bambu Studio: 파일 › 가져오기 › 설정 가져오기 → petg_overrides.json (once), then pick '0.20mm PETG GroundingSense v25' and slice."
