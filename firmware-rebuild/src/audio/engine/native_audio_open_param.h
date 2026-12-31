/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_OPEN_PARAM_H
#define NATIVE_AUDIO_OPEN_PARAM_H
#include "native_audio_control.h"

#ifdef NATIVE_AUDIO_CONTROL_USE_SDK_TYPES
typedef AUDIOOPENPARAM native_audio_open_param;
typedef LYRICTAG native_audio_lyric_tag;
#else
typedef struct tagLYRICTAG {
    long Time;
    const char *CurText,*AllText;
    long Offset,Length;
} native_audio_lyric_tag;
typedef struct tagAUDIOOPENPARAM {
    int Type,Mode;
    char *Filename;
    long SamplingRate;
    native_audio_finish_proc FinishedProc;
    int (*LyricProc)(const native_audio_lyric_tag *);
    long (*DataReqProc)(void *,long);
    int ErrCode;
} native_audio_open_param;
#endif

_Static_assert(sizeof(int)==4 && sizeof(unsigned)==4 && sizeof(long)==4 && sizeof(void*)==4,"C33 word ABI");
_Static_assert(sizeof(native_audio_open_param)==32 && offsetof(native_audio_open_param,Mode)==4 &&
               offsetof(native_audio_open_param,Filename)==8 && offsetof(native_audio_open_param,SamplingRate)==12 &&
               offsetof(native_audio_open_param,FinishedProc)==16 && offsetof(native_audio_open_param,LyricProc)==20 &&
               offsetof(native_audio_open_param,DataReqProc)==24 && offsetof(native_audio_open_param,ErrCode)==28,"real AUDIOOPENPARAM32");
#endif
