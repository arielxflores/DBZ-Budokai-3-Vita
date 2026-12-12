/*
 * Widescreen (16:9): the game's 3D drawn for the wider screen, and the picture shown across the whole of it.
 *
 * The game keeps the horizontal factor of its screen projection in one word, 0x49c054 (gp - 30108): the visible
 * width over the height, worked out from the display mode (0x129cb0, 0x143ae0: 0.8533 for the 4:3 modes; 1.0 for
 * a mode it sets for a few frames when loading). Its only reader is 0x12a820, which builds the projection (and the
 * screen matrix the cameras keep a copy of) from it. Called here instead (config/hle.txt), that function finds
 * three quarters of the 4:3 value there: the same picture height, a third more width, squeezed into the
 * 640-pixel frame buffer that the screen then stretches out again (the PCSX2 widescreen patch's values, 0.8533 ->
 * 0.64). The 2D parts (menus, the fight's gauges, text) are drawn in screen pixels and stretch with the picture.
 *
 * Shown: gs_gles.c's present takes the whole screen width (iw_wide()); the full-screen movies (the opening, the
 * story scenes: 4:3 pictures) are stretched across it too, nothing cut (gs_gles.c's movie_keep: IW_MOVIE_CROP,
 * IW_MOVIE_43).
 * IW_WIDE=0 (env.txt on the Vita): the game as it was, 4:3 in the middle of the screen.
 * (build 232) The menus can be 4:3 in the middle while the fights stay 16:9 (ux.c's menus setting).
 */
#include <stdlib.h>
#include <string.h>
#include "rt.h"
#include "target.h"

void F_0012a820(CPU *restrict c, uint8_t *restrict m);

static int s_wide = -1;
int iw_wide(void) {
    if (s_wide < 0) {
        const char *e = getenv("IW_WIDE");
        s_wide = e ? atoi(e) != 0 : 1;   /* (Budokai 3 too: its factor kept by wide_step) */
        rt_log("screen: %s", s_wide ? "16:9 (the 3D wider, the picture across the screen; IW_WIDE=0 for 4:3)"
                                    : "4:3 (IW_WIDE=0)");
    }
    return s_wide;
}

#define ASPECT_ADDR G_ASPECT_ADDR
#define ASPECT_4_3 0x3f5a740eu    /* 0.85333 */
#define ASPECT_16_9 0x3f23d706u   /* 0.64 */

/* (build 232) the menus in 4:3 (ux.c, menus=border / black): outside a fight the projection is built with the 4:3
   factor again, so the menus' 3D (the title's fighters, character select's models) keeps its shape in the 4:3
   picture; a fight's with the 16:9 one */
extern volatile int g_ux_menu43;
int iw_wide_now(void) { return iw_wide() && !g_ux_menu43; }
volatile uint32_t g_ux_proj43, g_ux_proj169;
void hle_screen_matrix(CPU *restrict c, uint8_t *restrict m) {
    if (iw_wide()) {
        uint32_t a = g_r32(ASPECT_ADDR);
        if (a == ASPECT_4_3 && !g_ux_menu43)
            g_w32(ASPECT_ADDR, ASPECT_16_9);
        else if (a == ASPECT_16_9 && g_ux_menu43)
            g_w32(ASPECT_ADDR, ASPECT_4_3);
        if (g_ux_menu43) g_ux_proj43++;
        else g_ux_proj169++;
#ifndef PLATFORM_VITA
        {   /* (the PC: when the projections are built, against the fight's start and end) */
            extern int g_in_fight;
            extern volatile uint32_t g_task_steps, g_task_cur;
            static int last = -1;
            static uint32_t n;
            if (getenv("IW_UX_STATS") && (g_in_fight != last || n < 6)) {
                rt_log("ux: projection built at step %u (fight %d, task %06x %s, menus 4:3 %d)", g_task_steps, g_in_fight,
                       g_task_cur, guest_fn_name(g_task_cur), g_ux_menu43);
                n = g_in_fight != last ? 0 : n + 1;
                last = g_in_fight;
            }
        }
#endif
    }
    F_0012a820(c, m);
}

/* The cameras' set-ups, 0x12ac30 and 0x12b360 (each step: the view, the screen and the clip matrices from the
   projection's parameters a camera keeps, 0x12a820's 24 words; none: built now). A camera's copy was built when it
   was made: one made while the menus were 4:3 (a fight's, while it loads) would keep the 4:3 factor into the fight, and
   the other way round. So the parameters' factor (+0x10) and the width's scale built from it (+0, 2047 over it) are
   set to the current one first, as 0x12a820 would have built them; any other factor is left alone. */
void F_0012ac30(CPU *restrict c, uint8_t *restrict m);
void F_0012b360(CPU *restrict c, uint8_t *restrict m);
volatile uint32_t g_ux_cam_fixed;
static void cam_aspect(uint8_t *m, uint32_t p) {
    if (!p || !iw_wide()) return;
    p &= IW_RAM_SIZE - 1u;
    if (p > IW_RAM_SIZE - 0x60u) return;
    uint32_t a, want = g_ux_menu43 ? ASPECT_4_3 : ASPECT_16_9;
    memcpy(&a, m + p + 0x10u, 4);
    if ((a != ASPECT_4_3 && a != ASPECT_16_9) || a == want) return;
    float w, x;
    memcpy(&w, &want, 4);
    x = 2047.0f / w;
    memcpy(m + p, &x, 4);
    memcpy(m + p + 0x10u, &want, 4);
    g_ux_cam_fixed++;
}
void hle_cam_set(CPU *restrict c, uint8_t *restrict m) {
    cam_aspect(m, c->r[6].w[0]);
    F_0012ac30(c, m);
}
void hle_cam_set2(CPU *restrict c, uint8_t *restrict m) {
    cam_aspect(m, c->r[6].w[0]);
    F_0012b360(c, m);
}


/* (Budokai 3) the projection's horizontal factor kept each step (ux.c's ux_step): the game's own 4:3 (0.85333, the
   same as Infinite World's) at G_ASPECT_ADDR, and the copy the battle camera keeps at G_ASPECT_CAM (the two words
   Grognougnou's USA Greatest Hits widescreen code writes each frame), made the Vita's 16:9 one; back to 4:3 while the
   menus are 4:3 (ux.c, Vita Settings > Menus). Any other value of the game's is left alone. */
#ifdef G_ASPECT_CAM
volatile uint32_t g_wide_writes;
void wide_step(uint8_t *m) {
    (void)m;
    if (!iw_wide()) return;
    static const uint32_t at[2] = {ASPECT_ADDR, G_ASPECT_CAM};
    uint32_t want = g_ux_menu43 ? ASPECT_4_3 : ASPECT_16_9, other = g_ux_menu43 ? ASPECT_16_9 : ASPECT_4_3;
    for (int i = 0; i < 2; i++) {
        uint32_t v = g_r32(at[i]);
        if (v == other) {
            g_w32(at[i], want);
            g_wide_writes++;
        }
#ifndef PLATFORM_VITA
        else if (v != want) {
            static uint32_t seen[2];
            if (v != seen[i] && getenv("IW_UX_STATS")) rt_log("wide: %08x holds %08x (neither factor): left alone", at[i], v);
            seen[i] = v;
        }
#endif
    }
}
#else
void wide_step(uint8_t *m) { (void)m; }
#endif
