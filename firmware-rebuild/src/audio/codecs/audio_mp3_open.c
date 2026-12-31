/* SPDX-License-Identifier: Apache-2.0
 * Original 0208b48c MP3 loader. The scan limit, two-frame probe,
 * Xing and VBRI tables and binary32 truncation points follow stock.
 */
#include "native_audio_rom.h"
#include "native_audio_codec_contexts.h"
#include "native_audio_mp3_context.h"
#include "native_audio_mp3_open.h"
#include "native_audio_blm_open.h"
#include "native_runtime_integer.h"
#include "native_runtime_soft.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define INLINE static inline __attribute__((always_inline))
#define WORD(a) (*(volatile unsigned *)(a))
#define HALF(a) (*(volatile unsigned short *)(a))
#define BYTE(a) (*(volatile unsigned char *)(a))
#define SLOTS native_audio_ram_mp3_contexts
#define ERROR WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)
#define VERSION(w) WORD(BBK_ROM_MPEG_HEADER_TABLES_VERSION+(((w)>>17)&12u))
#define LAYER(w) WORD(BBK_ROM_MPEG_HEADER_TABLES_LAYER+(((w)>>15)&12u))
#define BITRATE(base,w) WORD(BBK_ROM_MPEG_HEADER_TABLES_BITRATE+(base)+(((w)>>10)&60u))
#define RATE(group,w) WORD(BBK_ROM_MPEG_HEADER_TABLES_SAMPLE_RATE+((group)<<4)+(((w)>>8)&12u))

AUDIO_FN(native_audio_MP3SwapWord)
unsigned native_audio_MP3SwapWord(unsigned *p)
{
    unsigned word=*p;
    volatile unsigned a=word<<24;
    volatile unsigned b=(word&0xff00u)<<8;
    volatile unsigned c=(word>>8)&0xff00u;
    unsigned value=a|b|c|(word>>24);
    *p=value;
    return value;
}
AUDIO_FN(native_audio_MP3Big16)
unsigned native_audio_MP3Big16(unsigned value)
{
    return ((value&255u)<<8)|((value>>8)&255u);
}
AUDIO_FN(native_audio_MP3FrameBytes)
unsigned native_audio_MP3FrameBytes(const unsigned *frame)
{
    unsigned word=*(volatile const unsigned *)frame;
    unsigned version=VERSION(word);
    unsigned layer=LAYER(word);
    unsigned group=version-1,base=group*192u+((layer-1u)<<6);
    unsigned bitrate=BITRATE(base,word);
    unsigned rate=RATE(group,word);
    unsigned frame_bytes=native_runtime_map_divide((version==1 ? 144000u : 72000u)*bitrate,rate);
    if (version!=1) word=*(volatile const unsigned *)frame;
    return frame_bytes+((word>>9)&1u);
}

INLINE void finish_header(unsigned index)
{
    WORD(SLOTS[index]+MP3_OFFSET(info.szArtist))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.szAlbumTitle))=0;
    HALF(SLOTS[index]+MP3_OFFSET(info.wYear))=0;
    HALF(SLOTS[index]+MP3_OFFSET(info.wTrackNumber))=1;
    WORD(SLOTS[index]+MP3_OFFSET(info.szGenre))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.szLyrics))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.szTitle))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.szComments))=0;
    ERROR=0;
}
INLINE unsigned empty_slot(void)
{
    unsigned i=0;
    while (i<NATIVE_AUDIO_CONTEXT_COUNT && SLOTS[i]) i++;
    return i;
}
INLINE int open_memory(void)
{
    unsigned index=empty_slot();
    if (index==NATIVE_AUDIO_CONTEXT_COUNT) {ERROR=6;return -1;}
    unsigned allocated=native_runtime_malloc(sizeof(native_audio_mp3_context));
    SLOTS[index]=allocated;
    if (!allocated) {ERROR=3;return -1;}
    (void)native_runtime_memset(SLOTS[index],0,sizeof(native_audio_mp3_context));
    WORD(SLOTS[index]+MP3_OFFSET(buffered))=1;
    WORD(SLOTS[index]+MP3_OFFSET(file))=0;
    WORD(SLOTS[index]+MP3_OFFSET(xing_map))=0;
    WORD(SLOTS[index]+MP3_OFFSET(vbri_cumulative))=0;
    WORD(SLOTS[index]+MP3_OFFSET(vbri_count))=0;
    WORD(SLOTS[index]+MP3_OFFSET(byte_position))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwFileLength))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwDuration))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwBitRate))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwSampleRate))=0;
    BYTE(SLOTS[index]+MP3_OFFSET(info.bSampleSize))=16;
    BYTE(SLOTS[index]+MP3_OFFSET(info.bChannels))=1;
    BYTE(SLOTS[index]+MP3_OFFSET(info.bIsVBR))=0;
    BYTE(SLOTS[index]+MP3_OFFSET(info.bIsProtected))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwNumOfFrames))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwFrameSize))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwFrameDuration))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwFrameOffset))=0;
    finish_header(index);
    return (int)index;
}

INLINE int read_be32(struct u_FAT_FILE *file,unsigned *dst)
{
    if (!native_fs_fread(dst,4,1,file)) return 0;
    (void)native_audio_MP3SwapWord(dst);
    return 1;
}
INLINE int read_be16(struct u_FAT_FILE *file,unsigned short *dst)
{
    if (!native_fs_fread(dst,2,1,file)) return 0;
    *dst=(unsigned short)native_audio_MP3Big16(*dst);
    return 1;
}
INLINE int scan(struct u_FAT_FILE *file,unsigned origin,unsigned *frame,unsigned *raw)
{
    for (;;) {
        if (native_fs_fread(frame,1,4,file)!=4) return 0;
        *raw=*frame;
        (void)native_audio_MP3SwapWord(frame);
        if (native_audio_MPEGFrameValid(frame)) return 1;
        if ((int)((unsigned)native_fs_ftell(file)-origin)>0x3ffe) return 0;
        (void)native_fs_fseek(file,-3,1);
    }
}

typedef struct {
    unsigned tag;
    unsigned char id3[4];
    unsigned frame,fav[16],length,frames;
    unsigned short entries,scale,width,interval;
    unsigned chunk,flags,previous,size,start,map,table,count,spacing;
    unsigned vbr,channels,bitrate,rate,duration,millis,different,raw;
} mp3_work;
_Static_assert(offsetof(mp3_work,frame)==8 && offsetof(mp3_work,length)==76 &&
               offsetof(mp3_work,entries)==84 && offsetof(mp3_work,spacing)==124 &&
               offsetof(mp3_work,raw)==156,"stock MP3 work fields");

/* Scale cumulative VBRI offsets using the original unsigned conversion
 * through binary64 and single-precision final multiplication. */
INLINE void scale_positions(mp3_work *work,unsigned sum)
{
    sf_u64 len=native_soft_int_to_double((int)work->length);
    sf_u64 total=native_soft_int_to_double((int)sum);
    if ((int)sum<0) total=native_soft_double_add(total,0x41f0000000000000ULL);
    sf_u32 scale=native_soft_double_to_float(native_soft_double_div(len,total));
    for (unsigned i=0;i<work->count;i++) {
        unsigned addr=work->table+(i<<2);
        unsigned value=WORD(addr);
        sf_u32 cursor;
        if ((int)value>=0) cursor=native_soft_int_to_float((int)value);
        else {
            value=WORD(addr);
            sf_u32 half=native_soft_int_to_float((int)((value>>1)|(value&1u)));
            cursor=native_soft_float_add(half,half);
        }
        WORD(addr)=(unsigned)native_soft_float_to_int(native_soft_float_mul(cursor,scale));
    }
}

static const char mp3_mode[]="rbf";
AUDIO_FN(native_audio_codec_OpenMP3)
int native_audio_codec_OpenMP3(native_audio_open_param *parameters)
{
    volatile native_audio_open_param *live=parameters;
    mp3_work w;
    unsigned origin=0;
    int valid=0;
    w.different=0;
    if ((unsigned)live->Mode&8u) return open_memory();
    struct u_FAT_FILE *file=native_fs_fopen(live->Filename,mp3_mode);
    if (!file) {ERROR=7;return -1;}
    (void)native_fs_fseek(file,0,2);
    w.length=(unsigned)native_fs_ftell(file);
    if ((int)w.length<=999) goto invalid;
    (void)native_fs_fseek(file,-128,2);
    (void)native_fs_fread(&w.tag,4,1,file);
    if (w.tag==0x00474154u) w.length-=128;
    (void)native_fs_fseek(file,0,0);
    if (!native_fs_fread(&w.tag,4,1,file)) goto invalid;
    if ((w.tag&0xffffffu)==0x334449u) {
        (void)native_fs_fseek(file,2,1);
        if (!native_fs_fread(w.id3,4,1,file)) goto invalid;
        w.start=((w.id3[0]&127u)<<21)+((w.id3[1]&127u)<<14)+
                ((w.id3[2]&127u)<<7)+(w.id3[3]&127u)+10u;
        if ((int)w.start<(int)w.length) {
            (void)native_fs_fseek(file,(long)w.start,0);
            if (!native_fs_fread(&w.frame,4,1,file)) goto read_error;
            w.raw=w.frame;
            (void)native_audio_MP3SwapWord(&w.frame);
            valid=native_audio_MPEGFrameValid(&w.frame);
        }
    } else (void)native_fs_fseek(file,0,0);
    if (w.tag==0x20564146u) {
        (void)native_fs_fread(w.fav,1,64,file);
        if (w.fav[6]!=1 || !w.fav[11]) goto invalid;
        (void)native_fs_fseek(file,(long)w.fav[11],0);
    }
    if (!valid) {
        origin=(unsigned)native_fs_ftell(file);
        if (!scan(file,origin,&w.frame,&w.raw)) goto invalid;
    }
    w.start=(unsigned)native_fs_ftell(file)-4u;
    w.size=native_audio_MP3FrameBytes(&w.frame);
    unsigned mono=(w.frame&0xc0u)==0xc0u;
    if ((w.frame&0x180000u)==0x180000u) (void)native_fs_fseek(file,mono?17:32,1);
    else if ((w.frame&0x180000u)==0x100000u) (void)native_fs_fseek(file,mono?9:17,1);
    if (native_fs_fread(&w.tag,1,4,file)!=4) goto read_error;
    w.table=w.map=w.count=w.frames=0;
    w.vbr=w.tag==0x676e6958u || w.tag==0x6f666e49u || w.tag==0x49524256u;
    if (w.tag==0x49524256u) {
        (void)native_fs_fseek(file,6,1);
        if (!read_be32(file,&w.length) || !read_be32(file,&w.frames)) goto read_error;
        if (!read_be16(file,&w.entries)) goto read_error;
        w.count=(unsigned)w.entries+1;
        if (!read_be16(file,&w.scale) || !read_be16(file,&w.width)) goto read_error;
        if (w.width<1 || w.width>4) goto invalid;
        if (!read_be16(file,&w.interval)) goto read_error;
        w.spacing=w.interval;
        w.table=native_runtime_malloc(w.count<<2);
        if (!w.table) goto no_memory;
        unsigned sum=0;
        for (unsigned i=0;i<w.count;i++) {
            w.chunk=0;
            if (!native_fs_fread(&w.chunk,w.width,1,file)) {
                native_runtime_free(w.table);
                goto invalid;
            }
            (void)native_audio_MP3SwapWord(&w.chunk);
            /* Avoid a wide register shift on C33. */
            for (unsigned j=w.width;j<4;j++) w.chunk>>=8;
            sum+=w.scale*w.chunk;
            WORD(w.table+(i<<2))=sum;
        }
        scale_positions(&w,sum);
    } else if (w.vbr) {
        if (!read_be32(file,&w.flags)) goto read_error;
        if ((w.flags&1u) && !read_be32(file,&w.frames)) goto read_error;
        if ((w.flags&2u) && !read_be32(file,&w.length)) goto read_error;
        w.map=native_runtime_malloc(100);
        if (!w.map) goto no_memory;
        if (w.flags&4u) {
            if (!native_fs_fread((void *)w.map,100,1,file)) {
                ERROR=1;
                native_runtime_free(w.map);
                goto close;
            }
        } else {
            for (unsigned i=0;i<100;i++)
                BYTE(w.map+i)=(unsigned char)native_runtime_map_divide(i<<8,100);
        }
    } else {
        (void)native_fs_fseek(file,(long)(w.start+w.size),0);
        for (;;) {
            w.previous=w.frame;
            if (!scan(file,origin,&w.frame,&w.raw)) goto invalid;
            if ((w.frame&0x60c00u)==(w.previous&0x60c00u)) break;
            w.start=(unsigned)native_fs_ftell(file)-4u;
            w.size=native_audio_MP3FrameBytes(&w.frame);
            (void)native_fs_fseek(file,(long)(w.size-4),1);
        }
        unsigned next=native_audio_MP3FrameBytes(&w.frame);
        w.different=next!=w.size;
        w.size+=next;
    }

    unsigned version=VERSION(w.frame);
    unsigned layer=LAYER(w.frame);
    if (layer!=3) {ERROR=5;goto release;}
    unsigned group=version-1,base=group*192u+128;
    w.bitrate=BITRATE(base,w.frame);
    w.rate=RATE(group,w.frame);
    if (w.different) {
        unsigned sum=w.bitrate+BITRATE(base,w.previous);
        w.bitrate=(unsigned)((int)(sum+(sum>>31))>>1);
    }
    sf_u64 numerator;
    unsigned denom;
    if (w.vbr) {
        unsigned samples=WORD(BBK_ROM_MPEG_HEADER_TABLES_FRAME_SAMPLES+((group*3u+2u)<<2));
        numerator=native_soft_double_mul(native_soft_int_to_double((int)samples),0x408f400000000000ULL);
        denom=w.rate;
    } else {
        numerator=native_soft_double_mul(native_soft_int_to_double((int)w.size),0x4020000000000000ULL);
        denom=w.bitrate;
    }
    w.millis=native_soft_double_to_float(native_soft_double_div(numerator,native_soft_int_to_double((int)denom)));
    w.channels=(w.frame&0xc0u)==0xc0u ? 1u : 2u;
    if (!w.frames) w.frames=native_runtime_map_divide(w.length-w.start,w.size);
    sf_u64 count=native_soft_int_to_double((int)w.frames);
    sf_u64 total=native_soft_double_mul(count,native_soft_float_to_double(w.millis));
    w.duration=(unsigned)native_soft_double_to_int(total);
    (void)native_fs_fseek(file,(long)w.start,0);
    unsigned index=empty_slot();
    if (index==NATIVE_AUDIO_CONTEXT_COUNT) {ERROR=6;goto release;}
    unsigned allocated=native_runtime_malloc(sizeof(native_audio_mp3_context));
    SLOTS[index]=allocated;
    if (!allocated) {ERROR=3;goto release;}
    (void)native_runtime_memset(SLOTS[index],0,sizeof(native_audio_mp3_context));
    WORD(SLOTS[index]+MP3_OFFSET(file))=(unsigned)file;
    WORD(SLOTS[index]+MP3_OFFSET(xing_map))=w.map;
    WORD(SLOTS[index]+MP3_OFFSET(vbri_cumulative))=w.table;
    WORD(SLOTS[index]+MP3_OFFSET(vbri_count))=w.count;
    /* The original copies a slack stack word outside VBRI. No offset
     * consumer reads it unless the VBRI cumulative table was selected. */
    WORD(SLOTS[index]+MP3_OFFSET(vbri_interval))=w.spacing;
    WORD(SLOTS[index]+MP3_OFFSET(byte_position))=w.start;
    WORD(SLOTS[index]+MP3_OFFSET(frame_ms_binary32))=w.millis;
    WORD(SLOTS[index]+MP3_OFFSET(reference_header))=w.raw;
    AUDIO_PROGRESS.milliseconds=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwFileLength))=w.length;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwDuration))=w.duration;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwBitRate))=w.bitrate;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwSampleRate))=w.rate;
    BYTE(SLOTS[index]+MP3_OFFSET(info.bSampleSize))=16;
    BYTE(SLOTS[index]+MP3_OFFSET(info.bChannels))=(unsigned char)w.channels;
    BYTE(SLOTS[index]+MP3_OFFSET(info.bIsVBR))=(unsigned char)w.vbr;
    BYTE(SLOTS[index]+MP3_OFFSET(info.bIsProtected))=0;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwNumOfFrames))=w.frames;
    WORD(SLOTS[index]+MP3_OFFSET(info.dwFrameSize))=w.size;
    unsigned info=SLOTS[index];
    WORD(info+MP3_OFFSET(info.dwFrameDuration))=(unsigned)native_soft_float_to_int(w.millis);
    WORD(SLOTS[index]+MP3_OFFSET(info.dwFrameOffset))=w.start;
    finish_header(index);
    return (int)index;
release:
    if (w.map) native_runtime_free(w.map);
    if (w.table) native_runtime_free(w.table);
    goto close;
no_memory:
    ERROR=3;
    goto close;
read_error:
    ERROR=1;
    goto close;
invalid:
    ERROR=2;
close:
    (void)native_fs_fclose(file);
    return -1;
}
