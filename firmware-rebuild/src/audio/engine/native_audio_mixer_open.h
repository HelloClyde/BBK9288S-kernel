/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_MIXER_OPEN_H
#define NATIVE_AUDIO_MIXER_OPEN_H
#include "native_audio_open_param.h"
#ifdef NATIVE_AUDIO_CONTROL_USE_SDK_TYPES
typedef MIXEROPENPARAM native_audio_mixer_open_param;
#else
typedef struct tagMIXEROPENPARAM {
    long dwSampleRate;
    int nChannels;
    long dwBufferSize,dwReserved;
} native_audio_mixer_open_param;
#endif
_Static_assert(sizeof(native_audio_mixer_open_param)==16 && offsetof(native_audio_mixer_open_param,dwBufferSize)==8,"MIXEROPENPARAM16");
short native_audio_MOpen(native_audio_mixer_open_param *);
unsigned native_audio_MixerZero(unsigned,unsigned);
long native_audio_MixerData(void *,long);
int native_audio_MixerFinished(int,int);
#endif
