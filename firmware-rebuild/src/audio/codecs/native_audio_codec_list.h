/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_CODEC_LIST_H
#define NATIVE_AUDIO_CODEC_LIST_H
#include "native_audio_dispatch_ids.h"

/* Factory install/initialization order. The suffix selects a compile-time
 * method name. The STREAM_ constant selects the existing SDK slot. MID
 * initializes before WAV even though their slot IDs are 3 and 2. */
#define BBK_FOR_EACH_AUDIO_CODEC(visit) \
    visit(MP3) \
    visit(ASF) \
    visit(MID) \
    visit(WAV) \
    visit(PCM) \
    visit(ADP) \
    visit(BLM) \
    visit(MIX)

/* Both the number of stores per row and the set of slots must match.
 * A repeated or missing codec must not silently leave a stale pointer. */
#define BBK_COUNT_CODEC(name) + 1
#define BBK_CODEC_BIT(name) | (1u << STREAM_##name)
_Static_assert((0 BBK_FOR_EACH_AUDIO_CODEC(BBK_COUNT_CODEC)) == 8,
               "audio method count per row");
_Static_assert((0u BBK_FOR_EACH_AUDIO_CODEC(BBK_CODEC_BIT)) == 0xffu,
               "audio method slot coverage");
#undef BBK_CODEC_BIT
#undef BBK_COUNT_CODEC
#endif
