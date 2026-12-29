/* SPDX-License-Identifier: Apache-2.0
 * GetStatus and Open own 68 bytes of scratch, but the provider writes
 * the leading 64 only. Open caches dwBitRate (+8) at stream +56.
 * GetStatus copies the cached value to AUDIOSTATUS.BitRate (+12)
 * and the live dwSampleRate (+12) to AUDIOSTATUS.SamplingRate (+16). */
#ifndef NATIVE_AUDIO_STATUS_BUFFER_H
#define NATIVE_AUDIO_STATUS_BUFFER_H
#include "native_audio_stream.h"
typedef union {
    native_codec_status68 scratch;
    native_audio_media_info info;
} native_audio_status_buffer;
_Static_assert(sizeof(native_audio_status_buffer)==68 &&
               sizeof(native_audio_media_info)==64 &&
               offsetof(native_audio_media_info,dwDuration)==4 &&
               offsetof(native_audio_media_info,dwBitRate)==8 &&
               offsetof(native_audio_media_info,dwSampleRate)==12 &&
               offsetof(native_audio_media_info,bChannels)==17 &&
               offsetof(native_audio_media_info,bIsVBR)==18,"media status word and byte ABI");
#endif
