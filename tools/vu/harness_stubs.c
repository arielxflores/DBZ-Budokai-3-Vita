/* tools/vu/harness_stubs.c: what gs_vu1.c names from the rest of the runtime (the GPU path's queues, the counters),
   for the harness, which runs only the VU1 programs: none of it reached there */
#include <stdint.h>
volatile uint32_t g_ab_mask3, g_ab_pic_bit1, g_ab_pic_bit3, g_gs_nv_blocks, g_gs_nv_refs, g_raw_wait_us, g_raw_waits,
    g_rt_nat_draws, g_skin_ska_off, g_task_steps, g_vif_idiom[3];
uint8_t g_skin_pages[4096];
int gpu_raw_done(uint32_t mark) { (void)mark; return 1; }
void gpu_raw_frame(void) {}
uint32_t gpu_raw_head(void) { return 0; }
int gpu_raw_ready(void) { return 0; }
int gpu_raw_room(uint32_t n) { (void)n; return 0; }
uint8_t *gpu_raw_take(uint32_t n, uint32_t *idx) { (void)n; (void)idx; return 0; }
uint32_t gpu_ska_cap(void) { return 0; }
void gpu_still_empty(void) {}
uint32_t gpu_still_size(void) { return 0; }
uint8_t *gpu_still_take(uint32_t n, uint32_t *idx) { (void)n; (void)idx; return 0; }
uint32_t gpu_still_used(void) { return 0; }
int gs_src_stable(const void *p, uint32_t bytes) { (void)p; (void)bytes; return 0; }
int gs_vif_src_ok(const void *p, uint32_t bytes) { (void)p; (void)bytes; return 1; }
