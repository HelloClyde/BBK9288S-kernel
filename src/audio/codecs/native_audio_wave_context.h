/* SPDX-License-Identifier: Apache-2.0
 * PCM and MIX return the leading 64 bytes through the public media-info
 * interface. Both also expose a RIFF header via Seek followed by Read. */
#ifndef NATIVE_AUDIO_WAVE_CONTEXT_H
#define NATIVE_AUDIO_WAVE_CONTEXT_H
#include "native_audio_stream.h"
#include "native_audio_open_param.h"

#include "native_audio_rom.h"
typedef struct PcmHeader native_audio_wave_header;
#define AUDIO_EMPTY_PCM_HEADER { \
    .riff="RIFF", .wave="WAVE", .fmt="fmt ", .fmt_bytes=16, \
    .format=1, .channels=1, .block_align=2, .bits=16, .data="data" \
}

typedef struct {
    unsigned short enabled;
    unsigned short reserved;
    unsigned offset;
} native_audio_header_cursor;

typedef long (*native_audio_mix_request)(void *,long);
typedef struct {
    native_audio_media_info info;
    native_audio_wave_header header;
    native_audio_header_cursor cursor;
    native_audio_mix_request request;
} native_audio_mix_context;

typedef struct {
    native_audio_media_info info;
    native_audio_wave_header header;
    short samples[2][1024];
    unsigned available[2];
    short *position[2];
    unsigned consumer, producer;
    native_audio_header_cursor cursor;
} native_audio_pcm_context;

_Static_assert(sizeof(native_audio_wave_header)==44 &&
               offsetof(native_audio_wave_header,channels)==22 &&
               offsetof(native_audio_wave_header,frequency)==24 &&
               offsetof(native_audio_wave_header,bytes_per_second)==28,"WAV prefix");
_Static_assert(sizeof(native_audio_header_cursor)==8 &&
               offsetof(native_audio_header_cursor,offset)==4,"header emission cursor");
_Static_assert(sizeof(native_audio_pcm_context)==4236 &&
               offsetof(native_audio_pcm_context,header)==64 &&
               offsetof(native_audio_pcm_context,samples)==108 &&
               offsetof(native_audio_pcm_context,available)==4204 &&
               offsetof(native_audio_pcm_context,position)==4212 &&
               offsetof(native_audio_pcm_context,consumer)==4220 &&
               offsetof(native_audio_pcm_context,producer)==4224 &&
               offsetof(native_audio_pcm_context,cursor)==4228,"PCM buffers and header state");
_Static_assert(sizeof(native_audio_mix_context)==120 &&
               offsetof(native_audio_mix_context,header)==64 &&
               offsetof(native_audio_mix_context,cursor)==108 &&
               offsetof(native_audio_mix_context,request)==116,"MIX data callback");
_Static_assert(__builtin_types_compatible_p(native_audio_mix_request,
               __typeof__(((native_audio_open_param*)0)->DataReqProc)),"MIX callback type");
#endif
