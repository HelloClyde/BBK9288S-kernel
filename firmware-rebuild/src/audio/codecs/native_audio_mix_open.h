/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_MIX_OPEN_H
#define NATIVE_AUDIO_MIX_OPEN_H
#include "native_audio_control.h"
#include "native_runtime.h"
#include "native_runtime_integer.h"
#include "native_audio_open_param.h"
typedef native_audio_open_param native_audio_mix_open_param;
int native_audio_codec_OpenMIX(native_audio_mix_open_param *);
#include "native_runtime_bytes.h"
_Static_assert(sizeof(native_audio_mix_open_param)==32 && offsetof(native_audio_mix_open_param,Mode)==4 && offsetof(native_audio_mix_open_param,SamplingRate)==12 && offsetof(native_audio_mix_open_param,DataReqProc)==24,"actual MIX parameter offsets");
_Static_assert(sizeof(int)==4 && sizeof(long)==4 && sizeof(void*)==4 && sizeof(((native_audio_mix_open_param*)0)->DataReqProc)==4,"C33 word/function-pointer ABI");
#endif
