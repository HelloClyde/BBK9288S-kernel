/* SPDX-License-Identifier: Apache-2.0
 * ADP records own the file and one pending block run. The first 60-byte
 * placeholder starts with FFIR. Close and detection of unfinished files
 * rewrite it as RIFF. */
#ifndef NATIVE_AUDIO_ADP_CONTEXT_H
#define NATIVE_AUDIO_ADP_CONTEXT_H
#include "native_audio_stream.h"
typedef struct {
    unsigned riff, riff_bytes, wave, fmt, fmt_bytes;
    unsigned short format, channels;
    unsigned sample_rate, average_bytes;
    unsigned short block_bytes, bits, extra_bytes, samples_per_block;
    unsigned fact, fact_bytes, sample_count, data, data_bytes;
} native_audio_adp_fields;
typedef union {
    unsigned char bytes[60];
    native_audio_adp_fields fields;
} native_audio_adp_header;
enum { ADP_BLOCK_BYTES=256, ADP_BLOCKS_PER_WRITE=64, ADP_SAMPLES_PER_BLOCK=505 };
/* The two fields correspond to the private FS offsets in native_fs_feof
 * and native_fs_ftell. The intermediate bytes are not consumed here. */
typedef struct {
    unsigned char before_length[32];
    unsigned length;
    unsigned char before_cursor[20];
    unsigned cursor;
} native_audio_record_file_prefix;
#define ADP_FILE_FIELD(file,member) (*(volatile unsigned *)((unsigned)(file)+offsetof(native_audio_record_file_prefix,member)))
_Static_assert(offsetof(native_audio_record_file_prefix,length)==32 &&
               offsetof(native_audio_record_file_prefix,cursor)==56,"recorded stream fields");
typedef struct {
    struct u_FAT_FILE *file;
    native_audio_media_info info;
    unsigned sample_rate, used;
    unsigned payload[ADP_BLOCKS_PER_WRITE][ADP_BLOCK_BYTES/sizeof(unsigned)];
} native_audio_adp_context;
_Static_assert(sizeof(native_audio_adp_header)==60 &&
               offsetof(native_audio_adp_fields,riff_bytes)==4 &&
               offsetof(native_audio_adp_fields,sample_rate)==24 &&
               offsetof(native_audio_adp_fields,average_bytes)==28 &&
               offsetof(native_audio_adp_fields,sample_count)==48 &&
               offsetof(native_audio_adp_fields,data_bytes)==56,"ADP header");
_Static_assert(sizeof(native_audio_adp_context)==16460 &&
               offsetof(native_audio_adp_context,info)==4 &&
               offsetof(native_audio_adp_context,sample_rate)==68 &&
               offsetof(native_audio_adp_context,used)==72 &&
               offsetof(native_audio_adp_context,payload)==76,"ADP recording buffer");
_Static_assert(sizeof(((native_audio_adp_context *)0)->payload)==16384 &&
               ADP_BLOCK_BYTES==256 && ADP_SAMPLES_PER_BLOCK==(ADP_BLOCK_BYTES-4)*2+1,
               "ADP recording repair parameters");
#define ADP_CONTEXT(p) ((volatile native_audio_adp_context *)(p))
#endif
