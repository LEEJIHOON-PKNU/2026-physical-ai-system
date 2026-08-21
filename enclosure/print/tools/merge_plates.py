"""Merge single-plate Bambu 3MF projects into ONE project with several plates.

    python3 tools/merge_plates.py out.3mf plateA.3mf plateB.3mf [...]

Each input contributes one plate: its meshes, per-object settings (enable_support ...),
support-blocker painting and transforms are preserved verbatim; only ids, mesh paths and
UUIDs are renumbered so nothing collides, and the plate origin is shifted by the printer's
plate stride so Bambu Studio shows 플레이트 1, 2, ... each sliced and printed separately.
"""
import re
import sys
import uuid
import zipfile

STRIDE_X = 250.0        # A1 mini: bed 180 mm + gap; plate N origin = N * STRIDE_X

def newuuid():
    return str(uuid.uuid4())

out, inputs = sys.argv[1], sys.argv[2:]
mesh_files, res_objs, build_items, ms_objects, plates, extra = {}, [], [], [], [], {}
ct = rels = None
oid = 0

for pi, path in enumerate(inputs):
    z = zipfile.ZipFile(path)
    model = z.read("3D/3dmodel.model").decode()
    ms = z.read("Metadata/model_settings.config").decode()
    if ct is None:
        ct, rels = z.read("[Content_Types].xml"), z.read("_rels/.rels")
        for f in z.namelist():
            if "project_settings" in f or "cut_information" in f:
                extra[f] = z.read(f)
    id_map = {}
    for m in re.finditer(r"<object id=\"(\d+)\".*?</object>", model, re.S):
        block, old_oid = m.group(0), m.group(1)
        comp = re.search(r"<component ([^>]*?)/>", block).group(1)
        old_path = re.search(r"p:path=\"([^\"]+)\"", comp).group(1).lstrip("/")
        oid += 2
        new_cid, new_path = oid - 1, "3D/Objects/object_%d.model" % (oid - 1)
        mesh = z.read(old_path).decode()
        mesh = re.sub(r"(<object id=\")\d+(\")", lambda mm: mm.group(1) + str(new_cid) + mm.group(2), mesh, count=1)
        mesh = re.sub(r"p:UUID=\"[^\"]*\"", lambda mm: 'p:UUID="%s"' % newuuid(), mesh)
        mesh_files[new_path] = mesh.encode()
        block = re.sub(r"(<object id=\")\d+(\")", lambda mm: mm.group(1) + str(oid) + mm.group(2), block, count=1)
        block = block.replace('p:path="/%s"' % old_path, 'p:path="/%s"' % new_path)
        block = re.sub(r'objectid="\d+"', 'objectid="%d"' % new_cid, block, count=1)
        block = re.sub(r'p:UUID="[^"]*"', lambda mm: 'p:UUID="%s"' % newuuid(), block)
        id_map[old_oid] = oid
        res_objs.append("  " + block.strip())
    dx = pi * STRIDE_X
    instances = ""
    for m in re.finditer(r'<item objectid="(\d+)"[^>]*/>', model):
        line, old_oid = m.group(0), m.group(1)
        new_oid = id_map[old_oid]
        tr = re.search(r'transform="([^"]+)"', line).group(1).split()
        tr[9] = "%.6f" % (float(tr[9]) + dx)
        line = re.sub(r'objectid="\d+"', 'objectid="%d"' % new_oid, line, count=1)
        line = re.sub(r'transform="[^"]+"', 'transform="%s"' % " ".join(tr), line, count=1)
        line = re.sub(r'p:UUID="[^"]*"', lambda mm: 'p:UUID="%s"' % newuuid(), line)
        build_items.append("  " + line)
        instances += ('    <model_instance>\n      <metadata key="object_id" value="%d"/>\n'
                      '      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="%d"/>\n    </model_instance>\n'
                      % (new_oid, pi * 100 + new_oid + 40))
    for m in re.finditer(r'<object id="(\d+)">(.*?)</object>', ms, re.S):
        ms_objects.append('  <object id="%d">%s</object>' % (id_map[m.group(1)], m.group(2)))
    plates.append('  <plate>\n    <metadata key="plater_id" value="%d"/>\n    <metadata key="plater_name" value=""/>\n'
                  '    <metadata key="locked" value="false"/>\n    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
                  '    <metadata key="filament_maps" value="1"/>\n%s  </plate>' % (pi + 1, instances))
    z.close()

header = re.sub(r"<resources>.*", "", zipfile.ZipFile(inputs[0]).read("3D/3dmodel.model").decode(), flags=re.S)
model_out = (header + " <resources>\n" + "\n".join(res_objs) + "\n </resources>\n"
             ' <build p:UUID="%s">\n' % newuuid() + "\n".join(build_items) + "\n </build>\n</model>\n")
ms_out = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(ms_objects) + "\n"
          + "\n".join(plates) + "\n  <assemble>\n  </assemble>\n</config>\n")

with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
    zo.writestr("[Content_Types].xml", ct)
    zo.writestr("_rels/.rels", rels)
    zo.writestr("3D/3dmodel.model", model_out)
    for pth, data in mesh_files.items():
        zo.writestr(pth, data)
    rel_lines = "".join(
        '<Relationship Target="/%s" Id="rel-%d" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>' % (pth, i + 1)
        for i, pth in enumerate(mesh_files))
    zo.writestr("3D/_rels/3dmodel.model.rels",
                '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                + rel_lines + "</Relationships>")
    zo.writestr("Metadata/model_settings.config", ms_out)
    for f, data in extra.items():
        zo.writestr(f, data)
print("wrote %s | objects %d | plates %d | stride %.0f mm" % (out, len(res_objs), len(plates), STRIDE_X))
