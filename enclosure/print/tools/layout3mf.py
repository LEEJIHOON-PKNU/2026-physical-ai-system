"""Rewrite the item transforms of a Bambu 3MF so the four parts sit on one A1 mini plate with ~8-10 mm gaps."""
import sys, zipfile, re, shutil, os
src, dst = sys.argv[1], sys.argv[2]
import json
LAY = json.loads(sys.argv[3]) if len(sys.argv)>3 else None
ROT = "6.123234e-17 1 0 -1 6.123234e-17 0 0 0 1"   # +90 deg about z: (x,y)->(-y,x)
ID  = "1 0 0 0 1 0 0 0 1"
# name -> (rotation, tx, ty)  (tz is kept from the source file)
layout = {
    "CSI-NODE-PWR_Enclosure_Tray.stl":  (ROT, 40.5, 18.5),   # plate x 6..50,   y 6.5..173.5
    "CSI-NODE-PWR_Enclosure_Cover.stl": (ROT, 92.5, 18.5),   # plate x 58..102, y 6.5..173.5
    "CSI-NODE-PWR_Desk_Stand.stl":      (ID, 137.2, 266.3),  # plate x 112..162.4, y 108..164.6
    "CSI-NODE-PWR_Clearance_Coupon.stl":(ROT, 89.5, 32.0),   # plate x 115..159, y 20..78
}
if LAY:
    for k,v in LAY.items():
        if v[0] == "MAT": layout[k] = (v[1], v[2], v[3], v[4])          # explicit matrix + tz
        else: layout[k] = (ROT if v[0]=="ROT" else ID, v[1], v[2])
zin = zipfile.ZipFile(src)
model = zin.read("3D/3dmodel.model").decode()
# map object id -> name from <object id="2" name="..."> ; Bambu stores names in model_settings.config too
names = dict(re.findall(r'<object id="(\d+)"[^>]*?name="([^"]+)"', model))
if not names:
    ms = zin.read("Metadata/model_settings.config").decode()
    for oid, blk in re.findall(r'<object id="(\d+)">(.*?)</object>', ms, re.S):
        m = re.search(r'key="name" value="([^"]+)"', blk)
        if m: names[oid] = m.group(1)
print("objects:", names)
def repl(m):
    oid = m.group(1); old = m.group(2).split()
    name = names.get(oid)
    if name not in layout: return m.group(0)
    ent = layout[name]
    if len(ent) == 4: rot, tx, ty, tz = ent
    else: (rot, tx, ty), tz = ent, old[11]
    new = f"{rot} {tx} {ty} {tz}"
    print(f"  {name}: {' '.join(old)} -> {new}")
    return m.group(0).replace(m.group(2), new)
model2 = re.sub(r'<item objectid="(\d+)"[^>]*?transform="([^"]+)"', repl, model)
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename == "3D/3dmodel.model": data = model2.encode()
        zout.writestr(info, data)
print("wrote", dst)
