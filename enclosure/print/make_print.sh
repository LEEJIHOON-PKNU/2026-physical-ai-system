#!/usr/bin/env bash
# Build the v2.7 print files for the Bambu Lab A1 mini (0.4 nozzle, Bambu PETG Basic black).
#
#   stl/*.stl  ->  CSI-NODE_v27_coupon.3mf   the clearance coupon: print this ONE first
#              ->  CSI-NODE_v27_node.3mf     one node: tray + cover + desk stand
#              ->  CSI-NODE_v27_node_x2_stand_x4.3mf   two nodes plus four spare stands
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

# 판 배치는 tools/layout.py 가 줄을 직접 짠다(--pack).  자동 배치의 자리를 유지한 채 벌리는
# 예전 방식은 부품이 늘어날수록 간격이 줄어든다(10개짜리 판에서 3.7 mm).  줄을 새로 짜면
# 같은 판이 8.1 mm 이고, 여유가 있는 판은 18~20 mm 까지 벌어진다.  틀린 배치는 슬라이서가
# conflict 로 거절하고 gcode_check 가 베드 밖을 잡아내므로, 이 선택도 검사를 받는다.
PACK=${PACK:-1}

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
  # 자동 배치는 부품을 2.42 mm 만 띄운다.  베드는 180 x 180 인데 판은 그 절반도 안 쓰므로
  # 자리를 벌려 준다.  형상도 설정도 아닌 build item 의 좌표만 다시 쓴 뒤, 두 번째 패스를
  # --arrange 0 으로 돌려 그 자리를 그대로 굳힌다.
  python3 tools/layout.py "$name.3mf" "$W/$name.laid.3mf" --gap "${GAP:-8}" ${PACK:+--pack}
  mv "$W/$name.laid.3mf" "$name.3mf"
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

# 받침만.  트레이와 뚜껑은 그대로 쓰면서 스탠드만 다시 뽑을 때 쓴다.
build_plate CSI-NODE_v27_stand    stl/CSI-NODE_Desk_Stand.stl
build_plate CSI-NODE_v27_stand_x4 stl/CSI-NODE_Desk_Stand.stl \
                                  stl/CSI-NODE_Desk_Stand.stl \
                                  stl/CSI-NODE_Desk_Stand.stl \
                                  stl/CSI-NODE_Desk_Stand.stl

# 노드 두 대분을 한 판에.  4대를 뽑으려면 판을 네 번 거는 대신 두 번이면 된다(약 20분 절약이
# 아니라, 사람이 프린터 앞에 가는 횟수가 반으로 준다).  CLI 의 자동 배치는 같은 파일을 여러 번
# 주면 실패하므로 이름이 다른 사본을 만들어 넘긴다.  세 대분은 베드에 배치되지 않는다.
D="$W/dup"; mkdir -p "$D"
for i in 1 2; do
  cp stl/CSI-NODE_Enclosure_Tray.stl  "$D/Tray$i.stl"
  cp stl/CSI-NODE_Enclosure_Cover.stl "$D/Cover$i.stl"
done
for i in 1 2 3 4 5 6; do
  cp stl/CSI-NODE_Desk_Stand.stl      "$D/Stand$i.stl"
done
build_plate CSI-NODE_v27_node_x2 "$D/Tray1.stl" "$D/Cover1.stl" "$D/Stand1.stl" \
                                 "$D/Tray2.stl" "$D/Cover2.stl" "$D/Stand2.stl"

# 2세트 + 받침 2개.  노드 4대에 받침 4개면 충분할 때(여분 없음) 이쪽이 1시간 반 빠르다.
build_plate CSI-NODE_v27_node_x2_stand_x2 \
        "$D/Tray1.stl" "$D/Cover1.stl" "$D/Tray2.stl" "$D/Cover2.stl" \
        "$D/Stand1.stl" "$D/Stand2.stl" "$D/Stand3.stl" "$D/Stand4.stl"

# 2세트 + 여분 받침 4개를 한 판에.  부품이 열 개라 줄을 직접 짜야 8 mm 가 나온다.
# 받침 세 개씩 두 줄이 위, 트레이와 뚜껑 두 개씩 두 줄이 아래로 간다.
build_plate CSI-NODE_v27_node_x2_stand_x4 \
        "$D/Tray1.stl" "$D/Cover1.stl" "$D/Tray2.stl" "$D/Cover2.stl" \
        "$D/Stand1.stl" "$D/Stand2.stl" "$D/Stand3.stl" \
        "$D/Stand4.stl" "$D/Stand5.stl" "$D/Stand6.stl"

python3 tools/gcode_check.py CSI-NODE_v27_node_SLICED.3mf --margin 3 \
        --png ../../docs/figures/print_layout > /dev/null
python3 tools/gcode_check.py CSI-NODE_v27_node_x2_stand_x4_SLICED.3mf --margin 3 \
        --png ../../docs/figures/print_layout_full > /dev/null
echo "done -> 쿠폰 한 판 먼저, 확인되면 노드 판(1대분 / 2대분 / 2대분+받침4)"
