/* SPDX-License-Identifier: Apache-2.0
 * A codec handle selects one of ten 32-bit context addresses. Handle 0
 * is valid. The worker initializes each bank after vector publication.
 * The banks have distinct fixed addresses and need not be adjacent.
 */
#ifndef NATIVE_AUDIO_CODEC_CONTEXTS_H
#define NATIVE_AUDIO_CODEC_CONTEXTS_H
#include "native_audio_ram.h"

enum { NATIVE_AUDIO_CONTEXT_COUNT = 10 };
_Static_assert(sizeof(native_audio_address32) == 4, "C33 context address");

extern volatile native_audio_address32 native_audio_ram_mp3_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
extern volatile native_audio_address32 native_audio_ram_asf_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
extern volatile native_audio_address32 native_audio_ram_mid_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
extern volatile native_audio_address32 native_audio_ram_wav_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
extern volatile native_audio_address32 native_audio_ram_pcm_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
extern volatile native_audio_address32 native_audio_ram_adp_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
extern volatile native_audio_address32 native_audio_ram_blm_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
extern volatile native_audio_address32 native_audio_ram_mix_contexts[NATIVE_AUDIO_CONTEXT_COUNT];

/* Form the address, not the value. Each volatile load must remain at its
 * original site, including after an I/O call or a producer/consumer wait.
 * Some callers compute this before testing the handle. Use unsigned C33
 * address arithmetic to avoid forming a C array reference out of range. */
static inline __attribute__((always_inline))
native_audio_address32 native_audio_context_slot(
    volatile native_audio_address32 bank[NATIVE_AUDIO_CONTEXT_COUNT], int handle)
{
    return (native_audio_address32)bank + (unsigned)handle * sizeof(*bank);
}

#endif
