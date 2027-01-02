"""Build a Sega Saturn Patcher .ssp with all four games' English files.
Usage: make_ssp_all.py any_existing.ssp output.ssp"""
import os as _os, sys as _sys; _sys.path[:0]=[_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),'tools')]
import paths
import os, sys, zipfile, hashlib, bsdiff4, time
tpl, outp = sys.argv[1], sys.argv[2]
files = {
    "PS1.EXE._DFR": ("PS1.EXE", "ps1/PS1.EXE"),
    "PS1\\PS.COM._DFR": ("PS1/PS.COM", "ps1/PS.COM"),
    "PS2.EXE._DFR": ("PS2.EXE", "ps2/PS2.EXE"),
    "PS2\\PS2IMAGE.BIN._DFR": ("PS2/PS2IMAGE.BIN", "ps2/PS2IMAGE.BIN"),
    "PS3.EXE._DFR": ("PS3.EXE", "ps3/PS3.EXE"),
    "PS3\\PS3IMAGE.BIN._DFR": ("PS3/PS3IMAGE.BIN", "ps3/PS3IMAGE.BIN"),
    "PS4.EXE._DFR": ("PS4.EXE", "ps4/PS4.EXE"),
    "PS4\\PS4BIND.BIN._DFR": ("PS4/PS4BIND.BIN", "ps4/PS4BIND.BIN"),
    "PS4\\PS4BIND.IDX._DFR": ("PS4/PS4BIND.IDX", "ps4/PS4BIND.IDX"),
}
files.update({n + "._DFR": (n, "shell/" + n) for n in ("SELECT.BIN", "SELECT.OVR", "TITLE.BIN", "BU_DATA.BIN", "ILL_DATA.BIN", "ILL_DATA.IDX", "A.CPK", "B.CPK", "C.CPK", "D.CPK")})   # the collection's own screens, gallery and videos
files = {k: (paths.DISC + a, paths.OUT + b) for k, (a, b) in files.items()}
zin = zipfile.ZipFile(tpl)
zout = zipfile.ZipFile(outp, "w", zipfile.ZIP_DEFLATED)
md5 = []
for name, (orig, new) in files.items():
    t=time.time()
    o = open(orig, "rb").read(); n = open(new, "rb").read()
    zout.writestr(name, bsdiff4.diff(o, n))
    md5.append(f"{name[:-5]}:{hashlib.md5(o).hexdigest().upper()}")
    print(name, 'diffed in %.0fs'%(time.time()-t))
for i in zin.infolist():
    if i.filename.endswith("._DFR"): continue
    data = zin.read(i.filename)
    if i.filename == "driveOrder.txt":                      # Phantasy Star IV nearer the centre: see disc_order.py
        from disc_order import reorder
        size = lambda n: (lambda q: os.path.getsize(q) if os.path.exists(q) else 1 << 20)(paths.DISC + n.replace("\\", "/"))
        data = reorder(data.decode(), size).encode()
    if i.filename == "changes.md5": data = ("\r\n".join(md5) + "\r\n").encode()
    zout.writestr(i.filename, data)
zout.close()
print(outp, "written:", [ (i.filename, i.file_size) for i in zipfile.ZipFile(outp).infolist()])
