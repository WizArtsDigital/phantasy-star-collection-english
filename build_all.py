#!/usr/bin/env python3
"""Build the English Phantasy Star Collection files from your own disc and ROMs.

    python build_all.py                      check inputs, build all four games into out/
    python build_all.py PSC_English_x.ssp    the same, then package out/PSC_English.ssp
                                             (any existing .ssp for this disc works as the template)
"""
import hashlib, os, subprocess, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
INPUTS = {
    'disc/PS1.EXE': '37a723872beb3bd1a65693b581c94232',
    'disc/PS1/PS.COM': '306b0d5f9c793dc848e05c0f30956bb1',
    'disc/PS2.EXE': '5588a30969c16555c8adff76dd49aced',
    'disc/PS2/PS2IMAGE.BIN': 'ad692c895d5c2cab7b616df2135ea3b4',
    'disc/PS3.EXE': 'bf8653d94c92c3f74c2441e9b257a02d',
    'disc/PS3/PS3IMAGE.BIN': '359958755d967864711bb503a125ccc7',
    'disc/PS4.EXE': '0373db06256c758d8b96bce19610fc07',
    'disc/PS4/PS4BIND.BIN': 'ffa9fac4f0ffe92aeff83e72780b0315',
    'disc/PS4/PS4BIND.IDX': '99b22df4c04c0d38c8255377850d3168',
    'disc/SELECT.BIN': 'd8b5ad6eb0943840977c265d48a1fba9',
    'disc/SELECT.OVR': '6daca7073496dc286a865dc54037395c',
    'disc/TITLE.BIN': '716579629a2d8fcccf01d3cbd44ed360',
    'disc/BU_DATA.BIN': 'a7fb5bfba464332b119cb278430898f9',
    'disc/ILL_DATA.BIN': 'e6bb7ce706d2f2560bef1b15adeee6c1',
    'disc/ILL_DATA.IDX': '05106896e199ff5437f10634b31a2b40',
    'disc/A.CPK': '3a35c105cde989c45a871fcbfad4c3b6',
    'disc/B.CPK': '8c880cbb6e9fabb6a2f4e0f433d99931',
    'disc/C.CPK': '8deb04720991ace58e94078621a20783',
    'disc/D.CPK': '7e9a367fbd0beb215307c2876982b465',
    'roms_us/Phantasy Star (USA, Europe) (Rev 3).sms': '1110938df80f4e44c8213d7f85cfb5e6',
    'roms_us/Phantasy Star II (USA, Europe) (Rev A).md': '0fa38b12cf0ab0163d865600ac731a9a',
    'roms_us/Phantasy Star III - Generations of Doom (USA, Europe).md': '82c7bc027685cc8fc6c9e077beb1a75a',
}
EXTERNAL = ["external/psrp/disassembly/text/text1.inc", "external/ps3disasm/ps3.asm", "external/ps4disasm/ps4.asm"]
RELEASE = "0.6.2"
RELEASE_MD5 = {
    'ps1/PS.COM': 'afe0a6d65a8fe868d75886e6ebc9d550',
    'ps1/PS1.EXE': '76b12901c6573e9757bc2c2e3758be37',
    'ps2/PS2.EXE': 'a563e48bc89167b3e4b815744a7ff1d0',
    'ps2/PS2IMAGE.BIN': '689385799ea5fe6ada2eb5a9bc464b8a',
    'ps3/PS3.EXE': 'f7949aaa6a44fda0022e27222d042fbf',
    'ps3/PS3IMAGE.BIN': '8a9701f289a3dc801c0db23479f7be2f',
    'ps4/PS4.EXE': '3c6f8ffe14bde0778f33e3fab02b8ba7',
    'ps4/PS4BIND.BIN': 'c19e5280e7e51ae66d87016d56a5460d',
    'ps4/PS4BIND.IDX': '27997d69111f76c89f711e5097937533',
    'shell/SELECT.BIN': '1dee59dbee78559cf4539f5a86fec1bd',
    'shell/SELECT.OVR': 'efcdc5fbecc22da3a7578533dcaf1bc8',
    'shell/TITLE.BIN': '55f96f67c63f5ea74618145339aa2848',
    'shell/BU_DATA.BIN': 'ed3cfa58c443ab7bbf6f1d7f43fbb8a3',
    'shell/ILL_DATA.BIN': '0de781806cd6da0fcc052460bf50f6da',
    'shell/ILL_DATA.IDX': '6a6a21ccb256199f70837bfa751c2812',
    'shell/A.CPK': '07a5d8c1bc6139f0463d9f30df26247d',
    'shell/B.CPK': '030534ad8dea1a00ae1e37f35205d7a7',
    'shell/C.CPK': 'f5a5c7e38dd48e58101d4d23d44b8b99',
    'shell/D.CPK': '6f7d9238657ffd961eeee33925ab60f3',
}   # what the tested release contains; update when you make a new one
STEPS = ["ps1/jptext.py", "ps1/build_ps1.py", "tools/build_ps2_jpbase.py", "ps3/textblocks.py", "ps3/build_ps3.py",
         "ps4/extract_strings.py", "ps4/build_ps4.py", "shell/build_menus.py", "shell/build_gallery.py", "shell/build_gallery_bw.py", "shell/build_videos.py"]

def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()

bad = []
for f, want in INPUTS.items():
    p = os.path.join(ROOT, f)
    if not os.path.exists(p): bad.append("missing:       " + f)
    elif md5(p) != want: bad.append("wrong version: " + f)
bad += ["missing:       " + f for f in EXTERNAL if not os.path.exists(os.path.join(ROOT, f))]
if bad: sys.exit("Fix these first (see README.md):\n  " + "\n  ".join(bad))
for s in STEPS:
    print("==", s, flush=True)
    d, f = os.path.split(os.path.join(ROOT, s))
    subprocess.run([sys.executable, f], cwd=d, check=True)
print()
for f, want in RELEASE_MD5.items():
    print("same as " + RELEASE if md5(os.path.join(ROOT, "out", f)) == want else "CHANGED since " + RELEASE, "-", f)
if len(sys.argv) > 1:
    out = os.path.join(ROOT, "out", "PSC_English.ssp")
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_ssp_all.py"), os.path.abspath(sys.argv[1]), out], check=True)
