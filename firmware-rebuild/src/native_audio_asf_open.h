/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_ASF_OPEN_H
#define NATIVE_AUDIO_ASF_OPEN_H
#include "native_audio_open_param.h"
#include "native_runtime.h"
typedef struct {
    unsigned length,duration,bitrate,rate;
    unsigned char bits,channels,vbr,encrypted;
    unsigned other[11];
} native_audio_asf_info;
_Static_assert(sizeof(native_audio_asf_info)==64 && offsetof(native_audio_asf_info,bits)==16,"ASF stream64");
#include "native_runtime_bytes.h"
int native_audio_ASFGuid(struct u_FAT_FILE *);
int native_audio_ASFSkip(struct u_FAT_FILE *);
int native_audio_ASFStream(struct u_FAT_FILE *,native_audio_asf_info *);
int native_audio_ASFVariableRate(struct u_FAT_FILE *);
int native_audio_ASFPacketDuration(struct u_FAT_FILE *);
int native_audio_ASFIndex(struct u_FAT_FILE *,unsigned *,unsigned *,unsigned);
int native_audio_ASFSimpleIndex(struct u_FAT_FILE *,unsigned *,unsigned *,unsigned,unsigned);
int native_audio_ASFCodecs(struct u_FAT_FILE *);
int native_audio_codec_OpenASF(native_audio_open_param *);
long native_fs_ftell(struct u_FAT_FILE *);
#endif
