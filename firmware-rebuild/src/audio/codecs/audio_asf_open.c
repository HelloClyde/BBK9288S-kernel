/* SPDX-License-Identifier: Apache-2.0
 * Original 0208ce9e ASF factory and its object readers 0208d616..0208dd78.
 * The original file cursor is shared across all readers. Only the low word
 * of most 64-bit lengths participates in the stock seek calculations.
 */
#include "native_audio_rom.h"
#include "native_audio_codec_contexts.h"
#include "native_audio_asf_open.h"
#include "native_runtime_integer.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(a))
#define HALF(a) (*(volatile unsigned short *)(a))
#define BYTE(a) (*(volatile unsigned char *)(a))
#define SLOTS native_audio_ram_asf_contexts
#define ERROR WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)
#define EXACT(v) (native_fs_fread(&(v),1,sizeof(v),file)==sizeof(v))
#define SKIP(n) ((void)native_fs_fseek(file,(long)(n),1))

AUDIO_FN(native_runtime_memcmp)
int native_runtime_memcmp(unsigned left,unsigned right,unsigned length)
{
    for (unsigned i=0;i<length;i++) {
        int a=BYTE(left+i);
        int b=BYTE(right+i);
        if (a!=b) return a-b;
    }
    return 0;
}

AUDIO_FN(native_audio_ASFGuid)
int native_audio_ASFGuid(struct u_FAT_FILE *file)
{
    unsigned guid[4];
    if (!EXACT(guid)) return -1;
    for (unsigned i=0;i<62;i++) {
        if (!native_runtime_memcmp((unsigned)guid,BBK_ROM_ASF_IDENTIFIERS_GUID+(i<<4),16)) return (int)i;
    }
    return -1;
}

AUDIO_FN(native_audio_ASFSkip)
int native_audio_ASFSkip(struct u_FAT_FILE *file)
{
    unsigned size;
    if (!EXACT(size)) return -1;
    SKIP(size-20u);
    return 0;
}

AUDIO_FN(native_audio_ASFStream)
int native_audio_ASFStream(struct u_FAT_FILE *file,native_audio_asf_info *info)
{
    unsigned size,typesize,correction,rate,average;
    unsigned short flags,format,channels,alignment,bits;
    if (!EXACT(size)) return -1;
    SKIP(4);
    int id=native_audio_ASFGuid(file);
    if (id==-1) return -1;
    if (id!=35) {
        SKIP(size-40u);
        return 0;
    }
    SKIP(24);
    if (!EXACT(typesize) || !EXACT(correction) || !EXACT(flags)) return -1;
    int encrypted=(flags&0x8000u)!=0;
    SKIP(4);
    if (!EXACT(format) || !EXACT(channels) || !EXACT(rate) ||
        !EXACT(average) || !EXACT(alignment) || !EXACT(bits)) return -1;
    volatile native_audio_asf_info *p=info;
    p->bChannels=(unsigned char)channels;
    p->dwSampleRate=rate;
    p->dwBitRate=average<<3;
    p->bSampleSize=(unsigned char)bits;
    SKIP(typesize-16u+correction);
    return encrypted;
}

static const char variable_rate_name[]="IsVBR";
AUDIO_FN(native_audio_ASFVariableRate)
int native_audio_ASFVariableRate(struct u_FAT_FILE *file)
{
    unsigned short count,length,type,size;
    unsigned result=0;
    int match=0;
    SKIP(8);
    if (!EXACT(count)) return -1;
    for (unsigned i=0;i<count;i++) {
        if (!EXACT(length)) return -1;
        if (length) {
            unsigned chars=(unsigned)length>>1;
            unsigned name=native_runtime_malloc(chars<<2);
            if (name) {
                if (native_fs_fread((void *)name,2,chars,file)!=chars) {
                    native_runtime_free(name);
                    return -1;
                }
                for (unsigned j=0;j<chars;j++) BYTE(name+j)=BYTE(name+(j<<1));
                BYTE(name+chars)=0;
                match=native_runtime_strcmp(name,(unsigned)variable_rate_name)==0;
                native_runtime_free(name);
            } else SKIP(chars);
        }
        if (!EXACT(type) || !EXACT(size)) return -1;
        if (type==2) {
            unsigned value;
            if (!EXACT(value)) return -1;
            if (match) result=value;
        } else SKIP(size);
    }
    return result!=0;
}

static inline __attribute__((always_inline)) unsigned field_width(unsigned code)
{
    code&=3u;
    return code==3 ? 4u : code;
}
AUDIO_FN(native_audio_ASFPacketDuration)
int native_audio_ASFPacketDuration(struct u_FAT_FILE *file)
{
    unsigned left;
    unsigned short reserved,duration;
    unsigned char flags;
    if (!EXACT(left)) return -1;
    SKIP(28);
    left-=48;
    (void)native_fs_fread(&reserved,1,2,file);
    if (reserved!=0x101u) return -1;
    (void)native_fs_ftell(file);
    left-=2;
    if (!EXACT(flags)) return -1;
    left--;
    if (flags&128u) {
        if (flags&0x70u) return -1;
        unsigned correction=flags&15u;
        left-=1+correction;
        SKIP(correction);
        if (!EXACT(flags)) return -1;
    }
    unsigned skip=5+field_width(flags>>5)+field_width(flags>>1)+field_width(flags>>3);
    SKIP(skip);
    if (!EXACT(duration)) return -1;
    SKIP(left-2u-skip);
    return duration;
}

AUDIO_FN(native_audio_ASFIndex)
int native_audio_ASFIndex(struct u_FAT_FILE *file,unsigned *table,unsigned *count,unsigned start)
{
    unsigned interval,blocks,entries,offset;
    unsigned short streams;
    SKIP(8);
    if (!EXACT(interval) || !EXACT(streams) || !EXACT(blocks)) return -1;
    SKIP((unsigned)streams<<2);
    for (unsigned i=0;i<blocks;i++) {
        if (!EXACT(entries)) return -1;
        SKIP((unsigned)streams<<3);
        if (i==0) {
            *count=entries;
            if (entries) {
                *table=native_runtime_malloc(entries<<2);
                if (!*table) {ERROR=3;return -1;}
            }
        }
        for (unsigned j=0;j<entries;j++) {
            if (!EXACT(offset)) return -1;
            WORD(*table+(j<<2))=start+offset;
            if (streams>1) SKIP(((unsigned)streams-1)<<2);
        }
    }
    return (int)interval;
}

AUDIO_FN(native_audio_ASFSimpleIndex)
int native_audio_ASFSimpleIndex(struct u_FAT_FILE *file,unsigned *table,unsigned *count,unsigned start,unsigned packet_size)
{
    unsigned low,high,entries,packet;
    unsigned short packets;
    SKIP(24);
    if (!EXACT(low) || !EXACT(high)) return -1;
    unsigned interval=native_runtime_signed_divide(low,10000)+high*429497u;
    SKIP(4);
    if (!EXACT(entries)) return -1;
    if (entries && interval) {
        *count=entries;
        *table=native_runtime_malloc(entries<<2);
        if (!*table) {ERROR=3;return -1;}
    }
    for (unsigned i=0;i<entries;i++) {
        if (!EXACT(packet) || !EXACT(packets)) return -1;
        WORD(*table+(i<<2))=start+packet*packet_size;
    }
    /* This variant leaves the caller's default interval unchanged. */
    return 0;
}

AUDIO_FN(native_audio_ASFCodecs)
int native_audio_ASFCodecs(struct u_FAT_FILE *file)
{
    unsigned count;
    unsigned short type,name,description,information;
    SKIP(24);
    if (!EXACT(count)) return -1;
    for (unsigned i=0;i<count;i++) {
        if (!EXACT(type) || type!=2) return -1;
        if (!EXACT(name)) return -1;
        if (name) SKIP((unsigned)name<<1);
        if (!EXACT(description)) return -1;
        if (description) SKIP((unsigned)description<<1);
        if (!EXACT(information)) return -1;
        SKIP(information);
    }
    return 0;
}

/* The GUID reader consumed the 16-byte identifier. Keep the 88 bytes
 * following it as 32-bit words, including unused high halves. The legacy
 * calculation uses both halves only for the play duration. */
typedef struct { unsigned low, high; } native_asf_pair;
typedef struct {
    native_asf_pair object_size;
    unsigned file_id[4];
    native_asf_pair file_size, creation_time, packet_count;
    native_asf_pair play_duration, send_duration, preroll;
    unsigned flags, minimum_packet, maximum_packet, maximum_bitrate;
} native_asf_file_properties;
_Static_assert(sizeof(native_asf_file_properties)==88 &&
               offsetof(native_asf_file_properties,file_size)==24 &&
               offsetof(native_asf_file_properties,packet_count)==40 &&
               offsetof(native_asf_file_properties,play_duration)==48 &&
               offsetof(native_asf_file_properties,minimum_packet)==76 &&
               offsetof(native_asf_file_properties,maximum_bitrate)==84,
               "ASF file properties after GUID");

static const char asf_mode[]="rbf";
AUDIO_FN(native_audio_codec_OpenASF)
int native_audio_codec_OpenASF(native_audio_open_param *parameters)
{
    volatile native_audio_open_param *live=parameters;
    unsigned encrypted=0,vbr=0,table=0,count=0,interval=1;
    unsigned start=0,length=0,duration=0,bitrate=0,packets=0,packet_size=0,period=0;
    native_audio_asf_info info;
    if ((unsigned)live->Mode&8u) {ERROR=5;return -1;}
    struct u_FAT_FILE *file=native_fs_fopen(live->Filename,asf_mode);
    if (!file) {ERROR=7;return -1;}
    if (native_audio_ASFGuid(file)!=0) {ERROR=2;goto close;}
    unsigned header[4];
    if (native_fs_fread(header,1,14,file)!=14) goto read_error;
    if (((unsigned char *)header)[13]!=2 || !header[2]) goto unsupported;
    (void)native_runtime_memset((unsigned)&info,0,sizeof(info));
    int properties=0;
    for (unsigned left=header[2];left;left--) {
        int id=native_audio_ASFGuid(file);
        if (id==-1) goto unsupported;
        if (id==6 && !properties) {
            native_asf_file_properties props;
            if (!EXACT(props)) goto unsupported;
            length=props.file_size.low;
            duration=native_runtime_signed_divide(props.play_duration.low,10000)+props.play_duration.high*429497u;
            bitrate=props.maximum_bitrate;
            packets=props.packet_count.low;
            packet_size=props.minimum_packet;
            properties=1;
        } else if (id==7) {
            int status=native_audio_ASFStream(file,&info);
            if (status==-1) goto unsupported;
            if (status==1) encrypted=1;
        } else if (id==15) {
            int status=native_audio_ASFVariableRate(file);
            if (status==-1) goto unsupported;
            if (status==1) vbr=1;
        } else if (id==9) {
            if (native_audio_ASFCodecs(file)==-1) goto unsupported;
        } else if (native_audio_ASFSkip(file)==-1) {
            if (!properties) goto read_error;
            goto unsupported;
        }
    }
    if (!properties) goto unsupported;
    for (;;) {
        int id=native_audio_ASFGuid(file);
        if (id==-1) break;
        if (id==1) {
            start=(unsigned)native_fs_ftell(file)+34;
            period=(unsigned)native_audio_ASFPacketDuration(file);
            if (period==0xffffffffu) goto unsupported;
        } else if (id==3 || id==2) {
            int n=id==3 ? native_audio_ASFIndex(file,&table,&count,start)
                        : native_audio_ASFSimpleIndex(file,&table,&count,start,packet_size);
            if (n==-1) {ERROR=5;goto close;}
            if (n>0) interval=(unsigned)n;
        } else if (native_audio_ASFSkip(file)==-1) goto read_error;
    }
    ERROR=0;
    if (encrypted || !start) goto unsupported;
    (void)native_fs_fseek(file,0,0);
    unsigned index=0;
    while (index<NATIVE_AUDIO_CONTEXT_COUNT && SLOTS[index]) index++;
    if (index==NATIVE_AUDIO_CONTEXT_COUNT) {ERROR=6;goto close;}
    unsigned allocated=native_runtime_malloc(sizeof(native_audio_asf_context));
    SLOTS[index]=allocated;
    if (!allocated) {ERROR=3;goto close;}
    (void)native_runtime_memset(SLOTS[index],0,sizeof(native_audio_asf_context));
    /* Reload the slot for each store, also after calling a supplier. */
    ASF_CONTEXT(SLOTS[index])->file=file;
    ASF_CONTEXT(SLOTS[index])->position=0;
    ASF_CONTEXT(SLOTS[index])->index_offsets=(unsigned *)table;
    ASF_CONTEXT(SLOTS[index])->index_count=count;
    ASF_CONTEXT(SLOTS[index])->index_interval_ms=interval;
    (void)native_runtime_memcpy(SLOTS[index]+ASF_OFFSET(info),(unsigned)&info,sizeof(info));
    if (!vbr) {
        packets--;
        duration=period*packets;
    }
    ASF_CONTEXT(SLOTS[index])->info.dwFileLength=length;
    ASF_CONTEXT(SLOTS[index])->info.dwDuration=duration;
    unsigned record=SLOTS[index];
    ASF_CONTEXT(record)->info.dwBitRate=native_runtime_signed_divide(bitrate,1000);
    ASF_CONTEXT(SLOTS[index])->info.bIsVBR=(unsigned char)vbr;
    ASF_CONTEXT(SLOTS[index])->info.bIsProtected=(unsigned char)encrypted;
    ASF_CONTEXT(SLOTS[index])->info.dwNumOfFrames=packets;
    ASF_CONTEXT(SLOTS[index])->info.dwFrameSize=packet_size;
    ASF_CONTEXT(SLOTS[index])->info.dwFrameDuration=period;
    ASF_CONTEXT(SLOTS[index])->info.dwFrameOffset=start;
    ASF_CONTEXT(SLOTS[index])->info.szArtist=0;
    ASF_CONTEXT(SLOTS[index])->info.szAlbumTitle=0;
    ASF_CONTEXT(SLOTS[index])->info.wYear=0;
    ASF_CONTEXT(SLOTS[index])->info.wTrackNumber=1;
    ASF_CONTEXT(SLOTS[index])->info.szGenre=0;
    ASF_CONTEXT(SLOTS[index])->info.szLyrics=0;
    ASF_CONTEXT(SLOTS[index])->info.szTitle=0;
    ASF_CONTEXT(SLOTS[index])->info.szComments=0;
    ERROR=0;
    return (int)index;
read_error:
    (void)native_fs_fclose(file);
    ERROR=1;
    return -1;
unsupported:
    (void)native_fs_fclose(file);
    ERROR=5;
    return -1;
close:
    (void)native_fs_fclose(file);
    return -1;
}
