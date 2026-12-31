/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_MP3_OPEN_H
#define NATIVE_AUDIO_MP3_OPEN_H
#include "native_audio_open_param.h"
int native_audio_codec_OpenMP3(native_audio_open_param *);
unsigned native_audio_MP3SwapWord(unsigned *);
unsigned native_audio_MP3Big16(unsigned);
unsigned native_audio_MP3FrameBytes(const unsigned *);
#endif
