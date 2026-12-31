/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_PLAY_H
#define NATIVE_AUDIO_PLAY_H
#include "native_audio_stream.h"
#ifdef NATIVE_AUDIO_CONTROL_USE_SDK_TYPES
typedef AUDIOPLAYPARAM native_audio_play_param;
#else
typedef struct tagAUDIOPLAYPARAM {long Start,End,Loop;} native_audio_play_param;
#endif
_Static_assert(sizeof(native_audio_play_param)==12 && offsetof(native_audio_play_param,Loop)==8,
               "Audio.h play fields");
unsigned native_audio_OffsetMP3(int index,long time);
unsigned native_audio_OffsetBLM(int index,long time);
short native_audio_Play(int handle,native_audio_play_param *parameters);
short native_audio_MSetChannel(int channel,native_audio_mix_source *source,int loop,int flags);
unsigned native_audio_AllocMixerNode(void);
void native_audio_ReleaseMixerNode(unsigned node);
#endif
