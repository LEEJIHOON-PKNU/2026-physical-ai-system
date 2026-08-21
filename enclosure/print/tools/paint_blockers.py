"""Paint support BLOCKERS on the snap-window lintel undersides of the cover mesh inside a Bambu 3MF."""
import sys, zipfile, re, numpy as np
src, dst, code = sys.argv[1], sys.argv[2], sys.argv[3]          # code: "8" (expected blocker) or "4"
zin = zipfile.ZipFile(src)
root = zin.read("3D/3dmodel.model").decode()
# object name -> component path + transform
names = dict(re.findall(r'<object id="(\d+)"[^>]*?name="([^"]+)"', root))
if not names:
    ms = zin.read("Metadata/model_settings.config").decode()
    for oid, blk in re.findall(r'<object id="(\d+)">(.*?)</object>', ms, re.S):
        names[oid] = re.search(r'key="name" value="([^"]+)"', blk).group(1)
comp = {}
for oid, blk in re.findall(r'<object id="(\d+)"[^>]*>(.*?)</object>', root, re.S):
    m = re.search(r'<component p:path="([^"]+)"[^>]*transform="([^"]+)"', blk)
    if m: comp[oid] = (m.group(1), [float(v) for v in m.group(2).split()])
cover_id = next((k for k, v in names.items() if v == "CSI-NODE-PWR_Enclosure_Cover.stl"), None)
if cover_id is None:
    import shutil; shutil.copyfile(src, dst); print("no cover on this plate -> copied unchanged"); raise SystemExit(0)
path, tf = comp[cover_id]; offz = tf[11]
fn = path.lstrip("/")
model = zin.read(fn).decode()
verts = np.array([[float(x) for x in m] for m in re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', model)])
LINTEL_Z = 8.1 - offz          # STL z of the window tops, in mesh-local z
print(f"cover mesh {fn}, offset z {offz}, lintel local z {LINTEL_Z:.2f}, verts {len(verts)}")
painted = 0
def repl(m):
    global painted
    i1, i2, i3 = int(m.group(1)), int(m.group(2)), int(m.group(3))
    p = verts[[i1, i2, i3]]
    n = np.cross(p[1]-p[0], p[2]-p[0]); ln = np.linalg.norm(n)
    if ln < 1e-9: return m.group(0)
    n /= ln
    if n[2] < -0.9 and np.all(np.abs(p[:, 2] - LINTEL_Z) < 0.05):
        painted += 1
        return f'<triangle v1="{i1}" v2="{i2}" v3="{i3}" paint_supports="{code}"/>'
    return m.group(0)
model2 = re.sub(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"/>', repl, model)
print("painted triangles:", painted)
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename == fn: data = model2.encode()
        zout.writestr(info, data)
print("wrote", dst)
