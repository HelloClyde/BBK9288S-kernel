/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_CODEC_BUFFERS_H
#define NATIVE_AUDIO_CODEC_BUFFERS_H
#include "native_ros_flag_calls.h"
#include "native_audio_codec_bank.h"
#include "native_fs_dma_copy.h"
long native_audio_codec_BufferedMP3(int,void *,long);
int native_fs_flush_cache(void);
#endif
