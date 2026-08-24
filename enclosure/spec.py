"""CSI-NODE v2.7 enclosure contract: the jumper-wire node (no perfboard).

v2.7 drops the carrier board entirely.  A node is now three bought parts --
XIAO ESP32-C6, HLK-LD2410C-P, RP-SMA antenna -- and five jumper wires between
the two modules' own pin headers.  The case is what holds them: each module
drops into a fenced bay in the tray, and everything the wires do happens in a
basement under those bays.

Three requirements drove every number here.

1. NO PERFBOARD.  The tray carries the modules directly, so the bays are cut to
   the modules' own outlines and the shelf rails stand clear of the pin rows.

2. STANDARD JUMPER LENGTH.  The wires are not cut to fit.  A stock 10 cm
   jumper has to reach the far pin and its leftover has to disappear without
   pushing the lid open, so the basement is deep enough to swallow a fully
   plugged DuPont shell and wide enough to hold the slack of the longest
   stocked length.  ``check()`` proves both for 10 / 20 / 30 cm.

3. NOTHING ON THE OUTSIDE SAYS "HAND-BUILT".  The shell has exactly two
   openings -- the USB-C doorway and the antenna hole -- and both are sized to
   the connector that fills them.  No snap windows, no screw holes into the
   interior, no radome cut on the outer face, no wire exits.  A soldered node
   and a plug-together node fit the same envelope, so the finished object does
   not reveal which one is inside.

Frame (millimetres):

    x   along the case; x = 0 is the XIAO board's USB-end edge
    y   across the case; y = 0 is the centreline
    z   0 is the plane both module PCBs sit on; +z is toward the lid

Two classes of number live here and they are not interchangeable:

  * catalogue values are read off a datasheet or a product drawing;
  * MEASUREMENT_GATED values are stack-ups nobody publishes.  They are
    isolated below, re-checked by check(), and proven by printing
    CLEARANCE_COUPON before the real parts.
"""

VERSION = "2.7"
TITLE = "CSI-NODE v2.7 (점퍼선 직결 노드)"

# ---------------------------------------------------------------------------
# 1. Bought parts -- catalogue dimensions
# ---------------------------------------------------------------------------
# Seeed XIAO ESP32-C6, pre-soldered 2x7 male header (bom/BOM.csv, devicemart
# 15782635).  Pad geometry transcribed from pcb/design.py's XIAO-THT-2X7
# footprint, which is Seeed's own land pattern.
XIAO_L_MM = 21.0                 # USB-C end .. antenna end
XIAO_W_MM = 17.5
XIAO_PCB_T_MM = 1.2              # GATED: board stack, silk to silk
XIAO_ROW_GAP_MM = 15.25          # between the two pin rows (design.py: +-7.625)
XIAO_PIN_PITCH_MM = 2.54
XIAO_PINS_PER_ROW = 7
XIAO_USB_W_MM = 9.0              # USB-C receptacle shell width
XIAO_USB_H_MM = 3.2              # GATED: shell height above the PCB top face
XIAO_USB_OVERHANG_MM = 0.6       # GATED: shell face beyond the board edge
XIAO_TOP_PARTS_MM = 1.4          # GATED: module can/shield above the PCB top
XIAO_UFL_X_MM = 18.0             # GATED: U.FL socket centre from the USB edge
XIAO_UFL_H_MM = 2.5              # GATED: mated U.FL plug above the PCB top

# HLK-LD2410C-P, 24 GHz presence radar (coupang 9518088184).  Hi-Link's manual
# gives 16 x 22 mm with five 2.54 mm pin holes; the header is on the back, so
# with the antenna face up the pins point down exactly like the XIAO's.
RADAR_L_MM = 22.0                # along x, pin edge .. far edge
RADAR_W_MM = 16.0                # along y
RADAR_PCB_T_MM = 1.6
RADAR_TOP_PARTS_MM = 0.8         # GATED: what stands on the antenna face
RADAR_PIN_COUNT = 5
RADAR_PIN_PITCH_MM = 2.54
RADAR_PIN_EDGE_MM = 2.5          # GATED: pin row centre from the near edge

# 2.54 mm male header and DuPont female shell.  The shell length is the single
# most load-bearing gated number in this file: it sets the basement depth and
# therefore the height of the whole case.
HEADER_PLASTIC_MM = 2.5          # header body between module PCB and shell
HEADER_PIN_BELOW_MM = 6.0        # GATED: pin protrusion below the plastic
DUPONT_SHELL_LEN_MM = 14.0       # GATED: shell length along the pin
DUPONT_SHELL_ROW_MM = 2.7        # along the pin row (2.54 nominal + tolerance)
DUPONT_SHELL_CROSS_MM = 4.8      # GATED: across the pin row
DUPONT_FLOOR_GAP_MM = 1.5        # shell bottom to basement floor

# RP-SMA bulkhead jack with U.FL pigtail (협신전자 3157197712).
RPSMA_HOLE_DIA_MM = 6.6          # 1/4-36 UNS panel hole
RPSMA_FLANGE_DIA_MM = 11.0
RPSMA_BODY_DIA_MM = 8.5
RPSMA_BODY_IN_MM = 8.0           # GATED: how far the body reaches inboard
RPSMA_SPOTFACE_DIA_MM = 10.0
RPSMA_SPOTFACE_DEPTH_MM = 1.0
PIGTAIL_LEN_MM = 120.0           # shortest stocked pigtail
COAX_BEND_R_MM = 5.0             # 1.13 mm coax minimum bend radius

# Jumper wires.  Nobody sells "the length this case needs"; they sell 10, 20
# and 30 cm.  All three have to work, so both ends of the range are checked.
JUMPER_STOCK_MM = (100.0, 200.0, 300.0)
JUMPER_DESIGN_MM = 100.0         # the one the build guide tells people to use
JUMPER_OD_MM = 1.4               # 26 AWG DuPont wire over the insulation
JUMPER_COUNT = 5                 # VCC GND TX RX OUT
JUMPER_BEND_ALLOW_MM = 8.0       # two right-angle bends out of the shells
BASEMENT_PACKING = 0.20          # share of free basement volume loose wire may claim

MEASUREMENT_GATE = (
    "Print CLEARANCE_COUPON and check three things on it before the real "
    "parts: (1) a XIAO with jumpers pushed fully onto its header sits flat on "
    "the bay rails -- if it rocks, DUPONT_SHELL_LEN_MM is short; (2) a USB-C "
    "plug reaches the receptacle through the doorway; (3) the board drops "
    "between the fences without force.")

# ---------------------------------------------------------------------------
# 2. Where the modules sit
# ---------------------------------------------------------------------------
XIAO_X0_MM = 0.0
XIAO_X1_MM = XIAO_X0_MM + XIAO_L_MM                       # 21.0
XIAO_Y_HALF_MM = XIAO_W_MM / 2                            # 8.75
XIAO_ROW_Y_MM = XIAO_ROW_GAP_MM / 2                       # +-7.625
_XIAO_PIN_SPAN = (XIAO_PINS_PER_ROW - 1) * XIAO_PIN_PITCH_MM      # 15.24
XIAO_PIN_X0_MM = (XIAO_X0_MM + XIAO_X1_MM - _XIAO_PIN_SPAN) / 2   # 2.88
XIAO_PIN_X1_MM = XIAO_PIN_X0_MM + _XIAO_PIN_SPAN                  # 18.12

MODULE_GAP_MM = 6.0                                       # XIAO +x edge to radar -x edge
RADAR_X0_MM = XIAO_X1_MM + MODULE_GAP_MM                  # 27.0
RADAR_X1_MM = RADAR_X0_MM + RADAR_L_MM                    # 49.0
RADAR_Y_HALF_MM = RADAR_W_MM / 2                          # 8.0
RADAR_PIN_X_MM = RADAR_X0_MM + RADAR_PIN_EDGE_MM          # 29.5
_RADAR_PIN_SPAN = (RADAR_PIN_COUNT - 1) * RADAR_PIN_PITCH_MM      # 10.16
RADAR_PIN_Y0_MM = -_RADAR_PIN_SPAN / 2                    # -5.08

# The volume the plugged shells own.  Nothing structural may enter it.
SHELL_TOP_Z = -HEADER_PLASTIC_MM                          # -2.5
SHELL_BOT_Z = SHELL_TOP_Z - DUPONT_SHELL_LEN_MM           # -16.5
_SR = DUPONT_SHELL_ROW_MM / 2
_SC = DUPONT_SHELL_CROSS_MM / 2
XIAO_SHELL_X0 = XIAO_PIN_X0_MM - _SR                      # 1.53
XIAO_SHELL_X1 = XIAO_PIN_X1_MM + _SR                      # 19.47
XIAO_SHELL_Y_IN = XIAO_ROW_Y_MM - _SC                     # 5.225
XIAO_SHELL_Y_OUT = XIAO_ROW_Y_MM + _SC                    # 10.025
RADAR_SHELL_X0 = RADAR_PIN_X_MM - _SC                     # 27.1
RADAR_SHELL_X1 = RADAR_PIN_X_MM + _SC                     # 31.9
RADAR_SHELL_Y = abs(RADAR_PIN_Y0_MM) + _SR                # 6.43

# ---------------------------------------------------------------------------
# 3. Shell
# ---------------------------------------------------------------------------
WALL_MM = 3.0
FLOOR_MM = 3.0
ROOF_MM = 2.5
CORNER_R_MM = 3.0
INNER_R_MM = 2.0

BASEMENT_MM = HEADER_PLASTIC_MM + DUPONT_SHELL_LEN_MM + DUPONT_FLOOR_GAP_MM   # 18.0
CEILING_MM = 5.5                  # over the module plane; clears the USB-C shell

END_GAP_X0_MM = 1.0               # interior wall face in front of the USB shell
END_GAP_X1_MM = 2.0               # behind the radar, for the antenna jack
SIDE_GAP_MM = 13.0 - XIAO_Y_HALF_MM   # 4.25: snap channel + shell overhang

INT_X_MIN = XIAO_X0_MM - END_GAP_X0_MM - XIAO_USB_OVERHANG_MM + 0.6   # -1.0
INT_X_MAX = RADAR_X1_MM + END_GAP_X1_MM                                # 51.0
INT_Y_MAX = XIAO_Y_HALF_MM + SIDE_GAP_MM                               # 13.0
INT_Y_MIN = -INT_Y_MAX
FLOOR_TOP_Z = -BASEMENT_MM                                             # -18.0
CEIL_Z = CEILING_MM                                                    # 5.5

OUT_X_MIN = INT_X_MIN - WALL_MM                                        # -4.0
OUT_X_MAX = INT_X_MAX + WALL_MM                                        # 54.0
OUT_Y_MIN = INT_Y_MIN - WALL_MM                                        # -16.0
OUT_Y_MAX = INT_Y_MAX + WALL_MM                                        # 16.0
OUT_BOT_Z = FLOOR_TOP_Z - FLOOR_MM                                     # -21.0
OUT_TOP_Z = CEIL_Z + ROOF_MM                                           # 8.0

OUTER_L_MM = OUT_X_MAX - OUT_X_MIN                                     # 58.0
OUTER_W_MM = OUT_Y_MAX - OUT_Y_MIN                                     # 32.0
OUTER_H_MM = OUT_TOP_Z - OUT_BOT_Z                                     # 29.0

# The split is 0.8 mm above the module plane: low enough that the USB-C doorway
# is cut wholly out of the cover (the tray rim stays an unbroken loop), high
# enough that the tray rim is not a knife edge.
PARTING_Z = 0.8

# ---------------------------------------------------------------------------
# 4. Module bays
# ---------------------------------------------------------------------------
FIT_MM = 0.25                     # per side, module edge to fence
RAIL_UNDER_MM = 1.5               # how far a rail reaches under a module edge
FENCE_W_MM = 1.4
# The fences are taller than a module can rise, so nothing has to press down on
# it: a module lifts only until its own tallest part meets the ceiling, and it
# is still deep inside its fence when it gets there.  That is why the cover is
# a bare pan with no ribs and nothing touching the electronics.
FENCE_TOP_Z = 4.6

# XIAO: supported at its two ends, because both pin rows run down its long
# edges and the shells hang past them.  The -x rail is merged into the wall, so
# the board's USB end is stopped by the wall itself and needs no lip.
XIAO_RAIL_X0 = (INT_X_MIN, XIAO_X0_MM + RAIL_UNDER_MM)                 # -1.0 .. 1.5
XIAO_RAIL_X1 = (XIAO_X1_MM - RAIL_UNDER_MM, XIAO_X1_MM + FIT_MM + FENCE_W_MM)
XIAO_RAIL_Y = XIAO_Y_HALF_MM + FIT_MM + FENCE_W_MM                     # 10.4
XIAO_STOP_X = XIAO_X1_MM + FIT_MM                                      # 21.25

# Radar: supported along its two long edges, outside the shell row.
RADAR_RAIL_Y = (RADAR_SHELL_Y + 0.4, RADAR_Y_HALF_MM + FIT_MM + FENCE_W_MM)
RADAR_RAIL_X = (RADAR_X0_MM - FIT_MM - FENCE_W_MM, RADAR_X1_MM + FIT_MM + FENCE_W_MM)
RADAR_STOP_LEN_MM = 4.0           # length of the end lips that sit on the rails

# ---------------------------------------------------------------------------
# 5. Closure -- blind snaps, so the outside stays unbroken
# ---------------------------------------------------------------------------
# v2.6 let its hooks show through windows in the side wall.  Windows are a
# straight look into the wiring, so v2.7 engages blind pockets in the cover's
# inner wall face instead and opens with a fingernail in a scallop cut into the
# tray's outer face below the seam.
SNAP_X_MM = (12.0, 38.0)
SNAP_ARM_W_MM = 12.0
SNAP_ARM_T_MM = 2.0
SNAP_ARM_CLEAR_MM = 0.2           # arm back face to the inside wall
SNAP_ARM_TOP_Z = 4.2
# The arms are rooted at the basement floor, not on a plinth.  The jumper
# shells own the y-space next to them, so an arm cannot be made thicker, and a
# short arm of a thickness it cannot change is a snapped-off arm: from the
# floor the same hook travel costs a third of the fibre strain.  ARM_STRAIN
# below turns that into a rule instead of a hope.
SNAP_ROOT_Z = FLOOR_TOP_Z
SNAP_ROOT_TAPER_MM = 4.0          # stepped x-flare at the root, spreads the peak
SNAP_ROOT_FLARE_MM = 3.0
SNAP_ROOT_STEPS = 3
ARM_STRAIN_MAX = 0.020            # PETG yields near 0.04

# The whole hook -- band and both ramps -- has to sit inside the pocket once the
# lid is down, and the band of solid wall between the rim and the pocket floor
# is what actually holds the lid on.  Getting this wrong does not look wrong: it
# reads as a normal snap and the lid simply will not seat, which is why
# build.py intersects the two closed bodies and check() enforces containment.
SNAP_HOOK_PROJ_MM = 0.9
SNAP_HOOK_Z = (2.4, 3.0)          # full-projection band
SNAP_LEAD_MM = 0.9                # above the band; the cover's rim rides down it (45 deg)
SNAP_RELEASE_MM = 0.5             # below the band; steeper on purpose, so it takes
                                  # the pry scallop rather than a tug to open
SNAP_RAMP_STEPS = 4
SNAP_POCKET_Z = (1.7, 4.1)
SNAP_POCKET_W_MM = 13.0
SNAP_POCKET_DEPTH_MM = 1.2

PRY_X_MM = 25.0
PRY_W_MM = 12.0
PRY_DEPTH_MM = 1.0
PRY_H_MM = 2.5                    # scallop height below the seam

# ---------------------------------------------------------------------------
# 6. Openings -- there are two
# ---------------------------------------------------------------------------
USB_DOOR_W_MM = 10.2              # 9.0 shell + 0.6 either side
USB_DOOR_TOP_Z = 4.8              # 0.4 over the shell; open to the rim when printed
RPSMA_X_MM = INT_X_MAX            # +x end wall, on the centreline
RPSMA_Y_MM = 0.0
RPSMA_Z_MM = -6.5

# Radome: the roof over the radar is thinned FROM THE INSIDE, so the outer face
# stays one smooth panel with nothing on it.  The cover prints roof-down, so an
# inside pocket costs no support.  The window stops 1 mm short of the module's
# long edges on purpose -- that strip of full-thickness ceiling is what a lifting
# radar meets before it can clear its fence.
RADOME_T_MM = 1.0
RADOME_X_MM = (RADAR_X0_MM, RADAR_X1_MM)
RADOME_Y_MM = RADAR_Y_HALF_MM - 1.0
RADAR_AIR_GAP_MM = 1.5            # antenna face to radome, minimum

# ---------------------------------------------------------------------------
# 7. Outside of the tray
# ---------------------------------------------------------------------------
# No keyholes: a screw hole is a hole into the wiring.  The tray's bottom is a
# flat 58 x 32 panel, so it wall-mounts on two strips of foam tape, and the
# recesses below both locate the tape and keep it off the desk stand's pocket.
TAPE_PAD_MM = (18.0, 10.0)
TAPE_PAD_DEPTH_MM = 0.6
TAPE_PAD_X_MM = (9.0, 41.0)

# ---------------------------------------------------------------------------
# 8. Lid/tray lap joint
# ---------------------------------------------------------------------------
RABBET_W_MM = 1.5                 # cut from the OUTER half of the tray rim
RABBET_DEPTH_MM = 0.8
TONGUE_FIT_MM = 0.2

# ---------------------------------------------------------------------------
# 9. Desk stand
# ---------------------------------------------------------------------------
# The radar looks out of the lid, so a node lying flat watches the ceiling.
# The stand takes it by the USB end: lid to the room, antenna straight up.
STAND_FIT_MM = 0.3
STAND_WALL_MM = 4.0
STAND_BASE_MM = 9.0
STAND_DEPTH_MM = 18.0
STAND_CABLE_W_MM = 11.0
STAND_OFFSET_Y_MM = -70.0         # modelled clear of the other bodies

# ---------------------------------------------------------------------------
# 10. Clearance coupon
# ---------------------------------------------------------------------------
COUPON_X_MAX = 24.0
COUPON_OFFSET_Y_MM = 70.0

TRAY_NAME = "Enclosure Tray"
COVER_NAME = "Enclosure Cover"
COUPON_NAME = "Clearance Coupon"
STAND_NAME = "Desk Stand"


# ---------------------------------------------------------------------------
# Derived helpers
# ---------------------------------------------------------------------------
def xiao_pins():
    """[(name, x, y)] for all 14 XIAO header pins, USB end first."""
    left = ["D0", "D1", "D2", "D3", "D4", "D5", "D6"]
    right = ["5V", "GND", "3V3", "D10", "D9", "D8", "D7"]
    out = []
    for i, name in enumerate(left):
        out.append((name, XIAO_PIN_X0_MM + i * XIAO_PIN_PITCH_MM, -XIAO_ROW_Y_MM))
    for i, name in enumerate(right):
        out.append((name, XIAO_PIN_X0_MM + i * XIAO_PIN_PITCH_MM, +XIAO_ROW_Y_MM))
    return out


def radar_pins():
    """[(name, x, y)] for the radar header, in the order printed on its back."""
    names = ["TX", "RX", "OUT", "GND", "VCC"]
    return [(n, RADAR_PIN_X_MM, RADAR_PIN_Y0_MM + i * RADAR_PIN_PITCH_MM)
            for i, n in enumerate(names)]


#: radar pin -> XIAO pin.  Same five wires as docs/HARDWARE_GUIDE.md.
WIRING = (("VCC", "5V"), ("GND", "GND"), ("TX", "D7"), ("RX", "D6"), ("OUT", "D5"))


def wire_runs():
    """[(radar_pin, xiao_pin, straight-line mm between the two shell mouths)]."""
    xp = {n: (x, y) for n, x, y in xiao_pins()}
    rp = {n: (x, y) for n, x, y in radar_pins()}
    runs = []
    for r_name, x_name in WIRING:
        rx, ry = rp[r_name]
        xx, xy = xp[x_name]
        runs.append((r_name, x_name, ((rx - xx) ** 2 + (ry - xy) ** 2) ** 0.5))
    return runs


def basement_free_mm3():
    """Interior volume below the module plane, less the rails and plinths."""
    gross = (INT_X_MAX - INT_X_MIN) * (INT_Y_MAX - INT_Y_MIN) * BASEMENT_MM
    rails = 0.0
    for x0, x1 in (XIAO_RAIL_X0, XIAO_RAIL_X1):
        rails += (x1 - x0) * (2 * XIAO_RAIL_Y) * BASEMENT_MM
    rails += 2 * (RADAR_RAIL_X[1] - RADAR_RAIL_X[0]) * \
        (RADAR_RAIL_Y[1] - RADAR_RAIL_Y[0]) * BASEMENT_MM
    arms = 4 * SNAP_ARM_W_MM * SNAP_ARM_T_MM * (0.0 - FLOOR_TOP_Z)
    shells = (14 + 5) * DUPONT_SHELL_ROW_MM * DUPONT_SHELL_CROSS_MM * DUPONT_SHELL_LEN_MM
    jack = 3.14159 * (RPSMA_BODY_DIA_MM / 2) ** 2 * RPSMA_BODY_IN_MM
    return gross - rails - arms - shells - jack


def check():
    """Return (ok, [messages]).  Every rule can fail on a real spec edit."""
    bad, note = [], []

    # --- the three module stacks against the shell -------------------------
    usb_top = XIAO_PCB_T_MM + XIAO_USB_H_MM
    ufl_top = XIAO_PCB_T_MM + XIAO_UFL_H_MM
    radar_top = RADAR_PCB_T_MM + RADAR_TOP_PARTS_MM
    tallest = max(usb_top, ufl_top, radar_top)
    if tallest >= CEIL_Z:
        bad.append(f"tallest part {tallest:.1f} fouls the ceiling {CEIL_Z:.1f}")
    else:
        note.append(f"ceiling clears the USB-C shell by {CEIL_Z - usb_top:.1f} mm")
    if usb_top >= USB_DOOR_TOP_Z:
        bad.append(f"USB-C shell top {usb_top:.1f} is above the doorway "
                   f"{USB_DOOR_TOP_Z:.1f}; the plug would not enter")
    if USB_DOOR_W_MM <= XIAO_USB_W_MM:
        bad.append("USB doorway is narrower than the receptacle")
    else:
        note.append(f"USB doorway hugs the shell by {(USB_DOOR_W_MM - XIAO_USB_W_MM) / 2:.1f} mm a side")
    shell_face = XIAO_X0_MM - XIAO_USB_OVERHANG_MM
    if shell_face <= INT_X_MIN:
        bad.append(f"USB-C shell face {shell_face:.1f} is inside the wall {INT_X_MIN:.1f}")
    else:
        note.append(f"USB-C shell stands {shell_face - INT_X_MIN:.1f} mm off the wall face")

    # --- radome ------------------------------------------------------------
    radome_z = OUT_TOP_Z - RADOME_T_MM
    gap = radome_z - radar_top
    if gap < RADAR_AIR_GAP_MM:
        bad.append(f"radome leaves {gap:.1f} mm over the antenna, need {RADAR_AIR_GAP_MM}")
    else:
        note.append(f"radar looks through {RADOME_T_MM} mm of PETG with {gap:.1f} mm of air")
    if RADOME_T_MM < 0.8:
        bad.append("a radome under 0.8 mm will not print reliably")

    # --- the basement is the whole point -----------------------------------
    if SHELL_BOT_Z - DUPONT_FLOOR_GAP_MM != FLOOR_TOP_Z:
        bad.append("basement depth is not the plugged-shell stack plus its gap")
    else:
        note.append(f"basement {BASEMENT_MM:.1f} mm = header {HEADER_PLASTIC_MM} + "
                    f"shell {DUPONT_SHELL_LEN_MM} + gap {DUPONT_FLOOR_GAP_MM}")
    pin_tip = SHELL_TOP_Z - HEADER_PIN_BELOW_MM
    if pin_tip < FLOOR_TOP_Z:
        bad.append("bare header pins would hit the basement floor")

    # --- jumper lengths, both ends of the stocked range --------------------
    runs = wire_runs()
    longest = max(d for _, _, d in runs)
    need = 2 * DUPONT_SHELL_LEN_MM + longest + JUMPER_BEND_ALLOW_MM
    if need > min(JUMPER_STOCK_MM):
        bad.append(f"the {longest:.0f} mm run needs {need:.0f} mm of jumper; "
                   f"the shortest stocked is {min(JUMPER_STOCK_MM):.0f}")
    else:
        note.append(f"longest run {longest:.0f} mm needs {need:.0f} mm; a "
                    f"{JUMPER_DESIGN_MM:.0f} mm jumper leaves "
                    f"{JUMPER_DESIGN_MM - need:.0f} mm of slack")
    free = basement_free_mm3()
    room = free * BASEMENT_PACKING
    for stock in JUMPER_STOCK_MM:
        slack = sum(max(0.0, stock - 2 * DUPONT_SHELL_LEN_MM - d - JUMPER_BEND_ALLOW_MM)
                    for _, _, d in runs)
        vol = slack * 3.14159 * (JUMPER_OD_MM / 2) ** 2
        if vol > room:
            bad.append(f"{stock:.0f} mm jumpers leave {slack:.0f} mm of slack "
                       f"({vol:.0f} mm3); the basement offers {room:.0f} mm3")
        else:
            note.append(f"{stock:.0f} mm jumpers: {slack:.0f} mm of slack, "
                        f"{100 * vol / room:.0f}% of the basement's wire room")

    # --- pigtail coil ------------------------------------------------------
    coil_dia = min(INT_X_MAX - INT_X_MIN, INT_Y_MAX - INT_Y_MIN) - 2.0
    turns = PIGTAIL_LEN_MM / (3.14159 * coil_dia)
    if coil_dia / 2 < COAX_BEND_R_MM:
        bad.append("the basement cannot hold the pigtail at its bend radius")
    else:
        note.append(f"pigtail coils {turns:.1f} turns at r={coil_dia / 2:.0f} mm "
                    f"(min {COAX_BEND_R_MM:.0f})")

    # --- nothing structural inside the shell envelope ----------------------
    def overlaps(a0, a1, b0, b1):
        return a0 < b1 and b0 < a1

    for tag, (rx0, rx1), ry in (("-x", XIAO_RAIL_X0, XIAO_RAIL_Y),
                                ("+x", XIAO_RAIL_X1, XIAO_RAIL_Y)):
        if overlaps(rx0, rx1, XIAO_SHELL_X0, XIAO_SHELL_X1) and ry > XIAO_SHELL_Y_IN:
            bad.append(f"XIAO {tag} rail runs into the jumper shells")
    if RADAR_RAIL_Y[0] <= RADAR_SHELL_Y:
        bad.append("radar rails run into the jumper shells")
    else:
        note.append(f"radar rails clear the shells by {RADAR_RAIL_Y[0] - RADAR_SHELL_Y:.2f} mm")
    arm_in = INT_Y_MAX - SNAP_ARM_CLEAR_MM - SNAP_ARM_T_MM
    if arm_in <= XIAO_SHELL_Y_OUT:
        bad.append(f"snap arms at y={arm_in:.2f} run into the XIAO shells "
                   f"at {XIAO_SHELL_Y_OUT:.2f}")
    else:
        note.append(f"snap arms clear the XIAO shells by {arm_in - XIAO_SHELL_Y_OUT:.2f} mm")
    jack_x0 = INT_X_MAX - RPSMA_BODY_IN_MM
    if jack_x0 < RADAR_SHELL_X1:
        bad.append("the antenna jack reaches into the radar's jumper shells")
    jack_y = RPSMA_FLANGE_DIA_MM / 2
    plinth_y = INT_Y_MAX - SNAP_ARM_CLEAR_MM - SNAP_ARM_T_MM
    if any(overlaps(jack_x0, INT_X_MAX, sx - SNAP_ARM_W_MM / 2, sx + SNAP_ARM_W_MM / 2)
           for sx in SNAP_X_MM) and jack_y > plinth_y:
        bad.append("the antenna jack runs into a snap plinth")
    else:
        note.append(f"antenna jack reaches {RPSMA_BODY_IN_MM:.0f} mm in, clear of "
                    f"the radar bay and the snaps")
    if RPSMA_Z_MM + RPSMA_FLANGE_DIA_MM / 2 >= PARTING_Z:
        bad.append("the antenna flange crosses the parting plane")
    else:
        note.append("the antenna hole is wholly in the tray; the cover has no holes at all")

    # --- retention: the ceiling is the lift stop ---------------------------
    for tag, top in (("XIAO", usb_top), ("radar", radar_top)):
        lift = CEIL_Z - top
        if lift >= FENCE_TOP_Z:
            bad.append(f"{tag} can lift {lift:.1f} mm, clearing its {FENCE_TOP_Z:.1f} mm fence")
        else:
            note.append(f"{tag} may lift {lift:.1f} mm and is still {FENCE_TOP_Z - lift:.1f} mm "
                        f"inside its fence, so nothing has to hold it down")
    radome_lift = (OUT_TOP_Z - RADOME_T_MM) - radar_top
    if RADOME_Y_MM >= RADAR_Y_HALF_MM and radome_lift >= FENCE_TOP_Z:
        bad.append("the radome window runs to the radar's edge, so the window "
                   "and not the ceiling becomes its lift stop")
    if FENCE_TOP_Z >= CEIL_Z:
        bad.append("fences are taller than the cover cavity")

    # --- closure -----------------------------------------------------------
    hook_lo = SNAP_HOOK_Z[0] - SNAP_RELEASE_MM
    hook_hi = SNAP_HOOK_Z[1] + SNAP_LEAD_MM
    if not (PARTING_Z < SNAP_POCKET_Z[0] < hook_lo
            and hook_hi < SNAP_POCKET_Z[1] < CEIL_Z):
        bad.append(f"the hook spans {hook_lo:.1f}..{hook_hi:.1f} but the pocket is "
                   f"{SNAP_POCKET_Z[0]:.1f}..{SNAP_POCKET_Z[1]:.1f}; the ramps would "
                   f"jam against the cover wall and the lid would not seat")
    else:
        lip = SNAP_POCKET_Z[0] - PARTING_Z
        note.append(f"hook {hook_lo:.1f}..{hook_hi:.1f} inside pocket "
                    f"{SNAP_POCKET_Z[0]:.1f}..{SNAP_POCKET_Z[1]:.1f}; the lip that "
                    f"holds the lid is {lip:.1f} mm tall")
    if hook_hi > SNAP_ARM_TOP_Z:
        bad.append("the hook reaches above the arm it stands on")
    if SNAP_POCKET_DEPTH_MM <= SNAP_HOOK_PROJ_MM:
        bad.append("the snap pocket is shallower than the hook projection")
    if WALL_MM - SNAP_POCKET_DEPTH_MM < 1.5:
        bad.append("the snap pocket leaves less than 1.5 mm of cover wall")
    else:
        note.append(f"blind snap pocket leaves {WALL_MM - SNAP_POCKET_DEPTH_MM:.1f} mm "
                    f"of unbroken cover wall")
    arm_len = SNAP_ARM_TOP_Z - SNAP_ROOT_Z
    strain = 3 * SNAP_ARM_T_MM * SNAP_HOOK_PROJ_MM / (2 * arm_len ** 2)
    if strain > ARM_STRAIN_MAX:
        bad.append(f"snap arm skin strain {strain * 100:.1f}% over "
                   f"{ARM_STRAIN_MAX * 100:.0f}%; it will crack at the root")
    else:
        note.append(f"snap arm {arm_len:.1f} mm long, {strain * 100:.2f}% skin "
                    f"strain at full hook travel")
    if PRY_DEPTH_MM >= WALL_MM - 1.5:
        bad.append("the pry scallop leaves too little tray wall")

    # --- the exterior claim ------------------------------------------------
    openings = ["USB-C doorway (cover)", "antenna hole (tray)"]
    note.append("openings through the shell: " + ", ".join(openings) + " -- and nothing else")

    return (not bad), (bad + note)


if __name__ == "__main__":
    ok, messages = check()
    print(f"{TITLE}   {OUTER_L_MM:.0f} x {OUTER_W_MM:.0f} x {OUTER_H_MM:.0f} mm")
    print("clearance check:", "PASS" if ok else "FAIL")
    for line in messages:
        print("  -", line)
    print("\nmeasurement gate:\n  " + MEASUREMENT_GATE)
