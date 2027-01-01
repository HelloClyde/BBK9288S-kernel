/* SPDX-License-Identifier: Apache-2.0
 * Public AudioPlay, 020884dc..020886c8. */
#include "native_audio_dispatch_ids.h"
#include "native_audio_stream_dispatch.h"
#include "native_audio_stream_slot.h"
#include "native_audio_play.h"
#include "native_runtime_integer.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(unsigned)(a))
#define ASF_STATUS (*(native_codec_status_proc volatile *)(NATIVE_AUDIO_RAM_STATUSES_BASE+4u))

AUDIO_FN(native_audio_Play)
short native_audio_Play(int handle,native_audio_play_param *parameters)
{
    unsigned index=native_audio_public_index(handle);
    if (!native_audio_valid_index(index)) return 0;
    volatile native_audio_record64 *record=native_audio_stream_at(index);
    int codec=record->codec;
    if (codec==STREAM_NONE || WORD(NATIVE_AUDIO_RAM_TASK_STATE_ACTIVE)==index) return 0;
    volatile native_audio_play_param *request=parameters;
    if (request) {
        record->playback.start_ms=request->Start;
        record->position=request->Start;
        record->playback.end_ms=request->End;
        record->playback.loops_remaining=(unsigned)request->Loop;
    } else {
        record->playback.start_ms=0;
        record->position=0;
        record->playback.end_ms=0;
        record->playback.loops_remaining=1;
    }
    long end=record->playback.end_ms;
    if (end>0 && end<record->playback.start_ms) record->playback.end_ms=0;
    if (codec==STREAM_MP3 || codec==STREAM_BLM) {
        int decoder=(int)(unsigned)record->decoder;
        long until=record->playback.end_ms;
        record->end_byte_offset=codec==STREAM_MP3 ? native_audio_OffsetMP3(decoder,until)
                                    : native_audio_OffsetBLM(decoder,until);
    } else record->end_byte_offset=0;
    if (!record->playback.end_ms && codec==STREAM_ASF) {
        native_audio_media_info info;
        native_codec_status_proc status=ASF_STATUS;
        (void)status((int)(unsigned)record->decoder,&info);
        record->playback.end_ms=native_runtime_signed_divide((unsigned)info.dwDuration,1000)*1000u;
    }
    record->state=STREAM_READY;
    int loops=(int)record->playback.loops_remaining;
    record->playback.loops_remaining=loops>0 ? (unsigned)loops-1u : AUDIO_REPEAT_FOREVER;
    native_audio_wake_worker();
    return 1;
}
