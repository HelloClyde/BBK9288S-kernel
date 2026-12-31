/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_LYRIC_H
#define NATIVE_AUDIO_LYRIC_H
#include "native_audio_open_param.h"
_Static_assert(sizeof(native_audio_lyric_tag)==20 && offsetof(native_audio_lyric_tag,CurText)==4 &&
               offsetof(native_audio_lyric_tag,Length)==16,"native LYRICTAG offsets");
const native_audio_lyric_tag *native_audio_GetLyric(unsigned long *tag_count);
const native_audio_lyric_tag *native_audio_QueryLyric(unsigned long *tag_count);
#endif
