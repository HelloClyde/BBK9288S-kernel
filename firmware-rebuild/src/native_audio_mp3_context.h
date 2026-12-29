/* SPDX-License-Identifier: Apache-2.0
 * The file reader and caller-fed MP3 reader share one allocation.
 * The optional timing maps and file belong to the file reader only. */
#ifndef NATIVE_AUDIO_MP3_CONTEXT_H
#define NATIVE_AUDIO_MP3_CONTEXT_H
#include "native_audio_stream.h"
typedef struct {
    struct u_FAT_FILE *file;
    native_audio_media_info info;
    unsigned char *xing_map;
    unsigned byte_position;
    unsigned *vbri_cumulative;
    unsigned vbri_count, vbri_interval, buffered;
    unsigned char bytes[2][1024];
    unsigned available[2];
    unsigned char *position[2];
    unsigned consumer, producer;
    unsigned frame_ms_binary32, reference_header;
} native_audio_mp3_context;
#define MP3_OFFSET(member) ((unsigned)offsetof(native_audio_mp3_context,member))
#define MP3_INFO_OFFSET(member) ((unsigned)offsetof(native_audio_media_info,member))
_Static_assert(sizeof(native_audio_mp3_context)==2172 &&
               MP3_OFFSET(info)==4 && MP3_OFFSET(xing_map)==68 &&
               MP3_OFFSET(byte_position)==72 && MP3_OFFSET(vbri_cumulative)==76 &&
               MP3_OFFSET(vbri_count)==80 && MP3_OFFSET(vbri_interval)==84 &&
               MP3_OFFSET(buffered)==88 && MP3_OFFSET(bytes)==92,"MP3 context");
_Static_assert(MP3_OFFSET(available)==2140 && MP3_OFFSET(position)==2148 &&
               MP3_OFFSET(consumer)==2156 && MP3_OFFSET(producer)==2160 &&
               MP3_OFFSET(frame_ms_binary32)==2164 &&
               MP3_OFFSET(reference_header)==2168,"MP3 input cursors");
#endif
