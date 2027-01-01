/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_WORKER_IO_H
#define NATIVE_AUDIO_WORKER_IO_H
#include "native_audio_startup.h"
#include "native_audio_lyric_cursor.h"
#include "native_audio_volume.h"
#include "native_runtime_integer.h"
unsigned char native_settings_SecondaryVolumePercent(void);
unsigned char native_settings_GetPrimaryVolume(void);
unsigned native_audio_SecondaryVolume(void);
unsigned native_audio_PrimaryVolume(void);
const native_audio_lyric_tag *native_audio_NextLyric(void);
int native_audio_InitDriver(void);
void native_audio_InitPins(void);
void native_audio_ClearRegisterQueue(void);
int native_audio_EnableStream(void);
void native_audio_DisableStream(void);
void native_audio_SetInputRate(unsigned);
unsigned native_audio_ReadRegister(unsigned);
unsigned native_audio_ReadSample(unsigned);
int native_audio_DequeueRegister(unsigned *,unsigned *);
void native_audio_DrainRegisterQueue(void);
#endif
