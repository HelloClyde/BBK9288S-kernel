/* SPDX-License-Identifier: Apache-2.0
 * Original double buffers: MP3 counts bytes, PCM counts signed 16-bit
 * samples. The reader and writer cursors are independently advanced.
 */
#include "native_audio_codec_contexts.h"
#include "native_audio_mp3_context.h"
#include "native_audio_adp_context.h"
#include "native_audio_wave_context.h"
enum {
    PCM_HEADER_STATE=offsetof(native_audio_pcm_context,cursor),
    MIX_HEADER_STATE=offsetof(native_audio_mix_context,cursor),
    PCM_AVAILABLE=offsetof(native_audio_pcm_context,available),
    PCM_BLOCK_BYTES=sizeof(((native_audio_pcm_context *)0)->samples[0]),
    WAVE_HEADER_AT=offsetof(native_audio_mix_context,header)
};
/* PCM counts samples and MP3 counts bytes. Their buffer shapes differ
 * but the two cursors and two selectors follow the pair of counts at the
 * same relative offsets. Check both layouts before sharing this path. */
#define BUFFER_DELTA(type,field) (offsetof(type,field)-offsetof(type,available))
enum {
    BUFFER_POSITION=BUFFER_DELTA(native_audio_pcm_context,position),
    BUFFER_READER=BUFFER_DELTA(native_audio_pcm_context,consumer),
    BUFFER_WRITER=BUFFER_DELTA(native_audio_pcm_context,producer),
    HEADER_OFFSET=offsetof(native_audio_header_cursor,offset)
};
_Static_assert(BUFFER_POSITION==BUFFER_DELTA(native_audio_mp3_context,position) &&
               BUFFER_READER==BUFFER_DELTA(native_audio_mp3_context,consumer) &&
               BUFFER_WRITER==BUFFER_DELTA(native_audio_mp3_context,producer) &&
               sizeof(((native_audio_mp3_context *)0)->available[0])==sizeof(native_audio_address32) &&
               sizeof(((native_audio_pcm_context *)0)->available[0])==sizeof(native_audio_address32),
               "PCM and MP3 double buffer word layout");
#undef BUFFER_DELTA
#include "native_audio_codec_buffers.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define INLINE static inline __attribute__((always_inline))
#define WORD(a) (*(volatile unsigned *)(a))
#define HALF(a) (*(volatile unsigned short *)(a))
#define ERROR WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)
#define WAITERS WORD(NATIVE_AUDIO_RAM_TASK_STATE_WAITERS)

INLINE void producer_wait(void)
{
    volatile unsigned flags;
    WAITERS++;
    (void)native_ros_set_flg(6,8);
    (void)native_ros_twai_flg(&flags,6,4,2,-1);
    (void)native_ros_clr_flg(6,~4u);
    WAITERS--;
}
INLINE int consumer_wait(void)
{
    volatile unsigned flags;
    WAITERS++;
    (void)native_ros_set_flg(6,4);
    (void)native_ros_twai_flg(&flags,6,9,2,-1);
    (void)native_ros_clr_flg(6,~9u);
    WAITERS--;
    return (flags&1u)!=0;
}

INLINE unsigned write_buffer(unsigned slot,unsigned data,unsigned left,unsigned pcm)
{
    unsigned count=pcm ? PCM_AVAILABLE : MP3_OFFSET(available);
    unsigned size=pcm ? PCM_BLOCK_BYTES : sizeof(((native_audio_mp3_context *)0)->bytes[0]);
    unsigned done=0;
    while (left) {
        unsigned context=WORD(slot);
        unsigned second=WORD(context+count+BUFFER_WRITER)!=0;
        if (second) context=WORD(slot);
        unsigned offset=count+second*sizeof(native_audio_address32);
        if (WORD(context+offset)) {
            producer_wait();
            continue;
        }
        unsigned base=(pcm ? offsetof(native_audio_pcm_context,samples) : MP3_OFFSET(bytes))+(second ? size : 0);
        WORD(context+offset+BUFFER_POSITION)=context+base;
        unsigned n=left<size ? left : size;
        if (pcm) (void)native_fs_dma_copy(WORD(slot)+base,data,n);
        else (void)native_runtime_memcpy(WORD(slot)+base,data,n);
        context=WORD(slot);
        WORD(context+offset)+=pcm ? n>>1 : n;
        data+=n;
        left-=n;
        done+=n;
        WORD(WORD(slot)+count+BUFFER_WRITER)=second^1u;
    }
    return done;
}
INLINE unsigned read_buffer(unsigned slot,unsigned output,unsigned left,unsigned pcm)
{
    unsigned count=pcm ? PCM_AVAILABLE : MP3_OFFSET(available);
    unsigned done=0;
    while (left) {
        unsigned context=WORD(slot);
        unsigned second=WORD(context+count+BUFFER_READER)!=0;
        if (second) context=WORD(slot);
        unsigned offset=count+second*sizeof(native_audio_address32);
        unsigned available=WORD(context+offset);
        if ((int)available<=0) {
            if (consumer_wait()) break;
            continue;
        }
        if (pcm) available<<=1;
        unsigned n=available<left ? available : left;
        unsigned source=WORD(WORD(slot)+offset+BUFFER_POSITION);
        if (pcm) (void)native_fs_dma_copy(output,source,n);
        else (void)native_runtime_memcpy(output,source,n);
        unsigned units=pcm ? (unsigned)((int)n/2) : n;
        WORD(WORD(slot)+offset+BUFFER_POSITION)+=pcm ? units<<1 : units;
        WORD(WORD(slot)+offset)-=units;
        output+=n;
        done+=n;
        left-=n;
        context=WORD(slot);
        if ((int)WORD(context+offset)<=0) {
            WORD(context+offset)=0;
            WORD(WORD(slot)+count+BUFFER_READER)=second^1u;
        }
    }
    return done;
}

AUDIO_FN(native_audio_codec_WriteMP3)
long native_audio_codec_WriteMP3(int index,const void *data,long bytes)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_mp3_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    return (long)write_buffer(slot,(unsigned)data,(unsigned)bytes,0);
}
AUDIO_FN(native_audio_codec_BufferedMP3)
long native_audio_codec_BufferedMP3(int index,void *out,long bytes)
{
    return (long)read_buffer(native_audio_context_slot(native_audio_ram_mp3_contexts,index),(unsigned)out,(unsigned)bytes,0);
}
AUDIO_FN(native_audio_codec_WritePCM)
long native_audio_codec_WritePCM(int index,const void *data,long bytes)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_pcm_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    return (long)write_buffer(slot,(unsigned)data,(unsigned)bytes,1);
}
INLINE int reset_wave(int index,unsigned slot,unsigned state)
{
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT) {ERROR=4;return 0;}
    unsigned context=WORD(slot);
    if (!context) {ERROR=4;return 0;}
    HALF(context+state)=1;
    WORD(WORD(slot)+state+HEADER_OFFSET)=0;
    return 1;
}
AUDIO_FN(native_audio_codec_SeekPCM)
int native_audio_codec_SeekPCM(int index,long time)
{
    (void)time;
    return reset_wave(index,native_audio_context_slot(native_audio_ram_pcm_contexts,index),PCM_HEADER_STATE);
}
AUDIO_FN(native_audio_codec_SeekMIX)
int native_audio_codec_SeekMIX(int index,long time)
{
    (void)time;
    return reset_wave(index,native_audio_context_slot(native_audio_ram_mix_contexts,index),MIX_HEADER_STATE);
}

/* Header emission uses the same cursor rules for PCM and MIX, with a
 * different transfer provider and distinct callback data following it. */
INLINE unsigned wave_prefix(unsigned slot,unsigned dest,unsigned size,unsigned pcm)
{
    unsigned state=pcm ? PCM_HEADER_STATE : MIX_HEADER_STATE;
    unsigned context=WORD(slot);
    if (!HALF(context+state)) return 0;
    unsigned at=WORD(context+state+HEADER_OFFSET);
    unsigned remaining=sizeof(native_audio_wave_header)-at;
    if (remaining<=size) {
        context=WORD(slot);
        at=WORD(context+state+HEADER_OFFSET);
    }
    unsigned n=remaining<size ? remaining : size;
    if (pcm) (void)native_fs_dma_copy(dest,context+WAVE_HEADER_AT+at,n);
    else (void)native_runtime_memcpy(dest,context+WAVE_HEADER_AT+at,n);
    WORD(WORD(slot)+state+HEADER_OFFSET)+=n;
    if (remaining<=size) HALF(WORD(slot)+state)=0;
    return n;
}

AUDIO_FN(native_audio_codec_ReadPCM)
long native_audio_codec_ReadPCM(int index,void *out,long bytes)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_pcm_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    unsigned prefix=wave_prefix(slot,(unsigned)out,(unsigned)bytes,1);
    return (long)(prefix+read_buffer(slot,(unsigned)out+prefix,(unsigned)bytes-prefix,1));
}
AUDIO_FN(native_audio_codec_ReadMIX)
long native_audio_codec_ReadMIX(int index,void *out,long bytes)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_mix_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    unsigned prefix=wave_prefix(slot,(unsigned)out,(unsigned)bytes,0);
    unsigned left=(unsigned)bytes-prefix;
    if (left) {
        native_audio_mix_request proc=((volatile native_audio_mix_context *)WORD(slot))->request;
        prefix+=(unsigned)proc((void *)((unsigned)out+prefix),(long)left);
    }
    return (long)prefix;
}

/* ADP is fixed at 128 halfwords per call and commits every 64 blocks. */
AUDIO_FN(native_audio_codec_BlockADP)
long native_audio_codec_BlockADP(int index,const void *data,long bytes)
{
    (void)bytes;
    unsigned slot=native_audio_context_slot(native_audio_ram_adp_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    unsigned context=WORD(slot);
    unsigned address=(unsigned)ADP_CONTEXT(context)->payload+ADP_CONTEXT(context)->used;
    unsigned input=(unsigned)data;
    for (unsigned i=0;i<ADP_BLOCK_BYTES;i+=4) WORD(address+i)=WORD(input+i);
    ADP_CONTEXT(WORD(slot))->used+=ADP_BLOCK_BYTES;
    context=WORD(slot);
    unsigned used=ADP_CONTEXT(context)->used;
    if (used!=sizeof(ADP_CONTEXT(context)->payload)) return ADP_BLOCK_BYTES;
    unsigned written=(unsigned)native_fs_fwrite((const void *)ADP_CONTEXT(context)->payload,1,used,ADP_CONTEXT(context)->file);
    ADP_CONTEXT(WORD(slot))->used=0;
    if (native_fs_flush_cache()) return 0;
    return written>=sizeof(ADP_CONTEXT(context)->payload) ? (long)written : 0;
}
