/* SPDX-License-Identifier: Apache-2.0
 * WAV streams retain an editable header and the first payload position.
 * MID streams keep the original table of byte offsets for whole seconds. */
#ifndef NATIVE_AUDIO_FILE_CONTEXT_H
#define NATIVE_AUDIO_FILE_CONTEXT_H
#include "native_audio_stream.h"
typedef struct {
    struct u_FAT_FILE *file;
    native_audio_media_info info;
    unsigned short emit_header, reserved;
    unsigned position;
    unsigned char *header;
    unsigned header_bytes, header_offset;
    unsigned length_word, initial_riff_length, initial_data_length;
} native_audio_wav_context;
typedef struct {
    struct u_FAT_FILE *file;
    native_audio_media_info info;
    unsigned *second_offsets;
    unsigned position, emit_prefix;
} native_audio_mid_context;
_Static_assert(sizeof(native_audio_wav_context)==100 &&
               offsetof(native_audio_wav_context,info)==4 &&
               offsetof(native_audio_wav_context,emit_header)==68 &&
               offsetof(native_audio_wav_context,position)==72 &&
               offsetof(native_audio_wav_context,header)==76 &&
               offsetof(native_audio_wav_context,header_bytes)==80 &&
               offsetof(native_audio_wav_context,header_offset)==84 &&
               offsetof(native_audio_wav_context,length_word)==88 &&
               offsetof(native_audio_wav_context,initial_riff_length)==92 &&
               offsetof(native_audio_wav_context,initial_data_length)==96,"WAV file context");
_Static_assert(sizeof(native_audio_mid_context)==80 &&
               offsetof(native_audio_mid_context,info)==4 &&
               offsetof(native_audio_mid_context,second_offsets)==68 &&
               offsetof(native_audio_mid_context,position)==72 &&
               offsetof(native_audio_mid_context,emit_prefix)==76,"MID file context");
#define WAV_CONTEXT(p) ((volatile native_audio_wav_context *)(p))
#define MID_CONTEXT(p) ((volatile native_audio_mid_context *)(p))
#define MID_OFFSET(member) ((unsigned)offsetof(native_audio_mid_context,member))
#define WAV_OFFSET(member) ((unsigned)offsetof(native_audio_wav_context,member))
#endif
