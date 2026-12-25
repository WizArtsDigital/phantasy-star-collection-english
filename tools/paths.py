"""Where everything lives. All paths are relative to the repo root."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISC = os.path.join(ROOT, "disc", "")                    # files extracted from the Japanese Saturn disc
ROMS = os.path.join(ROOT, "roms_us", "")                 # US ROMs
OUT = os.path.join(ROOT, "out", "")                      # everything the build writes
PSRP = os.path.join(ROOT, "external", "psrp", "disassembly", "")
PS3DIS = os.path.join(ROOT, "external", "ps3disasm", "")
PS4DIS = os.path.join(ROOT, "external", "ps4disasm", "")
PS1_US = ROMS + "Phantasy Star (USA, Europe) (Rev 3).sms"
PS2_US = ROMS + "Phantasy Star II (USA, Europe) (Rev A).md"
PS3_US = ROMS + "Phantasy Star III - Generations of Doom (USA, Europe).md"
for n in ("", "ps1", "ps2", "ps3", "ps4"):
    os.makedirs(OUT + n, exist_ok=True)
