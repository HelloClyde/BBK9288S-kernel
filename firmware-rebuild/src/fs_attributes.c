/* SPDX-License-Identifier: Apache-2.0
 * Original stat/access policies, including partial output and error ordering.
 * Field access stays volatile because mapped input/output aliases are public
 * native behavior; full physical layouts are asserted against the SDK.
 */
#include "fs_attributes_abi.h"
FT_FN(native_fs_read_clock_record)
unsigned native_fs_read_clock_record(ft_u16 *record)
{
    unsigned char time[8],date[8];
    native_runtime_memset((ft_u32)record,0,14);
    native_rtc_read_calendar((ft_u32)time,(ft_u32)date);
    record[0]=time[2];record[1]=time[1];record[2]=time[0];
    record[3]=date[3];record[4]=date[2];record[5]=date[4];
    record[6]=*(ft_u16*)date;
    return record[6];
}

FT_FN(native_fs_packed_time)
unsigned native_fs_packed_time(short packed_time,short packed_date)
{
    unsigned char months[12];
    native_runtime_memcpy((ft_u32)months,(ft_u32)native_fs_month_days,12);
    unsigned date=(unsigned)(int)packed_date,time=(unsigned)(int)packed_time;
    unsigned month=(date&0x1e0u)>>5;
    int year=(int)((date&0xfe00u)>>9)+1980;
    unsigned seconds=(time&31u)*2u+((time&0x7e0u)>>5)*60u+((time&0xf800u)>>11)*3600u;
    unsigned days=0;
    for(unsigned y=1970;y<(unsigned)year;++y)
        if(y%400u==0u || ((y&3u)==0u && y%100u!=0u))++days;
    days+=(unsigned)(year-1970)*365u;
    if(month>2u && (year%400==0 || ((year&3)==0 && year%100!=0)))++days;
    for(unsigned m=1;m<month;++m)days+=months[m-1];
    days=days-1u+(date&31u);
    return seconds+days*86400u-28800u;
}

FT_FN(native_fs_stat_file)
int native_fs_stat_file(ft_fat_file *file,struct _stat *output)
{
    ft_u32 f=(ft_u32)file,o=(ft_u32)output;
    if(!f){native_fs_fat_errno=20;return -1;}
    if(FT_B(f+15)&0x10){FA_H(o+2)|=0x4000;FA_W(o+8)=0;}
    else{FA_H(o+2)&=0xbfff;FA_W(o+8)=FA_W(f+32);}
    ft_u16 clock[7];native_fs_read_clock_record(clock);
    ft_u32 packed=((ft_u32)clock[6]-1980u)*512u+(ft_u32)clock[4]*32u+clock[3];
    FA_H(f+22)=(ft_u16)packed;
    FA_W(o+12)=native_fs_packed_time(0,(short)packed);
    FA_W(o+16)=native_fs_packed_time((short)FA_H(f+26),(short)FA_H(f+28));
    FA_W(o+20)=native_fs_packed_time((short)FA_H(f+18),(short)FA_H(f+20));
    return 0;
}

FT_FN(native_fs_stat_core)
int native_fs_stat_core(ft_u32 path,struct _stat *output)
{
    native_fs_fat_errno=0;
    if(!native_fs_initialized){native_fs_fat_errno=16;return -1;}
    ft_fat_file *file=(ft_fat_file*)native_runtime_malloc(80);
    if(!file){native_fs_fat_errno=20;return -1;}
    native_runtime_memset((ft_u32)file,0,80);
    ft_lfn_cursor where;short drive;
    ft_u32 component=native_fs_parse_drive(path,&drive);
    if(drive==-1){native_fs_fat_errno=9;native_runtime_free((ft_u32)file);return -1;}
    ft_u32 o=(ft_u32)output;
    if(FT_B(component)=='\\' && native_runtime_strlen(component)==1){
        FA_H(o+2)|=0x4000;FA_W(o+8)=0;FA_W(o+12)=0;FA_W(o+16)=0;FA_W(o+20)=0;
    }else if(native_fs_find_directory(file,path,&where,0)==-1){native_runtime_free((ft_u32)file);return -1;}
    else native_fs_stat_file(file,output);
    native_runtime_free((ft_u32)file);return 0;
}

FT_FN(native_fs_stat)
int native_fs_stat(char *path,struct _stat *output)
{
    if(!native_fs_initialized){native_fs_fat_errno=16;return -1;}
    if(!path || !output)return -1;
    ft_u32 normalized=native_runtime_malloc(522);
    if(!normalized){native_fs_path_errno=1;return -1;}
    native_fs_path_errno=0;
    short drive=(short)native_fs_path_split_drive((ft_u32)path,normalized);
    if(drive==-1){native_runtime_free(normalized);return -1;}
    FA_H((ft_u32)output)=(ft_u16)drive;FA_H((ft_u32)output+4)=(ft_u16)drive;
    int result=native_fs_stat_core(normalized,output);
    native_fs_path_errno=native_fs_fat_errno;
    native_runtime_free(normalized);return result;
}

FT_FN(native_fs_cluster_is_open)
int native_fs_cluster_is_open(ft_fat_file *file)
{
    if(!file)return 0;
    for(unsigned i=0;i<100;++i){
        ft_u32 other=native_fs_file_table[i];
        if(other && FA_H((ft_u32)file+30)==FA_H(other+30))return 1;
    }
    return 0;
}

FT_FN(native_fs_access_core)
int native_fs_access_core(ft_u32 path,int mode)
{
    ft_fat_file *file=(ft_fat_file*)native_runtime_malloc(80);
    if(!file){native_fs_fat_errno=1;return -1;}
    native_runtime_memset((ft_u32)file,0,80);
    int result;ft_lfn_cursor where;
    if((FT_B(path)=='\\' || FT_B(path)=='/') && FT_B(path+1)==0)result=0;
    else{
        result=native_fs_find_directory(file,path,&where,0);
        if(result==0 && (mode==2 || mode==6) && native_fs_cluster_is_open(file))result=-1;
    }
    native_runtime_free((ft_u32)file);return result;
}

FT_FN(native_fs_access)
int native_fs_access(const char *path,int mode)
{
    if(!native_fs_initialized){native_fs_fat_errno=16;return -2;}
    native_fs_fat_errno=0;
    native_ros_twai_sem(1,-1);
    int result=native_fs_access_core((ft_u32)path,mode);
    native_ros_sig_sem(1);return result;
}

FT_FN(native_fs_ftell)
long native_fs_ftell(struct u_FAT_FILE *stream)
{
    if(!native_fs_initialized){native_fs_fat_errno=16;return 0;}
    return (long)FA_W((ft_u32)stream+56);
}
FT_FN(native_fs_feof)
int native_fs_feof(struct u_FAT_FILE *stream)
{
    if(!native_fs_initialized){native_fs_fat_errno=16;return 1;}
    return FA_W((ft_u32)stream+56)>=FA_W((ft_u32)stream+32);
}
FT_FN(native_fs_ferror)
int native_fs_ferror(struct u_FAT_FILE *stream)
{
    if(!native_fs_initialized){native_fs_fat_errno=16;return 1;}
    return FA_H((ft_u32)stream+62)&0x1000;
}
FT_FN(native_fs_clearerr)
void native_fs_clearerr(struct u_FAT_FILE *stream)
{
    if(!native_fs_initialized){native_fs_fat_errno=16;return;}
    FA_H((ft_u32)stream+62)&=0xefff;
}
