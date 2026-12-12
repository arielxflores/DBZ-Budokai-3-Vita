/* Budokai 3 builds (GAME=b3): Infinite World's functions the runtime names that Budokai 3 has no counterpart for
   (yet: tools/port found none). Its code never calls them; they are here so that the runtime's Infinite World-only
   parts (the QTE, the transition's fade, movie.c's calls Budokai 3's game never makes: the GetStat wrapper, GetTime)
   still link. */
#include "rt.h"

#define MISSING(fn) \
    void fn(CPU *restrict c, uint8_t *restrict m) { (void)c; (void)m; rt_fatal("Budokai 3: " #fn " is Infinite World's (no counterpart here)"); }

MISSING(F_0018ce58)   /* the game's mwPlyGetStat (movie.c) */
MISSING(F_0018d410)   /* mwPlyGetTime */
MISSING(F_00203470)   /* Player_QTEInputs (qte.c) */
MISSING(F_0027b450)   /* the transition's floating sprites (tasks.c) */

/* (Infinite World builds 219-262) its mesh packets, HUD, cameras, menus' and missions' functions: the runtime's
   hooks of them (hle_mesh.c, ux.c, wide.c, cheats.c) are left out of Budokai 3's hle.txt (tools/port/port_config.py) */
MISSING(F_0012ac30)   /* the camera's set-up (wide.c hle_cam_set) */
MISSING(F_0012b360)   /* (hle_cam_set2) */
MISSING(F_00132c18)
MISSING(F_002428b0)   /* the timer's draw (ux.c) */
MISSING(F_002562a0)   /* the HUD's draw (ux.c) */
MISSING(F_002c7550)   /* the menus' cursor step (ux.c) */
MISSING(F_002ca3a0)   /* the Options' Screen page (ux.c) */
