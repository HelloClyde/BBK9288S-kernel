/* SPDX-License-Identifier: Apache-2.0
 * Format-0 MIDI loader 0208dd90 and file helpers 0208e488..0208e636.
 * This is the original two-pass, single-track policy. The in-memory
 * parser cursor, division, tempo and seek table are firmware data.
 */
#include "native_audio_codec_contexts.h"
#include "native_audio_file_context.h"
#include "native_audio_mid_open.h"
#include "native_runtime_integer.h"
#include "native_runtime_soft.h"
#define AUDIO_FN(name) __attribute__((used,noinline,section(".c_" #name)))
#define WORD(a) (*(volatile unsigned *)(a))
#define HALF(a) (*(volatile unsigned short *)(a))
#define BYTE(a) (*(volatile unsigned char *)(a))
#define ERROR_CODE WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)
#define SLOTS native_audio_ram_mid_contexts
#define DIVISION HALF(NATIVE_AUDIO_RAM_MIDI_DIVISION)
#define TEMPO WORD(NATIVE_AUDIO_RAM_MIDI_TEMPO)
#define TRACK WORD(NATIVE_AUDIO_RAM_MIDI_TRACK)
#define CURSOR WORD(NATIVE_AUDIO_RAM_MIDI_CURSOR)
#define LENGTH WORD(NATIVE_AUDIO_RAM_MIDI_LENGTH)

AUDIO_FN(native_audio_MIDBig32)
unsigned native_audio_MIDBig32(unsigned value)
{
    /* Materialize each octet. The pinned C33 backend otherwise combines
     * the expression into an unsupported register rotate by 24. */
    volatile unsigned a=value<<24;
    volatile unsigned b=(value&0xff00u)<<8;
    volatile unsigned c=(value>>8)&0xff00u;
    return a|b|c|(value>>24);
}

AUDIO_FN(native_audio_MIDBig16)
unsigned native_audio_MIDBig16(unsigned value)
{
    return ((value&255u)<<8)|((value>>8)&255u);
}

/* The driver still passes the file handle to its memory-backed reader.
 * Only the byte reader checks bounds. The VLQ and tempo paths use the
 * raw cursor. Keep the exact distinction, including cursor writeback. */
AUDIO_FN(native_audio_MIDDelta)
unsigned native_audio_MIDDelta(struct u_FAT_FILE *file)
{
    (void)file;
    unsigned byte,acc=0;
    do {
        unsigned pos=CURSOR;
        byte=BYTE(pos);
        CURSOR=pos+1;
        acc=(acc<<7)+(byte&127u);
    } while (byte&128u);
    return acc;
}

AUDIO_FN(native_audio_MIDRead)
unsigned native_audio_MIDRead(struct u_FAT_FILE *file)
{
    (void)file;
    unsigned pos=CURSOR;
    unsigned offset=pos-TRACK;
    if (offset>=LENGTH) return 0;
    unsigned byte=BYTE(pos);
    CURSOR=pos+1;
    return byte;
}

AUDIO_FN(native_audio_MIDMeta)
int native_audio_MIDMeta(struct u_FAT_FILE *file)
{
    unsigned id=native_audio_MIDRead(file);
    unsigned length=native_audio_MIDDelta(file);
    if (id==0x51u) {
        unsigned pos=CURSOR;
        unsigned value=BYTE(pos);
        CURSOR=pos+1;
        value=(value<<8)+BYTE(pos+1);
        CURSOR=pos+2;
        value=(value<<8)+BYTE(pos+2);
        CURSOR=pos+3;
        unsigned millis=native_runtime_map_divide(value,1000);
        sf_u32 m;
        if ((int)millis<0) {
            m=native_soft_int_to_float((int)((millis>>1)|(millis&1)));
            m=native_soft_float_add(m,m);
        } else m=native_soft_int_to_float((int)millis);
        int div=(short)DIVISION;
        sf_u32 d=native_soft_int_to_float(div);
        if (div<0) d=native_soft_float_add(d,0x47800000u);
        TEMPO=native_soft_float_div(m,d);
    } else CURSOR+=length;
    return id!=0x2fu;
}

AUDIO_FN(native_audio_MIDSysEx)
unsigned native_audio_MIDSysEx(struct u_FAT_FILE *file)
{
    unsigned length=native_audio_MIDDelta(file);
    CURSOR+=length-1;
    unsigned last=native_audio_MIDRead(file);
    if (last!=0xf7u) {
        do last=native_audio_MIDRead(file); while (last==0xf7u);
    }
    return last;
}

/* Number of data bytes per channel event, original table 0224f344. */
static const unsigned event_width[8]={2,2,2,2,1,1,2,0};
static const char mid_mode[]="rb";

AUDIO_FN(native_audio_codec_OpenMID)
int native_audio_codec_OpenMID(native_audio_open_param *parameters)
{
    volatile native_audio_open_param *live=parameters;
    unsigned magic,header_length,bytes,error,first=0,table=0,duration=0;
    unsigned short format;
    if ((unsigned)live->Mode&8u) {ERROR_CODE=5;return -1;}
    struct u_FAT_FILE *file=native_fs_fopen(live->Filename,mid_mode);
    if (!file) {ERROR_CODE=7;return -1;}
    (void)native_fs_fseek(file,0,2);
    bytes=(unsigned)native_fs_ftell(file);
    (void)native_fs_fseek(file,0,0);
    if ((int)bytes<=1023) {error=2;goto fail;}
    (void)native_fs_fread(&magic,1,4,file);
    if (magic!=0x6468544du) {error=2;goto fail;}
    if (native_fs_fread(&header_length,1,4,file)!=4) goto read_error;
    header_length=native_audio_MIDBig32(header_length);
    if (native_fs_fread(&format,1,2,file)!=2) goto read_error;
    if (native_audio_MIDBig16(format)) {error=5;goto fail;}
    (void)native_fs_fseek(file,2,1);
    (void)native_fs_fread((void *)NATIVE_AUDIO_RAM_MIDI_DIVISION,1,2,file);
    unsigned division=native_audio_MIDBig16(DIVISION);
    DIVISION=(unsigned short)division;
    if (!division) {error=5;goto close_first;}
    if (header_length>6) (void)native_fs_fseek(file,(long)(header_length-6),1);
    TEMPO=0x3f800000u;
    unsigned start=(unsigned)native_fs_ftell(file);
    unsigned length=bytes-start;
    LENGTH=length;
    unsigned allocated=native_runtime_malloc(length);
    TRACK=allocated;
    if (!allocated) {error=3;goto close_first;}
    unsigned track=TRACK;
    if (!native_fs_fread((void *)track,LENGTH,1,file)) {
        native_runtime_free(TRACK);
        goto read_error;
    }

    /* Count elapsed milliseconds first. Rewind the memory cursor to
     * generate one seek-table entry per whole second on pass two. The
     * original retains the final tempo between passes and ignores the
     * first delta in both passes. Valid running status follows a status. */
    unsigned status=0;
    for (unsigned pass=0;pass<2;pass++) {
        unsigned millis=0,seconds=0;
        unsigned data=TRACK;
        CURSOR=data;
        unsigned tag=WORD(data);
        CURSOR=data+4;
        if (tag!=0x6b72544du) {
            ERROR_CODE=5;
            native_runtime_free(data);
            goto close;
        }
        (void)native_fs_fseek(file,4,1);
        CURSOR+=4;
        (void)native_audio_MIDDelta(file);
        for (;;) {
            unsigned event=native_audio_MIDRead(file);
            if (event<=0xefu) {
                if (event>=0x80u) {
                    status=event;
                    CURSOR++;
                }
                if (event_width[(status>>4)&7u]>1) CURSOR++;
            } else if (event==0xf0u) {
                (void)native_audio_MIDSysEx(file);
            } else if (event==0xffu && !native_audio_MIDMeta(file)) break;
            unsigned offset=start+CURSOR;
            offset-=TRACK;
            unsigned delta=native_audio_MIDDelta(file);
            unsigned used=CURSOR;
            used-=TRACK;
            if (used>=LENGTH) break;
            if (!delta) continue;
            sf_u32 ticks=native_soft_int_to_float((int)delta);
            millis+=(unsigned)native_soft_float_to_int(native_soft_float_mul(ticks,TEMPO));
            if (pass==1) {
                if (!first) first=offset;
                if ((int)native_runtime_map_divide(millis,1000)>(int)seconds) {
                    unsigned gap=native_runtime_map_divide(millis,1000)-seconds;
                    for (unsigned i=0;(int)i<(int)gap;i++)
                        WORD(table+((seconds+i)<<2))=offset;
                    seconds=native_runtime_map_divide(millis,1000);
                }
            }
        }
        if (!pass) {
            duration=millis;
            unsigned whole=native_runtime_map_divide(millis,1000);
            if ((int)whole<=0) {error=5;goto free_track;}
            table=native_runtime_malloc(whole<<2);
            if (!table) {error=3;goto free_track;}
        }
    }
    native_runtime_free(TRACK);

    /* Both late failures leave the seek table allocated in the stock
     * implementation. The file is retained on success only. */
    unsigned index=0;
    while (index<NATIVE_AUDIO_CONTEXT_COUNT && SLOTS[index]) index++;
    if (index==NATIVE_AUDIO_CONTEXT_COUNT) {error=6;goto fail;}
    allocated=native_runtime_malloc(sizeof(native_audio_mid_context));
    SLOTS[index]=allocated;
    if (!allocated) {error=3;goto fail;}
    (void)native_runtime_memset(allocated,0,sizeof(native_audio_mid_context));
    MID_CONTEXT(SLOTS[index])->file=file;
    MID_CONTEXT(SLOTS[index])->second_offsets=(unsigned *)table;
    MID_CONTEXT(SLOTS[index])->info.dwFileLength=bytes;
    MID_CONTEXT(SLOTS[index])->info.dwDuration=duration;
    MID_CONTEXT(SLOTS[index])->info.dwBitRate=0;
    MID_CONTEXT(SLOTS[index])->info.bSampleSize=16;
    MID_CONTEXT(SLOTS[index])->info.bChannels=2;
    MID_CONTEXT(SLOTS[index])->info.dwFrameOffset=first;
    MID_CONTEXT(SLOTS[index])->info.szArtist=0;
    MID_CONTEXT(SLOTS[index])->info.szAlbumTitle=0;
    MID_CONTEXT(SLOTS[index])->info.wYear=0;
    MID_CONTEXT(SLOTS[index])->info.wTrackNumber=1;
    MID_CONTEXT(SLOTS[index])->info.szGenre=0;
    MID_CONTEXT(SLOTS[index])->info.szLyrics=0;
    MID_CONTEXT(SLOTS[index])->info.szTitle=0;
    MID_CONTEXT(SLOTS[index])->info.szComments=0;
    ERROR_CODE=0;
    return (int)index;
free_track:
    native_runtime_free(TRACK);
    goto close_first;
read_error:
    error=1;
close_first:
    (void)native_fs_fclose(file);
    ERROR_CODE=error;
    return -1;
fail:
    ERROR_CODE=error;
close:
    (void)native_fs_fclose(file);
    return -1;
}
