/* SPDX-License-Identifier: Apache-2.0
 * Only valid after the boot loader has copied BbkWakeStage into IRAM.
 * The CPU fetches the vector table as 114 four-byte addresses. Calling
 * the ROM loader or ordinary C functions from here can touch powered-down
 * memory. Keep the two delay calls and all IRQ entries inside the overlay.
 */
#ifndef NATIVE_WAKE_VECTORS_H
#define NATIVE_WAKE_VECTORS_H
#include "native_iram_stages.h"
#include "native_speech_overlay.h"

enum {
    BBK_WAKE_VECTOR_BASE = 0x2400u,
    BBK_WAKE_VECTOR_COUNT = 114,
    BBK_WAKE_IRQ7_SLOT = 7,
    BBK_WAKE_RTC_SLOT = 65,
    BBK_WAKE_KEY_SLOT = 68,
    BBK_WAKE_DEFAULT = BBK_WAKE_RUN + offsetof(struct BbkWakeStage, irqs_and_delays),
    BBK_WAKE_IRQ7 = BBK_WAKE_RUN + (0x02000e76u - BBK_WAKE_LOAD),
    BBK_WAKE_KEY = BBK_WAKE_RUN + (0x02000e84u - BBK_WAKE_LOAD),
    BBK_WAKE_RTC = BBK_WAKE_RUN + (0x02000ea8u - BBK_WAKE_LOAD),
    BBK_WAKE_DELAY4000 = BBK_WAKE_RUN + (0x02000f90u - BBK_WAKE_LOAD),
    BBK_WAKE_DELAY4 = BBK_WAKE_RUN + (0x02000fb6u - BBK_WAKE_LOAD)
};

struct BbkWakeVectors {
    unsigned address[BBK_WAKE_VECTOR_COUNT];
};
/* Vector publication is a second overwrite of the speech image.
 * The table extends through the first 48 bytes of the live decoder
 * initialization entry at 0x2598. Neither write reaches its state.
 * The gap after the power code remains speech text, not free RAM. */
enum { BBK_WAKE_VECTOR_END = BBK_WAKE_VECTOR_BASE + sizeof(struct BbkWakeVectors) };
_Static_assert(BBK_WAKE_END + 700u == BBK_WAKE_VECTOR_BASE &&
               BBK_WAKE_VECTOR_BASE % _Alignof(struct BbkWakeVectors) == 0 &&
               BBK_WAKE_VECTOR_END == 0x25c8u &&
               (unsigned)BBK_WAKE_VECTOR_END <= (unsigned)SPEECH_STATE_BASE,
               "wake vectors overlap speech code only");
_Static_assert(BBK_WAKE_IRQ7_SLOT < BBK_WAKE_RTC_SLOT &&
               BBK_WAKE_RTC_SLOT < BBK_WAKE_KEY_SLOT &&
               BBK_WAKE_KEY_SLOT < BBK_WAKE_VECTOR_COUNT &&
               BBK_WAKE_VECTOR_BASE + offsetof(struct BbkWakeVectors,address[BBK_WAKE_IRQ7_SLOT]) == 0x241cu &&
               BBK_WAKE_VECTOR_BASE + offsetof(struct BbkWakeVectors,address[BBK_WAKE_RTC_SLOT]) == 0x2504u &&
               BBK_WAKE_VECTOR_BASE + offsetof(struct BbkWakeVectors,address[BBK_WAKE_KEY_SLOT]) == 0x2510u,
               "three independent wake vector overrides");

typedef void BbkWakeDelay(unsigned count);
#define BBK_WAKE_VECTORS (*(volatile struct BbkWakeVectors *)BBK_WAKE_VECTOR_BASE)
#define bbk_wake_delay4000 ((BbkWakeDelay *)BBK_WAKE_DELAY4000)
#define bbk_wake_delay4 ((BbkWakeDelay *)BBK_WAKE_DELAY4)

_Static_assert(sizeof(unsigned)==4 && sizeof(BbkWakeDelay *)==4 &&
               sizeof(struct BbkWakeVectors)==456 && BBK_WAKE_END<=BBK_WAKE_VECTOR_BASE,
               "S1C33 wake vector extent");
_Static_assert(BBK_WAKE_DEFAULT==0x1414 && BBK_WAKE_IRQ7==0x1422 &&
               BBK_WAKE_KEY==0x1430 && BBK_WAKE_RTC==0x1454 &&
               BBK_WAKE_DELAY4000==0x153c && BBK_WAKE_DELAY4==0x1562,
               "copied IRQ and delay entries");
#endif
