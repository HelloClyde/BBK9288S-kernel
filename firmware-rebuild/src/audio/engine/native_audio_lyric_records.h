/* SPDX-License-Identifier: Apache-2.0
 * One LRC workspace shared by the two parser passes and playback.
 * The tag table starts out with separately allocated strings. JoinLyrics
 * transfers each string to a single buffer and rewrites CurText in place.
 */
#ifndef NATIVE_AUDIO_LYRIC_RECORDS_H
#define NATIVE_AUDIO_LYRIC_RECORDS_H
#include "native_audio_ram.h"
#include "native_audio_open_param.h"

/* Fixed RAM, also defined in audio_worker.c. Use the C33 address view
 * used by the audio driver to keep the exact volatile access order. */
#define AUDIO_LRC (*(volatile native_audio_lyric_state *)NATIVE_AUDIO_RAM_LYRIC_BASE)
_Static_assert(sizeof(native_audio_lyric_state)==76 &&
               offsetof(native_audio_lyric_state,tags)==24 &&
               offsetof(native_audio_lyric_state,count)==36 &&
               offsetof(native_audio_lyric_state,current)==40 &&
               offsetof(native_audio_lyric_state,start)==72,"LRC workspace");
_Static_assert(sizeof(native_audio_lyric_tag)==20 &&
               offsetof(native_audio_lyric_tag,Time)==0 &&
               offsetof(native_audio_lyric_tag,CurText)==4 &&
               offsetof(native_audio_lyric_tag,AllText)==8 &&
               offsetof(native_audio_lyric_tag,Offset)==12 &&
               offsetof(native_audio_lyric_tag,Length)==16,"SDK LYRICTAG layout");

#define LRC_CHECK_TYPE(member,type) \
    __builtin_types_compatible_p(__typeof__(((native_audio_lyric_tag *)0)->member),type)
_Static_assert(LRC_CHECK_TYPE(Time,long) && LRC_CHECK_TYPE(CurText,const char *) &&
               LRC_CHECK_TYPE(AllText,const char *) && LRC_CHECK_TYPE(Offset,long) &&
               LRC_CHECK_TYPE(Length,long),"SDK LYRICTAG field types");
#undef LRC_CHECK_TYPE

/* The hard limit is per line. Reading a file uses 512-byte refills;
 * both file and in-memory input share one 1024-byte line buffer. */
enum { LRC_REFILL_BYTES=512, LRC_LINE_BYTES=1024, LRC_MARKS_PER_LINE=204 };
typedef unsigned native_audio_lyric_marks[LRC_MARKS_PER_LINE];
_Static_assert(sizeof(native_audio_lyric_marks)==816,"LRC timestamp workspace");

/* Keep address arithmetic in unsigned C33 words. The original cursor
 * has a count-1 fallback even when the current count is zero. */
static inline __attribute__((always_inline)) native_audio_address32
native_lyric_record_address(native_audio_address32 base,unsigned index)
{
    return base+index*sizeof(native_audio_lyric_tag);
}
#endif
