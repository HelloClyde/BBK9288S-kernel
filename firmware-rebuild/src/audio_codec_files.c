/* SPDX-License-Identifier: Apache-2.0
 * Stock file-backed seek/read pairs for all five playback codecs.
 * The absolute file cursor and the decoder-visible stream cursor are
 * different, especially while replaying the header after a seek.
 */
#include "native_audio_codec_contexts.h"
#include "native_audio_mp3_context.h"
#include "native_audio_file_context.h"
#include "native_audio_asf_context.h"
#include "native_audio_codec_files.h"
#include "native_audio_play.h"
#include "native_runtime_integer.h"
#include "native_runtime_soft.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define INLINE static inline __attribute__((always_inline))
#define WORD(a) (*(volatile unsigned *)(a))
#define HALF(a) (*(volatile unsigned short *)(a))
#define BYTE(a) (*(volatile unsigned char *)(a))
#define FILE_AT(c) ((struct u_FAT_FILE *)WORD(c))
#define BLMP(c) ((native_audio_blm *)((c)+68u))
#define ERROR WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)

INLINE sf_u64 unsigned_at(unsigned address)
{
    sf_u64 value=native_soft_int_to_double((int)WORD(address));
    if ((int)WORD(address)<0) value=native_soft_double_add(value,0x41f0000000000000ULL);
    return value;
}

AUDIO_FN(native_audio_codec_SeekMP3)
int native_audio_codec_SeekMP3(int index,long time)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_mp3_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    if (WORD(WORD(slot)+MP3_OFFSET(buffered))) return 1;
    unsigned duration=WORD(WORD(slot)+MP3_OFFSET(info.dwDuration));
    unsigned when=time<0 ? 0 : (unsigned)time;
    if (when>duration) when=duration;
    AUDIO_PROGRESS.milliseconds=when;
    unsigned start=native_audio_OffsetMP3(index,(long)when);
    unsigned offset=start,context=WORD(slot);
    unsigned reference=WORD(context+MP3_OFFSET(reference_header));
    (void)native_fs_fseek(FILE_AT(context),(long)start,0);
    for (;;) {
        unsigned frame;
        if (native_fs_fread(&frame,1,4,FILE_AT(WORD(slot)))!=4) {offset=start;break;}
        if (((frame^reference)&0x307fffu)==0) break;
        if ((int)(offset-start)>2048) {offset=start;break;}
        (void)native_fs_fseek(FILE_AT(WORD(slot)),-3,1);
        offset++;
    }
    AUDIO_PROGRESS.bytes_read=offset;
    WORD(WORD(slot)+MP3_OFFSET(byte_position))=offset;
    return 1;
}

AUDIO_FN(native_audio_codec_ReadMP3)
long native_audio_codec_ReadMP3(int index,void *out,long bytes)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_mp3_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    if (WORD(WORD(slot)+MP3_OFFSET(buffered))) return native_audio_codec_BufferedMP3(index,out,bytes);
    unsigned context=WORD(slot);
    unsigned offset=WORD(context+MP3_OFFSET(byte_position));
    unsigned n=(unsigned)native_fs_abs_read(out,offset,(unsigned)bytes,FILE_AT(context));
    WORD(WORD(slot)+MP3_OFFSET(byte_position))+=n;
    context=WORD(slot);
    unsigned distance=WORD(context+MP3_OFFSET(byte_position));
    distance-=WORD(context+MP3_OFFSET(info.dwFrameOffset));
    distance-=sizeof(((native_audio_mp3_context *)0)->bytes);
    sf_u64 elapsed=native_soft_int_to_double((int)distance);
    if ((int)distance<0) elapsed=native_soft_double_add(elapsed,0x41f0000000000000ULL);
    sf_u64 unit=native_soft_float_to_double(WORD(WORD(slot)+MP3_OFFSET(frame_ms_binary32)));
    sf_u64 scaled=native_soft_double_mul(elapsed,unit);
    scaled=native_soft_double_div(scaled,unsigned_at(context+MP3_OFFSET(info.dwFrameSize)));
    scaled=native_soft_double_mul(scaled,0x4072d00000000000ULL);
    scaled=native_soft_double_div(scaled,0x4072c00000000000ULL);
    AUDIO_PROGRESS.milliseconds=(unsigned)native_soft_double_to_int(scaled);
    AUDIO_PROGRESS.bytes_read=WORD(WORD(slot)+MP3_OFFSET(byte_position));
    return (long)n;
}

AUDIO_FN(native_audio_codec_SeekASF)
int native_audio_codec_SeekASF(int index,long time)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_asf_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    unsigned record=WORD(slot);
    ASF_CONTEXT(record)->position=0;
    unsigned value=(unsigned)time;
    if (value<ASF_CONTEXT(record)->info.dwFrameDuration) return 1;
    unsigned duration=ASF_CONTEXT(record)->info.dwDuration;
    if (value>duration) value=duration;
    unsigned context=WORD(slot),unit;
    if (ASF_CONTEXT(context)->info.bIsVBR && ASF_CONTEXT(context)->index_offsets) {
        unsigned i=native_runtime_signed_divide(value,ASF_CONTEXT(context)->index_interval_ms);
        unsigned last=ASF_CONTEXT(context)->index_count-1;
        if (i>last) i=last;
        value=WORD((unsigned)ASF_CONTEXT(WORD(slot))->index_offsets+(i<<2));
        value-=ASF_CONTEXT(record)->info.dwFrameOffset;
        unit=ASF_CONTEXT(record)->info.dwFrameSize;
    } else unit=ASF_CONTEXT(record)->info.dwFrameDuration;
    unsigned packet=native_runtime_signed_divide(value,unit);
    if ((packet&15u)==2 && (int)packet>0) packet--;
    unsigned target=packet*ASF_CONTEXT(record)->info.dwFrameSize;
    target+=ASF_CONTEXT(record)->info.dwFrameOffset;
    ASF_CONTEXT(WORD(slot))->seek_position=target;
    ASF_CONTEXT(WORD(slot))->emit_prefix=1;
    return 1;
}

INLINE unsigned asf_part(unsigned slot,unsigned context,void *out,unsigned size)
{
    unsigned offset=ASF_CONTEXT(context)->position;
    unsigned n=(unsigned)native_fs_abs_read(out,offset,size,ASF_CONTEXT(context)->file);
    ASF_CONTEXT(WORD(slot))->position+=n;
    return n;
}
AUDIO_FN(native_audio_codec_ReadASF)
long native_audio_codec_ReadASF(int index,void *out,long bytes)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_asf_contexts,index),size=(unsigned)bytes;
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    unsigned context=WORD(slot);
    if (!ASF_CONTEXT(context)->emit_prefix) return (long)asf_part(slot,context,out,size);
    context=WORD(slot);
    unsigned prefix=ASF_CONTEXT(context)->info.dwFrameSize<<1;
    prefix+=ASF_CONTEXT(context)->info.dwFrameOffset;
    unsigned offset=ASF_CONTEXT(context)->position;
    prefix-=offset;
    if (prefix>size) {
        unsigned n=(unsigned)native_fs_abs_read(out,offset,size,ASF_CONTEXT(context)->file);
        ASF_CONTEXT(WORD(slot))->position+=n;
        return (long)n;
    }
    unsigned n=asf_part(slot,WORD(slot),out,prefix);
    context=WORD(slot);
    ASF_CONTEXT(context)->position=ASF_CONTEXT(context)->seek_position;
    ASF_CONTEXT(WORD(slot))->emit_prefix=0;
    if (size!=prefix) n+=asf_part(slot,WORD(slot),(void *)((unsigned)out+n),size-prefix);
    return (long)n;
}

AUDIO_FN(native_audio_codec_SeekMID)
int native_audio_codec_SeekMID(int index,long time)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_mid_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    unsigned duration=WORD(WORD(slot)+MID_OFFSET(info.dwDuration));
    unsigned value=(unsigned)time;
    if (value>duration) value=duration;
    if ((int)value<0) value=0;
    unsigned second=native_runtime_map_divide(value,1000);
    (void)native_fs_fseek(FILE_AT(WORD(slot)),0,0);
    if (second) {
        unsigned context=WORD(slot);
        WORD(context+MID_OFFSET(position))=WORD(WORD(context+MID_OFFSET(second_offsets))+(second<<2)-4);
        WORD(WORD(slot)+MID_OFFSET(emit_prefix))=1;
    }
    return 1;
}
AUDIO_FN(native_audio_codec_ReadMID)
long native_audio_codec_ReadMID(int index,void *out,long bytes)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_mid_contexts,index),size=(unsigned)bytes;
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    unsigned context=WORD(slot);
    if (!WORD(context+MID_OFFSET(emit_prefix))) return (long)native_fs_fread(out,1,size,FILE_AT(context));
    unsigned at=(unsigned)native_fs_ftell(FILE_AT(WORD(slot)));
    context=WORD(slot);
    unsigned prefix=WORD(context+MID_OFFSET(info.dwFrameOffset))-at;
    if (prefix>size) return (long)native_fs_fread(out,1,size,FILE_AT(context));
    unsigned n=(unsigned)native_fs_fread(out,1,prefix,FILE_AT(WORD(slot)));
    context=WORD(slot);
    struct u_FAT_FILE *file=FILE_AT(context);
    (void)native_fs_fseek(file,(long)WORD(context+MID_OFFSET(position)),0);
    WORD(WORD(slot)+MID_OFFSET(emit_prefix))=0;
    if (prefix!=size) n+=(unsigned)native_fs_fread((void *)((unsigned)out+n),1,size-prefix,FILE_AT(WORD(slot)));
    return (long)n;
}

INLINE void wave_word(unsigned slot,unsigned offset,unsigned value)
{
    BYTE(WORD(WORD(slot)+WAV_OFFSET(header))+offset)=(unsigned char)value;
    BYTE(WORD(WORD(slot)+WAV_OFFSET(header))+offset+1)=(unsigned char)(value>>8);
    BYTE(WORD(WORD(slot)+WAV_OFFSET(header))+offset+2)=(unsigned char)(value>>16);
    BYTE(WORD(WORD(slot)+WAV_OFFSET(header))+offset+3)=(unsigned char)(value>>24);
}
AUDIO_FN(native_audio_codec_SeekWAV)
int native_audio_codec_SeekWAV(int index,long time)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_wav_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    unsigned info=WORD(slot);
    unsigned value=(unsigned)time,duration=WORD(info+WAV_OFFSET(info.dwDuration));
    if (value>duration) value=duration;
    unsigned unit=native_runtime_signed_divide(value,WORD(info+WAV_OFFSET(info.dwFrameDuration)));
    unsigned delta=unit*WORD(info+WAV_OFFSET(info.dwFrameSize));
    unsigned position=delta+WORD(info+WAV_OFFSET(info.dwFrameOffset));
    unsigned context=WORD(slot),length_offset=WORD(context+WAV_OFFSET(length_word));
    unsigned riff=WORD(context+WAV_OFFSET(initial_riff_length))-delta;
    unsigned data=WORD(context+WAV_OFFSET(initial_data_length))-delta;
    BYTE(WORD(context+WAV_OFFSET(header))+4)=(unsigned char)riff;
    BYTE(WORD(WORD(slot)+WAV_OFFSET(header))+5)=(unsigned char)(riff>>8);
    BYTE(WORD(WORD(slot)+WAV_OFFSET(header))+6)=(unsigned char)(riff>>16);
    BYTE(WORD(WORD(slot)+WAV_OFFSET(header))+7)=(unsigned char)(riff>>24);
    wave_word(slot,length_offset,data);
    WORD(WORD(slot)+WAV_OFFSET(header_offset))=0;
    WORD(WORD(slot)+WAV_OFFSET(position))=position;
    HALF(WORD(slot)+WAV_OFFSET(emit_header))=1;
    return 1;
}
AUDIO_FN(native_audio_codec_ReadWAV)
long native_audio_codec_ReadWAV(int index,void *out,long bytes)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_wav_contexts,index),size=(unsigned)bytes;
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    unsigned context=WORD(slot);
    if (!HALF(context+WAV_OFFSET(emit_header))) return (long)native_fs_fread(out,1,size,FILE_AT(context));
    context=WORD(slot);
    unsigned length=WORD(context+WAV_OFFSET(header_bytes));
    unsigned offset=WORD(context+WAV_OFFSET(header_offset));
    unsigned prefix=length-offset;
    if (prefix>size) {
        (void)native_runtime_memcpy((unsigned)out,WORD(context+WAV_OFFSET(header))+offset,size);
        WORD(WORD(slot)+WAV_OFFSET(header_offset))+=size;
        return (long)size;
    }
    context=WORD(slot);
    unsigned header=WORD(context+WAV_OFFSET(header));
    offset=WORD(context+WAV_OFFSET(header_offset));
    (void)native_runtime_memcpy((unsigned)out,header+offset,prefix);
    WORD(WORD(slot)+WAV_OFFSET(header_offset))+=prefix;
    HALF(WORD(slot)+WAV_OFFSET(emit_header))=0;
    context=WORD(slot);
    struct u_FAT_FILE *file=FILE_AT(context);
    (void)native_fs_fseek(file,(long)WORD(context+WAV_OFFSET(position)),0);
    HALF(WORD(slot)+WAV_OFFSET(emit_header))=0;
    unsigned left=size-prefix;
    if (left) prefix+=(unsigned)native_fs_fread((void *)((unsigned)out+prefix),1,left,FILE_AT(WORD(slot)));
    return (long)prefix;
}

AUDIO_FN(native_audio_TellContainer)
long native_audio_TellContainer(native_audio_blm *parser,struct u_FAT_FILE *file)
{
    unsigned pos=(unsigned)native_fs_ftell(file);
    return (long)(pos-((volatile native_audio_blm *)parser)->media_start);
}
AUDIO_FN(native_audio_codec_SeekBLM)
int native_audio_codec_SeekBLM(int index,long time)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_blm_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT || !WORD(slot)) {ERROR=4;return 0;}
    unsigned info=WORD(slot);
    unsigned value=time<0 ? 0 : (unsigned)time;
    unsigned end=WORD(info+8);
    if (value>end) value=end;
    sf_u64 elapsed=native_soft_int_to_double((int)value);
    sf_u64 scaled=native_soft_double_mul(elapsed,unsigned_at(info+28));
    sf_u64 unit=native_soft_float_to_double(WORD(WORD(slot)+168));
    sf_u64 relative=native_soft_double_div(scaled,unit);
    sf_u64 total=native_soft_double_add(relative,unsigned_at(info+36));
    unsigned start=(unsigned)native_soft_double_to_int(total),offset=start;
    unsigned reference=WORD(WORD(slot)+172);
    /* BLM probes from the current cursor, then applies the final seek.
     * In contrast the MP3 reader seeks before its probe. */
    for (;;) {
        unsigned frame,context=WORD(slot);
        if (native_audio_ReadContainerBlock(BLMP(context),FILE_AT(context),&frame,4)!=4) {
            offset=start;
            break;
        }
        if (((frame^reference)&0x307fffu)==0) break;
        if ((int)(offset-start)>2048) {offset=start;break;}
        context=WORD(slot);
        (void)native_audio_SeekContainer(BLMP(context),FILE_AT(context),-3,1);
        offset++;
    }
    AUDIO_PROGRESS.bytes_read=offset;
    unsigned context=WORD(slot);
    (void)native_audio_SeekContainer(BLMP(context),FILE_AT(context),(long)offset,0);
    return 1;
}
AUDIO_FN(native_audio_codec_ReadBLM)
long native_audio_codec_ReadBLM(int index,void *out,long bytes)
{
    unsigned slot=native_audio_context_slot(native_audio_ram_blm_contexts,index);
    if (index>=NATIVE_AUDIO_CONTEXT_COUNT) {ERROR=4;return 0;}
    unsigned context=WORD(slot);
    if (!context) {ERROR=4;return 0;}
    unsigned n=native_audio_ReadContainerBlock(BLMP(context),FILE_AT(context),out,(unsigned)bytes);
    context=WORD(slot);
    AUDIO_PROGRESS.bytes_read=(unsigned)native_audio_TellContainer(BLMP(context),FILE_AT(context));
    return (long)n;
}
