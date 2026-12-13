/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_CONTROL_H
#define NATIVE_AUDIO_CONTROL_H
#include <stddef.h>
#ifdef NATIVE_AUDIO_CONTROL_USE_SDK_TYPES
#include "Audio.h"
typedef AUDIOSTATUS native_audio_status;
#else
typedef struct tagAUDIOSTATUS {
    short IsRunning,PlayStatus;
    long TotalTime,CurrentTime,BitRate,SamplingRate;
    short IsVBR,IsStereo;
} native_audio_status;
#endif
_Static_assert(sizeof(native_audio_status)==24,"native SDK AUDIOSTATUS24");
_Static_assert(offsetof(native_audio_status,CurrentTime)==8 && offsetof(native_audio_status,IsStereo)==22,"native status offsets");
short native_audio_GetStatus(int handle,native_audio_status *status);
short native_audio_CloseAll(void);
void native_audio_ReleaseScratchBuffers(void);
void native_audio_ForceHardwareIdle(void);
void native_audio_ShutdownStep(void);
void native_audio_SetHardwareMode(unsigned mode);
void native_audio_ControlDelay(unsigned raw_units);
/* Eight actual Close and eight Status producers take signed integer codec
 * handles and return full R4 words. Upper consumers ignore these words;
 * their call types must still match the real producers. Status suppliers
 * copy64 bytes into the historical68-byte scratch. The vector-table writer
 * and active worker lifetime remain separate recovery obligations. */
typedef union {unsigned words[17];unsigned char bytes[68];} native_codec_status68;
typedef int (*native_codec_status_proc)(int,void *);
typedef int (*native_codec_close_proc)(int);
typedef int (*native_audio_finish_proc)(int,int);
typedef struct {
    void *decoder;int codec;unsigned mode,state;long position;
    unsigned reserved20[4],owns_scratch,reserved40[2];
    native_audio_finish_proc finished;unsigned reserved52;long sampling_rate;unsigned reserved60;
} native_audio_record64;
_Static_assert(sizeof(native_audio_record64)==64 && offsetof(native_audio_record64,finished)==48 && offsetof(native_audio_record64,sampling_rate)==56,"native stream64 producer layout");
#endif
