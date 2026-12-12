/* (make armrep) the Vita build's memcpy / memset / memmove wrappers and IW_MEMSTATS=1 (runtime/plat_vita.c's, the same
   code), so the replica copies as the Vita does and its copies can be counted by call site: tools/prof/b3armgame.sh's
   LEAF sees the wrappers' callers, IW_MEMSTATS=1 logs the sites with the most bytes. */
#include <arm_neon.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/syscall.h>
#include "rt.h"
/* ---- IW_MEMSTATS=1: memcpy / memset / memmove calls counted by call site (the linker sends every call here,
   -Wl,--wrap): which code copies how much, as the profiler only sees the time inside SceLibKernel's copy. Every
   10 s the log has the sites with the most bytes and the most calls, as addresses in the ELF (iw-vita-N.elf: the
   load base taken off). Off: one test of a flag a call. ---- */
void *__real_memcpy(void *d, const void *s, size_t n);
void *__real_memset(void *d, int c, size_t n);
void *__real_memmove(void *d, const void *s, size_t n);
static int s_ms_on = -1;
#define MS_N 2048
static struct { uintptr_t ra; uint32_t kind, calls, small; uint64_t bytes; } s_ms[MS_N];
extern volatile int g_armgate_tid, g_armgate_drawn;
static void ms_count_(uintptr_t ra, uint32_t kind, size_t n);
static void ms_count(uintptr_t ra, uint32_t kind, size_t n) {   /* (IW_MEMSTATS=2: the game's thread's drawn fight steps alone) */
    if (s_ms_on == 2) {
        if (!g_armgate_drawn || (int)syscall(SYS_gettid) != g_armgate_tid)
            return;
    }
    ms_count_(ra, kind, n);
}
static void ms_count_(uintptr_t ra, uint32_t kind, size_t n) {
    uint32_t h = (uint32_t)((ra >> 1) * 2654435761u) >> 21;   /* 11 bits */
    for (int k = 0; k < 16; k++) {
        uint32_t i = (h + (uint32_t)k) & (MS_N - 1);
        uintptr_t cur = s_ms[i].ra;
        if (cur == 0) {
            uintptr_t z = 0;
            if (!__atomic_compare_exchange_n(&s_ms[i].ra, &z, ra, 0, __ATOMIC_RELAXED, __ATOMIC_RELAXED) && z != ra)
                continue;
            s_ms[i].kind = kind;
            cur = ra;
        }
        if (cur == ra) {
            s_ms[i].calls++;
            s_ms[i].bytes += n;
            if (n <= 64) s_ms[i].small++;
            return;
        }
    }
}
static int ms_on(void) {
    if (__builtin_expect(s_ms_on < 0, 0)) {
        const char *e = getenv("IW_MEMSTATS");
        s_ms_on = e ? atoi(e) : 0;
    }
    return s_ms_on;
}
/* (small ones here: the library's copy is reached through a veneer and an import stub and sorts by size first, some
   tens of cycles before a byte moves, and the game's queue entries, the GS's draws and the VU1 kicks make a hundred
   thousand copies a second of 64 bytes or fewer) */
/* (their byte loops must stay loops: made into memcpy / memset calls, which the linker sends back here, they called
   themselves for ever: the clang build hung at its start) */
#ifdef __clang__
#define IW_NO_IDIOM __attribute__((no_builtin("memcpy", "memset", "memmove")))
#else
#define IW_NO_IDIOM __attribute__((optimize("no-tree-loop-distribute-patterns")))
#endif
IW_NO_IDIOM
void *__wrap_memcpy(void *d, const void *s, size_t n) {
    if (__builtin_expect(s_ms_on > 0, 0)) ms_count((uintptr_t)__builtin_return_address(0), 0, n);
    if (n <= 64) {
        uint8_t *dd = (uint8_t *)d;
        const uint8_t *ss = (const uint8_t *)s;
        for (; n >= 16; n -= 16, dd += 16, ss += 16)
            vst1q_u8(dd, vld1q_u8(ss));
        if (n >= 8) {
            vst1_u8(dd, vld1_u8(ss));
            dd += 8;
            ss += 8;
            n -= 8;
        }
        for (; n; n--)
            *dd++ = *ss++;
        return d;
    }
    return __real_memcpy(d, s, n);
}
IW_NO_IDIOM
void *__wrap_memset(void *d, int c, size_t n) {
    if (__builtin_expect(s_ms_on > 0, 0)) ms_count((uintptr_t)__builtin_return_address(0), 1, n);
    if (n <= 64) {
        uint8_t *dd = (uint8_t *)d;
        uint8x16_t v = vdupq_n_u8((uint8_t)c);
        for (; n >= 16; n -= 16, dd += 16)
            vst1q_u8(dd, v);
        for (; n; n--)
            *dd++ = (uint8_t)c;
        return d;
    }
    return __real_memset(d, c, n);
}
void *__wrap_memmove(void *d, const void *s, size_t n) {
    if (__builtin_expect(s_ms_on > 0, 0)) ms_count((uintptr_t)__builtin_return_address(0), 2, n);
    return __real_memmove(d, s, n);
}
extern int main(int, char **);
void plat_memstats_report(void) {   /* (kernel.c's perf report, every 5 s: logs every other time) */
    static unsigned n;
    if (!ms_on() || n++ % 2)
        return;
    uintptr_t base = (uintptr_t)&main;   /* (where main is: the sites' ELF addresses are theirs minus this plus main's there) */
    int idx[MS_N], m = 0;
    uint64_t tot = 0, totc = 0;
    for (int i = 0; i < MS_N; i++)
        if (s_ms[i].ra && s_ms[i].calls) { idx[m++] = i; tot += s_ms[i].bytes; totc += s_ms[i].calls; }
    /* the 16 with the most bytes, then the 8 with the most calls */
    char line[1400];
    int o = snprintf(line, sizeof line, "memstats: main %08x, %llu KB in %llu calls (10 s):", (unsigned)base,
                     (unsigned long long)(tot >> 10), (unsigned long long)totc);
    for (int pass = 0; pass < 2; pass++) {
        for (int k = 0; k < (pass ? 8 : 16) && k < m; k++) {
            int best = k;
            for (int j = k + 1; j < m; j++) {
                uint64_t a = pass ? s_ms[idx[j]].calls : s_ms[idx[j]].bytes, b = pass ? s_ms[idx[best]].calls : s_ms[idx[best]].bytes;
                if (a > b) best = j;
            }
            int t = idx[k]; idx[k] = idx[best]; idx[best] = t;
            const typeof(s_ms[0]) *e = &s_ms[idx[k]];
            if (o < (int)sizeof line - 80)
                o += snprintf(line + o, sizeof line - o, " %c%08x %lluK/%u(%u)", "cso"[e->kind], (unsigned)e->ra,
                              (unsigned long long)(e->bytes >> 10), e->calls, e->small);
        }
        rt_log("%s", line);
        o = snprintf(line, sizeof line, "memstats: by calls:");
    }
    memset(s_ms, 0, sizeof s_ms);
}
