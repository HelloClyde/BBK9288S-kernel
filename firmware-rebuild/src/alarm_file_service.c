/* SPDX-License-Identifier: Apache-2.0
 * Draft: ordinary paths retain original ordering; safety recovery branches
 * are candidates pending their separately recorded native prefix oracle.
 */
#include "alarm_service_abi.h"
AL_FN(native_alarm_WriteDefaults)
int native_alarm_WriteDefaults(void)
{
    alarm_settings_record record;
    /* Explicit deterministic file tail byte227: native copies an unwritten
     * private-stack byte here. Kept as a separate compatibility correction. */
    native_runtime_memset(AL_ADDR(&record),0,sizeof(record));
    record.date.year=2006;record.date.month=5;record.date.day=1;
    record.time.dayfrom1900=(unsigned short)((unsigned)native_alarm_DaysFromOrigin(2006,5,1)+0x6937u);
    record.label[0]=*(const volatile unsigned char*)0x221dd9cu;
    native_runtime_memcpy(AL_ADDR(record.path),AL_ADDR(AL_DEFAULT_LABEL),9);
    unsigned buffer=native_runtime_malloc(AL_FILE_BYTES);if(!buffer)return 0;
    native_runtime_memset(buffer,0,AL_FILE_BYTES);
    for(unsigned i=0;i<5;++i)native_runtime_memcpy(buffer+200u+i*228u,AL_ADDR(&record),228);
    _Alignas(4) time_settings_rtc_time daily={0,0,0,0xc0,0,0};
    for(unsigned i=0;i<3;++i)native_runtime_memcpy(buffer+1500u+i*8u,AL_ADDR(&daily),8);
    native_fs_mkdir((const char*)0x221ddacu);native_fs_mkdir((const char*)0x221ddb4u);
    struct u_FAT_FILE *file=native_fs_fopen(AL_PATH,AL_MODE_WB);unsigned long written=0;
    if(file){native_fs_fseek(file,0,0);written=native_fs_fwrite((const void*)buffer,AL_FILE_BYTES,1,file);native_fs_fclose(file);}
    native_runtime_free(buffer);return written!=0;
}
AL_FN(native_alarm_OpenSettings)
int native_alarm_OpenSettings(struct u_FAT_FILE **output)
{
    struct u_FAT_FILE *file=native_fs_fopen(AL_PATH,AL_MODE_RB);*output=file;
    if(file){
        native_fs_fseek(file,0,2);
        if(native_fs_ftell(file)==AL_FILE_BYTES)return 1;
        native_fs_fclose(file);native_fs_remove(AL_PATH);
    }
    /* Native success here means defaults were recreated, but not opened.
     * Return0 makes GetNewest stop before consuming the NULL/closed output.
     * Preserve the exact out-word; it is not a live FILE unless return1. */
    return native_alarm_WriteDefaults()?0:-1;
}
AL_FN(native_alarm_ValidateDailyTime)
int native_alarm_ValidateDailyTime(const volatile time_settings_rtc_time *time)
{
    unsigned attr=time->attr;
    if(time->hour<=23 && time->minute<=59 && ((attr&127u)>>5)<=2u && (attr>>7)==1u)return 1;
    native_fs_remove(AL_PATH);native_alarm_WriteDefaults();return 0;
}
AL_FN(native_alarm_CopyDirectoryPrefix)
char *native_alarm_CopyDirectoryPrefix(char *output,const char *path)
{
    native_runtime_strcpy(AL_ADDR(output),AL_ADDR(path));
    unsigned length=native_runtime_strlen(AL_ADDR(output));
    while(length && output[length-1]!='\\')--length;
    output[length]=0;return output;
}
AL_FN(native_alarm_CopyStem)
char *native_alarm_CopyStem(char *output,const char *path)
{
    unsigned length=native_runtime_strlen(AL_ADDR(path));
    unsigned copy=native_runtime_malloc(length+1u);
    /* Explicit safety candidate; no unchecked NULL strcpy. */
    if(!copy){output[0]=0;return 0;}
    native_alarm_CopyDirectoryPrefix((char*)copy,path);
    if(!*(char*)copy)native_runtime_strcpy(AL_ADDR(output),AL_ADDR(AL_DEFAULT_LABEL));
    else{
        char basename[200];unsigned prefix=native_runtime_strlen(copy);
        native_runtime_strcpy(AL_ADDR(basename),AL_ADDR(path+prefix));
        unsigned at=native_runtime_strlen(AL_ADDR(basename));
        unsigned dot=at;while(dot && basename[dot-1]!='.')--dot;
        /* Defined extensionless fallback; native loops below its buffer. */
        if(dot)basename[dot-1]=0;
        native_runtime_strcpy(AL_ADDR(output),AL_ADDR(basename));
    }
    native_runtime_free(copy);return output;
}
static unsigned terminated_within(const char *text,unsigned bytes)
{for(unsigned i=0;i<bytes;++i)if(!text[i])return 1;return 0;}
AL_FN(native_alarm_ValidateRecord)
int native_alarm_ValidateRecord(const struct native_alarm_settings_record *record)
{
    unsigned attr=record->time.attr;
    int valid=native_alarm_ValidDateTime(record->date.year,record->date.month,record->date.day,
        record->time.hour,record->time.minute,record->time.second);
    if(valid && ((attr&15u)>>1)<=4u && !(attr&128u) && terminated_within(record->path,200) &&
       native_runtime_strlen(AL_ADDR(record->path))<=199u && terminated_within(record->label,13) &&
       native_runtime_strlen(AL_ADDR(record->label))<=12u){
        char stem[200];
        if(!native_alarm_CopyStem(stem,record->path))return 0; /* resource exhaustion, preserve file */
        if(native_runtime_strlen(AL_ADDR(stem))<=99u)return 1;
    }
    native_fs_remove(AL_PATH);native_alarm_WriteDefaults();return 0;
}
