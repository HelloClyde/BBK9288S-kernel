/* SPDX-License-Identifier: Apache-2.0
 * Complete ordinary C bodies for the eight private codec Close and Status
 * producers. Addresses below designate mutable DATA, never original code.
 * The contexts remain partially recovered, so actual field loads retain
 * their byte offsets and volatile reloads across external calls.
 */
#include "native_audio_ram.h"
#include "native_audio_mp3_context.h"
#include "native_audio_file_context.h"
#include "native_audio_adp_context.h"
#include "native_codec_close_status.h"
#include "native_fs_dma_copy.h"
#define CODEC_FN(n) __attribute__((used,noinline,section(".c_" #n)))

long native_fs_ftell(struct u_FAT_FILE *);
#include "native_runtime_bytes.h"

static unsigned volatile *codec_slot(unsigned table,int handle)
{ return (unsigned volatile *)(table+((unsigned)handle<<2)); }
static unsigned codec_word(unsigned context,unsigned offset)
{ return *(unsigned volatile *)(context+offset); }
static int codec_invalid(void)
{ *(unsigned volatile *)((int)NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=4;return 0; }
static __attribute__((always_inline)) inline void codec_close_file(unsigned context)
{ native_fs_fclose((struct u_FAT_FILE *)codec_word(context,0)); }

/* 0208bf62..0208c000: external-source state at +58 controls ownership
 * of the two optional allocations and the file. Reload after each free. */
CODEC_FN(native_codec_CloseMP3) int native_codec_CloseMP3(int handle)
{
    unsigned volatile *slot;
    unsigned buffer,context;
    if(handle>9)return codec_invalid();
    slot=codec_slot(((int)NATIVE_AUDIO_RAM_MP3_CONTEXTS_BASE),handle);
    if(!*slot)return codec_invalid();
    context=*slot;
    if(!codec_word(context,MP3_OFFSET(buffered))){
        buffer=codec_word(context,MP3_OFFSET(xing_map));
        if(buffer)native_runtime_free(buffer);
        buffer=codec_word(*slot,MP3_OFFSET(vbri_cumulative));
        if(buffer)native_runtime_free(buffer);
        codec_close_file(*slot);
    }
    native_runtime_free(*slot);
    *slot=0;
    return 1;
}

/* 0208d360..0208d3ca */
CODEC_FN(native_codec_CloseASF) int native_codec_CloseASF(int handle)
{
    unsigned volatile *slot;
    unsigned buffer;
    if(handle>9)return codec_invalid();
    slot=codec_slot(((int)NATIVE_AUDIO_RAM_ASF_CONTEXTS_BASE),handle);
    if(!*slot)return codec_invalid();
    buffer=codec_word(*slot,0x4c);
    if(buffer)native_runtime_free(buffer);
    codec_close_file(*slot);
    native_runtime_free(*slot);
    *slot=0;
    return 1;
}

/* 0208e280..0208e2ce */
CODEC_FN(native_codec_CloseMID) int native_codec_CloseMID(int handle)
{
    unsigned volatile *slot;
    unsigned context;
    if(handle>9)return codec_invalid();
    slot=codec_slot(((int)NATIVE_AUDIO_RAM_MID_CONTEXTS_BASE),handle);
    context=*slot;
    if(!context)return codec_invalid();
    codec_close_file(context);
    native_runtime_free((unsigned)MID_CONTEXT(*slot)->second_offsets);
    native_runtime_free(*slot);
    *slot=0;
    return 1;
}

/* 0208eaf0..0208eb3e */
CODEC_FN(native_codec_CloseWAV) int native_codec_CloseWAV(int handle)
{
    unsigned volatile *slot;
    unsigned context;
    if(handle>9)return codec_invalid();
    slot=codec_slot(((int)NATIVE_AUDIO_RAM_WAV_CONTEXTS_BASE),handle);
    context=*slot;
    if(!context)return codec_invalid();
    codec_close_file(context);
    native_runtime_free((unsigned)WAV_CONTEXT(*slot)->header);
    native_runtime_free(*slot);
    *slot=0;
    return 1;
}

/* 0208c9c6..0208c9fe */
CODEC_FN(native_codec_ClosePCM) int native_codec_ClosePCM(int handle)
{
    unsigned volatile *slot;
    unsigned context;
    if(handle>9)return codec_invalid();
    slot=codec_slot(((int)NATIVE_AUDIO_RAM_PCM_CONTEXTS_BASE),handle);
    context=*slot;
    if(!context)return codec_invalid();
    native_runtime_free(context);
    *slot=0;
    return 1;
}

/* 0208f006..0208f188. Preserve the original finalization writes even for
 * a stream whose pending payload count at +48 is zero. No extra flush,
 * seek-back, I/O-result check or error sentinel is invented here. */
CODEC_FN(native_codec_CloseADP) int native_codec_CloseADP(int handle)
{
    unsigned volatile *slot;
    unsigned context,count,file,end,data_bytes,rounded,blocks;
    native_audio_adp_header header;
    if(handle>9)return codec_invalid();
    slot=codec_slot(((int)NATIVE_AUDIO_RAM_ADP_CONTEXTS_BASE),handle);
    if(!*slot)return codec_invalid();
    context=*slot;
    count=ADP_CONTEXT(context)->used;
    if(count)native_fs_fwrite((void *)ADP_CONTEXT(context)->payload,1,count,
                            ADP_CONTEXT(context)->file);
    file=(unsigned)ADP_CONTEXT(*slot)->file;
    ADP_FILE_FIELD(file,length)=ADP_FILE_FIELD(file,cursor);
    end=(unsigned)native_fs_ftell(ADP_CONTEXT(*slot)->file);
    data_bytes=end-sizeof(header);
    native_fs_fseek(ADP_CONTEXT(*slot)->file,0,0);
    native_runtime_memset((unsigned)&header,0,sizeof(header));
    header.bytes[0]='R';header.bytes[1]='I';header.bytes[2]='F';header.bytes[3]='F';
    header.bytes[8]='W';header.bytes[9]='A';header.bytes[10]='V';header.bytes[11]='E';
    header.bytes[12]='f';header.bytes[13]='m';header.bytes[14]='t';header.bytes[15]=' ';
    header.bytes[16]=20;header.bytes[20]=17;header.bytes[22]=1;header.bytes[33]=1;
    header.bytes[34]=4;header.bytes[36]=2;header.bytes[38]=249;header.bytes[39]=1;
    header.bytes[40]='f';header.bytes[41]='a';header.bytes[42]='c';header.bytes[43]='t';
    header.bytes[44]=4;header.bytes[52]='d';header.bytes[53]='a';header.bytes[54]='t';header.bytes[55]='a';
    header.fields.riff_bytes=end-8u;
    header.fields.sample_rate=ADP_CONTEXT(*slot)->sample_rate;
    header.fields.average_bytes=4055;
    rounded=(int)data_bytes>=0?data_bytes:end+195u;
    blocks=(unsigned)((int)rounded>>8);
    header.fields.sample_count=((blocks<<6)-blocks)*8u+blocks;
    header.fields.data_bytes=data_bytes;
    native_fs_fwrite(&header,1,sizeof(header),ADP_CONTEXT(*slot)->file);
    codec_close_file(*slot);
    native_runtime_free(*slot);
    *slot=0;
    return 1;
}

/* 0208f5ee..0208f630 */
CODEC_FN(native_codec_CloseBLM) int native_codec_CloseBLM(int handle)
{
    unsigned volatile *slot;
    unsigned context;
    if(handle>9)return codec_invalid();
    slot=codec_slot(((int)NATIVE_AUDIO_RAM_BLM_CONTEXTS_BASE),handle);
    context=*slot;
    if(!context)return codec_invalid();
    codec_close_file(context);
    native_runtime_free(*slot);
    *slot=0;
    return 1;
}

/* 0209000a..02090042 */
CODEC_FN(native_codec_CloseMIX) int native_codec_CloseMIX(int handle)
{
    unsigned volatile *slot;
    unsigned context;
    if(handle>9)return codec_invalid();
    slot=codec_slot(((int)NATIVE_AUDIO_RAM_MIX_CONTEXTS_BASE),handle);
    context=*slot;
    if(!context)return codec_invalid();
    native_runtime_free(context);
    *slot=0;
    return 1;
}

/* All eight original producers write exactly 64 bytes, even though the
 * upper AudioGetStatus caller owns 68 scratch bytes. The final four bytes
 * are not initialized here. PCM alone calls the actual DMA-copy provider. */
static __attribute__((always_inline)) inline int codec_status(int handle,void *out,unsigned table,unsigned offset,int dma)
{
    unsigned context;
    if(handle>9)return codec_invalid();
    context=*codec_slot(table,handle);
    if(!context)return codec_invalid();
    if(dma)native_fs_dma_copy((unsigned)out,context+offset,64);
    else native_runtime_memcpy((unsigned)out,context+offset,64);
    return 1;
}
CODEC_FN(native_codec_StatusMP3) int native_codec_StatusMP3(int h,void *out) /* 0208c7f0..0208c828 */
{ return codec_status(h,out,((int)NATIVE_AUDIO_RAM_MP3_CONTEXTS_BASE),4,0); }
CODEC_FN(native_codec_StatusASF) int native_codec_StatusASF(int h,void *out) /* 0208d5de..0208d616 */
{ return codec_status(h,out,((int)NATIVE_AUDIO_RAM_ASF_CONTEXTS_BASE),4,0); }
CODEC_FN(native_codec_StatusMID) int native_codec_StatusMID(int h,void *out) /* 0208e450..0208e488 */
{ return codec_status(h,out,((int)NATIVE_AUDIO_RAM_MID_CONTEXTS_BASE),4,0); }
CODEC_FN(native_codec_StatusWAV) int native_codec_StatusWAV(int h,void *out) /* 0208ed68..0208eda0 */
{ return codec_status(h,out,((int)NATIVE_AUDIO_RAM_WAV_CONTEXTS_BASE),4,0); }
CODEC_FN(native_codec_StatusPCM) int native_codec_StatusPCM(int h,void *out) /* 0208ce52..0208ce88 */
{ return codec_status(h,out,((int)NATIVE_AUDIO_RAM_PCM_CONTEXTS_BASE),0,1); }
CODEC_FN(native_codec_StatusADP) int native_codec_StatusADP(int h,void *out) /* 0208f248..0208f280 */
{ return codec_status(h,out,((int)NATIVE_AUDIO_RAM_ADP_CONTEXTS_BASE),4,0); }
CODEC_FN(native_codec_StatusBLM) int native_codec_StatusBLM(int h,void *out) /* 0208f940..0208f978 */
{ return codec_status(h,out,((int)NATIVE_AUDIO_RAM_BLM_CONTEXTS_BASE),4,0); }
CODEC_FN(native_codec_StatusMIX) int native_codec_StatusMIX(int h,void *out) /* 0209016c..020901a2 */
{ return codec_status(h,out,((int)NATIVE_AUDIO_RAM_MIX_CONTEXTS_BASE),0,0); }
