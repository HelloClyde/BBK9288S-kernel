/* SPDX-License-Identifier: Apache-2.0
 * Original stat/access policies, including partial output and error ordering.
 * Field access stays volatile because mapped input/output aliases are public
 * native behavior; full physical layouts are asserted against the SDK.
 */
#include "native_fs_name_workspace.h"
#include "native_fs_fat_errors.h"
#include "native_fs_stream_flags.h"
#include "fs_path_abi.h"
#include "fs_attributes_abi.h"
enum { FS_STAT_DIRECTORY = 0x4000 };
_Static_assert(offsetof(fs_path_stat_record,st_atime)==12 &&
               offsetof(fs_path_stat_record,st_mtime)==16 &&
               FS_OPEN_SLOTS==100,"stat timestamps and open file slots");

FT_FN(native_fs_read_clock_record)
unsigned native_fs_read_clock_record(fs_calendar_clock *record)
{
    fs_calendar_time_slot time;fs_calendar_date_slot date;
    native_runtime_memset((ft_u32)record,0,sizeof(*record));
    native_rtc_read_calendar_words((ft_u32)&time,(ft_u32)&date);
    record->second=time.second;record->minute=time.minute;record->hour=time.hour;
    record->day=date.value.day;record->month=date.value.month;record->weekday=date.value.week;
    record->year=date.value.year;
    return record->year;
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
    ft_u32 f=(ft_u32)file;
    volatile struct _stat *status=output;
    if(!f){native_fs_fat_errno=FS_FAT_STAT_FILE_UNAVAILABLE;return -1;}
    if(FS_FILE_VIEW(f).record.attributes&FS_ATTR_DIRECTORY){status->st_mode|=FS_STAT_DIRECTORY;status->st_size=0;}
    else{status->st_mode&=(ft_u16)~FS_STAT_DIRECTORY;status->st_size=FS_FILE_VIEW(f).record.file_size;}
    fs_calendar_clock clock;native_fs_read_clock_record(&clock);
    ft_u32 packed=fs_calendar_date(&clock);
    FS_FILE_VIEW(f).record.access_date=(ft_u16)packed;
    status->st_atime=native_fs_packed_time(0,(short)packed);
    status->st_mtime=native_fs_packed_time((short)FS_FILE_VIEW(f).record.write_time,(short)FS_FILE_VIEW(f).record.write_date);
    status->st_ctime=native_fs_packed_time((short)FS_FILE_VIEW(f).record.create_time,(short)FS_FILE_VIEW(f).record.create_date);
    return 0;
}

FT_FN(native_fs_stat_core)
int native_fs_stat_core(ft_u32 path,struct _stat *output)
{
    native_fs_fat_errno=FS_FAT_OK;
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    ft_fat_file *file=(ft_fat_file*)native_runtime_malloc(sizeof(ft_fat_file));
    if(!file){native_fs_fat_errno=FS_FAT_STAT_FILE_UNAVAILABLE;return -1;}
    native_runtime_memset((ft_u32)file,0,sizeof(ft_fat_file));
    ft_lfn_cursor where;short drive;
    ft_u32 component=native_fs_parse_drive(path,&drive);
    if(drive==-1){native_fs_fat_errno=FS_FAT_INVALID_DRIVE;native_runtime_free((ft_u32)file);return -1;}
    volatile struct _stat *status=output;
    if(FT_B(component)=='\\' && native_runtime_strlen(component)==1){
        status->st_mode|=FS_STAT_DIRECTORY;status->st_size=0;
        status->st_atime=0;status->st_mtime=0;status->st_ctime=0;
    }else if(native_fs_find_directory(file,path,&where,0)==-1){native_runtime_free((ft_u32)file);return -1;}
    else native_fs_stat_file(file,output);
    native_runtime_free((ft_u32)file);return 0;
}

FT_FN(native_fs_stat)
int native_fs_stat(char *path,struct _stat *output)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -1;}
    if(!path || !output)return -1;
    ft_u32 normalized=native_runtime_malloc(sizeof(NativeFatNameWorkspace));
    if(!normalized){native_fs_path_errno=1;return -1;}
    native_fs_path_errno=0;
    short drive=(short)native_fs_path_split_drive((ft_u32)path,normalized);
    if(drive==-1){native_runtime_free(normalized);return -1;}
    volatile struct _stat *status=output;
    status->st_dev=(ft_u16)drive;
    status->st_rdev=(ft_u16)drive;
    int result=native_fs_stat_core(normalized,output);
    native_fs_path_errno=native_fs_fat_errno;
    native_runtime_free(normalized);return result;
}

FT_FN(native_fs_cluster_is_open)
int native_fs_cluster_is_open(ft_fat_file *file)
{
    if(!file)return 0;
    for(unsigned i=0;i<FS_OPEN_SLOTS;++i){
        ft_u32 other=native_fs_file_table[i];
        if(other && FS_FILE_VIEW(file).record.first_cluster==FS_FILE_VIEW(other).record.first_cluster)return 1;
    }
    return 0;
}

FT_FN(native_fs_access_core)
int native_fs_access_core(ft_u32 path,int mode)
{
    ft_fat_file *file=(ft_fat_file*)native_runtime_malloc(sizeof(ft_fat_file));
    if(!file){native_fs_fat_errno=FS_FAT_NO_MEMORY;return -1;}
    native_runtime_memset((ft_u32)file,0,sizeof(ft_fat_file));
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
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return -2;}
    native_fs_fat_errno=FS_FAT_OK;
    native_ros_twai_sem(ROS_SEM_FILESYSTEM,ROS_SEM_WAIT_FOREVER);
    int result=native_fs_access_core((ft_u32)path,mode);
    native_ros_sig_sem(ROS_SEM_FILESYSTEM);return result;
}

FT_FN(native_fs_ftell)
long native_fs_ftell(struct u_FAT_FILE *stream)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return 0;}
    return (long)FS_FILE_VIEW(stream).position_bits;
}
FT_FN(native_fs_feof)
int native_fs_feof(struct u_FAT_FILE *stream)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return 1;}
    return FS_FILE_VIEW(stream).position_bits>=FS_FILE_VIEW(stream).record.file_size;
}
FT_FN(native_fs_ferror)
int native_fs_ferror(struct u_FAT_FILE *stream)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return 1;}
    return FS_FILE_VIEW(stream).flags&FS_STREAM_ERROR;
}
FT_FN(native_fs_clearerr)
void native_fs_clearerr(struct u_FAT_FILE *stream)
{
    if(!native_boot_ram_storage.initialized){native_fs_fat_errno=FS_FAT_NOT_INITIALIZED;return;}
    FS_FILE_VIEW(stream).flags&=(ft_u16)~FS_STREAM_ERROR;
}
