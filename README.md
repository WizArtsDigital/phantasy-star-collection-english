# Phantasy Star Collection - English (Sega Saturn)

An English translation patch for *Sega Ages: Phantasy Star Collection*, the Japan-only Saturn release of Phantasy Star I-IV.

**Current version: 0.6.1.** All four games, the collection menus, the save screens and the TV commercials are in English. The patch is still in testing.

## How it works

The Japanese disc stays the base. The build puts the official US text, fonts, names and menus into the Japanese game data, and changes the Saturn programs only where they need it.

## Status

| Part | Checked in the Ymir emulator | Still to check |
| --- | --- | --- |
| Collection menus | Menus, options, save-memory screens, gallery, all four commercials | "Memory not formatted" screens (the console formats its memory at power-on, so they never came up) |
| Phantasy Star I | All townspeople and event scenes, shops, hospital, church, battles, magic, items, dungeon, one vehicle, ending | A full playthrough |
| Phantasy Star II | 101 of 119 maps, shops, services, status and equipment screens, battles, level-up, story scenes, poison and sleep icons, ending | The paralysis icon, a full playthrough |
| Phantasy Star III | 278 scenes, battles, shops, inn, save, marriage, all four endings, techniques, technique shop, church | The church reviving someone, a full playthrough |
| Phantasy Star IV | All 351 maps, shops, inns, battles, defeat, level-up, save slots, ending and credits | A full playthrough |

These checks jumped straight to each place. Nobody has played any of the games from start to finish yet, and nothing has been tested on a real Saturn.

Still in Japanese: tiny handwritten notes inside some storyboard and enemy-sheet sketches in the Phantasy Star IV gallery, a few drawn sound effects, and the spoken words in the commercials. On-screen text in the commercials has English captions.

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

You also need Python 3 and these packages: `pip install bsdiff4 numpy pillow scipy`. The video captions also need `ffmpeg`. (`tools/sh2dis.py`, used only for research, also needs `capstone`.)

The Phantasy Star I build was tested with psrp commit `27ff4fc`.

## Build

```
python build_all.py path/to/PSC_English_0.6.1.ssp
```

This checks your files, builds all four games into `out/`, and packages `out/PSC_English.ssp`. The `.ssp` you pass in is a template. Any earlier patch for this disc works. Leave it out to build without packaging.

The build also tells you which files are the same as the tested 0.6.1 release.

To make a disc: open the original disc image in Sega Saturn Patcher, add the `.ssp` with *+ Game Patch*, then click *Build Image*.

## Folders

| Folder | What's in it |
| --- | --- |
| `ps1/`, `ps3/`, `ps4/` | The builders for those games |
| `shell/` | The collection menus, gallery and videos, plus the fonts they use |
| `qa/` | The test rig |
| `tools/` | The Phantasy Star II builder, the patch packager and research tools |
| `docs/` | Notes on the Phantasy Star IV disc format |

## Legal

Phantasy Star belongs to Sega. This is an unofficial fan project, not connected with or approved by Sega.
