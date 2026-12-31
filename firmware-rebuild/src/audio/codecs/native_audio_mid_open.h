/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_MID_OPEN_H
#define NATIVE_AUDIO_MID_OPEN_H
#include "native_audio_open_param.h"
#include "native_runtime.h"
int native_audio_codec_OpenMID(native_audio_open_param *);
unsigned native_audio_MIDBig32(unsigned);
unsigned native_audio_MIDBig16(unsigned);
unsigned native_audio_MIDDelta(struct u_FAT_FILE *);
unsigned native_audio_MIDRead(struct u_FAT_FILE *);
int native_audio_MIDMeta(struct u_FAT_FILE *);
unsigned native_audio_MIDSysEx(struct u_FAT_FILE *);
long native_fs_ftell(struct u_FAT_FILE *);
#include "native_runtime_bytes.h"
#endif
