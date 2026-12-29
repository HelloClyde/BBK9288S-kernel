/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_OPEN_H
#define NATIVE_AUDIO_OPEN_H
#include "native_ros_flag_calls.h"
#include "native_audio_open_param.h"
#include "native_audio_open_suppliers.h"
#include "native_audio_startup.h"
#include "native_audio_lyric_load.h"
#include "native_audio_lyric_cursor.h"
#include "native_audio_pcm_open.h"
#include "native_audio_wav_open.h"
#include "native_audio_adp_open.h"
#include "native_audio_mix_open.h"
#include "native_audio_mid_open.h"
#include "native_audio_asf_open.h"
#include "native_audio_mp3_open.h"
#include "native_audio_blm_open.h"
#include "native_gui_power_guard.h"
int native_audio_Open(native_audio_open_param *);

_Static_assert(sizeof(native_codec_close_proc)==4 && sizeof(native_codec_status_proc)==4 && sizeof(native_audio_finish_proc)==4,"flat function pointer words");
_Static_assert(sizeof(native_codec_status68)==68 && offsetof(native_audio_record64,playback[STREAM_START_TIME])==20 &&
               offsetof(native_audio_record64,owns_scratch)==36 && offsetof(native_audio_record64,lyric[STREAM_LYRIC_TIME])==40 &&
               offsetof(native_audio_record64,lyric_callback_word)==52 && offsetof(native_audio_record64,bit_rate)==56,"original private output and record offsets");
_Static_assert(__builtin_types_compatible_p(native_audio_lyric_proc,
               __typeof__(((native_audio_open_param *)0)->LyricProc)),"lyric callback ABI");
#endif
