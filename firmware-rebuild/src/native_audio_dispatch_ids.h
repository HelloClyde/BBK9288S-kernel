/* SPDX-License-Identifier: Apache-2.0
 * Only the first eight SDK codec IDs have dispatch columns in this kernel.
 * AUTO in an Open request and NONE in an empty stream share the same word. */
#ifndef NATIVE_AUDIO_DISPATCH_IDS_H
#define NATIVE_AUDIO_DISPATCH_IDS_H
enum native_audio_codec {
    STREAM_AUTO=-1, STREAM_NONE=-1,
    STREAM_MP3=0, STREAM_ASF=1, STREAM_WAV=2, STREAM_MID=3,
    STREAM_PCM=4, STREAM_ADP=5, STREAM_BLM=6, STREAM_MIX=7
};
enum native_audio_state {
    STREAM_READY=0, STREAM_STOPPED=1, STREAM_RUNNING=2, STREAM_PAUSED=3
};
enum native_audio_mode {
    STREAM_PLAYBACK=1u, STREAM_RECORD=2u, STREAM_STEREO=4u, STREAM_MEMORY=8u
};
#define STREAM_NO_LYRIC 0x80000000u
#ifdef NATIVE_AUDIO_CONTROL_USE_SDK_TYPES
#include "Audio.h"
_Static_assert(STREAM_AUTO==AOT_AUTO && STREAM_NONE==AOT_NONE &&
               STREAM_MP3==AOT_MP3 && STREAM_ASF==AOT_ASF &&
               STREAM_WAV==AOT_WAV && STREAM_MID==AOT_MID &&
               STREAM_PCM==AOT_PCM && STREAM_ADP==AOT_ADP &&
               STREAM_BLM==AOT_BLM && STREAM_MIX==AOT_MIX,"Audio.h codec IDs");
_Static_assert(STREAM_READY==ASTATUS_READY && STREAM_STOPPED==ASTATUS_STOPPED &&
               STREAM_RUNNING==ASTATUS_PLAYING && STREAM_RUNNING==ASTATUS_RECORDING &&
               STREAM_RUNNING==ASTATUS_RUNNING && STREAM_PAUSED==ASTATUS_PAUSED,
               "Audio.h playback and recording state");
_Static_assert(STREAM_PLAYBACK==AOM_PLAYBACK && STREAM_RECORD==AOM_RECORD &&
               STREAM_STEREO==AOM_STEREO && STREAM_MEMORY==AOM_MEMORY &&
               STREAM_NO_LYRIC==AOM_NOLYRIC,"Audio.h stream mode flags");
#endif
#endif
