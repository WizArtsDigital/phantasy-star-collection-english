# Phantasy Star Collection - English (Sega Saturn)

An English translation patch for *Sega Ages: Phantasy Star Collection*, the Japan-only Saturn release of Phantasy Star I-IV.

**Current version: 0.5.4.** All four games have English text. The patch is still in testing.

## How it works

The Japanese disc stays the base. The build puts the official US text, fonts, names and menus into the Japanese game data, and changes the Saturn programs only where they need it.

## Status

| Game | Checked in the Ymir emulator | Still to check |
| --- | --- | --- |
| Phantasy Star I | Intro, menus, two shops, saving and loading, a lost battle | Winning a battle, magic, items, dungeons, other party members, vehicles, ending |
| Phantasy Star II | New Game through the opening, name entry, battles | Longer play |
| Phantasy Star III | Opening, menus, town dialogue, save checks | Battles, longer play |
| Phantasy Star IV | Opening through the Holt cutscene, menus, battles, level-up | The 0.3.9 level-up line fix, shops, longer play |

Not tested on a real Saturn. Still in Japanese: the hiragana/katakana question before Phantasy Star I (either answer works), the Phantasy Star III title logo and its debug menu.

`CHANGES.txt` has the full history and technical notes.

## What you need

No Sega files are in this repo. You supply your own:

1. **`disc/`** - the files from the Japanese disc, taken out with Sega Saturn Patcher's *Extract Files*.
2. **`roms_us/`** - US ROMs, named exactly:
   - `Phantasy Star (USA, Europe) (Rev 3).sms`
   - `Phantasy Star II (USA, Europe) (Rev A).md`
   - `Phantasy Star III - Generations of Doom (USA, Europe).md`
3. **`external/`** - three disassemblies made by other people:

```
git clone https://github.com/maxim-zhao/psrp external/psrp
git clone https://github.com/lory90/ps3disasm external/ps3disasm
git clone https://github.com/lory90/ps4disasm external/ps4disasm
```

You also need Python 3 and one package: `pip install bsdiff4`. (`tools/sh2dis.py`, used only for research, also needs `capstone`.)

The Phantasy Star I build was tested with psrp commit `27ff4fc`.

## Build

```
python build_all.py path/to/PSC_English_0.5.4.ssp
```

This checks your files, builds all four games into `out/`, and packages `out/PSC_English.ssp`. The `.ssp` you pass in is a template. Any earlier patch for this disc works. Leave it out to build without packaging.

The build also tells you which files are the same as the tested 0.5.4 release.

To make a disc: open the original disc image in Sega Saturn Patcher, add the `.ssp` with *+ Game Patch*, then click *Build Image*.

## Folders

| Folder | What's in it |
| --- | --- |
| `ps1/`, `ps3/`, `ps4/` | The builders for those games |
| `tools/` | The Phantasy Star II builder, the patch packager and research tools |
| `docs/` | Notes on the Phantasy Star IV disc format |

## Legal

Phantasy Star belongs to Sega. This is an unofficial fan project, not connected with or approved by Sega.
