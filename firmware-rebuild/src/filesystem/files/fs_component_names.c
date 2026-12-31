/* SPDX-License-Identifier: Apache-2.0 - original DOS component policies. */
#include "native_fs_stream_flags.h"
FT_FN(native_fs_parse_drive)
unsigned native_fs_parse_drive(ft_u32 path,short *drive)
{
    *drive=0;
    while(FT_B(path)==' ' || FT_B(path)==':')++path;
    if(FT_B(path+1)==':'){
        int letter=(signed char)FT_B(path);
        if((unsigned)(letter-'a')<=25)letter-=32;
        short value=(short)(letter-'A');*drive=value;
        if(value>=native_fs_drive_count || value<0)*drive=-1;
        path+=2;
    }
    return path;
}
FT_FN(native_fs_name_unit_count)
unsigned native_fs_name_unit_count(ft_u32 text)
{
    unsigned count=0;
    while(FT_B(text)){++count;text+=FT_B(text)>128?2:1;}
    return count;
}
FT_FN(native_fs_uppercase_oem)
unsigned native_fs_uppercase_oem(ft_u32 text)
{
    while(FT_B(text)){
        if((signed char)FT_B(text)<0){++text;if(!FT_B(text))break;}
        else{unsigned c=FT_B(text);if(((c-'a')&255)<=25)FT_OUT(text)=c-32;}
        ++text;
    }
    return 0;
}
FT_FN(native_fs_name_needs_lfn)
unsigned native_fs_name_needs_lfn(ft_u32 text)
{
    unsigned length=native_runtime_strlen(text),last=0;
    for(unsigned i=0;i<length;++i)if(FT_B(text+i)=='/' || FT_B(text+i)=='\\')last=i+1;
    text+=last;
    if(FT_B(text)=='.')return 1;
    unsigned count=0;
    while(FT_B(text) && FT_B(text)!='.'){
        unsigned c=FT_B(text);
        if(c>128 || ((c-'a')&255)<=25 || c==' ')return 1;
        ++count;++text;if(count>8)return 1;
    }
    if(!FT_B(text))return 0;
    ++text;count=0;
    while(FT_B(text)){
        unsigned c=FT_B(text);
        if(c>128 || ((c-'a')&255)<=25 || c==' ')return 1;
        ++count;++text;if(count>3)return 1;
    }
    return 0;
}
FT_FN(native_fs_split_short_name)
unsigned native_fs_split_short_name(ft_u32 text,ft_u32 base,ft_u32 extension)
{
    int dot=(signed char)(native_runtime_strlen(text)-1);
    while(FT_B(text+dot)!='.' && dot>0)dot=(signed char)(dot-1);
    if(!dot){for(unsigned i=0;i<3;++i)FT_OUT(extension+i)=' ';}
    else{
        int source=(signed char)(dot+1);unsigned used=0;
        while(used<3){
            unsigned c=FT_B(text+source);
            if(!c){FT_OUT(extension+used++)=' ';continue;}
            if(c>128 && used==2){FT_OUT(extension+2)=' ';used=3;break;}
            if(c==' '){source=(signed char)(source+1);continue;}
            FT_OUT(extension+used++)=c;source=(signed char)(source+1);
        }
    }
    FT_OUT(extension+3)=0;
    int source=0;unsigned used=0;
    while(used<8){
        unsigned c=FT_B(text+source);
        if(!c || (source==dot && source!=0)){FT_OUT(base+used++)=' ';continue;}
        if(c==' ' || c=='.'){source=(signed char)(source+1);continue;}
        FT_OUT(base+used++)=c;source=(signed char)(source+1);
    }
    FT_OUT(base+8)=0;
    native_fs_uppercase_oem(base);native_fs_uppercase_oem(extension);return 0;
}
FT_FN(native_fs_find_free_file_slot)
int native_fs_find_free_file_slot(void)
{
    for(unsigned i=0;i<FS_OPEN_SLOTS;++i)if(!native_fs_file_table[i])return i;
    return -1;
}
