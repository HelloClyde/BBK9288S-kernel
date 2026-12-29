/* SPDX-License-Identifier: Apache-2.0
 * Public handles 1..10, distinct from a decoder handle or the global
 * active slot. Only a stream operation performs the indicated field reads.
 * GetStatus(0) and the factory no-op Read have different contracts. */
#ifndef NATIVE_AUDIO_STREAM_SLOT_H
#define NATIVE_AUDIO_STREAM_SLOT_H
#include "native_audio_control.h"
#include "native_audio_ram.h"

enum { NATIVE_AUDIO_STREAM_COUNT = 10 };
_Static_assert(NATIVE_AUDIO_RAM_STREAMS_BASE +
               NATIVE_AUDIO_STREAM_COUNT * sizeof(native_audio_record64) ==
               NATIVE_AUDIO_RAM_TASK_STATE_BASE, "stream array extent");

static inline __attribute__((always_inline))
unsigned native_audio_public_index(int handle)
{
    /* Subtract after conversion, including for INT_MIN and handle zero. */
    return (unsigned)handle - 1u;
}

/* Test before forming a pointer or acquiring the CPU lock. A valid
 * public index need not refer to an open record (SetCallBack). */
static inline __attribute__((always_inline))
int native_audio_valid_index(unsigned index)
{
    return index < NATIVE_AUDIO_STREAM_COUNT;
}
static inline __attribute__((always_inline))
volatile native_audio_record64 *native_audio_stream_at(unsigned index)
{
    return ((volatile native_audio_record64 *)NATIVE_AUDIO_RAM_STREAMS_BASE) + index;
}
#endif
