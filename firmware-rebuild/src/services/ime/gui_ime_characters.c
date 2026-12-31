/* SPDX-License-Identifier: Apache-2.0 - IME character table consumers.
 * The ROM lookup material is data read by C; it is never executed. */
#include "native_ime_state_ram.h"
#include "native_ime_resources.h"
#include "native_gui_ime.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#include "native_runtime_bytes.h"
FN(native_gui_ime_ReadCharacterTable)
unsigned native_gui_ime_ReadCharacterTable(unsigned offset)
{return native_runtime_memcpy(IME_RECOGNITION_ADDR(characters),IME_CHARACTER_BASE+offset,20);}
FN(native_gui_ime_CopyCharacters)
int native_gui_ime_CopyCharacters(unsigned offset,unsigned char count,unsigned output)
{
    native_runtime_memset(output,0,20);
    if(count>10)return 0;
    for(unsigned i=0;i<count;++i){
        unsigned table=native_gui_ime_ReadCharacterTable(offset+i*2u);
        *(unsigned short*)(output+i*2u)=*(unsigned short*)table;
    }
    return 1;
}

/* Each read performs the factory twenty-byte ROM-to-scratch transfer. The
 * index/data records are interpreted as little-endian values by C only. */
static unsigned table_word(unsigned offset)
{return *(volatile unsigned short*)native_gui_ime_ReadCharacterTable(offset);}
static unsigned table_pair(unsigned p)
{return *(volatile unsigned char*)p|((unsigned)*(volatile unsigned char*)(p+1u)<<8);}
static unsigned reversed_pair(unsigned p)
{return ((unsigned)*(volatile unsigned char*)p<<8)|*(volatile unsigned char*)(p+1u);}
static void table_prefix(unsigned offset,unsigned char *out,unsigned length)
{
    unsigned p=native_gui_ime_ReadCharacterTable(offset);
    for(unsigned i=0;i<length;++i)out[i]=*(volatile unsigned char*)(p+i);
}

FN(native_gui_ime_PinyinCount)
unsigned char native_gui_ime_PinyinCount(unsigned short index)
{
    if(index==439)return 22;
    unsigned p=native_gui_ime_ReadCharacterTable(IME_OFFSET(pinyin[0].first)+index*8u);
    return (unsigned char)(table_pair(p+8u)-table_pair(p));
}
FN(native_gui_ime_BihuaCount)
unsigned char native_gui_ime_BihuaCount(unsigned short index)
{
    if(index==1326)return 2;
    unsigned p=native_gui_ime_ReadCharacterTable(IME_OFFSET(stroke[0].first)+index*7u);
    return (unsigned char)(table_pair(p+7u)-table_pair(p));
}
FN(native_gui_ime_RelatedCount)
unsigned char native_gui_ime_RelatedCount(unsigned short index)
{
    if(index==2964)return 1;
    unsigned p=native_gui_ime_ReadCharacterTable(IME_OFFSET(related[0].first)+index*4u);
    return (unsigned char)(table_pair(p+4u)-table_pair(p));
}

FN(native_gui_ime_FindPinyin)
unsigned native_gui_ime_FindPinyin(unsigned input,unsigned count_out)
{
    unsigned char prefix[7]={0};
    unsigned length=(unsigned char)native_runtime_strlen(input),lo=0,hi=439;
    while(lo<=hi){
        unsigned mid=(lo+hi)>>1;
        table_prefix(IME_OFFSET(pinyin)+mid*8u,prefix,6);
        int comparison=(signed char)native_runtime_strncmp(input,(unsigned)prefix,length);
        if(!comparison){
            while(mid){
                --mid;table_prefix(IME_OFFSET(pinyin)+mid*8u,prefix,6);
                if(native_runtime_strncmp(input,(unsigned)prefix,length)){++mid;break;}
            }
            *(unsigned char*)count_out=native_gui_ime_PinyinCount((unsigned short)mid);
            return IME_OFFSET(pinyin_text)+2u*table_pair(native_gui_ime_ReadCharacterTable(IME_OFFSET(pinyin[0].first)+mid*8u));
        }
        if(comparison<0)hi=mid-1u;else lo=mid+1u;
    }
    *(unsigned char*)count_out=0;return ~0u;
}

FN(native_gui_ime_FindBihua)
unsigned native_gui_ime_FindBihua(unsigned input,unsigned count_out)
{
    unsigned char prefix[6]={0};
    unsigned length=(unsigned char)native_runtime_strlen(input),lo=0,hi=1326;
    while(lo<=hi){
        unsigned mid=(lo+hi)>>1;
        table_prefix(IME_OFFSET(stroke)+(unsigned short)mid*7u,prefix,5);
        if(!native_runtime_strncmp(input,(unsigned)prefix,length)){
            while(mid){
                mid=(unsigned short)(mid-1u);
                table_prefix(IME_OFFSET(stroke)+(unsigned short)mid*7u,prefix,5);
                if(native_runtime_strncmp(input,(unsigned)prefix,length)){
                    mid=(unsigned short)(mid+1u);break;
                }
            }
            *(unsigned char*)count_out=native_gui_ime_BihuaCount((unsigned short)mid);
            return IME_OFFSET(stroke_text)+2u*table_pair(native_gui_ime_ReadCharacterTable(IME_OFFSET(stroke[0].first)+(unsigned short)mid*7u));
        }
        if(native_runtime_strcmp(input,(unsigned)prefix)<0)hi=(unsigned short)(mid-1u);
        else lo=(unsigned short)(mid+1u);
    }
    *(unsigned char*)count_out=0;return ~0u;
}

FN(native_gui_ime_FindWubi)
unsigned native_gui_ime_FindWubi(unsigned input,unsigned count_out)
{
    signed char *keys=(signed char*)input;
    if(keys[0]=='z')return ~0u;
    unsigned index=table_word((IME_OFFSET(wubi_start) - 2u*'a')+(unsigned)((int)keys[0]*2));
    if(keys[1]=='z')return ~0u;
    unsigned entries=0;
    if(keys[1]){
        unsigned group=((unsigned)((int)keys[0]-97)*52u)&131068u;
        unsigned offset=(IME_OFFSET(wubi_second) + 2u - 2u*'a')+group+(unsigned)((int)keys[1]*2);
        unsigned limit=table_word(offset),first=table_word(offset-2u);
        entries=(unsigned short)(limit-first);
        index=(unsigned short)(index+first);
        if(entries<=1)return ~0u;
    }else keys[2]=0;
    if(keys[2]){
        unsigned key=(unsigned short)((unsigned)(int)keys[2]<<8);
        if(keys[3])key=(unsigned short)(key+(int)keys[3]);
        unsigned char position=1;
        for(;;){
            if(position>entries)return ~0u;
            if(table_word(IME_OFFSET(wubi_suffix)+index*2u+(unsigned)position*2u)==key)break;
            position=(unsigned char)(position+1u);
        }
        index=(unsigned short)(index+position);
        if(position>entries)return ~0u;
    }
    unsigned base=table_word(IME_OFFSET(wubi_block)+(index>>4)*2u);
    unsigned p=native_gui_ime_ReadCharacterTable(IME_OFFSET(wubi_count)+(index&65520u));
    unsigned sum=0,n=index&15u;
    for(unsigned i=0;i<n;++i)sum=(unsigned short)(sum+*(unsigned char*)(p+i));
    *(unsigned char*)count_out=*(unsigned char*)(p+n);
    return IME_OFFSET(wubi_text)+2u*(base+sum);
}

FN(native_gui_ime_FindRelated)
unsigned native_gui_ime_FindRelated(unsigned short code,unsigned count_out)
{
    unsigned key=((unsigned)(code&255u)<<8)|(code>>8),lo=0,hi=2964;
    while(lo<=hi){
        unsigned mid=(lo+hi)>>1;
        unsigned p=native_gui_ime_ReadCharacterTable(IME_OFFSET(related)+mid*4u);
        unsigned entry=reversed_pair(p);
        if(key==entry){
            *(unsigned char*)count_out=native_gui_ime_RelatedCount((unsigned short)mid);
            return IME_OFFSET(related_text)+2u*table_pair(native_gui_ime_ReadCharacterTable(IME_OFFSET(related[0].first)+mid*4u));
        }
        if(key<entry){if(!mid)return ~0u;hi=(unsigned short)(mid-1u);}
        else lo=(unsigned short)(mid+1u);
    }
    return ~0u;
}

FN(native_gui_ime_ResetCharacterPage)
int native_gui_ime_ResetCharacterPage(void)
{
    native_gui_ime_CopyCharacters(0,10,IME_CANDIDATES_ADDR);
    *(volatile unsigned*)IME_RECOGNITION_ADDR(match)=0;
    *(volatile unsigned char*)IME_MODE_ADDR(count)=60;
    *(volatile unsigned char*)IME_MODE_ADDR(page)=0;
    return 1;
}
