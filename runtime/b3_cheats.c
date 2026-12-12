/* Budokai 3's extras and cheats (GAME=b3 builds, in place of cheats.c: the same interface for ux.c's settings screen,
 * hold SELECT), switched on and off there and kept in settings.txt. They are Grognougnou's PCSX2 codes for the USA
 * Greatest Hits version (SLUS-20998, his C97EF0A4.pnach from budokai3-cheat-codes-grognougnou.rar,
 * grognougnou.com/budokai-3-cheats.html; codes by Grognougnou and NIM) made into the port's own, as the Infinite
 * World port's cheats.c made his codes for that game:
 *
 * - A code that writes a word each frame: written each step of the game's while the choice is on; the fighters'
 *   words only in a fight. Words that are settings rather than gauges (the most health, Ultimate Body, the aura's
 *   glow) are kept as they were the first time and put back when the choice goes off.
 * - Not taken: his widescreen code (the port's own: wide.c, the same projection factor 0x4280b4, and the camera's
 *   copy 0x44af20 his code writes too), and the codes that change instructions (Hyper Mode's time 0x1d6a40, Hyper
 *   Mode off 0x1aabe0): the game's code is compiled into the port, so a changed instruction in memory does nothing;
 *   each would be a hook of its function.
 *
 * Player 1's fighter's words (player 2's 0x2030 after each): the health 0x44cf00 (7000.0 his "infinite"), the most
 * it can be healed to 0x44cf04, 0x44cf0c; the ki 0x44cf14; the fatigue 0x44cf28 (1000.0: tired); Ultimate Body
 * 0x44cf48; the ki held still 0x44cf98; Hyper Mode's glow 0x44cfb4; the time back from fatigue 0x44cfec. The speed:
 * 0x44c214 (player 2 0x44e40c), 1.0 as the game has it. The capsules owned (Unlock all capsules): the progress's
 * counts 0x49559a .. 0x4957db, 9 of each. IW_CHEAT_PROBE=1 (PC) logs the fighters' words each second of a fight. */
#include <stdlib.h>
#include <string.h>
#include "rt.h"

enum { CH_UNLOCK, CH_GLOW, CH_P1, CH_N = CH_P1 + 12 };
enum { PF_HEALTH, PF_KI, PF_FATIGUE, PF_RECOVER, PF_BODY, PF_SPEED, PF_N };

static const char *const w_off_on[] = {"off", "on"}, *const l_off_on[] = {"Off", "On"};
static const char *const w_game_off[] = {"game", "off"}, *const l_game_off[] = {"On", "Off"};
static const char *const w_health[] = {"normal", "infinite", "onehit", "nolimit"},
                         *const l_health[] = {"Normal", "Infinite", "One hit KOs", "Heal past the bars"};
static const char *const w_ki[] = {"normal", "infinite", "none", "still"},
                         *const l_ki[] = {"Normal", "Infinite", "None", "Never changes alone"};
static const char *const w_fatigue[] = {"normal", "never", "fast"},
                         *const l_fatigue[] = {"Normal", "Never tired", "Tired after a hit"};
static const char *const w_recover[] = {"normal", "instant"}, *const l_recover[] = {"Normal", "At once"};
static const char *const w_speed[] = {"normal", "fast", "veryfast"}, *const l_speed[] = {"Normal", "Fast", "Very fast"};

typedef struct {
    const char *key, *name;
    int n;
    const char *const *words, *const *labels;
    const char *help;
} CheatDef;

#define PLAYER_DEFS(p)                                                                                                 \
    {"p" #p "_health", "Health", 4, w_health, l_health,                                                                \
     "Infinite: the bars always full. One hit KOs: the next hit ends the bout. Heal past the bars: healing items "     \
     "and capsules fill beyond the bars the fighter started with."},                                                   \
    {"p" #p "_ki", "Ki", 4, w_ki, l_ki,                                                                                \
     "Infinite: always full. None: no ki at all. Never changes alone: it neither charges nor fades by itself."},       \
    {"p" #p "_fatigue", "Fatigue", 3, w_fatigue, l_fatigue,                                                            \
     "From hits and teleports. Never tired: the fighter never tires from them (Hyper Mode still tires). Tired after a " \
     "hit: one hit is enough."},                                                                                       \
    {"p" #p "_recover", "Recovery from fatigue", 2, w_recover, l_recover,                                              \
     "At once: a tired fighter is back to fighting right away (back to the base form)."},                              \
    {"p" #p "_body", "Ultimate Body", 2, w_off_on, l_off_on,                                                           \
     "Normal hits do not stagger the fighter, all fight long."},                                                       \
    {"p" #p "_speed", "Speed", 3, w_speed, l_speed,                                                                    \
     "How fast the fighter moves: 1.5 or 2 times."},

static const CheatDef k_defs[CH_N] = {
    {"unlock_capsules", "Unlock all capsules", 2, w_off_on, l_off_on,
     "Every capsule owned, 9 of each: characters, stages, modes, skills, items and equipment. Save in Settings to keep "
     "them. Off stops giving them; the ones given stay until a save without them is loaded."},
    {"hyper_glow", "Hyper Mode glow", 2, w_game_off, l_game_off,
     "On: the red glow over a fighter in Hyper Mode, as in the game. Off: no glow, only the aura (both fighters)."},
    PLAYER_DEFS(1) PLAYER_DEFS(2)
};
int g_cheat[CH_N];

int cheats_count(void) { return CH_N; }
const char *cheats_key(int i) { return k_defs[i].key; }
const char *cheats_name(int i) { return k_defs[i].name; }
int cheats_values(int i) { return k_defs[i].n; }
const char *cheats_label(int i, int v) { return k_defs[i].labels[v < 0 || v >= k_defs[i].n ? 0 : v]; }
const char *cheats_word(int i, int v) { return k_defs[i].words[v < 0 || v >= k_defs[i].n ? 0 : v]; }
const char *cheats_help(int i) { return k_defs[i].help; }
int *cheats_var(int i) { return &g_cheat[i]; }
int cheats_setting(const char *k, const char *v) {
    for (int i = 0; i < CH_N; i++) {
        if (strcmp(k, k_defs[i].key)) continue;
        while (*v == ' ' || *v == '\t') v++;
        g_cheat[i] = 0;
        for (int w = 0; w < k_defs[i].n; w++) {
            size_t l = strlen(k_defs[i].words[w]);
            if (!strncmp(v, k_defs[i].words[w], l) && (v[l] == 0 || v[l] == '\n' || v[l] == '\r' || v[l] == ' ')) {
                g_cheat[i] = w;
                return 1;
            }
        }
        if (*v >= '0' && *v <= '9' && atoi(v) < k_defs[i].n) g_cheat[i] = atoi(v);
        return 1;
    }
    return 0;
}
void cheats_describe(char *out, size_t n) {
    size_t o = 0;
    out[0] = 0;
    for (int i = 0; i < CH_N && o + 1 < n; i++)
        if (g_cheat[i]) o += (size_t)snprintf(out + o, n - o, "%s%s=%s", o ? ", " : "", k_defs[i].key, cheats_word(i, g_cheat[i]));
    if (!o) snprintf(out, n, "none");
}

static inline uint32_t rd(const uint8_t *m, uint32_t a) { uint32_t v; memcpy(&v, m + a, 4); return v; }
static inline void wr(uint8_t *m, uint32_t a, uint32_t v) { memcpy(m + a, &v, 4); }
static inline void wr16(uint8_t *m, uint32_t a, uint16_t v) { memcpy(m + a, &v, 2); }

typedef struct {
    uint32_t addr, orig;
    uint8_t held;
} Kept;
static void kept_write(uint8_t *m, Kept *k, uint32_t a, uint32_t v) {
    if (!k->held || k->addr != a) {
        k->addr = a;
        k->orig = rd(m, a);
        k->held = 1;
    }
    wr(m, a, v);
}
static void kept_release(uint8_t *m, Kept *k, int put_back) {
    if (k->held && put_back) wr(m, k->addr, k->orig);
    k->held = 0;
}

#define F_HEALTH 0x44cf00u
#define F_STRIDE 0x2030u
static const uint32_t k_speed_addr[2] = {0x44c214u, 0x44e40cu};
#define V_FULL 0x45dac000u      /* 7000.0 */
#define V_TIRED 0x447a0000u     /* 1000.0 */
#define V_ONE 0x3f800000u
static const uint32_t k_speed[3] = {V_ONE, 0x3fc00000u, 0x40000000u};

enum { K_MOST, K_MOST2, K_BODY, K_GLOW, K_N };
static Kept s_pk[2][K_N];
volatile uint32_t g_cheat_writes;

static void player_step(uint8_t *m, int p, int fight) {
    const int *c = &g_cheat[CH_P1 + p * PF_N];
    uint32_t h = F_HEALTH + F_STRIDE * (uint32_t)p;
    Kept *k = s_pk[p];
    if (!fight) {
        for (int i = 0; i < K_N; i++) kept_release(m, &k[i], 0);
        return;
    }
    if (c[PF_HEALTH] == 1) {
        wr(m, h, V_FULL);
        kept_write(m, &k[K_MOST], h + 4, V_FULL);
        kept_write(m, &k[K_MOST2], h + 0xc, V_FULL);
    } else {
        if (c[PF_HEALTH] == 2) wr(m, h, 0);
        if (c[PF_HEALTH] == 3) kept_write(m, &k[K_MOST], h + 4, V_FULL);
        else kept_release(m, &k[K_MOST], 1);
        kept_release(m, &k[K_MOST2], 1);
    }
    if (c[PF_KI] == 1) wr(m, h + 0x14, V_FULL);
    else if (c[PF_KI] == 2) wr(m, h + 0x14, 0);
    else if (c[PF_KI] == 3) wr(m, h + 0x98, V_FULL);
    if (c[PF_FATIGUE]) wr(m, h + 0x28, c[PF_FATIGUE] == 1 ? 0 : V_TIRED);
    if (c[PF_RECOVER]) wr(m, h + 0xec, 0);
    if (c[PF_BODY]) kept_write(m, &k[K_BODY], h + 0x48, 0);
    else kept_release(m, &k[K_BODY], 1);
    if (g_cheat[CH_GLOW]) kept_write(m, &k[K_GLOW], h + 0xb4, 0);
    else kept_release(m, &k[K_GLOW], 1);
    {   /* the speed: the game's own 1.0 made the choice's; another value of the game's (0 while it holds the fighter
           still) left alone; back to 1.0 when switched off */
        static uint32_t written[2];
        uint32_t a = k_speed_addr[p], cur = rd(m, a);
        if (c[PF_SPEED] && (cur == V_ONE || (written[p] && cur == written[p]))) {
            written[p] = k_speed[c[PF_SPEED] % 3];
            wr(m, a, written[p]);
        } else if (!c[PF_SPEED] && written[p]) {
            if (cur == written[p]) wr(m, a, V_ONE);
            written[p] = 0;
        }
    }
}

/* his "all capsules" codes: 9 of each (16-bit, byte and serial writes) */
static void unlock_capsules(uint8_t *m) {
    static const struct { uint32_t a; uint16_t words, kind; } k[] = {
        {0x495762u, 1, 2}, {0x495764u, 0x1e, 4},                       /* system: characters, stages, modes */
        {0x49559au, 1, 2}, {0x49559cu, 0x2e, 4}, {0x495654u, 1, 1},      /* abilities */
        {0x495659u, 1, 1}, {0x49565eu, 1, 1}, {0x495668u, 0x09, 4}, {0x49568cu, 1, 2},
        {0x49568fu, 1, 1}, {0x495690u, 0x08, 4}, {0x4956b0u, 1, 2}, {0x4957dbu, 1, 1},   /* items */
        {0x4956b2u, 1, 2}, {0x4956b4u, 0x2b, 4}, {0x495760u, 1, 2}};                     /* equipment */
    for (unsigned i = 0; i < sizeof k / sizeof k[0]; i++) {
        if (k[i].kind == 1) m[k[i].a] = 9;
        else if (k[i].kind == 2) wr16(m, k[i].a, 0x0909);
        else for (uint32_t n = 0; n < k[i].words; n++) wr(m, k[i].a + 4u * n, 0x09090909u);
    }
}

static void probe(const uint8_t *m) {
    for (int p = 0; p < 2; p++) {
        uint32_t h = F_HEALTH + F_STRIDE * (uint32_t)p;
        const uint32_t off[9] = {0, 4, 0xc, 0x14, 0x28, 0x48, 0x98, 0xb4, 0xec};
        float f[10];
        for (int i = 0; i < 9; i++) { uint32_t v = rd(m, h + off[i]); memcpy(&f[i], &v, 4); }
        uint32_t s = rd(m, k_speed_addr[p]);
        memcpy(&f[9], &s, 4);
        rt_log("cheat probe: player %d: health %.1f, most %.1f, %.1f; ki %.1f; fatigue %.1f; body %.1f; ki still %.1f; "
               "glow %.3f; recovery %.1f; speed %.3f", p + 1, f[0], f[1], f[2], f[3], f[4], f[5], f[6], f[7], f[8], f[9]);
    }
}

/* (ux.c's ux_step) each step of the game's */
void cheats_step(uint8_t *m, int fight) {
    static int probe_on = -1;
    static uint32_t n;
    if (probe_on < 0) probe_on = getenv("IW_CHEAT_PROBE") && atoi(getenv("IW_CHEAT_PROBE")) != 0;
    n++;
    if (g_cheat[CH_UNLOCK] && !fight && !(n & 31u)) {
        unlock_capsules(m);
        g_cheat_writes++;
    }
    for (int p = 0; p < 2; p++) player_step(m, p, fight);
    if (probe_on && fight && !(n % 60u)) probe(m);
}

/* (Infinite World's missions' clock hook: no Budokai 3 counterpart; never in Budokai 3's hle.txt) */
void hle_mission_clock(CPU *restrict c, uint8_t *restrict m) { (void)c; (void)m; rt_fatal("Budokai 3: hle_mission_clock is Infinite World's"); }
