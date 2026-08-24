"""CSI-NODE-PWR v2.5 printable enclosure contract; pure Python, usable outside Fusion.

v2.5 = v2.4 with the rim rabbet moved to the OUTER half of the wall: the lid skirt is
flush with the outside, so the lid prints rim-down with no support at the seam.

v2.4 = the ordered v2.2 board + a perfboard radar adapter: the LD2410C-P sits on a
small piece of 2.54 mm perfboard that is captured by ribs under the tall roof and
looks up through a radome; the RP-SMA bulkhead moved to the +y side wall next to
the XIAO (short pigtail); an upright desk stand was added.

Every dimension is millimetres in the **PCB coordinate frame** used by
``~/grounding/pcb/design.py``:

    x = 0 .. 143    along the stick, USB-C at x=0, antenna at x=143
    y = 0 .. 25     across the stick
    z = 0           the PCB *bottom* face; the board occupies z 0 .. 1.6

Keeping the enclosure in the board's own frame means every opening can be
checked directly against a ``design.py`` coordinate without a transform.

Two classes of number live here and they are not interchangeable:

  * PCB-derived values are transcribed from design.py and are exact.
  * ``MEASUREMENT_GATED`` values are vertical build-ups that design.py does not
    model, because a 2-D PCB tool has no z axis. They are stated from component
    drawings and must be confirmed on the assembled stick before a final print.
"""

# ---------------------------------------------------------------------------
# 1. Board facts transcribed from design.py (exact)
# ---------------------------------------------------------------------------
# v2.6: the node is a single 2.54 mm PERFBOARD, 28 x 12 holes, hand-soldered.
# No CSI-NODE-PWR PCB, no battery, no toggle, no LEDs.  Hole (col c, row r) sits
# at x = (c - 0.5) * 2.54, y = (r - 0.5) * 2.54 with col 1 / row A at the origin.
PITCH_MM = 2.54
PCB_LENGTH_MM = 71.0                  # 28 holes (27 x 2.54 = 68.58) + edge margin
PCB_WIDTH_MM = 30.0                   # 12 holes (11 x 2.54 = 27.94) + edge margin
PCB_THICKNESS_MM = 1.6                # FR-4 perfboard

# What this build does NOT have any more (kept as flags so the generator can skip
# the features instead of us deleting code that v2.2 boards may still want).
HAS_TALL_ZONE = False                 # no 18 mm battery holder -> one flat roof
HAS_SWITCH = False                    # no toggle on a perfboard
HAS_HOLDER = False                    # no 18650 holder: USB power only
HAS_RADAR_POCKET = False              # the radar sits ON the board, not in the lid

# Battery holder body, the tallest object on the board.
HOLDER_BODY_LENGTH_MM = 77.1          # design.py:129
HOLDER_BODY_WIDTH_MM = 20.7           # design.py:129
HOLDER_BODY_HEIGHT_MM = 18.0          # design.py:129
HOLDER_CENTRE_X_MM = 85.0             # design.py COMPONENTS, ref BT1
HOLDER_X_MIN_MM = HOLDER_CENTRE_X_MM - HOLDER_BODY_LENGTH_MM / 2   # 46.45
HOLDER_X_MAX_MM = HOLDER_CENTRE_X_MM + HOLDER_BODY_LENGTH_MM / 2   # 123.55

# Toggle switch: gate-only SPDT, lever must reach outside the lid.
SWITCH_X_MM, SWITCH_Y_MM = 30.0, 12.5           # design.py COMPONENTS, ref SW1
SWITCH_LEVER_HEIGHT_MM = 13.0                   # design.py:164 "레버 포함 높이 약 13mm"
SWITCH_LEVER_TRAVEL_AXIS = "y"                  # pads at local y +-2.54, rot=0

# Power LED.
LED_X_MM, LED_Y_MM = 29.0, 4.5                  # design.py COMPONENTS, ref D1
LED_POSITIONS = ()                              # v2.6: no LEDs on a perfboard

# XIAO ESP32-C6 carrier position; USB-C faces -x.
XIAO_X_MM, XIAO_Y_MM = 11.43, 13.97             # v2.6: rows C/I, cols 2-8 (centre of the 14 pins)
USB_C_HALF_WIDTH_MM = 3.5                       # XIAO footprint silk, local x +-3.5

# ---------------------------------------------------------------------------
# 2. Vertical build-up -- MEASUREMENT GATED
# ---------------------------------------------------------------------------
# design.py is a 2-D layout: it fixes x/y and says nothing about z. The three
# numbers below are the only ones the enclosure depends on that were not read
# out of the PCB source, so they are isolated here and re-checked by
# check_clearances().
MEASUREMENT_GATE = (
    "Before the final print, measure on the assembled board: (1) XIAO PCB "
    "underside height above the carrier top face -- the 2.54 mm header plastic "
    "is assumed to bottom out on the perfboard, (2) USB-C receptacle shell top "
    "above the perfboard top face, (3) the radar module top face above the "
    "perfboard with its pins bent flat. Print CLEARANCE_COUPON first; it carries "
    "the XIAO stack and the USB-C doorway as a single throwaway part."
)
HEADER_STANDOFF_MM = 2.5              # GATED: 2.54 mm header plastic body
XIAO_PCB_THICKNESS_MM = 1.0           # GATED: Seeed XIAO series board stack
USB_C_SHELL_HEIGHT_MM = 3.2           # GATED: USB-C receptacle body

XIAO_TOP_MM = HEADER_STANDOFF_MM + XIAO_PCB_THICKNESS_MM          # 3.5 over board top
USB_C_TOP_MM = XIAO_TOP_MM + USB_C_SHELL_HEIGHT_MM                # 6.7 over board top
USB_C_CENTRE_MM = XIAO_TOP_MM + USB_C_SHELL_HEIGHT_MM / 2         # 5.1 over board top

# ---------------------------------------------------------------------------
# 3. Enclosure shell
# ---------------------------------------------------------------------------
WALL_MM = 3.0
FLOOR_MM = 3.0
ROOF_MM = 2.5
CORNER_RADIUS_MM = 3.0

# Gaps from the board edge to the inside face of the wall. The end gaps are not
# slack: the USB-C plug overmould needs depth at x<0 and the RP-SMA bulkhead
# flange plus the coax bend radius need depth at x>143.
# The side gap also has to hold the snap arms, which live in a clear channel
# between the board-retaining frame and the inside wall face.
SIDE_GAP_MM = 6.5
END_GAP_MM = 9.0

STANDOFF_MM = 3.0                     # board underside above the interior floor;
                                      # clears clipped THT pin tails of U1/J2/SW1

# The lid is stepped because the board is: only the 18 mm battery holder needs
# a tall roof. A flat lid at holder height would bury the toggle lever 7 mm
# below the surface where it cannot be operated.
LOW_ZONE_CEILING_MM = 14.0            # over board top; tallest part is the USB-C shell (6.7)
                                      # and the RP-SMA flange (11.0 dia) has to fit above the parting plane
# v2.4: the radar rides on a perfboard under the tall roof, above the holder:
#   holder top 19.6 + pin tails 1.5 + perfboard 1.6 + header 2.5 + module 2.2 + standoff 1.5
#   + clearance 0.4 = 29.3
HIGH_ZONE_CEILING_MM = LOW_ZONE_CEILING_MM      # v2.6: one flat roof (HAS_TALL_ZONE = False)
ZONE_STEP_X_MM = -9.0                 # v2.6: unused, kept at the interior start

PARTING_ABOVE_BOARD_MM = 1.0          # split plane, 1.0 mm above the board top

# ---------------------------------------------------------------------------
# 4. Derived shell coordinates (PCB frame)
# ---------------------------------------------------------------------------
INT_X_MIN = -END_GAP_MM                                  # -9.0
INT_X_MAX = PCB_LENGTH_MM + END_GAP_MM                   # 152.0
INT_Y_MIN = -SIDE_GAP_MM                                 # -4.0
INT_Y_MAX = PCB_WIDTH_MM + SIDE_GAP_MM                   # 29.0
OUT_X_MIN = INT_X_MIN - WALL_MM                          # -12.0
OUT_X_MAX = INT_X_MAX + WALL_MM                          # 155.0
OUT_Y_MIN = INT_Y_MIN - WALL_MM                          # -7.0
OUT_Y_MAX = INT_Y_MAX + WALL_MM                          # 32.0

FLOOR_TOP_Z = -STANDOFF_MM                               # -3.0
OUT_BOTTOM_Z = FLOOR_TOP_Z - FLOOR_MM                    # -6.0
BOARD_TOP_Z = PCB_THICKNESS_MM                           # 1.6
PARTING_Z = BOARD_TOP_Z + PARTING_ABOVE_BOARD_MM         # 2.6
LOW_CEIL_Z = BOARD_TOP_Z + LOW_ZONE_CEILING_MM           # 10.6
HIGH_CEIL_Z = BOARD_TOP_Z + HIGH_ZONE_CEILING_MM         # 21.1
LOW_TOP_Z = LOW_CEIL_Z + ROOF_MM                         # 13.1
HIGH_TOP_Z = HIGH_CEIL_Z + ROOF_MM                       # 23.6

OUTER_LENGTH_MM = OUT_X_MAX - OUT_X_MIN                  # 167.0
OUTER_WIDTH_MM = OUT_Y_MAX - OUT_Y_MIN                   # 39.0
OUTER_HEIGHT_MM = HIGH_TOP_Z - OUT_BOTTOM_Z              # 29.6

# ---------------------------------------------------------------------------
# 5. Board retention
# ---------------------------------------------------------------------------
BOARD_FIT_MM = 0.2                    # per side, board to retaining frame
LEDGE_OVERLAP_MM = 1.5                # how far the support rail reaches under
                                      # the board edge; bottom copper is masked
RAIL_WIDTH_MM = 4.0                   # rails are kept narrow so the snap arms
                                      # have full-depth channel outboard of them
FRAME_WALL_MM = 2.2                   # retaining frame wall thickness
FRAME_HEIGHT_MM = 2.1                 # frame top above the board bottom

RAIL_Y_INNER = LEDGE_OVERLAP_MM                       # 1.5
RAIL_Y_OUTER = LEDGE_OVERLAP_MM - RAIL_WIDTH_MM       # -2.5

# ---------------------------------------------------------------------------
# 6. Closure -- toolless snap fit, no screws and no inserts
# ---------------------------------------------------------------------------
# Four cantilever arms stand up from the tray floor in the side channels and
# engage through-windows in the cover's side walls. Both faces of each hook are
# ramped, so the lid presses on and pulls off by hand; the windows exist so the
# engagement is visible and so a fingernail can release a stiff one.
#
# The arms are rooted at the interior floor rather than at the rim because a
# cantilever needs length to flex: from the floor there are 12.5 mm of arm,
# where a rim-rooted arm would have had 5.6 mm and would simply snap off.
SNAP_POSITIONS_X = (10.0, 53.0)                 # v2.6: quarter points of the 71 mm board,
                                                # clear of the RP-SMA flange at x=26
SNAP_ARM_WIDTH_MM = 12.0
SNAP_ARM_THICK_MM = 2.0
SNAP_ARM_CLEAR_MM = 0.2               # arm back face to the inside wall
SNAP_ARM_TOP_Z = 9.5

SNAP_HOOK_PROJ_MM = 1.0               # engagement depth
SNAP_HOOK_Z0 = 6.0                    # full-projection band, bottom
SNAP_HOOK_Z1 = 8.0                    # full-projection band, top
SNAP_RAMP_MM = 1.0                    # lead-in below, release above
SNAP_RAMP_STEPS = 4                   # ramps are stepped, not sloped: the same
                                      # XY-plane extrude builds every feature in
                                      # this model, and at 0.2 mm layers a
                                      # 4-step stair and a true 45 deg face
                                      # slice to nearly the same thing

# The arm prints standing up, so bending it loads the layer bonds in tension --
# the usual place an FDM snap arm shears off. A stepped taper at the root
# spreads that peak instead of concentrating it on one layer line.
SNAP_ROOT_TAPER_MM = 3.0
SNAP_ROOT_EXTRA_MM = 1.2              # extra thickness at the very root
SNAP_ROOT_STEPS = 3

SNAP_WINDOW_WIDTH_MM = 13.0
SNAP_WINDOW_Z0 = 5.9
SNAP_WINDOW_Z1 = 8.1

# ---------------------------------------------------------------------------
# 7. Openings
# ---------------------------------------------------------------------------
# USB-C: a doorway in the left wall, rising from the parting plane so it is cut
# entirely out of the lid and the tray rim stays continuous.
USB_OPENING_WIDTH_MM = 13.0
USB_OPENING_TOP_Z = LOW_CEIL_Z        # 10.6

# RP-SMA bulkhead jack (RP-SMA-1.13-LINE pigtail, 협신전자): 1/4-36 UNS thread, panel
# hole 6.5.  v2.4 puts it on the +y SIDE wall at x = 40 (tall zone; only Q1/F1/C1,
# <= 3 mm tall, are under it), so the ~150 mm pigtail travels ~30 mm from the U.FL.
RPSMA_HOLE_DIA_MM = 6.6
RPSMA_FLANGE_DIA_MM = 11.0
RPSMA_BODY_DIA_MM = 8.5
RPSMA_BODY_LEN_MM = 12.0
RPSMA_X_MM = 26.0                     # v2.6: bare board between the XIAO (ends x=21.9)
                                      # and the radar pins (x=31.75); short U.FL run
RPSMA_CENTRE_Z = BOARD_TOP_Z + 7.4    # 9.0: flange 3.5 .. 14.5, body 4.75 .. 13.25
PARTS_UNDER_JACK_MM = 1.0             # v2.6: only solder blobs under the jack there
RPSMA_SPOTFACE_DIA_MM = 10.0
RPSMA_SPOTFACE_DEPTH_MM = 1.0

# Toggle lever slot; long axis follows the lever swing (y).
SWITCH_SLOT_X_MM = 4.0
SWITCH_SLOT_Y_MM = 10.0

LED_HOLE_DIA_MM = 3.0

# ---------------------------------------------------------------------------
# 7b. LD2410C-P on a perfboard adapter (v2.4)
# ---------------------------------------------------------------------------
# A 28 x 22 mm piece of 2.54 mm perfboard (11 x 8 holes) carries the module
# (antenna face up) and the 4-wire harness.  Four corner standoffs keep the
# module components 1.5 mm off the radome, four L-ribs locate the PERFBOARD
# edges, and the pin tails below rest on the battery holder.  A square of
# double-sided foam on the holder top is the belt-and-braces fix.
# v2.6: the module is on the MAIN board -- pins in col 13 rows D-H, body bent flat
# over cols 14-19 with the antenna face up.  No lid pocket, no ribs; the lid only
# needs the radome window above it.
RADAR_X_MM = 42.75                    # module centre, cols 14-19
RADAR_Y_MM = 13.97                    # rows D-H centre
RADAR_PCB_L_MM = 28.0                 # perfboard piece, along x
RADAR_PCB_W_MM = 22.0                 # perfboard piece, along y
RADAR_PCB_T_MM = 1.6
RADAR_MODULE_L_MM = 22.0              # LD2410C-P itself (for the radome window)
RADAR_MODULE_W_MM = 16.0
RADAR_STACK_MM = 2.2 + 2.5 + 1.6      # module+components, header plastic, perfboard
RADAR_PIN_LEN_MM = 1.5                # trimmed pin tails under the perfboard
RADAR_FIT_MM = 0.25                   # per side, perfboard to rib
RADAR_ONBOARD_TOP_MM = 2.5 + 2.2      # v2.6: bent pin height + module body, over the board top
RADAR_STANDOFF_MM = 1.5               # antenna face to ceiling (> component height)
RADAR_STANDOFF_PAD_MM = 2.0
RADAR_RIB_W_MM = 1.5
RADAR_RIB_LEG_MM = 6.0
RADAR_RIB_H_MM = RADAR_STANDOFF_MM + RADAR_STACK_MM + 1.0      # captures the perfboard edge
RADOME_THICKNESS_MM = 1.0
RADOME_MARGIN_MM = 1.0
RADOME_RECESS_MM = ROOF_MM - RADOME_THICKNESS_MM

# ---------------------------------------------------------------------------
# 7c. Upright desk stand
# ---------------------------------------------------------------------------
# Lying flat the radar would stare at the ceiling, so for a desk the stick stands
# on its USB end: the lid (radar window) faces the room, the RP-SMA antenna points
# up.  The stand is a block with a pocket the size of the enclosure cross-section
# and a through-hole under the USB-C doorway so the charger plugs in from below.
STAND_POCKET_FIT_MM = 0.3             # per side
STAND_WALL_MM = 6.0
STAND_POCKET_DEPTH_MM = 22.0
STAND_BASE_MM = 12.0                  # floor under the pocket; cable runs out sideways
STAND_USB_HOLE_Y_MM = 16.0            # across the USB plug overmould (+ slack)
STAND_USB_HOLE_Z_MM = 10.0            # plug height (+ slack), along the enclosure's z
STAND_CABLE_SLOT_MM = 10.0            # slot from the USB hole out of the -x face of the base
STAND_OFFSET_Y_MM = -130.0            # where the stand is modelled (clear of tray/cover/coupon)

STAND_BODY_NAME = "Desk Stand"

# ---------------------------------------------------------------------------
# 8. Mounting features (both wall-mount and desk-rest were requested)
# ---------------------------------------------------------------------------
# Keyholes sit in the two end chambers, where there is no PCB above them, so a
# pan-head screw has full headroom instead of the 3.0 mm under-board gap.
KEYHOLE_POSITIONS = ((-4.5, 15.0), (75.5, 15.0))     # v2.6: outside the 71 mm board
KEYHOLE_HEAD_DIA_MM = 8.0
KEYHOLE_SLOT_WIDTH_MM = 4.5
KEYHOLE_SLOT_RUN_MM = 6.0             # slot runs toward +x from the head

FOOT_PAD_POSITIONS = ((6.0, 1.0), (6.0, 24.0), (137.0, 1.0), (137.0, 24.0))
FOOT_PAD_DIA_MM = 10.0
FOOT_PAD_DEPTH_MM = 0.6

# ---------------------------------------------------------------------------
# 9. Lid/tray lap joint
# ---------------------------------------------------------------------------
RABBET_WIDTH_MM = 1.5                 # v2.5: cut from the OUTER half of the tray rim
RABBET_OUTER = True                   # lid skirt flush with the outer faces
RABBET_DEPTH_MM = 0.8
TONGUE_FIT_MM = 0.2                   # per side

COMPONENT_NAME = "CSI-NODE-PWR Enclosure"
TRAY_BODY_NAME = "Enclosure Tray"
COVER_BODY_NAME = "Enclosure Cover"
COUPON_BODY_NAME = "Clearance Coupon"


def check_clearances():
    """Return (ok, [messages]); every rule here can fail a real dimension change.

    This runs without Fusion so the contract can be checked from a shell before
    a 30-minute print, and it is also called by the generator so a bad spec edit
    surfaces as a dialog rather than as a part that does not close.
    """
    problems = []
    note = []

    lever_top = BOARD_TOP_Z + SWITCH_LEVER_HEIGHT_MM
    if HAS_SWITCH:
        if lever_top <= LOW_CEIL_Z:
            problems.append(
                f"toggle lever tip {lever_top:.1f} does not reach the low ceiling "
                f"{LOW_CEIL_Z:.1f}; it would be sealed inside and unusable")
        else:
            note.append(f"lever protrudes {lever_top - LOW_CEIL_Z:.1f} mm through the lid slot")

    if HAS_HOLDER:
        holder_top = BOARD_TOP_Z + HOLDER_BODY_HEIGHT_MM
        if holder_top >= HIGH_CEIL_Z:
            problems.append(
                f"holder top {holder_top:.1f} fouls the tall ceiling {HIGH_CEIL_Z:.1f}")
        else:
            note.append(f"holder clears the tall ceiling by {HIGH_CEIL_Z - holder_top:.1f} mm")
        if ZONE_STEP_X_MM >= HOLDER_X_MIN_MM:
            problems.append(
                f"zone step x={ZONE_STEP_X_MM} is past the holder body start "
                f"{HOLDER_X_MIN_MM:.2f}; the low roof would crush the holder")
    else:
        note.append("no battery holder: USB power only, single flat roof")

    usb_top = BOARD_TOP_Z + USB_C_TOP_MM
    if usb_top >= USB_OPENING_TOP_Z:
        problems.append(
            f"USB-C shell top {usb_top:.1f} is above the opening top "
            f"{USB_OPENING_TOP_Z:.1f}; the plug would not enter")
    else:
        note.append(f"USB-C opening clears the shell by {USB_OPENING_TOP_Z - usb_top:.1f} mm")

    flange_half = RPSMA_FLANGE_DIA_MM / 2
    if HAS_TALL_ZONE and RPSMA_X_MM < ZONE_STEP_X_MM + flange_half:
        problems.append("RP-SMA flange is not inside the tall zone")
    if RPSMA_CENTRE_Z - flange_half <= PARTING_Z:
        problems.append("RP-SMA flange reaches below the parting plane")
    if RPSMA_CENTRE_Z + flange_half >= HIGH_CEIL_Z:
        problems.append("RP-SMA flange fouls the tall ceiling")
    jack_bottom = RPSMA_CENTRE_Z - RPSMA_BODY_DIA_MM / 2
    if jack_bottom <= BOARD_TOP_Z + PARTS_UNDER_JACK_MM:
        problems.append(f"RP-SMA body bottom {jack_bottom:.1f} hits parts under it")
    else:
        note.append(f"RP-SMA body clears the board parts by {jack_bottom - BOARD_TOP_Z - PARTS_UNDER_JACK_MM:.1f} mm")
    for sx in SNAP_POSITIONS_X:
        if abs(sx - RPSMA_X_MM) < SNAP_WINDOW_WIDTH_MM / 2 + flange_half:
            problems.append(f"snap window at x={sx} collides with the RP-SMA flange")

    if SNAP_ARM_TOP_Z >= LOW_CEIL_Z:
        problems.append(
            f"snap arm top {SNAP_ARM_TOP_Z} fouls the low ceiling {LOW_CEIL_Z}")
    else:
        note.append(f"snap arms clear the low ceiling by "
                    f"{LOW_CEIL_Z - SNAP_ARM_TOP_Z:.1f} mm")

    arm_free = SIDE_GAP_MM - FRAME_WALL_MM - BOARD_FIT_MM
    if arm_free < SNAP_ARM_THICK_MM + SNAP_ARM_CLEAR_MM:
        problems.append(
            f"side channel {arm_free:.1f} mm is too narrow for a "
            f"{SNAP_ARM_THICK_MM} mm snap arm")
    else:
        note.append(f"side channel leaves {arm_free:.1f} mm for a "
                    f"{SNAP_ARM_THICK_MM} mm arm")

    if not (PARTING_Z < SNAP_WINDOW_Z0 < SNAP_WINDOW_Z1 < LOW_CEIL_Z):
        problems.append("snap window is not inside the cover side wall")
    if not (SNAP_WINDOW_Z0 < SNAP_HOOK_Z0 and SNAP_HOOK_Z1 < SNAP_WINDOW_Z1):
        problems.append("snap hook band does not sit inside its window")

    root_free = (SIDE_GAP_MM - FRAME_WALL_MM - BOARD_FIT_MM
                 - SNAP_ARM_CLEAR_MM - SNAP_ARM_THICK_MM - SNAP_ROOT_EXTRA_MM)
    if root_free < 0.4:
        problems.append(
            f"tapered snap root leaves only {root_free:.1f} mm to the board frame")
    else:
        note.append(f"tapered snap root clears the board frame by {root_free:.1f} mm")

    arm_len = SNAP_ARM_TOP_Z - FLOOR_TOP_Z
    if arm_len < 8.0:
        problems.append(f"snap arm is only {arm_len:.1f} mm long; too stiff to flex")
    else:
        note.append(f"snap arm free length {arm_len:.1f} mm")

    for sx in SNAP_POSITIONS_X:
        if not (0 < sx < PCB_LENGTH_MM):
            problems.append(f"snap x={sx} is off the board span")

    # v2.4 perfboard radar stack between holder top and tall ceiling
    radar_stack = RADAR_PIN_LEN_MM + RADAR_STACK_MM + RADAR_STANDOFF_MM
    if HAS_RADAR_POCKET:
        gap = HIGH_CEIL_Z - holder_top - radar_stack
        if gap < 0.2:
            problems.append(f"radar stack {radar_stack:.1f} mm does not fit between holder top "
                            f"{holder_top:.1f} and tall ceiling {HIGH_CEIL_Z:.1f} (gap {gap:.1f})")
        else:
            note.append(f"radar pin tails clear the holder top by {gap:.1f} mm")
        half_l = RADAR_PCB_L_MM / 2 + RADAR_FIT_MM + RADAR_RIB_W_MM
        half_w = RADAR_PCB_W_MM / 2 + RADAR_FIT_MM + RADAR_RIB_W_MM
        if not (INT_Y_MIN < RADAR_Y_MM - half_w and RADAR_Y_MM + half_w < INT_Y_MAX):
            problems.append("radar perfboard frame wider than the interior")
        if not (ZONE_STEP_X_MM < RADAR_X_MM - half_l and RADAR_X_MM + half_l < INT_X_MAX):
            problems.append("radar perfboard frame is not inside the tall zone")
    else:
        radar_top = BOARD_TOP_Z + RADAR_ONBOARD_TOP_MM
        head = LOW_CEIL_Z - radar_top
        if head < RADAR_STANDOFF_MM:
            problems.append(f"radar module top {radar_top:.1f} leaves only {head:.1f} mm to the "
                            f"ceiling {LOW_CEIL_Z:.1f}; need {RADAR_STANDOFF_MM}")
        else:
            note.append(f"radar module (on the board) clears the roof by {head:.1f} mm")
        ml, mw = RADAR_MODULE_L_MM / 2 + RADOME_MARGIN_MM, RADAR_MODULE_W_MM / 2 + RADOME_MARGIN_MM
        if not (INT_X_MIN < RADAR_X_MM - ml and RADAR_X_MM + ml < INT_X_MAX):
            problems.append("radome window runs past the interior in x")
        if not (INT_Y_MIN < RADAR_Y_MM - mw and RADAR_Y_MM + mw < INT_Y_MAX):
            problems.append("radome window runs past the interior in y")
    if RADOME_THICKNESS_MM < 0.8:
        problems.append("radome thinner than 0.8 mm will not print reliably")

    for kx, ky in KEYHOLE_POSITIONS:
        if -BOARD_FIT_MM < kx < PCB_LENGTH_MM + BOARD_FIT_MM:
            problems.append(f"keyhole x={kx} lands under the board")

    return (not problems), (problems + note)


if __name__ == "__main__":
    ok, messages = check_clearances()
    print(f"CSI-NODE-PWR enclosure  {OUTER_LENGTH_MM:.1f} x {OUTER_WIDTH_MM:.1f} "
          f"x {OUTER_HEIGHT_MM:.1f} mm")
    print("clearance check:", "PASS" if ok else "FAIL")
    for line in messages:
        print("  -", line)
    print("\nmeasurement gate:\n  " + MEASUREMENT_GATE)
