/* SPDX-License-Identifier: Apache-2.0
 * Complete OEM/UCS2 pair conversion and directory-name presentation service.
 * The NLS arrays are typed immutable ROM data, never retained code providers.
 */
#include "native_fs_directory_records.h"
#include "fs_name_abi.h"
FN(native_fs_oem_to_ucs)
unsigned native_fs_oem_to_ucs(unsigned input)
{
    if(input<=128)return input;
    unsigned low=input&255,high=(input&65535)>>8;
    for(unsigned i=0;i<native_fs_nls_oem_count;++i){
        const fn_range *range=&native_fs_nls_oem_ranges[i];
        unsigned first=(fn_u16)range->first,last=(fn_u16)range->last;
        if(low<(first&255)||low>(last&255)||high<(first>>8)||high>(last>>8))continue;
        unsigned rows=(last>>8)-(first>>8)+1;
        unsigned index=(low-(first&255))*rows+high-(first>>8);
        const fn_u8 *table=(const fn_u8*)native_fs_nls_oem_data+range->offset;
        return *(const fn_u16*)(table+2*index);
    }
    return 0xa1a5;
}
FN(native_fs_ucs_to_oem)
unsigned native_fs_ucs_to_oem(unsigned input)
{
    if(input<=128)return input;
    for(unsigned i=0;i<native_fs_nls_ucs_count;++i){
        const fn_range *range=&native_fs_nls_ucs_ranges[i];
        if(input<range->first||input>range->last)continue;
        const fn_u8 *table=(const fn_u8*)native_fs_nls_ucs_data+range->offset;
        unsigned packed=*(const fn_u16*)(table+2*(input-range->first));
        return ((packed&255)<<8)|(packed>>8);
    }
    return 0xa1a5;
}
FN(native_fs_oem_pair)
void native_fs_oem_pair(unsigned first,unsigned second,fn_u8 *high,fn_u8 *low)
{
    unsigned result=native_fs_oem_to_ucs((first&255)|((second&255)<<8))&65535;
    OUT(low)=result;OUT(high)=result>>8;
}
FN(native_fs_oem_pair_high)
unsigned native_fs_oem_pair_high(unsigned first,unsigned second)
{ fn_u8 high,low;native_fs_oem_pair(first,second,&high,&low);return high; }
FN(native_fs_oem_pair_low)
unsigned native_fs_oem_pair_low(unsigned first,unsigned second)
{ fn_u8 high,low;native_fs_oem_pair(first,second,&high,&low);return low; }
FN(native_fs_ucs_pair)
void native_fs_ucs_pair(unsigned high,unsigned low,fn_u8 *first,fn_u8 *second)
{
    unsigned result=native_fs_ucs_to_oem((low&255)|((high&255)<<8))&65535;
    OUT(first)=result>>8;OUT(second)=result;
}
FN(native_fs_ucs_pair_first)
unsigned native_fs_ucs_pair_first(unsigned high,unsigned low)
{ fn_u8 first,second;native_fs_ucs_pair(high,low,&first,&second);return first; }
FN(native_fs_ucs_pair_second)
unsigned native_fs_ucs_pair_second(unsigned high,unsigned low)
{ fn_u8 first,second;native_fs_ucs_pair(high,low,&first,&second);return second; }

FN(native_fs_short_name_to_text)
void native_fs_short_name_to_text(const fn_u8 *entry,fn_u8 *output)
{
    unsigned used=0,index=0;
    if(B(entry)!=' '){
        do{OUT(output+used)=B(entry+index);++index;++used;}
        while(index<=7 && B(entry+index)!=' ');
    }
    OUT(output+used)='.';++used;index=0;
    if(B(entry+FS_SHORT(extension))!=' '){
        do{OUT(output+used)=B(entry+FS_SHORT(extension)+index);++index;++used;}
        while(index<=2 && B(entry+FS_SHORT(extension)+index)!=' ');
    }
    if(B(output+used-1)=='.')OUT(output+used-1)=0;
    else OUT(output+used)=0;
}
FN(native_fs_name_to_oem)
void native_fs_name_to_oem(const void *name,fn_u8 *output,unsigned flags)
{
    const fn_u8 *input=name;
    unsigned source=0,used=0;
    if(!(flags&255)){
        while(B(input+source)){OUT(output+source)=B(input+source);++source;}
        OUT(output+source)=0;return;
    }
    while(B(input+source)||B(input+source+1)){
        if(!B(input+source+1)&&B(input+source)<=128){
            OUT(output+used)=B(input+source);
        }else{
            OUT(output+used)=native_fs_ucs_pair_first(B(input+source+1),B(input+source));
            ++used;
            /* Reload after the first output store: input/output may alias. */
            OUT(output+used)=native_fs_ucs_pair_second(B(input+source+1),B(input+source));
        }
        source+=2;++used;
    }
    OUT(output+used)=0;
}
