/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_BLM_OPEN_H
#define NATIVE_AUDIO_BLM_OPEN_H
#include "native_audio_open_param.h"
#include "native_runtime.h"

typedef struct {
    unsigned char state[4],header[32],current[32],width,index;
    unsigned char reserved70[2];
    unsigned period,text_length,media_length,media_start,text_start,block,position;
} native_audio_blm;
_Static_assert(sizeof(native_audio_blm)==100 && offsetof(native_audio_blm,period)==72 &&
               offsetof(native_audio_blm,position)==96,"original container state100");
int native_audio_codec_OpenBLM(native_audio_open_param *);
unsigned native_audio_BLMBig32(unsigned);
int native_audio_MPEGFrameValid(const unsigned *);
void native_audio_BLMShift(native_audio_blm *);
unsigned native_audio_BLMHeader(struct u_FAT_FILE *,void *,native_audio_blm *);
void native_audio_BLMPosition(unsigned,native_audio_blm *);
void native_audio_BLMAdvance(native_audio_blm *);
void native_audio_BLMUpdate(void *,unsigned,native_audio_blm *);
unsigned native_audio_ReadContainerMeta(struct u_FAT_FILE *,void *,native_audio_blm *);
unsigned native_audio_ContainerTextLength(native_audio_blm *);
unsigned native_audio_ContainerMediaLength(native_audio_blm *);
unsigned native_audio_ReadContainerText(native_audio_blm *,struct u_FAT_FILE *,void *);
unsigned native_audio_ReadContainerBlock(native_audio_blm *,struct u_FAT_FILE *,void *,unsigned);
long native_audio_SeekContainer(native_audio_blm *,struct u_FAT_FILE *,long,int);
long native_fs_ftell(struct u_FAT_FILE *);
unsigned native_runtime_memset(unsigned,unsigned,unsigned);
#endif
