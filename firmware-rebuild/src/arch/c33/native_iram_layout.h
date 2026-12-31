/* SPDX-License-Identifier: Apache-2.0
 * The dictionary and the power transition use IRAM at different times.
 * Both stacks descend. Distances to their initial SP do not bound IRQs
 * or prove that the two overlays cannot run concurrently. */
#ifndef NATIVE_IRAM_LAYOUT_H
#define NATIVE_IRAM_LAYOUT_H
#include "native_iram_stages.h"
#include "native_speech_overlay.h"
#include "native_retained_ram.h"

enum {
    BBK_IRAM_DICTIONARY_SP = 0x3f00u,
    BBK_IRAM_SYSTEM_SP = 0x3f80u
};

/* Reset and power staging share a stack top. The 64 bytes before the
 * retained area are not added to the available stack. */
_Static_assert(!(BBK_IRAM_SYSTEM_SP & 3u) &&
               BBK_IRAM_SYSTEM_SP + 64u == BBK_RETAINED_BASE &&
               BBK_IRAM_DICTIONARY_SP + 128u == BBK_IRAM_SYSTEM_SP,
               "internal stack positions");
_Static_assert(BBK_BOOT_RUN + BBK_BOOT_LENGTH <= SPEECH_IRAM_START &&
               BBK_BOOT_LOAD + BBK_BOOT_LENGTH + 16u == SPEECH_LOAD_START,
               "reset and speech copy ranges");
/* The entire wake stage replaces part of the decoder's executable text.
 * The decoder tables survive, but the installation must run again.
 * dictionary_installed is cleared by InitFlags, not by the power copy. */
_Static_assert((unsigned)SPEECH_IRAM_START < BBK_WAKE_RUN &&
               (unsigned)BBK_WAKE_END <= SPEECH_STATE_BASE &&
               BBK_WAKE_END - BBK_WAKE_RUN == 3396u,
               "wake stage inside speech code");
_Static_assert(SPEECH_IRAM_END + 3436u == BBK_IRAM_DICTIONARY_SP &&
               BBK_WAKE_END + 7740u == BBK_IRAM_SYSTEM_SP,
               "overlay ends relative to initial SP");
#endif
