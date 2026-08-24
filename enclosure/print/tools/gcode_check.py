"""Sanity-check every plate of a sliced Bambu 3MF before it goes near the printer.

    python3 tools/gcode_check.py CSI-NODE-PWR_v26_2plates_SLICED.3mf [--margin 8] [--png prefix]

For each Metadata/plate_N.gcode it reports the extrusion bounding box against the
printable area (fails if anything is outside, warns if closer than --margin mm to an
edge), checks that the Bambu machine start G-code is really there (bed levelling,
purge line) and not the PrusaSlicer default, counts layers / time / weight / support,
and can draw the first layer of each plate (--png) so a non-expert can see the layout.
Exit status 1 on any failure, so make_print.sh stops instead of shipping a bad file.
"""
import argparse
import json
import math
import re
import sys
import zipfile

MOVE = re.compile(r"^G[0123] ")
AX = {a: re.compile(r"\b%s(-?\d*\.?\d+)" % a) for a in "XYE"}


def parse_plate(text):
    x = y = None
    layer = -1
    feature = "?"
    ext = {}                      # feature -> [minx, miny, maxx, maxy, length]
    segs = {}                     # layer -> list of (feature, x0, y0, x1, y1)  (first layer only kept)
    for line in text.splitlines():
        if line.startswith("; CHANGE_LAYER") or line.startswith(";LAYER_CHANGE"):
            layer += 1
            continue
        if line.startswith("; FEATURE:") or line.startswith(";TYPE:"):
            feature = line.split(":", 1)[1].strip()
            continue
        if not MOVE.match(line):
            continue
        mx, my, me = AX["X"].search(line), AX["Y"].search(line), AX["E"].search(line)
        nx = float(mx.group(1)) if mx else x
        ny = float(my.group(1)) if my else y
        if me and float(me.group(1)) > 0 and x is not None and (mx or my) and layer >= 0:
            b = ext.setdefault(feature, [1e9, 1e9, -1e9, -1e9, 0.0])
            for px, py in ((x, y), (nx, ny)):
                b[0], b[1], b[2], b[3] = min(b[0], px), min(b[1], py), max(b[2], px), max(b[3], py)
            b[4] += math.hypot(nx - x, ny - y)
            if layer == 0:
                segs.setdefault(layer, []).append((feature, x, y, nx, ny))
        x, y = nx, ny
    return layer + 1, ext, segs.get(0, [])


def header(text, key):
    m = re.search(r"%s\s*:\s*([^;\n]*)" % re.escape(key), text)
    return m.group(1).strip() if m else "?"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("threemf")
    ap.add_argument("--margin", type=float, default=8.0, help="warn if extrusion is closer than this to a bed edge (mm)")
    ap.add_argument("--png", help="write <prefix>_plateN.png first-layer previews")
    ap.add_argument("--ref", nargs="*", default=[], help="resolved preset JSONs the sliced settings must match")
    a = ap.parse_args()

    z = zipfile.ZipFile(a.threemf)
    cfg = json.loads(z.read("Metadata/project_settings.config").decode())
    area = [tuple(float(v) for v in p.split("x")) for p in cfg["printable_area"]]
    bx0, by0 = min(p[0] for p in area), min(p[1] for p in area)
    bx1, by1 = max(p[0] for p in area), max(p[1] for p in area)
    ok = check_settings(cfg, a.ref)
    plates = sorted(f for f in z.namelist() if re.match(r"Metadata/plate_\d+\.gcode$", f))
    if not plates:
        print("FAIL: no plate_N.gcode inside", a.threemf)
        sys.exit(1)
    for f in plates:
        n = int(re.search(r"plate_(\d+)", f).group(1))
        text = z.read(f).decode(errors="replace")
        layers, ext, first = parse_plate(text)
        minx = min(b[0] for b in ext.values()); miny = min(b[1] for b in ext.values())
        maxx = max(b[2] for b in ext.values()); maxy = max(b[3] for b in ext.values())
        print("== plate %d: %s, %s g, %s layers, objects %s" % (
            n, header(text, "total estimated time"), header(text, "total filament weight [g]"),
            layers, header(text, "model label id")))
        print("   extrusion bbox X %.1f..%.1f  Y %.1f..%.1f  (bed %g..%g x %g..%g)" % (minx, maxx, miny, maxy, bx0, bx1, by0, by1))
        margins = (minx - bx0, bx1 - maxx, miny - by0, by1 - maxy)
        if min(margins) < 0:
            print("   FAIL: extrusion outside the printable area"); ok = False
        elif min(margins) < a.margin:
            print("   WARN: only %.1f mm from a bed edge (margin %.0f)" % (min(margins), a.margin))
        else:
            print("   OK: >= %.1f mm from every bed edge" % min(margins))
        sup = ext.get("Support", [0, 0, 0, 0, 0])[4] + ext.get("Support interface", [0, 0, 0, 0, 0])[4]
        print("   support extrusion %.0f mm%s" % (sup, "" if sup else " (no support on this plate)"))
        start = text.split("; EXECUTABLE_BLOCK_START", 1)[-1].split("; MACHINE_START_GCODE_END", 1)[0]
        need = {"bed levelling": ";===== bed leveling", "purge line": ";===== nozzle load line",
                "claim action": "M1002 gcode_claim_action", "home": "G28"}
        missing = [k for k, v in need.items() if v not in start]
        if missing:
            print("   FAIL: machine start G-code lacks %s -> the CLI got an unresolved machine preset" % ", ".join(missing)); ok = False
        else:
            print("   OK: Bambu A1 mini start G-code present (%d lines)" % start.count("\n"))
        if a.png:
            draw(first, (bx0, by0, bx1, by1), "%s_plate%d.png" % (a.png, n), n)
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


CRITICAL = ("layer_height", "wall_loops", "line_width", "travel_speed", "default_acceleration", "skirt_loops",
            "enable_support", "support_type", "support_style", "support_on_build_plate_only", "nozzle_temperature",
            "hot_plate_temp", "textured_plate_temp", "filament_flow_ratio", "machine_max_acceleration_x",
            "machine_start_gcode", "machine_end_gcode", "layer_change_gcode")
IGNORE = {"type", "name", "from", "instantiation", "setting_id", "filament_id", "inherits", "version", "best_object_pos",
          "compatible_printers", "compatible_printers_condition", "compatible_prints", "compatible_prints_condition",
          "printer_model", "printer_variant", "upward_compatible_machine", "is_custom_defined", "description",
          "filament_settings_id", "print_settings_id", "printer_settings_id", "pre_start_fan_time",
          "enable_prime_tower"}   # the CLI forces the prime tower off for a single filament


def norm(v):
    """Compare like the GUI does: '25' == ['25'] == 25.0, '0%' == '0.0', per-AMS lists only by first entry."""
    vals = v if isinstance(v, list) else [v]
    out = []
    for x in vals[:1]:
        x = str(x).rstrip("%")
        try:
            out.append("%g" % float(x))
        except ValueError:
            out.append(x)
    return out


def check_settings(cfg, refs):
    """The sliced project_settings.config must carry every key of the resolved presets (GUI-identical)."""
    if not refs:
        return True
    ok = True
    mism, unknown, total = [], [], 0
    for rf in refs:
        for k, v in json.load(open(rf)).items():
            if k in IGNORE:
                continue
            total += 1
            if k not in cfg:
                unknown.append(k)                 # key this CLI build does not know (deprecated/newer GUI key)
            elif norm(cfg[k]) != norm(v):
                mism.append((k, cfg[k], v))
    for k, got, want in mism:
        crit = k in CRITICAL
        ok = ok and not crit
        print("   %s: %s = %s, preset says %s" % ("FAIL" if crit else "warn", k, str(got)[:60], str(want)[:60]))
    print("== settings: %d/%d preset keys match the sliced project%s" % (
        total - len(mism) - len(unknown), total, ("; %d keys unknown to this CLI: %s" % (len(unknown), ", ".join(unknown))) if unknown else ""))
    return ok


def draw(segs, bed, path, n):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"Outer wall": "#111", "Inner wall": "#888", "Support": "#f28e2b", "Support interface": "#e15759",
              "Bottom surface": "#4e79a7", "Sparse infill": "#59a14f", "Internal solid infill": "#76b7b2",
              "Bridge": "#ff9da7", "Overhang wall": "#b07aa1", "Gap infill": "#9c755f"}
    fig, ax = plt.subplots(figsize=(6, 6))
    for feat, x0, y0, x1, y1 in segs:
        ax.plot([x0, x1], [y0, y1], color=colors.get(feat, "#bab0ac"), lw=0.7)
    ax.add_patch(plt.Rectangle((bed[0], bed[1]), bed[2] - bed[0], bed[3] - bed[1], fill=False, ec="red", lw=2))
    ax.set_xlim(bed[0] - 10, bed[2] + 10); ax.set_ylim(bed[1] - 10, bed[3] + 10); ax.set_aspect("equal")
    ax.set_title("plate %d - first layer (red = printable area)" % n); ax.grid(True, alpha=.3)
    fig.tight_layout(); fig.savefig(path, dpi=100); plt.close(fig)
    print("   wrote", path)


if __name__ == "__main__":
    main()
