/* SPDX-License-Identifier: Apache-2.0
 * ADP records own the file and one pending block run. The first 60-byte
 * placeholder starts with FFIR. Close and detection of unfinished files
 * rewrite it as RIFF. */
#ifndef NATIVE_AUDIO_ADP_CONTEXT_H
#define NATIVE_AUDIO_ADP_CONTEXT_H
#include "native_audio_stream.h"
typedef struct {
    unsigned char riff[4];
    unsigned riff_bytes;
    unsigned char wave[4], fmt[4];
    unsigned fmt_bytes;
    unsigned short format, channels;
    unsigned sample_rate, average_bytes;
    unsigned short block_bytes, bits, extra_bytes, samples_per_block;
    unsigned char fact[4];
    unsigned fact_bytes, sample_count;
    unsigned char data[4];
    unsigned data_bytes;
} native_audio_adp_fields;
typedef union {
    unsigned char bytes[60];
    native_audio_adp_fields fields;
} native_audio_adp_header;
enum {
    ADP_BLOCK_BYTES=256, ADP_BLOCKS_PER_WRITE=64, ADP_SAMPLES_PER_BLOCK=505,
    ADP_FORMAT_IMA=17, ADP_CHANNELS=1, ADP_SAMPLE_BITS=4, ADP_AVERAGE_BYTES=4055,
    ADP_FINAL_RIFF=0x46464952u, ADP_PENDING_FFIR=0x52494646u
};
enum native_adp_stage {
    ADP_COMPLETE, ADP_RECORDING
};
_Static_assert(sizeof(native_audio_adp_fields)==60 &&
               offsetof(native_audio_adp_fields,riff)==0 &&
               offsetof(native_audio_adp_fields,wave)==8 &&
               offsetof(native_audio_adp_fields,fmt)==12 &&
               offsetof(native_audio_adp_fields,fmt_bytes)==16 &&
               offsetof(native_audio_adp_fields,format)==20 &&
               offsetof(native_audio_adp_fields,channels)==22 &&
               offsetof(native_audio_adp_fields,block_bytes)==32 &&
               offsetof(native_audio_adp_fields,bits)==34 &&
               offsetof(native_audio_adp_fields,extra_bytes)==36 &&
               offsetof(native_audio_adp_fields,samples_per_block)==38 &&
               offsetof(native_audio_adp_fields,fact)==40 &&
               offsetof(native_audio_adp_fields,fact_bytes)==44 &&
               offsetof(native_audio_adp_fields,data)==52, "ADP chunk layout");

static inline __attribute__((always_inline))
void native_adp_tag(unsigned char to[4],const char tag[5])
{
    to[0]=tag[0]; to[1]=tag[1]; to[2]=tag[2]; to[3]=tag[3];
}

/* The ROM initializes only the populated lanes of the cleared fields.
 * Preserve each store width and the low-byte-first C33 file format. */
_Static_assert(__BYTE_ORDER__==__ORDER_LITTLE_ENDIAN__, "ADP header byte order");
static inline __attribute__((always_inline))
void native_adp_field_byte(void *field,unsigned lane,unsigned value)
{
    ((unsigned char *)field)[lane]=(unsigned char)(value>>(8u*lane));
}

/* The caller has already cleared the header. The recorder marks unfinished
 * files FFIR. Closing a recording emits RIFF with the final sample count. */
static inline __attribute__((always_inline))
void native_adp_header_tags(native_audio_adp_fields *h,enum native_adp_stage phase)
{
    native_adp_tag(h->riff,phase==ADP_RECORDING ? "FFIR" : "RIFF");
    native_adp_tag(h->wave,"WAVE");
    native_adp_tag(h->fmt,"fmt ");
    native_adp_field_byte(&h->fmt_bytes,0,offsetof(native_audio_adp_fields,fact)-offsetof(native_audio_adp_fields,format));
    native_adp_field_byte(&h->format,0,ADP_FORMAT_IMA);
    native_adp_field_byte(&h->channels,0,ADP_CHANNELS);
    native_adp_field_byte(&h->block_bytes,1,ADP_BLOCK_BYTES);
    native_adp_field_byte(&h->bits,0,ADP_SAMPLE_BITS);
    native_adp_field_byte(&h->extra_bytes,0,sizeof(h->samples_per_block));
    native_adp_field_byte(&h->samples_per_block,0,ADP_SAMPLES_PER_BLOCK);
    native_adp_field_byte(&h->samples_per_block,1,ADP_SAMPLES_PER_BLOCK);
    native_adp_tag(h->fact,"fact");
    native_adp_field_byte(&h->fact_bytes,0,sizeof(h->sample_count));
    native_adp_tag(h->data,"data");
}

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
