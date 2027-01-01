/* SPDX-License-Identifier: Apache-2.0
 * Original BLM reader and audio slot factory. Retain the complete format
 * and version check, firmware table lookups and original file semantics.
 */
#include "native_audio_codec_contexts.h"
#include "native_audio_blm_open.h"
#include "native_runtime_integer.h"
#include "native_runtime_soft.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(a))
#define HALF(a) (*(volatile unsigned short *)(a))
#define BYTE(a) (*(volatile unsigned char *)(a))
#define SLOTS native_audio_ram_blm_contexts
#define ERROR WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)
#define WIDTH(i) BYTE(0x023958f8u+(i))
#define POSITION(i) BYTE(0x023918f8u+(i))

/* The other caller of this shared validation routine is the MP3 loader. */
AUDIO_FN(native_audio_MPEGFrameValid)
int native_audio_MPEGFrameValid(const unsigned *frame)
{
    const volatile unsigned *word=frame;
    if ((*word&0xffe00000u)!=0xffe00000u) return 0;
    if ((*word&0x180000u)==0x80000u) return 0;
    if (!(*word&0x60000u)) return 0;
    unsigned rate=*word&0xf000u;
    if (rate==0 || rate==0xf000u) return 0;
    return (*word&0xc00u)!=0xc00u;
}

AUDIO_FN(native_audio_BLMBig32)
unsigned native_audio_BLMBig32(unsigned word)
{
    /* Keep the C33 compiler from forming a register rotate by 24. */
    volatile unsigned a=word<<24;
    volatile unsigned b=(word&0xff00u)<<8;
    volatile unsigned c=(word>>8)&0xff00u;
    return a|b|c|(word>>24);
}

AUDIO_FN(native_audio_BLMShift)
void native_audio_BLMShift(native_audio_blm *parser)
{
    volatile unsigned char *bytes=parser->state;
    unsigned carry=bytes[0]&1u;
    for (unsigned i=0;i<4;i++) {
        unsigned part=bytes[i]>>1;
        bytes[i]=(unsigned char)part;
        if (i==3 ? carry : (bytes[i+1]&1u)) bytes[i]=(unsigned char)(part|128u);
    }
}

static inline __attribute__((always_inline)) unsigned load_length(volatile unsigned char *p)
{
    unsigned value=p[0];
    value+=(unsigned)p[1]<<8;
    value+=(unsigned)p[2]<<16;
    value+=(unsigned)p[3]<<24;
    return value;
}

AUDIO_FN(native_audio_BLMHeader)
unsigned native_audio_BLMHeader(struct u_FAT_FILE *file,void *buffer,native_audio_blm *parser)
{
    volatile native_audio_blm *p=parser;
    volatile unsigned char *raw=buffer;
    static const unsigned char signature[16]={
        'E','E','B','B','K','B','L','M',0x88,0x95,0xa8,0xb1,0,0,0,1
    };
    if (!native_fs_fread(buffer,64,1,file)) return 1;
    for (unsigned i=0;i<16;i++) if (raw[i]!=signature[i]) return 2;
    (void)native_runtime_memcpy((unsigned)p->header,(unsigned)buffer+24,32);
    unsigned text=load_length(raw+16);
    p->text_length=text;
    p->media_length=load_length(raw+20);
    p->text_start=64;
    p->media_start=64+text;
    for (unsigned i=1;i<16;i+=2) {
        unsigned char temp=p->header[i];
        p->header[i]=p->header[i+16];
        p->header[i+16]=temp;
    }
    p->state[0]=raw[20];
    p->state[1]=raw[21];
    unsigned char a=raw[22];
    p->state[2]=a;
    unsigned char b=raw[23];
    p->state[3]=b;
    p->state[2]=a^raw[17];
    p->state[3]=b^raw[16];
    native_audio_BLMShift(parser);
    native_audio_BLMShift(parser);
    native_audio_BLMShift(parser);
    for (unsigned i=0;i<32;i++) {
        unsigned char byte=p->header[i];
        p->header[i]=byte^p->state[i&3u];
    }
    return 0;
}

static inline __attribute__((always_inline)) void refresh(volatile native_audio_blm *p,unsigned index)
{
    unsigned char value=POSITION(index);
    for (unsigned i=0;i<32;i++) p->current[i]=value^p->header[i];
}

AUDIO_FN(native_audio_BLMPosition)
void native_audio_BLMPosition(unsigned offset,native_audio_blm *parser)
{
    volatile native_audio_blm *p=parser;
    unsigned relative=offset-p->text_start;
    unsigned total=0,block=0;
    p->period=0;
    for (unsigned i=0;i<128;i++) {
        unsigned width=WIDTH(i);
        total=width+p->period;
        p->period=total;
    }
    unsigned within=native_runtime_unsigned_remainder(relative,total);
    unsigned cursor=0;
    for (unsigned i=0;i<128;i++) {
        cursor+=WIDTH(i);
        if (cursor>within) {
            block=i;
            p->block=i;
            unsigned width=WIDTH(i);
            p->width=(unsigned char)width;
            p->index=(unsigned char)(width-(cursor-within));
            break;
        }
    }
    unsigned periods=native_runtime_signed_divide(relative,p->period);
    unsigned index=(((periods<<7)+block)&8191u)<<1;
    p->position=index;
    refresh(p,index);
}

AUDIO_FN(native_audio_BLMAdvance)
void native_audio_BLMAdvance(native_audio_blm *parser)
{
    volatile native_audio_blm *p=parser;
    unsigned index=p->position+2;
    p->position=index;
    if (index>0x3fffu) p->position=0;
    refresh(p,p->position);
    unsigned block=p->block+1;
    p->block=block;
    if (block>127) p->block=0;
    p->width=WIDTH(p->block);
    p->index=0;
}

AUDIO_FN(native_audio_BLMUpdate)
void native_audio_BLMUpdate(void *buffer,unsigned length,native_audio_blm *parser)
{
    volatile native_audio_blm *p=parser;
    volatile unsigned char *data=buffer;
    for (unsigned i=0;(int)i<(int)length;i++) {
        unsigned idx=p->index;
        unsigned char byte=data[i];
        data[i]=byte^p->current[idx];
        unsigned char next=(unsigned char)(p->index+1);
        p->index=next;
        if (next>=p->width) native_audio_BLMAdvance(parser);
    }
}

AUDIO_FN(native_audio_SeekContainer)
long native_audio_SeekContainer(native_audio_blm *parser,struct u_FAT_FILE *file,long offset,int origin)
{
    volatile native_audio_blm *p=parser;
    unsigned pos=(unsigned)offset;
    if (origin==0) pos+=p->media_start;
    unsigned result=(unsigned)native_fs_fseek(file,(long)pos,origin);
    return (long)(result-p->media_start);
}

AUDIO_FN(native_audio_ReadContainerMeta)
unsigned native_audio_ReadContainerMeta(struct u_FAT_FILE *file,void *buffer,native_audio_blm *parser)
{
    unsigned result=(unsigned char)native_audio_BLMHeader(file,buffer,parser);
    (void)native_audio_SeekContainer(parser,file,0,0);
    return result;
}

AUDIO_FN(native_audio_ContainerTextLength)
unsigned native_audio_ContainerTextLength(native_audio_blm *p)
{
    return p->text_length;
}
AUDIO_FN(native_audio_ContainerMediaLength)
unsigned native_audio_ContainerMediaLength(native_audio_blm *p)
{
    return p->media_length;
}

AUDIO_FN(native_audio_ReadContainerText)
unsigned native_audio_ReadContainerText(native_audio_blm *parser,struct u_FAT_FILE *file,void *buffer)
{
    volatile native_audio_blm *p=parser;
    (void)native_fs_fseek(file,(long)p->text_start,0);
    native_audio_BLMPosition(p->text_start,parser);
    unsigned n=native_fs_fread(buffer,1,p->text_length,file);
    native_audio_BLMUpdate(buffer,n,parser);
    return n;
}

AUDIO_FN(native_audio_ReadContainerBlock)
unsigned native_audio_ReadContainerBlock(native_audio_blm *parser,struct u_FAT_FILE *file,void *buffer,unsigned size)
{
    native_audio_BLMPosition((unsigned)native_fs_ftell(file),parser);
    unsigned n=native_fs_fread(buffer,1,size,file);
    native_audio_BLMUpdate(buffer,n,parser);
    return n;
}

static const char blm_mode[]="rbf";
AUDIO_FN(native_audio_codec_OpenBLM)
int native_audio_codec_OpenBLM(native_audio_open_param *parameters)
{
    volatile native_audio_open_param *live=parameters;
    unsigned header[16],raw,error;
    native_audio_blm state;
    if ((unsigned)live->Mode&8u) {ERROR=5;return -1;}
    struct u_FAT_FILE *file=native_fs_fopen(live->Filename,blm_mode);
    if (!file) {ERROR=7;return -1;}
    unsigned rc=(unsigned char)native_audio_ReadContainerMeta(file,header,&state);
    if (rc) {
        (void)native_fs_fclose(file);
        ERROR=rc==1 ? 1 : 2;
        return -1;
    }
    unsigned length=native_audio_ContainerMediaLength(&state);
    (void)native_audio_SeekContainer(&state,file,0,0);
    (void)native_audio_ReadContainerBlock(&state,file,&raw,4);
    unsigned frame=native_audio_BLMBig32(raw);
    if (!native_audio_MPEGFrameValid(&frame)) {
        (void)native_fs_fclose(file);
        ERROR=2;
        return -1;
    }
    unsigned version=WORD(0x0224ec74u+((frame>>17)&12u));
    unsigned layer=WORD(0x0224ec84u+((frame>>15)&12u));
    if (layer!=3) {error=5;goto fail;}
    unsigned group=version-1;
    unsigned bitrate=WORD(0x0224ec94u+group*192u+128u+((frame>>10)&60u));
    unsigned rate=WORD(0x0224eed4u+(group<<4)+((frame>>8)&12u));
    unsigned frame_bytes=native_runtime_map_divide((version==1 ? 144000u : 72000u)*bitrate,rate);
    frame_bytes+=(frame>>9)&1u;
    unsigned channels=(frame&0xc0u)==0xc0u ? 1u : 2u;
    unsigned frames=native_runtime_map_divide(length,frame_bytes);
    sf_u64 bits=native_soft_double_mul(native_soft_int_to_double((int)frame_bytes),0x4020000000000000ULL);
    sf_u64 unit=native_soft_double_div(bits,native_soft_int_to_double((int)bitrate));
    sf_u32 frame_duration=native_soft_double_to_float(unit);
    unsigned milliseconds=native_runtime_map_divide(frame_bytes<<3,bitrate);
    sf_u64 count=native_soft_int_to_double((int)frames);
    sf_u64 total=native_soft_double_mul(count,native_soft_float_to_double(frame_duration));
    unsigned duration=(unsigned)native_soft_double_to_int(total);
    unsigned index=0;
    while (index<NATIVE_AUDIO_CONTEXT_COUNT && SLOTS[index]) index++;
    if (index==NATIVE_AUDIO_CONTEXT_COUNT) {error=6;goto fail;}
    unsigned allocated=native_runtime_malloc(176);
    SLOTS[index]=allocated;
    if (!allocated) {error=3;goto fail;}
    (void)native_runtime_memset(allocated,0,176);
    (void)native_runtime_memcpy(SLOTS[index]+68,(unsigned)&state,100);
    WORD(SLOTS[index])=(unsigned)file;
    WORD(SLOTS[index]+168)=frame_duration;
    WORD(SLOTS[index]+172)=raw;
    WORD(SLOTS[index]+4)=length;
    WORD(SLOTS[index]+8)=duration;
    WORD(SLOTS[index]+12)=bitrate;
    WORD(SLOTS[index]+16)=rate;
    BYTE(SLOTS[index]+20)=16;
    BYTE(SLOTS[index]+21)=(unsigned char)channels;
    BYTE(SLOTS[index]+22)=0;
    BYTE(SLOTS[index]+23)=0;
    WORD(SLOTS[index]+24)=frames;
    WORD(SLOTS[index]+28)=frame_bytes;
    WORD(SLOTS[index]+32)=milliseconds;
    WORD(SLOTS[index]+36)=0;
    WORD(SLOTS[index]+40)=0;
    WORD(SLOTS[index]+44)=0;
    HALF(SLOTS[index]+48)=0;
    HALF(SLOTS[index]+50)=1;
    WORD(SLOTS[index]+52)=0;
    WORD(SLOTS[index]+56)=0;
    WORD(SLOTS[index]+60)=0;
    WORD(SLOTS[index]+64)=0;
    ERROR=0;
    return (int)index;
fail:
    ERROR=error;
    (void)native_fs_fclose(file);
    return -1;
}
