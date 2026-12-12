/* Budokai 3's Settings screen (task "Option Main") and the port's Vita Settings in it, as Infinite World's Options
 * (ux.c, builds 239-261): included by ux.c (its statics: the Vita Settings page, the settings), Budokai 3 builds only.
 *
 * The game's Settings state: a pointer at gp - 0x73f0 (0x428500; B3's gp 0x42f8f0), its tasks' functions
 * 0x2e8a70-0x2e9100 (Options_TaskUpdate*). In it: the page taking the buttons +0x370 (IW +0x340), the main page's
 * cursor +0x3a4 (IW +0x374; 0 Game Options, 1 Save/Load, 2 Controller, 3 Screen, 4 Sound, 5 Voice Language, 6 EXIT),
 * the main page's input 0x2e6d60, the help bubble's state at gp - 0x73ec, the help set 0x2db7c0 (its number in a0).
 *
 * (build 13, the first step) the probes: B3_OPT_PROBE=1 logs the page taking the buttons and the cursors as they
 * change (=2 also the state's words that changed), and the nodes Menu_TextureRenderFunc_ (0x230fc0) draws, by
 * their offset in the state, once each for each page and cursor. */
#define B3O_STATE_PTR 0x428500u
#define B3O_IN 0x370u
#define B3O_CUR 0x3a4u
#define B3O_MAIN_IN 0x2e6d60u
#define B3O_VS_ROW 3u   /* (the Vita Settings row, the game's "Screen") */

static uint32_t b3o_state(const uint8_t *m) {
    uint32_t n, v;
    memcpy(&n, m + G_TASK_HEAD, 4);
    for (int k = 0; k < 256 && n && (n & 0x1FFFFFFu) != G_TASK_END; k++) {
        memcpy(&v, m + ((n + 0x1cu) & 0x1FFFFFFu), 4);
        if (v >= 0x2e8a70u && v < 0x2e9100u) {
            uint32_t st;
            memcpy(&st, m + B3O_STATE_PTR, 4);
            return st && st < 0x02000000u - 0x800u ? st : 0;
        }
        memcpy(&n, m + ((n + 0x28u) & 0x1FFFFFFu), 4);
    }
    return 0;
}

static volatile uint32_t s_b3o_st;   /* the Settings' state while its tasks run, else 0 */
static int s_b3o_probe = -1;
static uint32_t s_b3o_help_vs = ~0u;   /* (the Vita Settings row's help number: b3o_help) */
static int s_ctl_row3;                 /* (the Controls page's L2 / R2 row chosen; Infinite World's in ux.c the same) */

static void b3c_step(uint32_t st);
static int s_b3o_first_up;   /* (build 15, b3o_pad: an UP to give the game once, the Settings opening) */
static int s_b3o_pending;    /* (build 15: the Settings opening, before the game's move to Vita Settings: the cursor held
                                on Vita Settings, so its label is lit, Game Options' panel left out; put back to 0 as the
                                UP is given, so that the move, and the panel's switch, are the game's own) */
#define B3O_OPEN_IN 0x2e71d0u
static int getenv_b3o_order_off(void) {
#ifndef PLATFORM_VITA
    static int off = -1;
    if (off < 0) off = getenv("B3_ORDER") && atoi(getenv("B3_ORDER")) == 0;   /* (the test: the game's own order) */
    return off;
#else
    return 0;
#endif
}
static void b3o_step(uint8_t *m) {
    uint32_t st = b3o_state(m);
    if (st && !s_b3o_st && !getenv_b3o_order_off()) {   /* (build 15: the Settings opening) */
        s_b3o_first_up = 1;
        s_b3o_pending = g_r32(st + B3O_CUR) == 0u;
    }
    if (!st) s_b3o_first_up = s_b3o_pending = 0;
    if (st && s_b3o_pending) {
        uint32_t in = g_r32(st + B3O_IN), cur = g_r32(st + B3O_CUR);
        if (s_b3o_first_up) {
            if (in != B3O_OPEN_IN && in != B3O_MAIN_IN) s_b3o_pending = 0;   /* (not the opening as expected) */
            else if (cur == 0u) g_w32(st + B3O_CUR, B3O_VS_ROW);
        } else if (cur != 0u) {
            s_b3o_pending = 0;   /* (the game's move done) */
        }
    }
    s_b3o_st = st;
    b3c_step(st);   /* (the Controls page's L2 / R2 row) */
    if (s_b3o_help_vs == ~0u) s_b3o_help_vs = m[0x427d88u + B3O_VS_ROW];   /* (the main page's help numbers, gp - 0x7b68) */
    if (s_b3o_probe < 0) s_b3o_probe = getenv("B3_OPT_PROBE") ? atoi(getenv("B3_OPT_PROBE")) : 0;
    if (!st || !s_b3o_probe) return;
    if (s_b3o_probe == 4 && g_r32(st + B3O_IN) == B3O_MAIN_IN) {   /* (the test: the labels' and the bar's y each step) */
        char ln[400];
        int o = snprintf(ln, sizeof ln, "b3opt trace: step %u cur %u |", g_task_steps, g_r32(st + B3O_CUR));
        for (int r = 0; r < 8; r++) {
            uint32_t node = g_r32(st + 0x20u + 4u * (uint32_t)r), def = node ? g_r32(node + 0x30u) : 0;
            float y = 0;
            if (def && def < 0x02000000u - 0x60u) { uint32_t yv = g_r32(def + 0x24u); memcpy(&y, &yv, 4); }
            o += snprintf(ln + o, sizeof ln - (size_t)o, " %.1f", y);
        }
        rt_log("%s", ln);
    }
    static uint32_t last_in = ~0u, last_c[4] = {~0u, ~0u, ~0u, ~0u};
    uint32_t in = g_r32(st + B3O_IN), c0 = g_r32(st + B3O_CUR), c1 = g_r32(st + 0x3a8u), c2 = g_r32(st + 0x3acu),
             c3 = g_r32(st + 0x3b0u);
    if (in != last_in || c0 != last_c[0] || c1 != last_c[1] || c2 != last_c[2] || c3 != last_c[3]) {
        rt_log("b3opt: input %06x cursor %u (+0x3a8 %u, +0x3ac %u, +0x3b0 %u) step %u", in, c0, c1, c2, c3, g_task_steps);
        if (s_b3o_probe >= 2) {
            static uint32_t prev[0x500 / 4];
            static int have;
            for (int o = 0; o < 0x500; o += 4) {
                uint32_t v = g_r32(st + (uint32_t)o);
                if (have && v != prev[o / 4]) rt_log("b3opt: state +%03x %08x -> %08x", o, prev[o / 4], v);
                prev[o / 4] = v;
            }
            have = 1;
        }
        last_in = in; last_c[0] = c0; last_c[1] = c1; last_c[2] = c2; last_c[3] = c3;
    }
}

/* Menu_TextureRenderFunc_ (0x230fc0, a0 the node): the probe's log */
static void b3o_tex_probe(CPU *restrict c) {
    uint32_t st = s_b3o_st;
    if (!st || !s_b3o_probe) return;
    uint32_t node = c->r[4].w[0], in = g_r32(st + B3O_IN), cur = g_r32(st + B3O_CUR);
    static uint32_t seen[512][3];
    static int n_seen;
    int k;
    for (k = 0; k < n_seen && !(seen[k][0] == node && seen[k][1] == in && seen[k][2] == cur); k++) {}
    if (k < n_seen || n_seen >= 512) return;
    seen[n_seen][0] = node; seen[n_seen][1] = in; seen[n_seen][2] = cur; n_seen++;
    int off = -1;
    for (int o = 0; o < 0x500; o += 4) if (g_r32(st + (uint32_t)o) == node) { off = o; break; }
    uint32_t def = g_r32(node + 0x30u);
    float x = 0, y = 0;
    if (def && def < 0x02000000u - 0x60u) {
        uint32_t xv = g_r32(def + 0x20u), yv = g_r32(def + 0x24u);
        memcpy(&x, &xv, 4); memcpy(&y, &yv, 4);
    }
    rt_log("b3opt: node %06x (state +%x) drawn, input %06x cursor %u, part %06x at %.1f,%.1f, flags %x", node, off, in, cur,
           def, x, y, g_r32(node + 4u));
    if (s_b3o_probe >= 3 && def && def < 0x02000000u - 0x60u) {   /* (B3_OPT_PROBE=3: the part's words, as floats) */
        char line[600];
        int n = 0;
        for (uint32_t o = 0; o < 0x60u && n < (int)sizeof line - 24; o += 4) {
            uint32_t v = g_r32(def + o);
            float f;
            memcpy(&f, &v, 4);
            if (v && (v >> 23 & 0xffu) > 0x60u && (v >> 23 & 0xffu) < 0xa0u)
                n += snprintf(line + n, sizeof line - (size_t)n, " %g", (double)f);
            else
                n += snprintf(line + n, sizeof line - (size_t)n, " #%x", v);
        }
        rt_log("b3opt:   part %06x:%s", def, line);
    }
}

/* ------------------------------------------------------------------ (build 13) Vita Settings in the Settings screen
   Asked by the user: the Settings screen set up as Infinite World's Options (ux.c, builds 239-259). The fourth row,
   "Screen", is "Vita Settings" (tools/replace/b3_paints.py draws the name in the list and the panel's title, and
   clears the row's help line); "Controller" is "Controls". With the cursor on it the panel shows the port's settings
   under the title, as a preview (the game's Screen panel's rows and picture, state +0x28c / +0x290 / +0x288, left
   out); CROSS gives the game its CROSS (its Screen page opens, 0x2e6b20 then 0x2e4130) and opens the page over it
   (the Screen page's highlight bar +0x298 left out too): Up / Down a row, Left / Right change it, CROSS where a row
   asks (the game's own Screen page: the "Screen" row), CIRCLE or TRIANGLE back (the game's TRIANGLE, which closes its
   Screen page). The words are ours (tools/replace/b3_vspage.py), laid as the panel's (rows 48.6 apart from y 209, the
   label at x 440, the value round x 815), dimmed when not chosen as the game dims its own; the help in the cat's
   bubble ours (the game's for the row cleared, its number kept for the page: hle_help_set). */
#define B3O_TRANS_IN 0x2e6b20u   /* (the way into any row's page) */
#define B3O_SCREEN_IN 0x2e4130u  /* (the Screen page: Brightness Control, Screen Adjust) */
#define B3O_PG_X 440             /* the rows' labels' left */
#define B3O_PG_Y0 209            /* the first row's middle */
#define B3O_PG_DY 48.6f
#define B3O_VAL_X 815            /* the values' middle */
#define B3O_HELP_X 674           /* the bubble's lines' middle; 28 apart round y 462 */
#define B3O_HELP_Y 462
#define B3O_HELP_DY 28
static uint32_t s_b3o_row_at;    /* (the step the cursor came to the Vita Settings row: the bubble's text shows ~20 later) */

/* the lime bar under the chosen row, as the game's Screen page has it: 34 rows high round the row's middle, solid from
   x 452 to 690, faded in from 430 and out by 725 (measured on the PC build's picture) */
static void b3o_bar(uint32_t *b, int y) {
    for (int j = -17; j <= 16; j++) {
        int yy = y + j - VP_OY;
        if (yy < 0 || yy >= VP_H) continue;
        int e = 17 - (j < 0 ? -j : j);
        float fy = e >= 2 ? 1.0f : (float)(e + 1) / 3.0f;
        for (int x = 430; x < 725; x++) {
            float fx = x < 452 ? (float)(x - 430) / 22.0f : x > 690 ? (float)(725 - x) / 35.0f : 1.0f;
            uint32_t A = (uint32_t)(fx * fy * 255.0f + 0.5f);
            b[yy * VP_W + (x - VP_OX)] = (A << 24) | (42u << 16) | (164u << 8) | 106u;
        }
    }
}
/* the page (active: opened, else the preview under its row) */
static void b3o_compose(int active) {
    if (!s_vp_atlas) {
        s_vp_atlas = ux_png_decode(k_vsp_png, (int)sizeof k_vsp_png, &s_vp_aw, &s_vp_ah);
        if (!s_vp_atlas) return;
    }
    int w = s_vp_pub == 0 ? 1 : 0;
    uint32_t *b = s_vp_buf[w];
    memset(b, 0, sizeof s_vp_buf[0]);
    s_pg_ox = VP_OX; s_pg_oy = VP_OY; s_pg_w = VP_W; s_pg_h = VP_H;
    s_pg_geom[w][0] = VP_OX; s_pg_geom[w][1] = VP_OY; s_pg_geom[w][2] = VP_W; s_pg_geom[w][3] = VP_H;
    s_vp_dull = 0;
    char v[96];
    for (int i = 0; i < VP_ROWS && s_vp_top + i < N_LINES; i++) {
        const OvLine *L = &k_lines[s_vp_top + i];
        int y = B3O_PG_Y0 + (int)(B3O_PG_DY * (float)i + 0.5f), sel = active && s_vp_top + i == s_vp_row;
        int dim = sel ? 256 : 128;   /* (the game's rows not chosen: half their colour) */
        if (L->kind == L_HEAD) {
            vp_put(b, vp_section(L->name), B3O_PG_X, y, 0, active ? 256 : 128);
            continue;
        }
        if (sel) b3o_bar(b, y);
        snprintf(v, sizeof v, "row:%s", L->kind == L_CHEAT ? cheats_name(L->ch) : L->name);
        vp_put(b, v, B3O_PG_X, y, 0, dim);
        vp_value(L, v, sizeof v);
        int vw = *v ? vp_put(b, v, B3O_VAL_X, y, 1, dim) : 0;
        if (sel && vw) {
            vp_put(b, "arrow:<", B3O_VAL_X - vw / 2 - 14, y, 1, 256);
            vp_put(b, "arrow:>", B3O_VAL_X + vw / 2 + 14, y, 1, 256);
        }
    }
    if (s_vp_top > 0) vp_tri(b, 896, 190, 1);
    if (s_vp_top + VP_ROWS < N_LINES) vp_tri(b, 916, 198, 0);
    char hk[48];
    vp_help_key(&k_lines[s_vp_row], active, hk, sizeof hk);
    if (active || s_vp_help_on) {
        const VspHelp *hp = k_vsp_help;
        while (hp->key && strcmp(hp->key, hk)) hp++;
        if (!hp->key && strchr(hk, ':')) {
            *strchr(hk, ':') = 0;
            for (hp = k_vsp_help; hp->key && strcmp(hp->key, hk); hp++) {}
        }
        int n = 0;
        while (hp->key && n < 3 && hp->line[n]) n++;
        for (int i = 0; i < n; i++)
            vp_text(b, hp->line[i], B3O_HELP_X, B3O_HELP_Y + ((2 * i - (n - 1)) * B3O_HELP_DY) / 2);
    }
    __atomic_store_n(&s_vp_pub, w, __ATOMIC_RELEASE);
    __atomic_add_fetch(&s_vp_ver, 1u, __ATOMIC_RELEASE);
}

/* Menu_TextureRenderFunc_ (hooked, a0 the node): the game's Screen panel's rows and picture left out under the page;
   returns 1 when the node is not to be drawn */
static int b3c_tex_render(CPU *restrict c, uint8_t *restrict m);
/* ------------------------------------------------------------------ (build 15) the main page's order
   Asked by the user: Vita Settings at the top, Game Options under it, Controls, then Save/Load where Vita Settings was
   (as Infinite World's Options open on Vita Settings). The game keeps its own rows (the cursor +0x3a4: 0 Game Options,
   1 Save/Load, 2 Controls, 3 Screen = Vita Settings, 4 Sound, 5 Voice Language, 6 EXIT; its panels, help numbers and
   pages by them); each row's label (state +0x20 + 4 * row, its part at *(node + 0x30): x 144, y 140 + 40 * row) is
   drawn at the row it is shown on, the list's bar (+0x3c) too, and the main page's cursor step (0x2dbf90, called at
   0x2e6e44 with the cursor's address, rows 0..7, wrapping: config/b3/hle.txt "site", port_config.py) steps the shown
   rows: the cursor given to it as its shown row and taken back as the game's. The page opens on the top row (one UP
   given to the game from Game Options, its own move). */
static const int k_b3o_show[7] = {1, 3, 2, 0, 4, 5, 6};   /* the game's row -> the row it is shown on */
static const int k_b3o_row[7] = {3, 0, 2, 1, 4, 5, 6};    /* the row shown -> the game's row */
void F_002dbf90(CPU *restrict c, uint8_t *restrict m);
void hle_b3_list_step(CPU *restrict c, uint8_t *restrict m) {
    const uint32_t p = c->r[5].w[0];   /* (a1: the cursor's address) */
    const uint32_t st = s_b3o_st;
    const int ours = st && p == st + B3O_CUR && c->r[7].w[0] == 7u && p < 0x02000000u - 4u;
    uint32_t cur = ours ? g_r32(p) : 7u;
    if (cur < 7u) g_w32(p, (uint32_t)k_b3o_show[cur]);
    F_002dbf90(c, m);
    if (cur < 7u) {
        const uint32_t d = g_r32(p);
        if (d < 7u) g_w32(p, (uint32_t)k_b3o_row[d]);
    }
}
/* a row's label, or the bar, at the row shown: its part's y (+0x24) where the game puts it (x 144 for the labels) */
static void b3o_row_fix(uint32_t node, int row) {
    uint32_t def = g_r32(node + 0x30u);
    if (!def || def >= 0x02000000u - 0x60u) return;
    float y, game = 140.0f + 40.0f * (float)row, want = 140.0f + 40.0f * (float)k_b3o_show[row];
    uint32_t yv = g_r32(def + 0x24u), wv;
    memcpy(&y, &yv, 4);
    if (y == game && game != want) {
        memcpy(&wv, &want, 4);
        g_w32(def + 0x24u, wv);
    }
}
static int b3o_tex_render(CPU *restrict c, uint8_t *restrict m) {
    b3o_tex_probe(c);
    uint32_t st = s_b3o_st;
    if (!st) return 0;
    uint32_t node = c->r[4].w[0];
    if (node && s_b3o_pending) {   /* (build 15: Game Options' panel, its title band, title, rows and values, left out) */
        for (uint32_t o = 0x7cu; o <= 0x9cu; o += 4u)
            if (node == g_r32(st + o)) return 1;
    }
    if (node && !getenv_b3o_order_off()) {
        for (int r = 0; r < 7; r++)
            if (node == g_r32(st + 0x20u + 4u * (uint32_t)r)) { b3o_row_fix(node, r); break; }
        if (node == g_r32(st + 0x3cu)) {
            uint32_t cur = g_r32(st + B3O_CUR);
            if (cur < 7u) b3o_row_fix(node, (int)cur);
        }
    }
    if (s_vs_page && !s_vs_game && node) {
        if (node == g_r32(st + 0x288u) || node == g_r32(st + 0x28cu) || node == g_r32(st + 0x290u)) return 1;
        if (s_vs_page == 2 && node == g_r32(st + 0x298u)) return 1;
    }
    return b3c_tex_render(c, m);
}

/* the help set (0x2db7c0, its number in a0, set each picture by the page taking the buttons): the Vita Settings
   row's (its picture cleared) kept under the page, our lines drawn over it */
static void b3o_help(CPU *restrict c) {
    uint32_t st = s_b3o_st, in = st ? g_r32(st + B3O_IN) : 0;
    if (in == B3O_MAIN_IN && g_r32(st + B3O_CUR) == B3O_VS_ROW) s_b3o_help_vs = c->r[4].w[0];
    else if ((s_vs_page == 2 || s_ctl_row3) && s_b3o_help_vs != ~0u) {
        c->r[4].w[0] = s_b3o_help_vs;
        c->r[4].w[1] = 0;
    }
#ifndef PLATFORM_VITA
    static uint32_t last = ~0u;
    if (s_b3o_probe && c->r[4].w[0] != last) {
        last = c->r[4].w[0];
        rt_log("b3opt: help %u (input %06x, page %d)", last, in, s_vs_page);
    }
#endif
}

/* (ux_pad) the page's buttons; *done: the game's buttons are what is returned, nothing more to do */
static uint32_t b3c_pad(uint32_t b);
static uint32_t b3o_pad(uint32_t b, int *done) {
    *done = 0;
    b = b3c_pad(b);   /* (the Controls page's L2 / R2 row) */
    uint32_t st = s_b3o_st, in = st && !g_ux_ov_on ? g_r32(st + B3O_IN) : 0, cur = st ? g_r32(st + B3O_CUR) : 0;
    if (in != B3O_SCREEN_IN && in != B3O_TRANS_IN) s_vs_game = 0;
    if (s_vs_page == 2) {   /* (the page open over the game's Screen page: the game gets no buttons) */
        if (in == B3O_SCREEN_IN || in == B3O_TRANS_IN) s_vs_wait = 0;
        if (in == B3O_MAIN_IN && s_vs_wait > 0) {   /* (the game not yet on its way into the Screen page) */
            s_vs_wait--;
            s_ov_cross_prev = b;
            *done = 1;
            return 0;
        }
        if (in != B3O_SCREEN_IN && in != B3O_TRANS_IN) {   /* (the main page again, or no Settings) */
            if (s_vs_back <= 0) vp_close();
            s_vs_back = 0;
            s_vs_page = 0;
        } else if (s_vs_back > 0) {   /* (back: the game's TRIANGLE closes its Screen page) */
            s_vs_back--;
            s_ov_swallow &= b;
            *done = 1;
            return 0x0010u;
        } else {
            vp_pad(b);
            if (s_vs_page && s_vp_dirty) {
                s_vp_dirty = 0;
                b3o_compose(s_vs_page == 2);
            }
            s_ov_cross_prev = b;
            *done = 1;
            return 0;
        }
    }
    if (!g_ux_ov_on && s_b3o_first_up) {   /* (build 15: the page opening on Vita Settings, the top row: one UP) */
        if (in == B3O_MAIN_IN) {
            s_b3o_first_up = 0;
            if (s_b3o_pending && cur == B3O_VS_ROW) {   /* (the cursor back to 0 for the game's move) */
                g_w32(st + B3O_CUR, 0u);
                cur = 0u;
            }
            if (cur == 0u) {
                *done = 1;
                return (b & ~0x4000u) | 0x1000u;
            }
            s_b3o_pending = 0;
        }
    }
    if (!g_ux_ov_on) {
        s_ov_swallow &= b;
        b &= ~s_ov_swallow;
    }
    int vrow = in == B3O_MAIN_IN && cur == B3O_VS_ROW;   /* (the page shown under its row) */
    if (vrow && !s_b3o_row_at) s_b3o_row_at = g_task_steps ? g_task_steps : 1u;
    if (!vrow) s_b3o_row_at = 0;
    int help_on = vrow && g_task_steps - s_b3o_row_at >= 20u;
    if (!vrow) s_vp_help_on = 0;
    else if (help_on && !s_vp_help_on) {
        s_vp_help_on = 1;
        s_vp_dirty = 1;
    }
    if (vrow != (s_vs_page == 1)) {
        s_vs_page = vrow;
        s_vp_dirty = 1;
    }
    if (s_vs_page == 1 && s_vp_dirty) {
        s_vp_dirty = 0;
        b3o_compose(0);
    }
    if (vrow && (b & 0x0040u) && !(s_ov_cross_prev & 0x0040u)) {   /* (CROSS: the game opens its Screen page, the page over it) */
        s_ov_cross_prev = b;
        vp_open(b);
        s_vs_wait = 8;
        s_vp_dirty = 0;
        b3o_compose(1);
        *done = 1;
        return b & ~0x0100u;
    }
    s_ov_cross_prev = b;
    return b;
}

/* ------------------------------------------------------------------ (build 13) L2 / R2 on the game's Controls page
   As Infinite World's build 259 (asked by the user there; here "as the Options screen set up in Infinite World"): the
   L2 / R2 choice (the rear touch pad's halves or the screen's) as a third row of the Controls page's left panel, under
   Vibration. The page's inputs (state +0x370): 0x2e5d10 as it comes in, 0x2e5830 on the 1P / 2P tabs, 0x2e45c0 on the
   rows (+0x3a8: 1 Config., 2 Vibration), 0x2e4c70 the custom buttons. The panel's two rows are brought closer so that
   three fit above its bottom (each node's picture part, *(node + 0x30): x +0x20, y +0x24, moved as it is drawn, from
   the place the game gives it): the labels +0x104 / +0x108, Config.'s values +0x10c.. +0x114, Vibration's +0x118 /
   +0x11c, the rows' light boxes +0x264 / +0x268 (their corners +0x34 / +0x3c made shorter), the arrows +0x27c /
   +0x280 (the game puts them at the cursor's row's value). Ours, under them, in the page's lettering (b3_vspage.py:
   "ctl:"), drawn over the picture: DOWN on Vibration chooses it (the game's cursor stays on Vibration, its box and
   arrows moved to ours, its label and value dull), UP goes back, LEFT / RIGHT change it, START sets it back to Rear
   touch; the help in the cat's bubble ours (the game's set to the Vita Settings row's, cleared). In the game's
   pixels (640 x 448): rows 70 apart, boxes 64 high round 209, 279, 349; labels 13 above the middle, values 13 below. */
#define B3C_IN_OPEN 0x2e5d10u
#define B3C_IN_TABS 0x2e5830u
#define B3C_IN_ROWS 0x2e45c0u
#define B3C_IN_CUSTOM 0x2e4c70u
#define B3C_KY (544.0f / 448.0f)   /* the game's pixels to the screen's (960 x 544) */
#define B3C_KX (960.0f / 640.0f)
#define B3C_BOX_HH 32.0f           /* the boxes' half height (the game's: 42) */
#define B3C_OUR_Y 349.0f           /* our row's middle; its label 13 above, its value 13 below */
static volatile uint32_t s_b3c_st;   /* the Settings' state while the Controls page's panel is up, else 0 */
static uint32_t s_b3c_prev, s_b3c_swallow;
static int s_b3c_saved = -1, s_b3c_dirty = 1;
/* the nodes moved: state offset, kind (0 a word, 1 a box, 2 / 3 the left / right arrow), the y the game gives it, ours */
static const struct { uint16_t off; int8_t row, kind; float y0, y1; } k_b3c_nodes[] = {
    {0x104, 1, 0, 201.0f, 196.0f}, {0x108, 2, 0, 286.0f, 266.0f},                                  /* the labels */
    {0x10c, 1, 0, 245.0f, 222.0f}, {0x110, 1, 0, 245.0f, 222.0f}, {0x114, 1, 0, 245.0f, 222.0f},   /* Config.'s values */
    {0x118, 2, 0, 330.0f, 292.0f}, {0x11c, 2, 0, 330.0f, 292.0f},                                  /* Vibration's */
    {0x264, 1, 1, 219.0f, 209.0f}, {0x268, 2, 1, 306.0f, 279.0f},                                  /* the boxes */
    {0x27c, 0, 2, 0.0f, 0.0f}, {0x280, 0, 3, 0.0f, 0.0f}};                                         /* the arrows */
void ctrl_line_part(uint32_t part);
static int b3c_tex_render(CPU *restrict c, uint8_t *restrict m) {
    uint32_t st = s_b3c_st;
    if (!st) return 0;
    uint32_t node = c->r[4].w[0];
    {   /* (build 15) the label lines to the Vita's buttons, as Infinite World's (upload_replace.c) */
        uint32_t part = g_r32(node + 0x30u);
        if (part) ctrl_line_part(part);
    }
    int k, n = (int)(sizeof k_b3c_nodes / sizeof k_b3c_nodes[0]);
    for (k = 0; k < n && g_r32(st + k_b3c_nodes[k].off) != node; k++) {}
    if (k == n) return 0;
    uint32_t def = g_r32(node + 0x30u);
    if (!def || def >= 0x02000000u - 0x60u) return 0;
    uint32_t cur = g_r32(st + 0x3a8u), in = g_r32(st + B3O_IN);
    int ours = s_ctl_row3 && in == B3C_IN_ROWS, kind = k_b3c_nodes[k].kind;
    float y, want, a = -1.0f;
    uint32_t yv = g_r32(def + 0x24u), v;
    memcpy(&y, &yv, 4);
    if (kind == 2 || kind == 3) {   /* (the arrows, at the cursor's row's value) */
        if (in != B3C_IN_ROWS || cur < 1u || cur > 2u) return 0;
        float y0 = cur == 1u ? 245.0f : 330.0f;
        if (y != y0) return 0;
        want = ours ? B3C_OUR_Y + 13.0f : cur == 1u ? 222.0f : 292.0f;
        if (ours) a = (kind == 2) == (s_touch == 1) ? 1.0f : 0.0f;   /* (the one toward the other choice) */
    } else {
        if (y != k_b3c_nodes[k].y0) return 0;   /* (not where the game puts it: another of its states) */
        want = kind == 1 && ours && k_b3c_nodes[k].row == 2 ? B3C_OUR_Y : k_b3c_nodes[k].y1;
    }
    memcpy(&v, &want, 4);
    g_w32(def + 0x24u, v);
    if (kind == 1) {   /* (the boxes shorter) */
        float f = -B3C_BOX_HH;
        memcpy(&v, &f, 4);
        g_w32(def + 0x34u, v);
        f = B3C_BOX_HH;
        memcpy(&v, &f, 4);
        g_w32(def + 0x3cu, v);
    }
    if (a >= 0.0f) {
        memcpy(&v, &a, 4);
        g_w32(def + 0x5cu, v);
    }
    if (ours && k_b3c_nodes[k].row == 2 && kind == 0) {   /* (Vibration dull while ours is chosen, as the game's other row) */
        float h = 0.5f;
        memcpy(&v, &h, 4);
        for (int i = 0; i < 3; i++) g_w32(def + 0x50u + 4u * (uint32_t)i, v);
    }
#ifndef PLATFORM_VITA
    if (s_b3o_probe) {
        static unsigned shown;
        if (shown++ < 200 && !(g_task_steps % 7u))
            rt_log("b3ctl: +%x %.1f -> %.1f (kind %d, row cursor %u, ours %d)", k_b3c_nodes[k].off, y, want, kind, cur, ours);
    }
#endif
    return 0;   /* (drawn by the game, where moved) */
}
static void b3c_compose(void);
/* (ux_pad) the page's buttons for our row; the game gets the rest */
static uint32_t b3c_pad(uint32_t b) {
    uint32_t st = s_b3c_st;
    uint32_t press = b & ~s_b3c_prev;
    s_b3c_prev = b;
#ifndef PLATFORM_VITA
    if (press && s_b3o_probe)
        rt_log("b3ctl: press %04x, page %06x row %u, ours %d", press, st ? g_r32(st + B3O_IN) : 0u,
               st ? g_r32(st + 0x3a8u) : 0u, s_ctl_row3);
#endif
    s_b3c_swallow &= b;
    b &= ~s_b3c_swallow;
    if (!st || g_ux_ov_on || g_r32(st + B3O_IN) != B3C_IN_ROWS) {
        if (s_ctl_row3) { s_ctl_row3 = 0; s_b3c_dirty = 1; }
        return b;
    }
    if (!s_ctl_row3) {
        if ((press & 0x4000u) && g_r32(st + 0x3a8u) == 2u) {   /* (DOWN on Vibration, the game's last row: ours) */
            s_ctl_row3 = 1;
            s_b3c_dirty = 1;
            s_b3c_swallow |= 0x4000u;
            b &= ~0x4000u;
        }
        return b;
    }
    const uint32_t mine = 0x1000u | 0x4000u | 0x2000u | 0x8000u | 0x0800u;
    int was = s_touch;
    if (press & 0x1000u) s_ctl_row3 = 0;   /* (UP: back to Vibration, where the game's cursor stayed) */
    else if (press & 0x2000u) s_touch = 1;
    else if (press & 0x8000u) s_touch = 0;
    else if (press & 0x0800u) s_touch = 0;   /* (START: the default, as the game's START sets its rows') */
    if ((press & 0x1000u) || s_touch != was) s_b3c_dirty = 1;
    s_b3c_swallow |= b & mine;
    return b & ~mine;
}
/* (b3o_step, each step) the page's panel up or not; our row drawn anew when it changed */
static void b3c_step(uint32_t st) {
    uint32_t in = st ? g_r32(st + B3O_IN) : 0;
    int up = in == B3C_IN_OPEN || in == B3C_IN_TABS || in == B3C_IN_ROWS || in == B3C_IN_CUSTOM;
    if (!up) {
        if (s_b3c_st) {
            s_b3c_st = 0;
            s_ctl_show = 0;
            s_ctl_row3 = 0;
            if (s_b3c_saved >= 0 && s_touch != s_b3c_saved) ux_settings_save();
            s_b3c_saved = -1;
            rt_log("Controls page: left (L2 / R2 %s)", s_touch ? "front touch" : "rear touch");
        }
        return;
    }
    if (!s_b3c_st) {
        s_b3c_saved = s_touch;
        s_b3c_dirty = 1;
        rt_log("Controls page: up");
    }
    s_b3c_st = st;
    {   /* (build 15) the page's label lines to the Vita's buttons, as Infinite World's Controller page's (upload_replace.c:
           the same layout, found and bent each step while the page is up) */
        extern void ctrl_lines_patch(uint8_t *m);
        ctrl_lines_patch(g_ram);
    }
    float a = 0.0f;   /* (as the page comes in: once the game's rows have faded in, its Config. label's alpha) */
    uint32_t lab = g_r32(st + 0x104u), def = lab && lab < 0x02000000u - 0x40u ? g_r32(lab + 0x30u) : 0;
    if (def && def < 0x02000000u - 0x60u) {
        uint32_t av = g_r32(def + 0x5cu);
        memcpy(&a, &av, 4);
    }
    int show = in == B3C_IN_TABS || in == B3C_IN_ROWS || (in == B3C_IN_OPEN && a >= 0.5f);
    if (show != s_ctl_show) {
        s_ctl_show = show;
        s_b3c_dirty = 1;
    }
    if (s_b3c_dirty) {
        s_b3c_dirty = 0;
        b3c_compose();
    }
}
/* our row's picture: its label and value (lit when chosen, else dull as the game's other rows), and while it is
   chosen its help lines in the cat's bubble (the Controls page's: its middle (712, 472), as the game's lines; 26 apart) */
#define B3C_HELP_X 712
#define B3C_HELP_Y 472
#define B3C_OX 60
#define B3C_OY 340
#define B3C_W 860
#define B3C_H 200
static void b3c_compose(void) {
    if (!s_vp_atlas) {
        s_vp_atlas = ux_png_decode(k_vsp_png, (int)sizeof k_vsp_png, &s_vp_aw, &s_vp_ah);
        if (!s_vp_atlas) return;
    }
    if (s_vs_page) return;   /* (the Vita Settings page has the buffers) */
    int w = s_vp_pub == 0 ? 1 : 0;
    uint32_t *b = s_vp_buf[w];
    memset(b, 0, (size_t)B3C_W * B3C_H * 4);
    s_pg_ox = B3C_OX; s_pg_oy = B3C_OY; s_pg_w = B3C_W; s_pg_h = B3C_H;
    s_pg_geom[w][0] = B3C_OX; s_pg_geom[w][1] = B3C_OY; s_pg_geom[w][2] = B3C_W; s_pg_geom[w][3] = B3C_H;
    s_vp_dull = 0;
    if (s_ctl_show) {
        int dim = s_ctl_row3 ? 256 : 128;
        vp_put(b, "ctl:L2 / R2", 193, (int)((B3C_OUR_Y - 13.0f) * B3C_KY + 0.5f), 1, dim);
        vp_put(b, s_touch ? "ctl:FRONT" : "ctl:REAR", 217, (int)((B3C_OUR_Y + 13.0f) * B3C_KY + 0.5f), 1, dim);
        if (s_ctl_row3) {
            const VspHelp *hp = k_vsp_help;
            const char *hk = s_touch ? "ctltouch:1" : "ctltouch:0";
            while (hp->key && strcmp(hp->key, hk)) hp++;
            int n = 0;
            while (hp->key && n < 3 && hp->line[n]) n++;
            for (int i = 0; i < n; i++)
                vp_text(b, hp->line[i], B3C_HELP_X, B3C_HELP_Y + ((2 * i - (n - 1)) * 26) / 2);
        }
    }
    s_pg_ox = VP_OX; s_pg_oy = VP_OY; s_pg_w = VP_W; s_pg_h = VP_H;
    __atomic_store_n(&s_vp_pub, w, __ATOMIC_RELEASE);
    __atomic_add_fetch(&s_vp_ver, 1u, __ATOMIC_RELEASE);
}
