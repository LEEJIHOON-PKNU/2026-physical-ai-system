"""Write the final, GUI-identical settings into a project 3MF.

    python3 tools/sync_settings.py X_SLICED.3mf X.3mf --ref machine.json process.json filament.json \
                                   --user petg_overrides.json petg_filament.json

1. Copies Metadata/project_settings.config from the sliced 3MF (the project 3MF was assembled from the
   CLI's first pass with supports OFF, and Bambu Studio shows a preset as modified ('*') -- slicing
   WITHOUT supports -- when the embedded values differ from the installed preset of the same name).
2. Restores every key the CLI mangled to the resolved preset value: per-AMS lists it truncates to one
   entry (filament_dev_ams_drying_*), keys it does not know (filament_*_safe, ...), and
   enable_prime_tower, which it forces to 0 for a single filament.
3. Records the preset lineage the GUI writes itself (inherits_group, different_settings_to_system) from
   the user preset files, so a teammate without the presets installed gets them created under the right
   Bambu system parents.
"""
import argparse
import json
import os
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from resolve_preset import resolve   # noqa: E402

META = {"type", "name", "from", "instantiation", "setting_id", "filament_id", "inherits", "version", "compatible_printers",
        "compatible_printers_condition", "compatible_prints", "compatible_prints_condition", "is_custom_defined",
        "printer_model", "printer_variant", "upward_compatible_machine", "description", "print_settings_id",
        "filament_settings_id", "printer_settings_id", "best_object_pos"}


def differs_from_system(user_json):
    """Keys whose value really differs from the Bambu system parent (what the GUI lists itself)."""
    user = json.load(open(user_json))
    mine = resolve(user_json)
    parent = resolve(user["inherits"], user["type"]) if user.get("inherits") else {}
    return sorted(k for k, v in mine.items() if k not in META and norm(parent.get(k)) != norm(v))


def norm(v):
    vals = v if isinstance(v, list) else [v]
    out = []
    for x in vals:
        x = str(x).rstrip("%")
        try:
            out.append("%g" % float(x))
        except ValueError:
            out.append(x)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sliced")
    ap.add_argument("project")
    ap.add_argument("--ref", nargs="*", default=[], help="resolved preset JSONs (tools/resolve_preset.py output)")
    ap.add_argument("--user", nargs="*", default=[], help="user preset JSONs: process then filament (for inherits_group)")
    a = ap.parse_args()

    cfg = json.loads(zipfile.ZipFile(a.sliced).read("Metadata/project_settings.config").decode())
    fixed = []
    for rf in a.ref:
        for k, v in json.load(open(rf)).items():
            if k in META:
                continue
            if k not in cfg or norm(cfg[k]) != norm(v):
                cfg[k] = v
                fixed.append(k)
    if a.user:
        users = {json.load(open(u)).get("type"): u for u in a.user}
        proc, fil = users.get("process"), users.get("filament")
        cfg["inherits_group"] = [json.load(open(proc)).get("inherits", "") if proc else "",
                                 json.load(open(fil)).get("inherits", "") if fil else "", ""]
        cfg["different_settings_to_system"] = [";".join(differs_from_system(proc)) if proc else "",
                                               ";".join(differs_from_system(fil)) if fil else "", ""]
    data = json.dumps(cfg, indent=4, ensure_ascii=False).encode()
    tmp = a.project + ".tmp"
    with zipfile.ZipFile(a.project) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            zout.writestr(info, data if info.filename == "Metadata/project_settings.config" else zin.read(info.filename))
    shutil.move(tmp, a.project)
    print("synced settings %s -> %s (%d bytes); restored %d keys: %s" % (a.sliced, a.project, len(data), len(fixed), ", ".join(fixed)))


if __name__ == "__main__":
    main()
