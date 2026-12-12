# Dragon Ball Z: Budokai 3 for the PS Vita

A native PS Vita port of **Dragon Ball Z: Budokai 3** (PlayStation 2, USA Greatest Hits release, SLUS-20998). The
game's executable is recompiled to C and runs on the Vita with the PS2's hardware replaced: a renderer for the Vita's
GPU (vitaGL), sound, films through the Vita's video decoder, and controls written for the handheld. It is not an
emulator.

This repository contains **no game data**. The game is read from your own disc image of the USA Greatest Hits
release, see [Game files](#game-files).

This is an unofficial port, not affiliated with the game's rights holders.

<p align="center">
  <img src="docs/screenshots/title.jpg" width="49%">
  <img src="docs/screenshots/overworld.jpg" width="49%">
  <img src="docs/screenshots/fight.jpg" width="49%">
  <img src="docs/screenshots/controls.jpg" width="49%">
</p>

## What works

- The game from the logos through the menus, Dragon Universe and Dueling; saving and loading included. The modes are
  the PS2 game's own code.
- 16:9 without black bars: fights and the films fill the screen. The menus are stretched by default, or shown 4:3
  with gold borders or black bars.
- The fight HUD unstretched, at the sides of the screen.
- **Vita Settings** at the top of the game's Settings menu, in the game's own style, with extras and cheats (see
  below).
- The PS Vita's buttons in the game's pictures and messages, and the Controls page showing a Vita.
- Dragon Universe's flight at full speed, the land drawn by the GPU; its right stick's up and down inverted.
- Music, voices, sound effects and the films.

What changed in each version: [CHANGELOG.md](CHANGELOG.md).

## Installation

Requirements:

- A PS Vita or PS TV running HENkaku / Ensō
- `libshacccg.suprx` extracted to `ur0:data/` (see
  [this guide](https://samilops2.gitbook.io/vita-troubleshooting-guide/shader-compiler/extract-libshacccg.suprx)):
  the game's GPU programs are compiled on the Vita the first time they are needed.
- Recommended: the [CapUnlocker](https://github.com/GrapheneCt/CapUnlocker) kernel plugin, which lets the game use
  the Vita's fourth CPU core for its sound, films and graphics feed. Without it the game runs, but those share a
  core with the renderer.
- Free space on `ux0:` for the disc image (4.7 GB, or 2.3 GB packed, see below; about 75 MB more for the films)

Steps:

1. Install `DBZ_Budokai_3_Vita.vpk` from the
   [releases page](https://github.com/arielxflores/DBZ-Budokai-3-Vita/releases) with VitaShell.
2. Copy your disc image to the memory card as described below.
3. Start **Dragon Ball Z: B3** from the LiveArea.

## Game files

You need a disc image (`.iso`) of your own copy of the USA Greatest Hits release, SLUS-20998. Copy it to
`ux0:data/b3/disc.iso`. (An `.iso` under another name in `ux0:data/b3`, `ux0:data`, `ux0:` or `ux0:iso` is found
too.)

The image is 4.7 GB, most of it empty. `tools/port/discpack.py` packs it without the empty stretches into a 2.3 GB
`disc.pak`, which the game reads from `ux0:data/b3` whole or in 512 MiB parts (`disc.pak.000`, `disc.pak.001`, ...:
for a transfer that cannot take a file over 4 GB, or one that may stop halfway). On a PC, from this repository's
folder:

```
python3 tools/port/discpack.py "/path/to/your Budokai 3.iso" disc.pak
split -b 512M -d -a 3 disc.pak disc.pak.      # (only for the parts)
```

Saves are kept in `ux0:data/b3/mc0`, the settings in `ux0:data/b3/settings.txt` and a log in `ux0:data/b3/log.txt`.

### The films (optional)

The films play best as MP4 files, which the Vita's video decoder plays; without them they are decoded from the disc
image in software, which is slower. To make them from your own disc on a PC (Linux or WSL, with `ffmpeg`), from this
repository's folder:

```
bash tools/movies/b3_movies.sh "/path/to/your Budokai 3.iso" "$PWD/movies"
```

Then copy the `.mp4` files from `movies` to `ux0:data/b3/movies/` on the Vita.

## Controls

The PS2 controller's buttons are where they are on the Vita, with these differences:

- **L2 / R2**: the left and right halves of the rear touch pad, or of the screen: Settings > Controls > L2 / R2
  (*Rear* or *Front*, under Vibration).
- **SELECT held**: the port's settings screen, anywhere in the game (a short press goes to the game).

## Vita Settings

In the game: **Settings > Vita Settings**, the first row (Cross opens it; Up / Down a row, Left / Right change it,
Circle or Triangle goes back). The same settings are also on the screen you get by holding SELECT.

Display:

- **Menus**: *Stretched* (across the 16:9 screen, the default), *4:3 borders* or *4:3 black bars*. Fights and the
  films are always 16:9.
- **Fight HUD**: *At the sides* (unstretched, each part at its side of the screen; the default), *In the middle*
  (unstretched, as on a 4:3 screen) or *Stretched*.
- **Fight frame rate**: *Up to 60* (as many pictures as the Vita can draw; the default) or *Even* (60 where the Vita
  keeps up, else a steady 30).
- **Resolution**: *100%* (the screen's own 960 x 544; the default) or lower: the pictures drawn at fewer pixels and
  scaled up, softer. Takes effect at the next start.
- **Hyper Mode glow**: *On* (the red glow over a fighter in Hyper Mode, as in the game) or *Off* (only the aura).
- **Screen**: Cross opens the game's own Screen page (Brightness Control, Screen Adjust).

Extras:

- **Unlock all capsules**: every capsule, 9 of each (characters, stages, modes, skills, items and equipment) for the
  save you load. Save in Settings > Save/Load to keep them.

Cheats, for player 1 and player 2 separately: health (infinite, one hit KOs, healing past the bars), ki (infinite,
none, never changes by itself), fatigue (never tired, tired after a hit), recovery from fatigue at once, Ultimate
Body and speed (fast, very fast).

Everything but the display settings is off by default, and each one goes back to the game's own behaviour when you
turn it off.

### Your own border

The border of *4:3 borders* is z3xox's gold border (see [Credits](#credits)). To use your own, put a `trim.png`
and / or a `fill.png` in `ux0:data/b3/bars/`:

- `trim.png` is the strip along the picture's edge. It is drawn as high as the screen at its own width-to-height
  proportion (the gold one is 34 x 720).
- `fill.png` is the panel over the rest of the side, stretched to fit (the gold one is 126 x 720).

Both are drawn as they are on the left and mirrored on the right. Either file alone replaces only its piece; any
size works, and transparent parts show black. They are read when the border is first drawn, so restart the game
after changing them.

## Notes

- The port runs the Vita at 444 MHz (CPU) / 222 MHz (GPU and bus).
- Only the USA Greatest Hits release (SLUS-20998) is supported.
- If a scene the tests never reached uses a VU1 program the port has not compiled, it still runs, more slowly, and
  the game leaves that program in `ux0:data/b3/vu1dump`: opening an issue with those files lets the next version
  compile it.

## Building

The build needs [VitaSDK](https://vitasdk.org/), Python 3 and the game's executable (`SLUS_209.98`) from your own
disc, which the recompiler turns into C:

```
cp /path/to/SLUS_209.98 .
bash tools/regen_b3.sh       # the game's code recompiled to C, into gen-b3 (not kept in the repository)
bash tools/regen_b3_vu.sh    # its VU1 programs' code
bash tools/vitagl/build.sh   # vitaGL with this port's patch
make vita                    # build/vita-b3/iw.vpk
```

Most of the game's VU1 programs are in its executable; the rest come from its data files and are not kept in the
repository: a run of the PC build (`make host`) with `IW_VU_DUMP=config/b3/vu1extra` writes each one it meets, and
`tools/regen_b3_vu.sh` compiles them. The same code base builds the Infinite World port (`make GAME=iw`). How the
port works: [handoff/README.md](handoff/README.md); the development notes: [NEXT-B3.md](NEXT-B3.md).

## Credits

- [arielxflores](https://github.com/arielxflores), the port, made with Claude (Anthropic's AI) writing the code
- [z3xox](https://github.com/z3xox) for the gold border art (`assets/bars`) and
  [Tenkaichi3Decomp](https://github.com/z3xox/Tenkaichi3Decomp), whose ideas and code the Tenkaichi 3 Vita port,
  and the ports after it, build on
- Grognougnou (and NIM) for the PCSX2 codes the extras and cheats come from
  ([grognougnou.com](https://www.grognougnou.com/budokai-3-cheats.html))
- Dimps, the developer of Dragon Ball Z: Budokai 3
- [Rinnegatamante](https://github.com/Rinnegatamante) for vitaGL and vitaShaRK, and
  [bythos14](https://github.com/bythos14) for SceShaccCgExt
- The [VitaSDK](https://vitasdk.org/) team
- The third-party code and data used by the port are listed in [THIRD_PARTY.md](THIRD_PARTY.md).

## License

The port's code is under the [GNU Affero General Public License, version 3](LICENSE), as Tenkaichi3Decomp's port
code and the Tenkaichi 3 Vita port are. `tools/vitagl/vitagl-iw.patch` modifies vitaGL and is under vitaGL's
license (LGPL-3.0). The third-party pieces keep their own licenses, see [THIRD_PARTY.md](THIRD_PARTY.md).

Dragon Ball, Dragon Ball Z and Budokai 3 belong to their rights holders. This project is not affiliated with or
endorsed by them, and distributes none of the game's data. You need your own legally obtained copy of the game to
use it.
