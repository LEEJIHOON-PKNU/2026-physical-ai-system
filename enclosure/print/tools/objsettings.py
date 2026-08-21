import sys, zipfile, re
src, dst = sys.argv[1], sys.argv[2]
per = {"CSI-NODE-PWR_Enclosure_Tray.stl": {"enable_support": "0"},
       "CSI-NODE-PWR_Desk_Stand.stl": {"enable_support": "0"},
       "CSI-NODE-PWR_Clearance_Coupon.stl": {"enable_support": "0"}}     # printed roof-down: nothing overhangs
zin = zipfile.ZipFile(src); ms = zin.read("Metadata/model_settings.config").decode()
def repl(m):
    blk = m.group(0); name = re.search(r'key="name" value="([^"]+)"', blk).group(1)
    if name not in per: return blk
    extra = "".join(f'\n    <metadata key="{k}" value="{v}"/>' for k, v in per[name].items())
    print("  per-object:", name, per[name])
    return blk.replace('<metadata key="extruder" value="1"/>', '<metadata key="extruder" value="1"/>' + extra, 1)
ms2 = re.sub(r'<object id="\d+">.*?</object>', repl, ms, flags=re.S)
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename == "Metadata/model_settings.config": data = ms2.encode()
        zout.writestr(info, data)
print("wrote", dst)
