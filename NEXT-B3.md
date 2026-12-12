# Budokai 3 on the PS Vita: where it stands, how it is made

Started 2026-12-01 from the Infinite World port's build 218 (this repository, branch `b3`). Infinite World's own
notes stay in NEXT.md; the IW port goes on in its own chat, and this branch takes its runtime improvements later
by merging.

## How it is made

Budokai 3 and Infinite World are the same Dimps engine four years apart (the same task list, renderer packets, VU1
programs' family, CRI ADX / Sofdec, AMSOUND), so the port is Infinite World's recompiler and runtime pointed at
Budokai 3's executable (SLUS_209.98, the USA Greatest Hits disc, "DBZ3GH"):

1. **The function map, without a Ghidra project** (there is none for Budokai 3): `tools/port/find_funcs.py`
   finds the functions from the code itself (every jal target; a function ends at a jr ra / j that no branch
   before it jumps past; padding skipped). Checked on Infinite World's executable against its Ghidra map: 10,568
   of its 11,899 starts found, 185 named functions missed (those reached only through pointers: `fnptrs.py`'s
   entries cover them). Budokai 3: 8,356 functions, code up to 0x321900.
2. **Infinite World's names carried over** (`tools/port/match_funcs.py`, passes repeated until nothing new: equal
   code with addresses masked, the call graph, referenced strings, near-equal code (sequence ratio), equal call
   sequences, the order between two matched functions): 4,100 of Budokai 3's 8,356 functions matched, 1,957 given
   a name (`config/iw2b3_funcs.map`, `b3_funcs.csv`).
3. **The data addresses carried over** (`tools/port/data_map.py`): the addresses each pair of matched functions
   computes, aligned instruction by instruction, voted: 2,758 pairs (`config/iw2b3_data.map`). gp: IW 0x4a35f0,
   B3 0x42f8f0.
4. **The configuration** (`tools/port/port_config.py` -> `config/b3/`): the HLE table at Budokai 3's addresses
   (87 of IW's 107 entries; the rest listed as "not yet" in it), and `names.txt`: the 23 functions the runtime
   calls or wraps by Infinite World's name, so the runtime's references bind to Budokai 3's (emit.py `--names`; a
   Budokai 3 function whose own address is one of those names is called G_<address>). `entries.txt`: 484
   functions reached only through pointers.
5. **Recompiled**: `tools/regen_b3.sh` -> gen-b3 (8,882 functions; 19 jr's with no table found, 1 missing target:
   both logged at run time if reached). VU1: `vurecomp.py`, `vuwords.py`, `VUSPLIT=4 vunative.py` on SLUS_209.98.
6. **Built**: `make GAME=b3 host` (PC) / `make GAME=b3 vita` (title ID DBZB00003, `ux0:data/b3/`).
   `runtime/game.h`: the game's addresses the runtime uses (`GAME_IW` 0 in Budokai 3 builds), the data folder.
   `runtime/b3_stubs.c`: IW functions without a Budokai 3 counterpart (never called by its code).

## Budokai 3: the addresses (checked by hand)

- The task list: runner 0x1461a0 (IW 0x140200), its call of each task 0x1461e0 (jalr; IW 0x14023c), return
  0x1461e8; head 0x436458, sentinel 0x436470 (IW 0x4acd58 / 0x4acd70; data map 3 and 10 votes, and the runner's
  own lui / lw).
- Hand-matched library functions (port_config.py MANUAL): scePadInit 0x116550 (one function in B3's libpad 3.0;
  IW's split at 0x10e2f8), scePadGetDmaStr 0x116bf8, sceMcEnd 0x119e30, sceMcChangeThreadPriority 0x119e98,
  qcopy64 0x12fa30; Sofdec mwPlyStartFname 0x1867c8, mwPlyStartFnameLp 0x18a638, mwSfdStop 0x186a98,
  mwPlyDestroy 0x184548 (B3's CRI is older: IW has a stub in front of each). sceSifSetDma is a system call in
  B3's libkernel (kernel.c's 0x77).
- The screen projection's factor: 0x4280b4 (gp - 0x783c; IW 0x49c054); its builder matched by order only
  (0x132640): to check before widescreen is turned on.
- The DMA queue: 0x436040 / 0x436050 (channels), 0x436080 (queues); ADXM's lock data 0x3bc4e0, 0x3bc4b0,
  0x3bc538, 0x3c3dd0 (IW 0x424910 ...): carried over, not used yet.

## Fixed on the way (build 2)

- **The disc's file search** (iop.c, SearchFile): Budokai 3's older libcdvd sends 300 bytes (the name at 0x24, the
  EE address for the result at 0x124, its own buffer, then the layer); the result went nowhere, so CRI read
  CACHE.LST from sector 0 and searched garbage names; later its file loader stopped at "# DATA LOAD #" (an ADXF open
  failed: the loader's error flag gp-0x7358 stays set) after the memory card's New Game. Found by gdb on the PC build.
- **The stack pointer after sceSifInitRpc**: in both games a "jr ra" stub's delay slot is sceSifInitRpc's first
  instruction (addiu sp, -64). find_funcs.py made a function start after that slot (0x10d824), the HLE went there,
  and every call left sp 64 bytes down (the search's result was copied to the wrong place). A start is no longer
  made after a delay slot that is itself a function's start; the HLE is at 0x10d820.
- IW's picture and message patches (upload_replace.c: the Options pages, the Controller page, the messages without
  "PS2") scan main memory for IW's structures and wrote into Budokai 3's: the screen went black once the game's
  steps were counted. Off in Budokai 3 (GAME_IW).
- **The fighters' bodies** (limbs flung across the stage, heads apart from bodies): the skinning rewrite
  (hle_skin_tree) returns the walk's pointer in s0, as the game's function does; Infinite World's hle.txt marks it
  "asguest" (its callers reload s0 after the call), and port_config.py dropped that word when it carried the table
  over, so the callers kept a stale s0 and read the next model's transforms from the wrong place. The flags are carried
  over now; IW_SKIN_CHECK=3 agrees (s0 and the vertices; the few words apart are the interrupts' counters).
  IW_SKIN_HLE=0 (tests): the recompiled function only.

## Build 3: Infinite World's builds 219-262 merged in (2026-12-08)

The Infinite World port's history was rewritten for its release (a new root); its build 218 (bc52a1c) is this
branch's base (52f97d9) less re/ and some notes, so the merge used a local graft (`git replace --graft bc52a1c
52f97d9`: a later merge from IW needs it again, or merges from the last merged IW commit, 649ca16, its build 262).

Carried over as they are (the engine's, each checked on the PC in a fight here): the recompiler's --merge-tails,
--cs-elide, --sp-names (tools/regen_b3.sh), SP_RAW; the cores rebalanced (the GS thread alone on the fourth); two
skinning helpers (cores 0 and 2) with their prefetches and block stores; the draw thread's native indices in GPU
memory and the still pieces' strips across pictures; the VIF read-aheads off; the freeze watchdog; the memory card's
"." and ".." (IW build 233: Load Game on the Vita); the timer woken by the draw thread; the Fight frame rate (Up to
60 / Even), the Resolution and L2 / R2 on the touch settings; the settings screen (hold SELECT); the 4:3 menus with
z3xox's gold border or black bars; the model chains' sends at B3's call sites (port_config.py now carries hle.txt's
"site" lines: 0x13ed30, 0x13ec00) and hle_qstart at 0x1419a0; WAVE AFTERDRAW never left out (B3's 0x260510).
IW_SKIN_CHECK agrees, IW_DMAH_CHECK 262,144 checked, 0 differ.

Made Budokai 3's own:
- Widescreen on by default (IW_WIDE=0 for 4:3): wide.c's wide_step keeps the projection factor (0x4280b4, the game's
  4:3 0x3f5a740e, the same as IW's) and the battle camera's copy (0x44af20) at the Vita's 16:9 each step, 4:3 while
  the menus are 4:3. Both are the words Grognougnou's widescreen code for this disc writes: 0x4280b4 confirmed.
- runtime/b3_cheats.c (in place of cheats.c, the same interface): Grognougnou's USA Greatest Hits codes
  (C97EF0A4.pnach): Unlock all capsules, Hyper Mode glow, and per player Health (infinite, one hit KOs, heal past the
  bars), Ki (infinite, none, never changes alone), Fatigue, Recovery from fatigue, Ultimate Body, Speed. Checked on
  the PC (IW_CHEAT_PROBE=1): player 1's health held at 7000.0 (3000.0: three bars), player 2's speed 1.5.
- ux.c: Budokai 3's rows (Menus, Fight frame rate, Resolution, the cheats); IW's Unlock All, HUD, Screen page,
  Options rows, Dragon Mission and popups left to GAME_IW.

Left out for Budokai 3 (IW's own screens or functions without a checked counterpart; config/b3/hle.txt "not yet"):
hle_mesh_pk (no B3 match), hle_skel_chain (B3 0x2a3660 a near match: to check against the decompile), the HUD's
16:9 narrowing (B3's HUD functions to find), the cameras' hooks (wide_step does their work), the Options' Vita
Settings page (B3's Options menu to hook), the missions' clock. The codes that change instructions (Hyper Mode's time,
Hyper Mode off) need hooks of their functions.

## Build 4 (2026-12-08, virtual tests while the Vita was busy)

- Vita3K, build 3 with b3-fight-env.txt's settings: boot to a COM vs COM fight by the script, then ~16,000 steps of
  fights (the skinning helpers on their threads, the skinned strips' arena, the native draws): no fault, no freeze.
- The fight HUD kept 4:3 in 16:9 (ux.c; Vita Settings > Fight HUD: at the sides / in the middle / stretched): the
  2D batches' variables at B3's addresses (game.h G_PRIM_*: the data map's direct pairs), the batch's end hooked at
  0x138990 (IW's 0x132310 with one nop more), B3's HUD tasks by their functions (G_HUD_TASK: FIX DRAW 0x21da80, the
  combo and damage counters, the messages, the lever, the pause menu) instead of IW's draw functions; one context for
  all, what sits in the middle fifth narrowed about the middle. Checked on the PC: the panels at the edges, the timer
  in the middle.
- The native bone chains (hle_skel.c) at B3's 0x2a3660: IW's 0x262970 with its branch-likelies as plain branches
  (the loads moved to the branches' targets); IW_SKEL_CHECK: 299 calls, 0 differ.
- The settings screen checked on the PC (hold SELECT at the main menu): B3's rows; the menus 4:3 with the gold
  borders behind it.
- The banners: not the characters' shadow pass either (IW_TASK_SKIP=1c7040: still dark).
- The banners, a fight picture's draws (IW_OPS_DUMP=6500 IW_OPS_DUMP_MIN=200, 304 draws; its screenshot is the one
  named by the vertical blank, ~step + 2395 here): only one draw has fog (not a banner), and the stage's draws are
  all hv 0 (the CPU's vertices, not the native GPU path: consistent with IW_NATIVE=0 changing nothing). Next: a
  PC switch leaving out one texture slot's draws (IW_SKIP_TEX) to find the banners' draw, then its state (CLUT,
  TEXA, TCC, alpha) against the reference.
- Vita3K, build 4: the same fight script, ~15,600 fight steps with the native bone chains: no fault, no freeze.
- B3's mesh packets (FUN_00138e40, the game thread's hottest function on the PC in a fight, ~3-4%): IW's 0x1327f0
  (made native in IW build 220) grew to 3,328 bytes here (IW 1,036; 0.39 alike: B3's has its callees inlined, its
  tables at 0x3a7000..): a native one of its own from the decompile (433 lines), with hle_mesh.c's check, once a
  Vita profile says it is worth it.

## Build 5 (2026-12-08): the original release's executable, the decompilation's names, native mesh packets

- manumastro/Budokai3Decomp (github, AGPL-3.0 as a whole: a reference here, none of its code taken) matches the
  original USA executable (SLUS_209.98, 3,605,552 bytes, md5 a0d27087...; the user's own original disc, the file in
  b3-results/ref/SLUS_209.98.original). The Greatest Hits build is another compile: the libraries at the same
  addresses up to ~0x116b00, the game laid out otherwise. find_funcs on the original (text to 0x310980: 8,227
  functions), match_funcs original -> Greatest Hits: 7,786 matched (exact 2,839), config/orig2b3_funcs.map;
  config/orig/b3_funcs_from_orig.csv: 1,544 Greatest Hits functions with the decompilation's names (amTask_Run
  0x1461a0, amDma_Request 0x1417e0, amDma_StartNext 0x1419a0, amDraw_FlushPacket 0x138990, amDraw_ResetPackets
  0x12fcd0, Wave_TaskAfterDraw 0x260510: each what the port had found by hand). config/orig/b3_decomp_index.csv:
  every matched function's source file in the decompilation and whether it is byte-matched C (6,642) or still asm.
- tools/port/dis.py: a listing of R5900 code (registers by name, lui pairs' addresses, gp offsets).
- The mesh's packets natively (hle_mesh.c from IW build 220) at B3's 0x138e40 (the original's func_00138390, an
  exact match; in the decompilation still asm): read instruction by instruction, IW's FUN_001327f0 at other
  addresses (game.h G_MPK_*), with two differences: the passes' flags come from the mesh's own first two words
  (a1 the mask, a2 added; IW passes them), and both headers take their colours from 0x3a6be0. Its callees: the
  program's tag 0x139de0, the textures' CALLs 0x139b40, the lookups 0x147050 / 0x1474b0 (port_config.py MANUAL;
  the lookups' call sites for the check, MANUAL_SITES). IW_MESHPK_CHECK=6000 (one call in two, menus and a fight):
  0 differed, every call with a hook set. (The first check, before the flags' fix, differed: the check's job.)

## After build 5 (virtual tests)

- IW_SKIP_CYCLE=K (gs_gles.c, a test switch): in a fight, draws that sample the texture at the current TBP are sent
  to the junk target, the TBP advancing every 2K vertical blanks (each logged "skip cycle: ..."). Two runs (b3run/sk1,
  sk2; 286 textures left out in turn): no single texture's leaving out brought the banners' colour back or took it
  away; the whole scene's brightness rises over the fight's first second and masks the rest. The banners put aside.
- The memory card's "(PS2)" messages are not in the executable: they are pictures in the disc's data (build 7).
- Vita3K, build 5, the fight loop (fight_seq_loop.txt, IW_TASK_NEW=1, a fresh card): 16 loops (vertical blank
  96,378) with no fault.

## Build 6 (2026-12-08): PlayStation Vita prompts in the menus, L2 / R2 in the settings

- The game's Settings menu (main menu > Options; task "Option Main" 0x2e9070): Game Options, Save/Load, Controller,
  Screen (Brightness Control, Screen Adjust: the HUD's place, worth keeping on the Vita), Sound, Voice Language, EXIT.
- The controller picture (232 x 160, 8-bit, the Settings' Controller panel and the Controller page) is the same
  upload as Infinite World's (hash 1fd05d12856851aa): IW's PS Vita drawing (vitapad.py, upload_replace_pad.h) used
  as is, the pages' version (the Controller page's label lines end at its buttons as in IW). upload_replace.c on
  for Budokai 3 (it was off: IW's messages), but only for the pad and Budokai 3's own table.
- tools/replace/b3_paints.py -> runtime/upload_replace_b3.h (k_edit_b3, Edit entries: a rectangle of our own
  drawing only): the menus' "SELECT : Help" (168 x 32, 4-bit, hash c0a15a7c92e1c3d5) with the PS2's flat SELECT
  rectangle drawn as the Vita's SELECT capsule (paints.py's capsule). Its inputs in tools/replace/b3in (the upload,
  IW_UPLOAD_DUMP; its palette recovered index by index from a decode, IW_TEX_DUMP). IW_REPLACE_CHECK=1: "as made".
- Not done: the button strip (288 x 32: L1 L2 R1 R2 and the face buttons; "L1"/"R1" as
  the Vita's "L"/"R" would need the button's shaded face redrawn: left as is); the vibration row (the Vita has
  none: the setting does nothing). The picture with "Config. / Vibration" (176 x 64) is also IW's (IW paints it
  "Square Mash", its QTE): not used here.
- The port's settings (hold SELECT): a CONTROLS section with L2 / R2 (the rear touch pad's halves, or the screen's),
  the Controller page's L2 (P+K+G+E) and R2 (P+K) shortcuts.
- Note: on the PC, BT3_GS=gpu is needed for the GPU path (pictures, IW_SHOW); IW_UPLOAD_DUMP_ALL=1 writes ~100,000
  files in a minute.
- The memory card's "(PS2)" messages: pictures, not text (main memory holds no string of them): done in build 7.
- A PC profile (IW_PROF=230,25 and the runtime's own "profile: ... in game code" lines) in the fight's opening:
  FUN_0013ec20 (the original's func_0013E170, sys/amObject: a small wrapper whose callees build an object's packets),
  0x138e40 (the mesh packets, native), amDraw_KickPending 0x138aa0, amTask_Run 0x1461a0, Scr_TaskMain 0x14baa0 lead
  the game code; the PC is no guide to the Vita's costs: the device profile decides the next native rewrites.

## Builds 7-8 (2026-12-08): the memory card's messages without "(PS2)", the Vita's START

- The messages are pictures, as Infinite World's: DATA_USA.AFS entry 1995 (#AMT, 46 memory-card messages, 4-bit, each
  its own palette; entry 2025 the same archive). tools/replace/b3_messages.py (its disc reading: pakdisc.py, from
  disc.pak or a whole image; amt.py, the #AMT pictures) cuts " (PS2)" out of every line it is in (found by its drawn
  alpha against message 4's own "(PS2)", within 8%), each changed line centred again, and "MEMORY CARD slot 1" /
  "slot 2" become "MEMORY CARD": 22 messages. Also the start-up warning (504 x 168, its third line) and the Settings'
  Save / Load help lines (224 x 68: "... / memory card (PS2) / in MEMORY CARD slot 1." -> two lines, "memory card.",
  the full stop moved after "card", the pair moved down half a line), from their uploads in tools/replace/b3in (not
  in any #AMT of DATA_USA.AFS with the messages' lettering: a scan of all 2,601 found none other).
  runtime/upload_replace_b3msg.h: cuts only (k_rep_b3, upload_replace.c's Rep entries for Budokai 3), nothing of the
  game's. IW_REPLACE_CHECK=1 on the PC: every changed picture "as made".
- Build 8: the console's hardware out of the messages too (b3_messages.py LINE_EDITS, as IW's messages.py): the
  loading, creating, saving and checking messages' "memory card (PS2), remove the controller, / reset, or switch
  off" / "switch off/reset" become "memory card / or switch off the console." (the slash's halves parted at the
  glyphs); the formatting message loses its "remove the controller," line, the last line moved up half a line and the
  first two down (COPY / ERASE / move-down cuts). Left: "MEMORY CARD slot 1 & MEMORY CARD slot 2" (not seen with one
  card). PC boot: every changed picture "as made".
- The character select and the stage select on the PC's GPU path (cs1, build 7): no texture glitch seen.
- The Controller page's "START [the PS2's START] Default": the PS2's START (a dark triangle) is drawn in the page's
  header band (600 x 120, 4-bit, rows 27-46, columns 421-451 on the band's flat green; found with IW_GPU_AREA, op 21,
  and that run's IW_TEX_DUMP by slot): b3_paints.py draws the Vita's START capsule there (k_edit_b3).
- kernel.c (PC): a file "dumpnow" in the run's folder writes main memory to ram_now_<vertical blank>.bin (a test
  driver asks for it while a screen is up).

## Build 9 (2026-12-08): the ARM model of the Vita's CPU; the data files' VU1 programs compiled

- The ARM model (IW's build 206 tools, set up here for Budokai 3): QEMU 8.2.2's arm-linux-user built with plugins
  (/root/src-ext/qemu-8.2.2, needs python's distlib) and tools/prof/qemu/iwcache.c against it (the Vita's caches: 32
  KB L1s, 2 MB L2; a cycle model of instructions + 20 an L1 miss + 120 an L2 miss at 444 MHz). `make GAME=b3 armrep
  ARM_CLANG=/usr/bin/clang` (build/arm-rep-b3; the Makefile now passes GAME_DEF and -D_FILE_OFFSET_BITS=64 (the memory
  card's readdir under qemu-arm 32-bit failed with large inodes: the card never emptied, the save's directory not
  seen), and links the Vita's memcpy / memset wrappers, tools/prof/armrep_mem.c, IW_MEMSTATS=1 by call site, =2 the
  game's thread's drawn fight steps alone). The PC clock slowed from a step on (plat_host.c IW_TIME_SCALE=10,
  IW_TIME_SCALE_STEP=5400: the emulated threads keep up, so no copies for the mirror that only the emulation's
  slowness made). The tools packed for the PC: b3-results/tools/b3-arm-model-tools.tgz (qemu-arm, libiwcache.so,
  README).
- The game's thread (tools/prof/b3armgame.sh, fight steps 1500+, IW_SKIN_PAR=1 IW_SKIN_ASYNC=1 as the Vita's
  defaults): a drawn step 2.47 M instructions, 9.3 ms modelled; an undrawn one 0.96 M, 3.1 ms. Flat (the native
  mesh packets 0.85, FUN_001401c0 0.37, the skinning's chain 0.32, gs_vif1_mix_tag 0.30, ...): the game's thread is
  not what holds 60 back. (The fight's opening, steps 400-520, is dearer: its cross fade reads the picture back
  every step, ~900 KB of zeros, and its GIF packets are copied: ~22 ms a drawn step there.)
- The draw thread (tools/prof/armbench.sh: IW_DQREC=fight.dq:600:60 on the PC, then IW_DQPLAY in the replica):
  226 M instructions and 543.6 ms modelled a picture: 9 of Budokai 3's VU1 programs (uploaded each step from its
  data files, not the executable: "VU1: program not compiled", hashes 791fd7b9 c9210f57 35d67be1 faca39ed 7a619389
  6bd9411c 780ebfb9 10bf203d 53662e10) ran in the VU1 interpreter. On the Vita too (every build so far). Dumped with
  IW_VU_DUMP (config/b3/vu1extra, not in git: the game's code; packed for the PC as b3-vu1extra.tgz), compiled with
  vurecomp / vuwords / vunative (VU_EXTRA_DIR; tools/regen_b3_vu.sh): 27 programs. PC check (IW_VU_CHECK=1,
  IW_VU_NATIVE_CHECK=1, menus and a fight): 2,660,000 compiled calls against the interpreter, 0 differed; 12.1 M
  native batches, 0 differed; no program not compiled. The replay now 6.90 M instructions, 47.2 ms modelled a
  picture (11.5 times less): GsVu1_Unpack's L2 misses (the vertex data from main memory; the Vita's L2 prefetch
  thread, IW_L2PF, is off in the replica), rec_match (the programs recognised at each upload, 3 a step), the
  programs' native loops, the GS stage.
- Next, once the Vita has a profile of build 9: the draw thread's unpacks (prefetch, or the stage's static data
  kept), rec_match (the programs uploaded whole each step: recognised by their first words), the mirror's copies.
- PC note: `make GAME=b3 host` with IW_VU_CHECK=1 compares every compiled VU1 call with the interpreter.
- Vita3K, build 9 (fight loop, 900 s): no fault, 0 programs not compiled; but slower there than build 8 (a fight's
  steps 5-7 a second against 10-13, 0.8-1.2 drawn against 1.8-2.2): Vita3K's ARM translation runs the compiled
  programs' NEON code far slower than the scalar interpreter; QEMU (and the model) the other way round (the
  replay's plain pass 169 -> 14.7 ms a picture). The Vita's own NEON decides: build 9's device test, with build 8's
  for comparison if wanted.

## Build 10 (2026-12-09): Budokai 3's fight programs drawn by the GPU's vertex programs

- The replay's programs (arm-b2.out "native: program"): four of a kind by their entries (8 / 76-93 / 136-156:
  2892390680cd0973, 9d7b9307e4522116, 35d67be10be00eaa, c9210f57ffc25cf3) and 7a619389f06d112f (8 / 78 / 153: the
  most vertices, 607,860 in its entry 78), 97a70143ccf0e1a2. Only 9d7b9307 is one of IW's five (NV_SCALED). c9210f57
  against 9d7b9307 (tools/vu/vudis.py): 22 instructions differ, x y z w all divided by q (mulq.xyzw) and s t q times q
  where 9d7b9307 divides z w alone and keeps s t q: IW's FLAT (6fcc31fd, also 76 / 150). 7a619389: 5108cf4a's entries
  (STAGE); 35d67be1: CEL's other-primitives entry 83; 28923906: OUTLINE's 93.
- gs_vu1.c nv_b3_kind (IW_NV_B3, on; =0 off): c9210f57 FLAT, 7a619389 STAGE, 35d67be1 CEL, 28923906 OUTLINE. Checked
  on the PC (IW_NATIVE_CHECK=1 IW_NATIVE=0 IW_VU_WORKER=0: each batch made again by nv_vertex, the GPU programs' C
  model, against the fast path): 3.78 M batches (FLAT 609k, CEL 550k, STAGE 1.69 M, SCALED 383k, OUTLINE 550k), 131.9 M
  vertices, 5 differ (OUTLINE strips' first vertex, w near 0, a 32nd of a pixel). With the native path on (PC,
  IW_VU_WORKER=0): 44,080 batches, 822,095 vertices a second by the GPU's programs, the fight drawn right (characters,
  outlines, the stage, its banners in colour). Not their lean strips (nv_lean_entry: IW's five alone; no check for it).
- The ARM replay can't show it (IW_GPU_NULL: the native path takes nothing, "native: 0 batches"): the Vita's profile.
- Vita3K, build 10 (900 s): no fault; the native path taken there too (1,900 batches, 38,000 vertices a second at
  Vita3K's pace), but Vita3K slower again (a fight's steps 2.4-4.8 a second against build 9's 5-7, build 8's 10-13):
  its GPU emulation of the vertex programs, as its NEON for build 9. On the PC b3-fight-env-nvoff.txt (IW_NV_B3=0) for
  a device comparison. The dark stage banners: right in every PC shot with the VU worker off (the Vita's default) and
  the native path on (nvon2): look again on the Vita.
- The bubble, LiveArea and boot pictures (same build 10 package, code unchanged): icon0.png the user's picture
  (128 x 128, 8-bit); bg0.png the user's picture b3_bg2_1.jpg (1210 x 720 -> 840 x 500, 256 colours by k-means,
  Floyd-Steinberg); template.xml and frame1.png the user's, from LiveArea Designer (style ad0, which has no gate: the
  Budokai 3 logo, 328 x 221 full colour as IW's frame1, is the start item, at (256, 271) on the card; content-rev and
  rev raised from 1 to 3 so an installed copy reads the LiveArea again); pic0.png (8-bit) and boot.z (RGBA) the
  background alone (the user's choice, no logo), scaled to cover 960 x 544. startup.png (not shown by ad0) the picture's top with
  the game's title logo from its two title-screen layers (tools/replace/b3in/logo). All by
  python3 -P tools/port/b3_livearea.py; the designer's files in tools/replace/b3in/la/designer.

## Open (build 2)

- The stage's tall banners (World Tournament) are dark or black on the GPU path once the fight is on, coloured in the
  software reference (BT3_GS=1) and in the fight's opening camera pass. Not the native VU1 code (IW_VU_NATIVE_CHECK:
  0 of 260,000 batches differ), not the GPU's native draws (IW_NATIVE=0 IW_NATIVE_GPU=0: the same), not the
  decimation (IW_DECIMATE=0: the same); the runtime's own mipmaps (IW_MIP=0) fixed them in the opening pass only.
  Next: one picture recorded (IW_DQREC) and replayed through both renderers, the banners' draws compared.
- Character select's large portraits: small patches out of place; the stage select's globe: a patchwork. The region
  clamp (CLAMP WMS/WMT 2, a sub-rectangle of the texture) is used all over Budokai 3's menus (938 different setups to
  the fight; never region repeat) and the GPU path clamps at the texture's edge instead: the first thing to try.

## Carried over in build 2 (checked on the PC)

- The DMA queue's send natively and its two DMAC handlers natively (kernel.c; game.h G_DMAQ_*, G_DMAH_*): Budokai 3's
  queue is Infinite World's with 12-byte queue records instead of 76 (the decompile of 0x1417e0 / 0x1419a0 /
  0x141b20 / 0x141ce0 against IW's 0x13b760 / 0x13b920 / 0x13ba90 / 0x13bc50). IW_DMAH_CHECK=1: 196,608 handler calls
  checked against the guest's, 0 differ; the sends ~2,000 a second in a fight, all native.
- The vertical blank handler's flip variables (the early blank, the decimation's flip, the perf line): G_VB(o), IW's
  block 0x73fa0 lower (B3's handler 0x1484a0 reads the reload at 0x428034, the count at 0x428038, the flag 0x428064).
  Before, Budokai 3 builds read Infinite World's addresses there (the perf line's "every 8947649 blanks").

## Device test (build 2 on)

`b3-fight-env.txt` (b3test.sh's fourth argument): IW_PAD_SEQ from the boot to a COM vs COM fight, Goku against Goku
on the World Tournament stage, and a cross every 900 steps after (a fight between two COMs goes on for minutes; the
press restarts one that ended), checked on the PC from an empty card; IW_MC=mctest IW_MC_FRESH=1 (mc.c): a card of
its own, emptied at the first card call, so the user's own save (mc0) is never touched and every round starts alike.
PC: `IW_DATA=<dir> IW_MC=x IW_MC_FRESH=1 IW_PAD_SEQ="$(cat fight_seq_loop.txt)"` reaches the fight at ~5,400 steps.

## PC test tools

- `tofight.py <run dir>`: drives a PC run (IW_TASK_NEW=1, IW_PAD_CMD=<dir>/pad.cmd, output in <dir>/out.txt) from the
  boot to a COM vs COM fight by the tasks each screen makes; makes <dir>/shots once the fight is on (IW_SHOW writes
  only into an existing folder: no screenshots of the menus). `nav.py <run dir> "<buttons;...>" <seconds>`: presses
  buttons, the latest screenshot as latest.png.

## Budokai 3's decompile (Ghidra)

Ghidra 11.4.2 with the PS2 module (ghidra-emotionengine-reloaded v2.1.27, built here for 11.4.2: javac against
Ghidra's jars, the language compiled with support/sleigh), headless: ghidra/b3/B3ImportNames.java (the port's
function map and IW names in), B3ExportDecomp.java (every function's C, 8,408 functions, none failed). On the PC:
b3-results/ghidra (the project, the decompile, the module).

## Left out of Budokai 3 builds for now (each IW-only: to carry over and check one at a time)

- tasks.c's Infinite World screens (the start's speed-ups, the logos / title skips, character and stage select, the
  pause's frame copy, the Controller page): GAME_IW. The decimation itself (fights' undrawn steps, the draw-priority
  tasks 0x3000-0x3fff left out of them) runs in both: the battle work gp-0x7790, its players at +0x8918.
- kernel.c's native DMA queue send (IW_DMA_SEND, IW_HLE_DMAH), gs.c's packet buffer halves (F_001281a0),
  plyworker.c, qte.c, the transition's sprites: passed straight to the game's code.
- The skinning beside the game (hle_skin_tree), ADXM's lock (hle_adxm_lock / unlock), the movies' MP4 player
  (movie.c: all of Sofdec's entries or none; GetStat / GetTime / SetOutVol / GetStatEx to find in B3's older
  CRI), widescreen (IW_WIDE defaults to 0 here).

## The disc

Budokai 3's DVD image is 4.66 GB, its files 2.38 GB (from sector 1,112,515 on; the first half is empty).
`tools/port/discpack.py` packs it without the empty stretches (disc.pak: a header of runs, then their sectors);
runtime/cdimage.c reads it like the disc (main.c tries disc.iso, then disc.pak). On the Vita:
`ux0:data/b3/disc.pak`, put there once by `b3disc.sh`.

## PC

    IW_DATA=/root/b3disc BT3_GS=gpu IW_SHOW=60 IW_PAD_AUTO=1 build/host-b3/iw     (shots/gpu_NNNNN.ppm)

Build 1's PC run: logos (Atari, FUNimation, Dimps, Sofdec / ADX), the opening movie (IPU), the title, the New
Game / Load Game menu, all drawn right (4:3).

## Build 11: everything to the Vita over USB (b3copy.sh); the disc in parts

- handoff/b3/b3copy.sh (in b3-results): the disc, the build and an empty env.txt to the Vita over the USB cable, as
  IW's iw-usb.sh sends builds: Grarak's psp2-tooling link (deci4p_host.py serves host0:, needs usbipd attach and
  sudo), retail-cp copying from host0: onto the memory card; serve over Wi-Fi only for the commands (mkdir, list,
  install, trash). The disc: packed in WSL (~/b3-disc-<iso size>.pak, as b3disc.sh), sent as 512 MB parts
  ux0:data/b3/disc.pak.000 ... .004 (2.28 GB: over 2 GB, which the USB copier never had; a stopped part is sent
  again alone; parts already there whole, by fs list's sizes, are skipped).
- runtime/cdimage.c: the image as one file or in parts (Img: path, else path.000, path.001, ..., each IMG_PART =
  512 MiB but the last), read as one; the reopen-on-failure keeps the kind. Checks: the whole disc read in random
  sizes (1-512 sectors) from disc.pak and from the parts, the same hash; the PC build to the title from the parts
  alone; Vita3K build 11 from the parts (tools/vita/emu_b3.sh DISC=<folder>), the opening movie playing at 200 s.
- APP_VER 00.11. Code otherwise as build 10.

## Build 12: the movies from MP4 copies (the first logo, the opening, the ending, the stage previews)

- The Vita test of build 11 (test-11intro): the first logo (DATA_CMN.AFS 3963, a 4 s SFD with sound) and the opening
  (/USR/OPENING.SFD) decoded on Sofdec through the emulated IPU: 21 pictures a second, 32% of the game's samples in
  the colour conversion (Mpeg_IpuColorSpaceConvert). Now Infinite World's player (movie.c, the Vita's AvPlayer on an
  MP4 copy) stands in: config/b3/hle.txt by port_config.py with the movie entries in (MANUAL: GetStat 0x188230,
  SetOutVol 0x1886e0, the two the game reaches through the handle's function table at 0x3dd0b0: +0x14 Destroy,
  +0x18 StartFname, +0x1c Stop, +0x20 GetStat, +0x2c SetOutVol); GetTime, the GetStat wrapper and the subtitle
  lookup left out (Budokai 3's movie module, 0x142f40-0x1445a0, never calls them). The module's slot (0x4360a0,
  0x110 bytes) is laid out as IW's; the frame record's size is at +0x08 / +0x0c (IW's +0x0c / +0x10): movie.c.
- The copies: tools/movies/b3_movies.sh <disc> <out> (OPENING, ENDING00, DBZ2OPUS / DBZ2OPEU (Budokai 2's opening,
  its save's bonus), AFS0_3963 (the logo), AFS0_3970-3982 (the stage previews)): 74 MB, b3-results/movies on the PC,
  ux0:data/b3/movies on the Vita (b3copy.sh's step 2, over USB). Checked: the PC (the stand-in keeps time: logo,
  opening, the title after it) and Vita3K (both from their MP4s, the opening's pictures right).
- Seen in test-11intro too: the autosave warning screen at 10-11 pictures a second with the game idle ("gs thread
  busy 132%", deferred uploads written 28% of the GS thread, the EE waiting ~800 ms/s for the draw thread): to look
  into (its fades show it).

## Build 13: the Settings screen as Infinite World's Options (Vita Settings, Controls, L2 / R2 on the Controls page)

- Asked by the user: the game's Settings screen set up as IW's Options, "all the toggles and adjustments for Vita",
  "Controller" as "Controls". runtime/ux_b3opt.h (included by ux.c for Budokai 3), from the probes (B3_OPT_PROBE=1 /
  2: the page taking the buttons, the cursors, the state's words that change, each node drawn): the state at
  *(gp - 0x73f0) = 0x428500 while the "Option Main" tasks (0x2e8a70-0x2e9100) run; +0x370 the page's input (0x2e71d0
  the opening, 0x2e6d60 the main page, 0x2e6b20 the way into a row's page, 0x2e4130 the Screen page, 0x2e5d10 /
  0x2e5830 / 0x2e45c0 / 0x2e4c70 the Controls page coming in / its 1P-2P tabs / its rows / the custom buttons), +0x3a4
  the main cursor (0-6), +0x3a8 the Controls rows' (1 Config., 2 Vibration).
- The list's and the panel title's "Screen" is "Vita Settings", "Controller" is "Controls" (tools/replace/b3_paints.py:
  our lettering in the game's look, by the upload's hash), the Screen row's help line cleared; the Controls page's
  wavy banner "Controls" (the game's word kept to "Control", the rest ours: an "s" in Nunito Black leaning as the
  word, its layers each the index the game's letters have at that offset from their fill).
- On the Vita Settings row the panel shows the port's settings (the game's Screen rows and picture left out:
  hle_tex_render, Menu_TextureRenderFunc_ 0x230fc0, now hooked); CROSS opens the page (the game's own CROSS opens its
  Screen page under it): Up / Down, Left / Right, CROSS on "Screen" for the game's own Screen page (Brightness
  Control, Screen Adjust), CIRCLE / TRIANGLE back (the game's TRIANGLE). The words: tools/replace/b3_vspage.py ->
  runtime/vspage_atlas_b3.h (the page's row / value / section styles, the help lines' glyphs, 4 rows from y 209, 48.6
  apart, the lime bar under the chosen row as the game's Screen page has). The help in the cat's bubble ours: the help
  set (0x2db7c0, hle_help_set) kept at the Vita Settings row's (cleared) number while the page or our Controls row
  is up.
- The Controls page: the left panel's rows brought closer (labels, values, boxes and arrows moved as drawn) and a
  third row under Vibration, "L2 / R2", Rear / Front (the same setting as Vita Settings > L2 / R2): DOWN on Vibration
  chooses it, Left / Right change it, START back to Rear, UP back; saved on leaving the page. Its help in the bubble.
- ux_pad for Budokai 3 goes from b3o_pad to the held SELECT's settings screen (IW's Options code skipped). The
  overlay's Screen row says "(from Settings)"; settings.txt's header names Budokai 3.
- Checked on the PC: the preview, the page and every row, the game's Screen page from it and back, the Controls page's
  row (chosen, changed, START, back up), the setting saved. Not done: the game's cursor sound on moving to our row
  (IW's ctl_cursor_step); IW's order of the rows / opening on Vita Settings (the game's own order kept).
- APP_VER 00.13.

## Build 14: the LiveArea's name "Dragon Ball Z:" over "B3"

- Asked by the user: param.sfo's TITLE "Dragon Ball Z:\nB3" (the line break a newline in the string: the LiveArea
  shows it as two lines), STITLE (the bubble's name) "Dragon Ball Z: B3" (one line; the home screen wraps it).
  Makefile: APP_TITLE / APP_STITLE (Infinite World's both its APP_NAME, as before). APP_VER 00.14 (an update over
  13: the LiveArea read again). Code as build 13.

## Build 15: the Controls page's lines, the Settings order, Dragon Universe's flight, publishing

- Asked by the user: the Controls page's Vita and its button lines as Infinite World's. Budokai 3's page is laid out
  as IW's Controller page (the same records: the controller picture at 340, 253, 232 x 160, the same upload, and
  the same eight label lines, anchors and texels), so IW's line patch (upload_replace.c ctrl_lines_patch: the Vita
  record found, then the lines' records and drawn elements near it, each stretched to the Vita's button) runs each
  step while the page is up (ux_b3opt.h b3c_step); ctrl_line_part also bends a line's part as it is drawn (three of
  the eight are drawn through Menu_TextureRenderFunc_). Checked on the PC: every line ends on its button.
- Asked by the user: the Settings list as Vita Settings, Game Options, Controls, Save/Load, Sound, Voice Language,
  EXIT. The game keeps its rows (+0x3a4: 0 Game Options, 1 Save/Load, 2 Controls, 3 Vita Settings, ...); the labels
  (+0x20 + 4 * row) and the bar (+0x3c) are drawn at the row shown (their part's y); the main page's cursor step,
  0x2dbf90 called at 0x2e6e44 with the cursor's address (rows 0..7, wrapping), is a call-site hook
  (config/b3/hle.txt "site 002e6e44 hle_b3_list_step", from port_config.py's Budokai 3 extras): the cursor given to
  it as its shown row and taken back as the game's. The screen opens on Vita Settings: through the opening (input
  0x2e71d0) the cursor is held on 3 (its label lit, Game Options' panel +0x7c..+0x9c left out), put back to 0 as the
  main page takes buttons and one UP given (the game's own move switches the panel). B3_ORDER=0 (PC): the game's order.
- Asked by the user: Dragon Universe's flight at 1-2 pictures a second on the Vita. On the PC: six VU1 programs not
  compiled (instructions 0..574-599 and 0..210: the terrain, the water, the trees' and the clouds' passes), run in
  the interpreter (578 ms/s of 735 ms/s of VU1 work, 24,000 calls/s). Dumped (IW_VU_DUMP) into config/b3/vu1extra
  (now 15) and compiled (tools/regen_b3_vu.sh): no interpreter left in the flight; VU1 196 ms/s at 24 pictures a
  second on this PC (its GL is the limit here), the terrain's 15b82280_78 the largest (~20k vertices a picture,
  0.19 us each). Flying over land, coast and sea met no other program. The Vita still dumps any program not compiled
  into ux0:data/b3/vu1dump: fetch it after a round to compile the rest.
- PC test tools: pad commands "lstick X Y FRAMES" / "rstick ..." (the sticks held: flying), "show N" (screenshots every
  N-th picture from then on). The scripted way into the flight (a fresh test card): IW_MC=dutest IW_MC_FRESH=1
  IW_PAD_SEQ=?2eb7c0,+60,start/267d90,+120,start/2c8400,+120,cross/2911e0,+240,cross,+240,up,cross,?26af00,+300,cross,
  ?2a3130,+240,start,+240,cross,?285d30,+400,cross,?2ad000,+400,cross/2bb340,+300,cross,+120,cross,+120,cross,+120,
  cross,+120,triangle/2a08e0,+3000 (Dragon Universe, New Story, Goku, the story's pages, the skill tray, the flight).
- Publishing (asked by the user, as the Infinite World repository): docs/b3 (README, CHANGELOG 1.0, THIRD_PARTY),
  tools/port/b3_publish.sh (the tree as published: one commit, a bundle; IW's notes and screenshots and config/orig
  left out, GAME=b3 the default, a check that none of the game's files are in it), handoff/b3/b3publish.sh (the
  user's PC: the screenshots added, the repository created and pushed with gh, release v1.0 with the package). The
  LiveArea's startup.png (unused by ad0; it held the game's title logo) dropped.

## Build 16: Goku's speckled, flickering shading in Dragon Universe's flight

- Reported by the user (build 15 on the Vita): Goku's model, flying in the overworld, glitched all over and flickered.
  Seen in Vita3K's pictures of build 15 (dark red-brown patches over his clothes, different each picture) and on the
  PC as well (fewer). Not the compiled VU1 programs (IW_VU_CHECK: 340,000 calls the same as the interpreter; the
  native loops' check the same; the ARM harness built as for the Vita the same), not the skinning (in order, on
  helpers, or collected then run in order: the same; no two groups write one vertex), not the hoisting, merging,
  coalescing or mipmaps: the homogeneous fast path (IW_VU_HFP=0: clean). The draw list (IW_OPS_DUMP in the flight):
  each body part's colours a fast-path draw (hv 1, GEQUAL, depth written) and its cel shading over them a general
  draw (hv 0, DATE, blended, GEQUAL: the shading's program, 07a9585e / 6f90d440, one the native path does not take).
  The depth steps of builds 214-216 (zbias / zofs: a pass over earlier 3D drawn nearer by its layer, the CPU's
  vertices one more) were given to the fast path's draws only: the colours went a step and a GS Z unit nearer, the
  shading none, and it lost its GEQUAL ties wherever the CPU's integer Z fell under the GPU's z / w. Before build 15
  both passes were general vertices (the interpreter), alike. Now a general draw gets the same steps (its zs the GS
  Z unit, set when it is made; the shader's u_ofs.z / .w for it 1 + n r and n units): the shading DATE layer, 2
  steps over the colours. IW_ZGEN=0: as before. PC: the speckles gone, the shading as with the fast path off.
- PC test tools kept: IW_VU_HFP_SKIP=hash[_entry],... (a program's batches without the fast path: mixing them
  misdraws, as found; a built-in list empty), IW_SKIN_OVL=1 and IW_SKIN_PAR_INLINE=1 (the skinning's groups:
  shared vertices, run collected in order), tools/vu/harness_stubs.c (the ARM harness links again: CC="clang-18
  --target=arm-linux-gnueabihf" LDX=-fuse-ld=lld GEN=gen-b3 bash tools/vu/harness.sh dump.bin).

## Build 17: Dragon Universe's flight at full speed, Goku's shading on one plane with his colours

- Reported by the user (build 16 on the Vita): Goku still glitched all over and flickered while flying, everything
  felt slow, and the music stuttered in the flight's pause menu (START).
- The Vita's measured flight (test-15du, build 15): the draw thread 93% busy (the land's native loop 23%, the cel
  shading's program on the CPU 10%, its waits for the game 14%), ~40 ms a drawn picture; the game waited for it a
  picture ahead and missed its vertical blanks: 31 steps a second (50 as the flight began), everything at half speed,
  19 pictures drawn. Paced now as character select (tasks.c, IW_MENU_OW=1 default): while the flight's "# FLIGHT #"
  task runs (its functions 0x29b730 flying, 0x29b670 into the pause, 0x29ade0 the pause menu over the darkened
  world) the game steps at its own pace, a step drawn when the draw thread is through the last picture, else its
  transfers dropped (the screen keeps the last picture; at most 4 in a row, every other one at an even pace). PC:
  the flight 57-59 steps a second (31 before on the Vita, 36-42 on the PC), the pause 55-58 and the music's stream
  without running short (2-7 underruns a period before), the HUD, map, banner and the pause's menus drawn right;
  Edit Skills (0x299930) as before.
- The speckles: the PC's 24-bit depth buffer had hidden them; with the Vita's float one (IW_DEPTH_F32=1) build 16
  showed whole patches of the shading lost, different each picture. Each body part's colours are a fast-path draw
  (the program's own floats, the GPU dividing) and its shading the next draw, general vertices (the GS's: x and y in
  16ths of a pixel, Z an integer) over the very same triangles; on the parts' steep planes the two lay 2-5 GS Z
  units apart, past the layers' steps. gs_gles.c pair_positions (the render thread, before the list's vertices go
  up): a general GEQUAL draw right after a fast-path one with the same vertex count and strips (each index less its
  draw's first) and every vertex's x / w, y / w within a quarter pixel of its own is drawn as homogeneous vertices
  (hv 2) with the fast-path draw's x y z w, its own s t q, colour and fog: one plane, the shading its layer's two
  steps over it. PC with float depth: the shading clean and steady over 8 pictures; 6.5 pairs a list taken, none
  refused. IW_ZPAIR=0: not (Infinite World's default off).
- APP_VER 00.17.

## Build 18: Goku's shading over the Vita's native draws too; the flight's right stick turned over

- Reported by the user (build 17 on the Vita): Goku more glitched than before, the overworld's ground changing colours
  and flickering while flying; asked for the right stick's up and down turned over in the flight.
- Vita3K's build 17 pictures: Goku's clothes in dark patches (as on the Vita). The PC as the Vita (IW_DMA_COPY=2: VIF1
  by reference; IW_VU_WORKER=0; then the native path runs: Budokai 3's fight programs 28923906 and others drawn by
  the GPU's vertex programs; IW_ARENA_HOST=1: the raw ring, the still region, the skinned strips' arena; with
  IW_DEPTH_F32=1 and IW_TEST_DRAW_MS=25 IW_TEST_DRAW_ALL=1 IW_TEST_DRAW_SPREAD=1, tools: the scratchpad's dufly.sh,
  the left stick held forward): the same patches; build 17's pairs taken ~1 a list (6.5 on the PC's own defaults).
- gs_gles.c pair_positions taken triangle by triangle (each general vertex the position of the vertex at the same
  place in the other draw's indices: a native draw's strips share vertices across strips, a general one's not; the
  same number of indices), over native draws too (their positions made on the CPU as k_vs_nat makes them, hv_block.h
  nv_vertex). The PC as the Vita, flying forward: 6.3 pairs a list, Goku's shading clean and steady in 12 pictures;
  the ground steady too (the Vita's own flicker not seen here: its test pictures wanted).
- pad.c: while the flight's "# FLIGHT #" flies (0x29b730, tasks.c b3_flying), the right stick's y turned over
  (256 - y, at most 255). B3_FLY_INVERT=0: as the game has it.
- APP_VER 00.18.

## Build 19: an undrawn step's texture uploads kept (the flight's textures)

- Reported by the user (build 18 on the Vita, test 18du): flying, Goku's, the ground's and the sky's textures
  suddenly glitched. The test's pictures: the sky noise, Goku in the wrong colours (white top, black arms), black
  cracks in the ground. Its log: uploads 1500-2700 a second as the flight began, then 0 for the rest (build 15's
  flight: ~3100 a second throughout); the texture slots not full (38 MB, none given up).
- The cause: since build 17 the flight's undrawn steps had their transfers dropped whole (hw.c, as character select's
  and a decimated fight's), their texture uploads with them; the game sends a texture when it is not in GS memory by
  its own count and not again while it holds it there, so the drawn steps drew with whatever the GS's memory had.
- hw.c keep_*: the scan of a dropped transfer (VIF1, the VIF codes and their DIRECT data's GIF packets; GIF channel)
  keeps each IMAGE packet with the BITBLTBUF / TRXPOS / TRXREG / TRXDIR the dropped data set before it, and at the
  transfer's end sends them to the draw thread as VIF1 DIRECTs (gs_vif1_keep: copied into the queue, in order with
  the drawn steps' transfers; the frame's bookkeeping left alone). Only while g_menu_async (the flight and its pause,
  character select's own screens in Infinite World off: B3_KEEP_UPLOADS default !GAME_IW). PC as the Vita, flying:
  ~5000-6000 packets, ~30 MB kept per 600 dropped transfers with any; the GS's uploads 3800-6500 a second (1600-1900
  before); 56 steps a second, everything drawn right.
- Also from 18du: the game 51-55 steps a second in the flight (31 on build 15), 26 pictures; the Vita switched off
  once in the opening of the first try (pictures of the home screen from then on); the rerun went through, Vita3K's
  build 18 through the opening too: not the build, as far as seen.
- APP_VER 00.19.

## Build 20: the kept uploads by reference (the flight's speed back)

- Reported by the user (build 19 on the Vita, test 19du): no glitches, but flying slow again. Its log: the game
  30-35 steps a second (51-55 on build 18), 15-17 pictures; the game's thread waiting for room in the queues 23-28%
  of its time: the kept uploads (5-8 MB a second) copied into the Vita's 512 KB draw queue, which filled while the
  draw thread drew. (The PC's queues are 16 MB / 8 MB: IW_DQ_KB=512 IW_GQ_KB=256 for the Vita's.)
- hw.c keep_*: the IMAGE data (1 KB or more, in main memory) by reference (gs.c gs_vif1_keep_ref: dma_ref's
  rules, a drawn step's REF block's: the packet buffer's and small pieces copied; the mirror keeps them if the game
  writes there first), the rest copied, in order. PC as the Vita with its queues: ~90% of the kept data by reference,
  60 steps a second with the draw thread 25 ms slower a picture, everything drawn right over land and sea.
- The Vita's C1-2569-2 at the launch of build 19's first test: SCE_KERNEL_ERROR_NO_FREE_PHYSICAL_PAGE (the system's
  memory after hours of use and Wi-Fi tools; a power off cleared it); build 18's first test's switching off likely the
  same.
- APP_VER 00.20.

## Build 21: Dragon Universe's land by the GPU's stage programs; Infinite World's build 267

- Asked by the user: the flight's frame rate higher before the first release; Infinite World's chat as a reference.
  Build 20 on the Vita (test 20du): the game 40 steps a second, 20 pictures; the draw thread 85-96% busy, ~50 ms a
  drawn picture; the land's program 15b82280 entry 78 through the fast path's loop ~212 ms a second (400 K vertices).
- Infinite World's builds since 1.1 (its src-backup iw-src-269): 263 the LiveArea's name (ours already), 264-266
  measures, 267 (taken: cherry-picked) every 64th VU1 call no longer forced the full way (a stage object drawn black
  now and then; ~1.5 ms a drawn picture in its fights), 268-269 the characters' strips replayed from the skinned
  strips' arena (not reached in the flight: its arena 0 a second).
- 15b82280 (fog by the depth) and 2d19851e (s t moved) are Infinite World's stage programs themselves (same hash):
  its builds 227 / 228 draw them as NV_STAGEF / NV_STAGEU (and 97a70143 as NV_PROJ); Budokai 3's nv_b3_kind did not
  list them. Listed now (IW_NV_STAGEF=0: not). PC, IW_NATIVE_CHECK=1 IW_NATIVE=0 IW_VU_WORKER=0, flying: 1.05 M
  batches, 40.9 M vertices made by nv_vertex exactly as the fast path made them (position, s t q, colour, fog: 0
  different). PC as the Vita, flying: native 819 K vertices a second, 720 K of them from the still region (the land's
  pieces kept in GPU memory across pictures); the VU1 programs' time 39-82 ms a second (~196 before); the land, fog,
  lake, HUD and Goku drawn right.
- Asked of the user too: a test with the fast path's vertices on a worker thread (queue/du20wk.env, IW_VU_WORKER=1
  IW_VU_CORE=0): with the land native the fast path's share is small now.
- APP_VER 00.21.
- The Vita, test 21du (build 21, the left stick held: the flight, then a Dragon Universe fight it flew into): the
  flight 47-59 steps a second (40 on build 20), 23-30 pictures (20), the draw thread 23-43 ms a drawn picture (~50);
  long stretches at 60 steps and 30 pictures; the fight 60 steps, 33 pictures; no "not compiled", the music without
  underruns; the pictures (the dash's aura, the desert, the fight) drawn right. The release's candidate.
- docs/b3/CHANGELOG.md 1.0 and README: the flight's full speed, the GPU's land, Goku's shading, the right stick, 267.
