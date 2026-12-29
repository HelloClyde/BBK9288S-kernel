/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_CLOSE_STOP_H
#define NATIVE_AUDIO_CLOSE_STOP_H
#include "native_audio_control.h"

short native_audio_Stop(int handle);
short native_audio_Close(int handle);

/* The AudioWrite consumer at 02088932 forwards the signed index,
 * input buffer and byte count to this same table. */
typedef long (*native_audio_codec_write_proc)(int,const void *,long);
_Static_assert(sizeof(short)==2 && sizeof(int)==4 && sizeof(void*)==4,"C33 ABI");
_Static_assert(offsetof(native_audio_record64,codec)==4 &&
               offsetof(native_audio_record64,mode)==8 &&
               offsetof(native_audio_record64,state)==12 &&
               offsetof(native_audio_record64,owns_scratch)==36,"real audio record fields");
#endif
