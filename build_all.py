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
    'roms_us/Phantasy Star (USA, Europe) (Rev 3).sms': '1110938df80f4e44c8213d7f85cfb5e6',
    'roms_us/Phantasy Star II (USA, Europe) (Rev A).md': '0fa38b12cf0ab0163d865600ac731a9a',
    'roms_us/Phantasy Star III - Generations of Doom (USA, Europe).md': '82c7bc027685cc8fc6c9e077beb1a75a',
}
EXTERNAL = ["external/psrp/disassembly/text/text1.inc", "external/ps3disasm/ps3.asm", "external/ps4disasm/ps4.asm"]
RELEASE = "0.5.4"
RELEASE_MD5 = {
    'ps1/PS.COM': '443ee29071f712bdb996b4608b7f703f',
    'ps1/PS1.EXE': '76b12901c6573e9757bc2c2e3758be37',
    'ps2/PS2.EXE': '51224c9ddde3db61cfa96a0228828640',
    'ps2/PS2IMAGE.BIN': 'c302f04a5ecdea75aef6d29366ae76df',
    'ps3/PS3.EXE': 'de38fdbff8467b3ae3b6c1448f11e6a7',
    'ps3/PS3IMAGE.BIN': 'c58efc40b06834119ff12bc1a0ac189e',
    'ps4/PS4.EXE': '3c6f8ffe14bde0778f33e3fab02b8ba7',
    'ps4/PS4BIND.BIN': '1a52c368ae99839ad0bac5aac7ae287f',
    'ps4/PS4BIND.IDX': '0e45a11cc79339a50e5a1d42a8e4f666',
}   # what the tested release contains; update when you make a new one
STEPS = ["ps1/jptext.py", "ps1/build_ps1.py", "tools/build_ps2_jpbase.py", "ps3/textblocks.py", "ps3/build_ps3.py",
         "ps4/extract_strings.py", "ps4/build_ps4.py"]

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
