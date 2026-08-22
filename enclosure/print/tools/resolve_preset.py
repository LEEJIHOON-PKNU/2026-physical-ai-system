"""Flatten a Bambu Studio preset (machine / process / filament) for the CLI.

    python3 tools/resolve_preset.py petg_overrides.json out.json          # a user preset file
    python3 tools/resolve_preset.py "Bambu Lab A1 mini 0.4 nozzle" out.json --type machine

Bambu's presets are thin layers: `inherits` chains (leaf -> ... -> fdm_*_common) and, for
machines, `include`d template files that hold the start/end/layer-change G-code. The GUI
resolves all of that; `bambu-studio --load-settings` does NOT -- it applies only the keys
written in the file it is given, on top of whatever the input project (or the built-in
PrusaSlicer defaults) already carries. That is how the first sliced files got a 2-line
start G-code (no bed levelling, no purge line) and, after switching machine files, a
process with travel_speed 120 / line_width 0.4 / skirt 1 instead of the A1 mini values.

This script walks the chain exactly like the GUI (parent first, then `include`s, then the
file's own keys) using the cloud-synced system profiles in
~/Library/Application Support/BambuStudio/system/BBL (falling back to the app bundle), so
the CLI receives every key explicitly and the result is identical to what the GUI slices.
tools/gcode_check.py verifies the sliced project_settings.config against the GUI afterwards.
"""
import argparse
import json
import os

SYSTEM = os.path.expanduser("~/Library/Application Support/BambuStudio/system/BBL")
BUNDLE = "/Applications/BambuStudio.app/Contents/Resources/profiles/BBL"
META = {"inherits", "include", "instantiation"}


def base_dir():
    return SYSTEM if os.path.isfile(os.path.join(SYSTEM, "machine", "fdm_machine_common.json")) else BUNDLE


def read(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def system_file(typ, name):
    return os.path.join(base_dir(), typ, name + ".json")


def resolve_dict(raw, typ):
    out = resolve_dict(read(system_file(typ, raw["inherits"])), typ) if raw.get("inherits") else {}
    for inc in raw.get("include", []):
        out.update({k: v for k, v in read(system_file(typ, inc)).items() if k not in META and k != "name"})
    out.update({k: v for k, v in raw.items() if k not in META})
    return out


def resolve(src, typ=None):
    raw = read(src) if os.path.isfile(src) else read(system_file(typ, src))
    typ = typ or raw["type"]
    cfg = resolve_dict(raw, typ)
    cfg["type"] = typ
    cfg["name"] = raw["name"]
    cfg["instantiation"] = "true"
    return cfg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="preset JSON file, or a system preset name (then give --type)")
    ap.add_argument("dst")
    ap.add_argument("--type", choices=["machine", "process", "filament"])
    a = ap.parse_args()
    cfg = resolve(a.src, a.type)
    with open(a.dst, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=1, ensure_ascii=False)
    print("resolved %s '%s' (%s): %d keys -> %s" % (cfg["type"], cfg["name"], base_dir(), len(cfg), a.dst))


if __name__ == "__main__":
    main()
