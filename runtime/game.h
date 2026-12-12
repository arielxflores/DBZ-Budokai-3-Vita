/* The game this build is for: Infinite World (the default) or Budokai 3 (-DGAME_B3: make GAME=b3).
 *
 * The two are the same Dimps engine a few years apart, recompiled from each game's own executable. These are the
 * runtime's direct references into the game's code and data. Budokai 3's were carried over from Infinite World's
 * by tools/port (match_funcs.py: the function map, config/iw2b3_funcs.map; data_map.py: the data map,
 * config/iw2b3_data.map) and checked by hand against Budokai 3's code (NEXT.md, "Budokai 3: the addresses").
 *
 * GAME_IW is 1 in Infinite World builds: the runtime's Infinite World-only speed-ups and fixes (each tied to that
 * game's tasks, menus and data) are left out of Budokai 3's until each is carried over and checked.
 */
#ifndef GAME_H
#define GAME_H

#ifdef GAME_B3
#define GAME_IW 0
#define GAME_NAME "Dragon Ball Z Budokai 3"
#define GAME_DATA "ux0:data/b3"
/* the task list (tasks.c): the runner 0x1461a0 calls each task's function at 0x1461e0 (jalr), returning to
   0x1461e8; the list's head and its sentinel (IW: 0x140200, 0x14023c, 0x140244, 0x4acd58, 0x4acd70) */
#define G_TASK_SITE 0x1461e0u
#define G_TASK_RET 0x1461e8u
#define G_TASK_HEAD 0x436458u
#define G_TASK_END 0x436470u
/* the screen projection's horizontal factor (wide.c; IW gp - 30108 = 0x49c054) */
#define G_ASPECT_ADDR 0x4280b4u
/* the battle camera's copy of it (Grognougnou's widescreen code writes both: wide.c's wide_step) */
#define G_ASPECT_CAM 0x44af20u
/* the skinning's default for a node without its own (hle_skin.c; the game's lw a1, -32680(gp) at 0x13f560; IW
   -32688 at 0x139210): gp-relative */
#define G_SKIN_DEF_GP 32680u
/* the battle work (a pointer at gp - G_BATTLE_GP; IW gp-0x7380, 442 votes in the data map) and its count of players
   (IW +0x8b68: Budokai 3's +0x8918, 44 of the functions that read it) */
#define G_BATTLE_GP 0x7790u
#define G_PLAYERS_OFF 0x8918u
/* the game's packet buffer: start, end, cursor up, cursor down at gp - G_PK_GP (IW gp-0x77d0; B3's code at
   0x12fcd0, the same function as IW's 0x1281a0) */
#define G_PK_GP 0x7a50u
/* the game's DMA queue (kernel.c: its send and its two DMAC handlers natively; IW 0x13b760 / 0x13ba90 / 0x13bc50):
   the queues (12 bytes each here, 76 in IW: the count at +4, the read index +6, the write index +8, the sends +0xa),
   each channel's owner and pending owner (a byte each), the queues' current transfer (gp-relative words), their rings
   (gp-relative pointers, 24 bytes an entry) and the rings' size; the two handlers' addresses (B3's 0x1417e0 send,
   0x1419a0 kick, 0x141b20 / 0x141ce0 handlers: the same code as IW's, checked against the decompile) */
#define G_DMAQ_QS 0x436080u
#define G_DMAQ_STRIDE 12u
#define G_DMAQ_OWNER 0x436040u
#define G_DMAQ_PEND 0x436050u
#define G_DMAQ_BUSY_GP 0x77c0u
#define G_DMAQ_RING_GP 0x7960u
#define G_DMAQ_SIZE_GP 0x7964u
#define G_DMAH_NEXT 0x141b20u
#define G_DMAH_OWN 0x141ce0u
/* the vertical blank handler's flip variables (kernel.c: the early blank, the decimation's flip; B3's handler 0x1484a0,
   IW's 0x142800): IW's at gp - o (gp 0x4a35f0) for o 0x761c (the reload) .. 0x75e0; Budokai 3's the same block
   0x73fa0 lower (the data map's direct pairs and the handler's own reads: the reload 0x428034, the count 0x428038,
   the want-to-flip byte 0x428064) */
#define G_VB(o) (0x4a35f0u - (o) - 0x73fa0u)
/* "WAVE AFTERDRAW" (tasks.c: never left out of an undrawn step; IW build 260's crash fix): B3's task function */
#define G_WAVE_AFTERDRAW 0x260510u
/* the 2D batches (ux.c: the fight HUD kept 4:3 in 16:9): the open batch's kind, its DMA tag, the packet buffer's write
   pointer, the screen's width, gp-relative (IW 0x777c / 0x7770 / 0x77c8 / 0x75bc; the data map's direct pairs
   0x427ef0, 0x427efc, 0x427ea8, 0x428094); B3's batch end 0x138990 is IW's 0x132310 with one nop more */
#define G_PRIM_OPEN_GP 0x7a00u
#define G_PRIM_HEAD_GP 0x79f4u
#define G_PRIM_PUT_GP 0x7a48u
#define G_SCREEN_W_GP 0x785cu
/* the fight's HUD tasks (their 2D batches narrowed; ux.c): FIX DRAW (the players' panels, the timer), the combo and
   damage counters' states, the messages, the beam struggle's lever, the pause menu */
/* a mesh's packets (hle_mesh.c; IW's FUN_001327f0, B3's 0x138e40: the same code at other addresses, read
   instruction by instruction; B3's two headers both take their colours from 0x3a6be0, IW's second 0x40f2f0): the
   packet buffer's cursor, the packing mode, the texture context and its base, the VU1 program sent last, the "no
   second pass" flag (gp-relative); the 30 constants, the REF tag, the hooks (+0 the program's, +4 the chain's, +8 /
   +12 its two settings), the programs' tags' table, the no-program tag, the texture contexts, the two 8-byte tables,
   the colour tables; the headers' gp-relative words; the call sites' return addresses (the lookups 0x147050 x3 /
   0x1474b0, the two hooks' jalr) */
#define G_MPK_CURSOR_GP 31304u
#define G_MPK_MODE_GP 31240u
#define G_MPK_TEXCTX_GP 31288u
#define G_MPK_TEXBASE_GP 30936u
#define G_MPK_LASTPRG_GP 31276u
#define G_MPK_NOSECOND_GP 31184u
#define G_MPK_CONSTS 0x412480u
#define G_MPK_REFTAG 0x434540u
#define G_MPK_HOOKS 0x434720u
#define G_MPK_PROGTAB 0x3a6c50u
#define G_MPK_NOPROG 0x413120u
#define G_MPK_TEXCTXS 0x4364c0u
#define G_MPK_TAB_A 0x3a6bc0u
#define G_MPK_TAB_B 0x3a6bd0u
#define G_MPK_COL1 0x3a6be0u
#define G_MPK_COL2 0x3a6be0u
#define G_MPK_H88A_GP 31256u
#define G_MPK_H92_GP 32704u
#define G_MPK_H96_GP 32708u
#define G_MPK_H100_GP 32712u
#define G_MPK_H288A_GP 31252u
#define G_MPK_H88B_GP 31248u
#define G_MPK_H288B_GP 31244u
#define G_MPK_H240_GP 32728u
#define G_MPK_RA_LK1 0x1390a8u
#define G_MPK_RA_LK2 0x1390f8u
#define G_MPK_RA_LK3 0x139130u
#define G_MPK_RA_LK4 0x139160u
#define G_MPK_PRG_HOOK_SITE 0x139e38u
#define G_MPK_PRG_HOOK_RA 0x139e40u
#define G_MPK_HOOK_SITE 0x139884u
#define G_MPK_HOOK_RA 0x13988cu
#define G_MPK_FN 0x138e40u
#define G_MPK_FLAGS_FROM_MESH 1   /* (B3: the flags from the mesh's words, a1 the mask, a2 added) */
#define G_HUD_TASK(t) ((t) == 0x21da80u || (t) == 0x23cd50u || (t) == 0x23ce50u || (t) == 0x23cf40u || \
                       (t) == 0x23d990u || (t) == 0x23da70u || (t) == 0x23db50u || (t) == 0x23bf60u || \
                       (t) == 0x25e3c0u || (t) == 0x225410u)
#else
#define GAME_IW 1
#define GAME_NAME "Infinite World"
#define GAME_DATA "ux0:data/iw"
#define G_TASK_SITE 0x14023cu
#define G_TASK_RET 0x140244u
#define G_TASK_HEAD 0x4acd58u
#define G_TASK_END 0x4acd70u
#define G_ASPECT_ADDR 0x49c054u
#define G_SKIN_DEF_GP 32688u
#define G_BATTLE_GP 0x7380u
#define G_PLAYERS_OFF 0x8b68u
#define G_PK_GP 0x77d0u
#define G_DMAQ_QS 0x4ac8c0u
#define G_DMAQ_STRIDE 76u
#define G_DMAQ_OWNER 0x4ac840u
#define G_DMAQ_PEND 0x4ac850u
#define G_DMAQ_BUSY_GP 0x7520u
#define G_DMAQ_RING_GP 0x76c0u
#define G_DMAQ_SIZE_GP 0x76c4u
#define G_DMAH_NEXT 0x13ba90u
#define G_DMAH_OWN 0x13bc50u
#define G_VB(o) (0x4a35f0u - (o))
#define G_WAVE_AFTERDRAW 0x1d1210u
#define G_PRIM_OPEN_GP 0x777cu
#define G_PRIM_HEAD_GP 0x7770u
#define G_PRIM_PUT_GP 0x77c8u
#define G_SCREEN_W_GP 0x75bcu
#define G_HUD_TASK(t) 0
#define G_MPK_CURSOR_GP 30664u
#define G_MPK_MODE_GP 30596u
#define G_MPK_TEXCTX_GP 30648u
#define G_MPK_TEXBASE_GP 30264u
#define G_MPK_LASTPRG_GP 30636u
#define G_MPK_NOSECOND_GP 30528u
#define G_MPK_CONSTS 0x485700u
#define G_MPK_REFTAG 0x4aac90u
#define G_MPK_HOOKS 0x4aae70u
#define G_MPK_PROGTAB 0x40f3d0u
#define G_MPK_NOPROG 0x4863a0u
#define G_MPK_TEXCTXS 0x4acdc0u
#define G_MPK_TAB_A 0x40f2c0u
#define G_MPK_TAB_B 0x40f2d0u
#define G_MPK_COL1 0x40f2e0u
#define G_MPK_COL2 0x40f2f0u
#define G_MPK_H88A_GP 30612u
#define G_MPK_H92_GP 32700u
#define G_MPK_H96_GP 32704u
#define G_MPK_H100_GP 32708u
#define G_MPK_H288A_GP 30608u
#define G_MPK_H88B_GP 30604u
#define G_MPK_H288B_GP 30600u
#define G_MPK_H240_GP 32728u
#define G_MPK_RA_LK1 0x132a3cu
#define G_MPK_RA_LK2 0x132a88u
#define G_MPK_RA_LK3 0x132ac0u
#define G_MPK_RA_LK4 0x132af0u
#define G_MPK_PRG_HOOK_SITE 0x1337c8u
#define G_MPK_PRG_HOOK_RA 0x1337d0u
#define G_MPK_HOOK_SITE 0x1331e4u
#define G_MPK_HOOK_RA 0x1331ecu
#define G_MPK_FN 0x1327f0u
#define G_MPK_FLAGS_FROM_MESH 0
#endif

#endif
