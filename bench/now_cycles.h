/*
 * now_cycles.h — portable cycle counter hook.
 *
 * VENDOR: wire now_cycles() to your HiFi5 cycle counter (e.g. the Xtensa
 * CCOUNT special register via XT_RSR_CCOUNT(), or your platform timer). The
 * default below uses the host monotonic clock so the bench builds and runs on
 * a desktop; replace it for on-target measurement.
 *
 * Report cycles per 32-sample block for nam_a2_process() and for the marked
 * conv hotspot. Real-time budget at 44.1 kHz:
 *     cycles_budget_per_block = cpu_hz * 32 / 44100
 */
#ifndef NOW_CYCLES_H
#define NOW_CYCLES_H

#include <stdint.h>

#if defined(NAM_HIFI5)
  /* <xtensa/tie/xt_timer.h> or XT_RSR_CCOUNT — fill in for your toolchain */
  #include <xtensa/hal.h>
  static inline uint64_t now_cycles(void) { return (uint64_t)xthal_get_ccount(); }
#else
  #include <time.h>
  static inline uint64_t now_cycles(void) {
      struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
      return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec; /* ns, not cycles */
  }
#endif

#endif /* NOW_CYCLES_H */
