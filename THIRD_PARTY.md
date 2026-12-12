# Third-party code and data

## In the Vita program (linked into `eboot.bin`)

| Component | Use | License |
|---|---|---|
| [vitaGL](https://github.com/Rinnegatamante/vitaGL) by Rinnegatamante, with this port's changes (`tools/vitagl/vitagl-iw.patch`) | OpenGL-style rendering on the Vita's GPU | LGPL-3.0 |
| [vitaShaRK](https://github.com/Rinnegatamante/vitaShaRK) by Rinnegatamante | Shader compilation at run time (for vitaGL) | LGPL-3.0 |
| [SceShaccCgExt](https://github.com/bythos14/SceShaccCgExt) by bythos14 | Extension library for the system's shader compiler (for vitaShaRK) | GPL-3.0 |
| [math-neon](https://github.com/vitasdk/packages/tree/master/math-neon) by Lachlan Tychsen-Smith | NEON maths routines (for vitaGL) | MIT |
| [zlib](https://zlib.net/) by Jean-loup Gailly and Mark Adler | Compression | zlib |
| [stb_image](https://github.com/nothings/stb) by Sean Barrett (`runtime/third_party/stb_image.h`) | Reading the border's PNGs and the settings page's pictures | Public domain / MIT |
| The PSPSDK's 8 x 8 font (`runtime/vita/debugScreenFont.c`, `runtime/ux_font.h`) by Marcus R. Brown, James Forshaw and John Kelley | The text of the SELECT settings screen | BSD |
| newlib (C library) and the [VitaSDK](https://vitasdk.org/) system stubs | C library, system calls | BSD-style / MIT |
| z3xox's gold border (`assets/bars`), from [Tenkaichi3Decomp](https://github.com/z3xox/Tenkaichi3Decomp) | The border of the *4:3 borders* menus | AGPL-3.0 |

`libshacccg.suprx`, the system's shader compiler, is not included: each user extracts it from their own Vita.

## Not included, used when present on the Vita

| Component | Use | License |
|---|---|---|
| [CapUnlocker](https://github.com/GrapheneCt/CapUnlocker) by GrapheneCt | Lets the port's sound, film and graphics-feed threads use the fourth CPU core | MIT |

## Used at build time only

| Component | Use | License |
|---|---|---|
| [Nunito](https://fonts.google.com/specimen/Nunito) (`tools/replace/fonts`, its license in `Nunito-OFL.txt`) | The lettering of the Vita Settings page and the Settings menu's names (`tools/replace/b3_vspage.py`, `b3_paints.py`; the results are in `runtime/vspage_atlas_b3.h`, `runtime/upload_replace_b3.h`) | SIL Open Font License 1.1 |
| [Liberation Sans](https://github.com/liberationfonts/liberation-fonts) and [Inter](https://rsms.me/inter/) (the system's copies) | The lettering of the port's own help lines and labels (`tools/replace/b3_vspage.py`, `b3_paints.py`; the results are in `runtime/vspage_atlas_b3.h`, `runtime/upload_replace_b3.h`) | SIL Open Font License 1.1 |
| `tools/vita/InstrProfilingPlatformVita.c`, from the [LLVM](https://llvm.org/) profile runtime | Profile-guided optimisation builds | Apache-2.0 with LLVM exception |
| `tools/vita/ldscript-lld.ld`, from GNU binutils' linker scripts | The Vita program's memory layout | The FSF's permissive notice in the file |
| `tools/prof/qemu/iwcache.c`, from QEMU's cache plugin by Mahmoud Mandour | Cache measurements on the PC (development only) | GPL-2.0-or-later |

## Data

- The extras and cheats (`runtime/b3_cheats.c`) apply the effects of Grognougnou's and NIM's PCSX2 codes for the
  game's USA Greatest Hits release ([grognougnou.com](https://www.grognougnou.com/budokai-3-cheats.html)).
- The game's function list (`b3_funcs.csv`) is the port's own (`tools/port/find_funcs.py`); the names it shares with
  Infinite World (`config/iw2b3_funcs.map`) come from Rage-lab's Ghidra project of that game,
  [Dragonball-Z-Infinite-World-Decomp](https://github.com/Rage-lab/Dragonball-Z-Infinite-World-Decomp).
