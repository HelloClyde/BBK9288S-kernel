/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_CODEC_BANK_H
#define NATIVE_AUDIO_CODEC_BANK_H
#include "native_audio_close_stop.h"
#include "native_audio_open_param.h"
#include "native_codec_close_status.h"
typedef int (*native_audio_factory_proc)(native_audio_open_param *);
typedef int (*native_audio_codec_seek_proc)(int,long);
typedef long (*native_audio_codec_read_proc)(int,void *,long);
/* Column 4 has the ADP 256-byte writer. For the otherwise unconsumed
 * column 5 all eight original bodies access no argument registers and
 * return zero. Expose only this established contract. */
typedef int (*native_audio_codec_operation5_proc)(void);
int native_audio_codec_InitMP3(void);
int native_audio_codec_SeekMP3(int index,long time);
long native_audio_codec_ReadMP3(int index,void *out,long bytes);
long native_audio_codec_BlockMP3(int index,const void *data,long bytes);
int native_audio_codec_Operation5MP3(void);
long native_audio_codec_WriteMP3(int index,const void *data,long bytes);
int native_audio_codec_InitASF(void);
int native_audio_codec_SeekASF(int index,long time);
long native_audio_codec_ReadASF(int index,void *out,long bytes);
long native_audio_codec_BlockASF(int index,const void *data,long bytes);
int native_audio_codec_Operation5ASF(void);
long native_audio_codec_WriteASF(int index,const void *data,long bytes);
int native_audio_codec_InitWAV(void);
int native_audio_codec_SeekWAV(int index,long time);
long native_audio_codec_ReadWAV(int index,void *out,long bytes);
long native_audio_codec_BlockWAV(int index,const void *data,long bytes);
int native_audio_codec_Operation5WAV(void);
long native_audio_codec_WriteWAV(int index,const void *data,long bytes);
int native_audio_codec_InitMID(void);
int native_audio_codec_SeekMID(int index,long time);
long native_audio_codec_ReadMID(int index,void *out,long bytes);
long native_audio_codec_BlockMID(int index,const void *data,long bytes);
int native_audio_codec_Operation5MID(void);
long native_audio_codec_WriteMID(int index,const void *data,long bytes);
int native_audio_codec_InitPCM(void);
int native_audio_codec_SeekPCM(int index,long time);
long native_audio_codec_ReadPCM(int index,void *out,long bytes);
long native_audio_codec_BlockPCM(int index,const void *data,long bytes);
int native_audio_codec_Operation5PCM(void);
long native_audio_codec_WritePCM(int index,const void *data,long bytes);
int native_audio_codec_InitADP(void);
int native_audio_codec_SeekADP(int index,long time);
long native_audio_codec_ReadADP(int index,void *out,long bytes);
long native_audio_codec_BlockADP(int index,const void *data,long bytes);
int native_audio_codec_Operation5ADP(void);
long native_audio_codec_WriteADP(int index,const void *data,long bytes);
int native_audio_codec_InitBLM(void);
int native_audio_codec_SeekBLM(int index,long time);
long native_audio_codec_ReadBLM(int index,void *out,long bytes);
long native_audio_codec_BlockBLM(int index,const void *data,long bytes);
int native_audio_codec_Operation5BLM(void);
long native_audio_codec_WriteBLM(int index,const void *data,long bytes);
int native_audio_codec_InitMIX(void);
int native_audio_codec_SeekMIX(int index,long time);
long native_audio_codec_ReadMIX(int index,void *out,long bytes);
long native_audio_codec_BlockMIX(int index,const void *data,long bytes);
int native_audio_codec_Operation5MIX(void);
long native_audio_codec_WriteMIX(int index,const void *data,long bytes);
int native_audio_codec_InitMixer(void);
#endif
