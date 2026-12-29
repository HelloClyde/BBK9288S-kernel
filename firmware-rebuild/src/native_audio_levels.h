/* SPDX-License-Identifier: Apache-2.0
 * The ordinary volume setter divides by 101. The unmute, reset and
 * stream-start code instead divide by 100. At full volume that selects
 * the first equalizer word, immediately following the 64 volume words.
 * Preserve the raw halfword address calculation at this boundary. */
#ifndef NATIVE_AUDIO_LEVELS_H
#define NATIVE_AUDIO_LEVELS_H
#include "native_audio_rom.h"
enum {
    AUDIO_EQ_REGISTER=2, AUDIO_LEVEL_REGISTER=11, AUDIO_LEVEL_MUTED=0xfefe,
    AUDIO_LEVEL_STEPS=64, AUDIO_EQ_PRESETS=6,
    AUDIO_LEVEL_SET_DIVISOR=101, AUDIO_LEVEL_RESTORE_DIVISOR=100
};
_Static_assert(sizeof(((struct AudioMixer *)0)->volume)==2u*AUDIO_LEVEL_STEPS &&
               sizeof(((struct AudioMixer *)0)->equalizer)==2u*AUDIO_EQ_PRESETS &&
               BBK_ROM_AUDIO_MIXER_VOLUME+2u*AUDIO_LEVEL_STEPS==BBK_ROM_AUDIO_MIXER_EQUALIZER,
               "full-volume restore lookup");
static inline __attribute__((always_inline))
unsigned native_audio_level_word(unsigned base,unsigned index)
{
    return *(const volatile unsigned short *)(base+index*sizeof(unsigned short));
}
#endif
