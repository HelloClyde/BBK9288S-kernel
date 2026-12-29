/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_WAVE_SETUP_H
#define NATIVE_AUDIO_WAVE_SETUP_H
#include "native_audio_wave_context.h"
#include "native_runtime_integer.h"

_Static_assert(offsetof(native_audio_pcm_context,info)==0 &&
               offsetof(native_audio_mix_context,info)==0 &&
               offsetof(native_audio_pcm_context,header)==offsetof(native_audio_mix_context,header),
               "PCM and MIX share the media information and header offsets");

static inline __attribute__((always_inline))
volatile native_audio_wave_header *native_audio_slot_header(const volatile unsigned *slot)
{
    return (volatile native_audio_wave_header *)(*slot + offsetof(native_audio_pcm_context,header));
}

static inline __attribute__((always_inline))
volatile native_audio_media_info *native_audio_slot_info(const volatile unsigned *slot)
{
    return (volatile native_audio_media_info *)*slot;
}

/* Called after each codec's own header copy and any MIX-specific edits.
 * The stream slot may change between stores. For each rate-dependent field
 * the original code reads the slot before reading SamplingRate again. */
static inline __attribute__((always_inline))
void native_audio_setup_wave(const volatile unsigned *slot, const volatile native_audio_open_param *live)
{
    volatile native_audio_wave_header *header=native_audio_slot_header(slot);
    header->frequency=(unsigned)live->SamplingRate;
    header=native_audio_slot_header(slot);
    header->bytes_per_second=(unsigned)live->SamplingRate<<1;

    native_audio_slot_info(slot)->dwFileLength=0;
    native_audio_slot_info(slot)->dwDuration=0;
    volatile native_audio_media_info *info=native_audio_slot_info(slot);
    info->dwBitRate=(unsigned)live->SamplingRate<<4;
    info=native_audio_slot_info(slot);
    info->dwSampleRate=(unsigned)live->SamplingRate;
    native_audio_slot_info(slot)->bSampleSize=16;
    native_audio_slot_info(slot)->bChannels=1;
    native_audio_slot_info(slot)->bIsVBR=0;
    native_audio_slot_info(slot)->bIsProtected=0;
    native_audio_slot_info(slot)->dwNumOfFrames=0;
    /* Keep this one pointer live across the signed division helper. */
    info=native_audio_slot_info(slot);
    unsigned rate=(unsigned)live->SamplingRate;
    info->dwFrameSize=native_runtime_map_divide(rate,500u);
    native_audio_slot_info(slot)->dwFrameDuration=1;
    native_audio_slot_info(slot)->dwFrameOffset=0;
    native_audio_slot_info(slot)->szArtist=0;
    native_audio_slot_info(slot)->szAlbumTitle=0;
    native_audio_slot_info(slot)->wYear=0;
    native_audio_slot_info(slot)->wTrackNumber=1;
    native_audio_slot_info(slot)->szGenre=0;
    native_audio_slot_info(slot)->szLyrics=0;
    native_audio_slot_info(slot)->szTitle=0;
    native_audio_slot_info(slot)->szComments=0;
}
#endif
