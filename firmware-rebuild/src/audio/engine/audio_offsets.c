/* SPDX-License-Identifier: Apache-2.0
 * Media-time to byte-offset conversions at 0208c000 and 0208f630.
 * Values passed to the original software arithmetic use raw binary32
 * and binary64 words. Preserve the legacy truncation and conversion order.
 */
#include "native_audio_codec_contexts.h"
#include "native_audio_mp3_context.h"
#include "native_audio_play.h"
#include "native_runtime_integer.h"
#include "native_runtime_soft.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(unsigned)(a))
#define BYTE(a) (*(volatile unsigned char *)(unsigned)(a))

static inline __attribute__((always_inline)) sf_u64 unsigned_double_at(unsigned address)
{
    sf_u64 value=native_soft_int_to_double((int)WORD(address));
    /* Reload the sign word after the signed conversion, as in the driver. */
    if ((int)WORD(address)<0) value=native_soft_double_add(value,0x41f0000000000000ULL);
    return value;
}

static inline __attribute__((always_inline))
unsigned linear_offset(unsigned info,unsigned slot,unsigned time,unsigned duration_field)
{
    sf_u64 elapsed=native_soft_int_to_double((int)time);
    sf_u64 frame_size=unsigned_double_at(info+24u);
    sf_u64 scaled=native_soft_double_mul(elapsed,frame_size);
    sf_u64 unit=native_soft_float_to_double(WORD(WORD(slot)+duration_field));
    sf_u64 relative=native_soft_double_div(scaled,unit);
    sf_u64 start=unsigned_double_at(info+32u);
    return (unsigned)native_soft_double_to_int(native_soft_double_add(relative,start));
}

AUDIO_FN(native_audio_OffsetBLM)
unsigned native_audio_OffsetBLM(int index,long time)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_blm_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {
        WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=4;
        return 0;
    }
    unsigned info=WORD(slot)+4u;
    unsigned position=time<0 ? 0 : (unsigned)time;
    unsigned duration=WORD(info+4u);
    if (position>duration) position=duration;
    return linear_offset(info,slot,position,0xa8);
}

AUDIO_FN(native_audio_OffsetMP3)
unsigned native_audio_OffsetMP3(int index,long time)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_mp3_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {
        WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=4;
        return 0;
    }
    if (WORD(WORD(slot)+MP3_OFFSET(buffered))) return 0;
    unsigned info=WORD(slot)+MP3_OFFSET(info);
    unsigned position=time<0 ? 0 : (unsigned)time;
    unsigned duration=WORD(info+MP3_INFO_OFFSET(dwDuration));
    if (position>duration) position=duration;
    if (!BYTE(info+MP3_INFO_OFFSET(bIsVBR))) return linear_offset(info,slot,position,MP3_OFFSET(frame_ms_binary32));

    /* Variable bit rate. Prefer the 100-element byte map, else interpolate
     * between entries of a separate table of cumulative byte counts. */
    unsigned map=WORD(WORD(slot)+MP3_OFFSET(xing_map));
    if (map) {
        unsigned cell=native_runtime_signed_divide(position*99u,WORD(info+MP3_INFO_OFFSET(dwDuration)));
        unsigned weight=BYTE(map+cell);
        return (weight*WORD(info))>>8;
    }
    sf_u32 elapsed=native_soft_int_to_float((int)position);
    unsigned context=WORD(slot);
    sf_u32 frames=native_soft_float_div(elapsed,WORD(context+MP3_OFFSET(frame_ms_binary32)));
    sf_u32 interval=native_soft_int_to_float((int)WORD(context+MP3_OFFSET(vbri_interval)));
    sf_u32 coordinate=native_soft_float_div(frames,interval);
    int integer=native_soft_float_to_int(coordinate);
    sf_u32 fraction=native_soft_float_sub(coordinate,native_soft_int_to_float(integer));
    unsigned base=0,cell=(unsigned)integer;
    if (integer!=0) {
        int entries=(int)WORD(context+MP3_OFFSET(vbri_count));
        cell=(unsigned)(integer>entries ? entries : integer)-1u;
        unsigned table=WORD(WORD(slot)+MP3_OFFSET(vbri_cumulative));
        base=WORD(table+(cell<<2));
        base+=WORD(info+MP3_INFO_OFFSET(dwFrameOffset));
    }
    context=WORD(slot);
    if ((int)cell>=(int)(WORD(context+MP3_OFFSET(vbri_count))-1u)) return base;
    sf_u32 left=native_soft_int_to_float((int)base);
    unsigned cursor=WORD(context+MP3_OFFSET(vbri_cumulative))+(cell<<2);
    unsigned span=WORD(cursor+4u);
    span-=WORD(cursor);
    sf_u32 delta;
    if ((int)span>=0) delta=native_soft_int_to_float((int)span);
    else {
        sf_u32 half=native_soft_int_to_float((int)((span>>1)|(span&1u)));
        delta=native_soft_float_add(half,half);
    }
    sf_u32 offset=native_soft_float_mul(delta,fraction);
    return (unsigned)native_soft_float_to_int(native_soft_float_add(left,offset));
}
