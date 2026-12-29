/* SPDX-License-Identifier: Apache-2.0 - alarm selection over the real file/RTC. */
#include "native_retained_ram.h"
#include "alarm_service_abi.h"
static void disable_selected(void){AL_CURRENT.attr&=(unsigned char)~1u;}
AL_FN(native_alarm_GetNewestAlarmInfo)
int native_alarm_GetNewestAlarmInfo(void)
{
    struct u_FAT_FILE *file;int opened=native_alarm_OpenSettings(&file);
    if(opened!=1){disable_selected();return opened;}
    _Alignas(4) time_settings_rtc_time choices[8];
    alarm_settings_record records[5];
    native_runtime_memset(AL_ADDR(choices),0,sizeof(choices));
    native_runtime_memset(AL_ADDR(records),0,sizeof(records));
    native_fs_fseek(file,1500,0);unsigned long daily_read=native_fs_fread(choices,24,1,file);
    native_fs_fseek(file,200,0);unsigned long record_read=native_fs_fread(records,1140,1,file);
    native_fs_fclose(file);
    /* The original proceeds through unwritten locals after short reads.
     * A legal I/O failure does not justify deleting the user's alarm file. */
    if(daily_read!=1 || record_read!=1){disable_selected();return 0;}
    for(unsigned i=0;i<3;++i)if(!native_alarm_ValidateDailyTime(&choices[i])){disable_selected();return 0;}
    for(unsigned i=0;i<5;++i){
        if(!native_alarm_ValidateRecord(&records[i])){disable_selected();return 0;}
        native_runtime_memcpy(AL_ADDR(&choices[i+3]),AL_ADDR(&records[i].time),8);
    }
    _Alignas(4) time_settings_rtc_time now={0};_Alignas(4) time_settings_rtc_date date={0};
    native_rtc_GetCurrDateTime(&now,&date);
    for(unsigned i=0;i<8;++i){
        unsigned attr=choices[i].attr;
        if((attr&192u)==64u || (attr&128u)){
            choices[i].dayfrom1900=now.dayfrom1900;
            if(!native_alarm_TimeAfter(&choices[i],&now)){
                choices[i].dayfrom1900=(unsigned short)(choices[i].dayfrom1900+1u);
                if(choices[i].dayfrom1900==54422u)choices[i].dayfrom1900=0;
            }
        }
    }
    int have=0,selected=-1;
    for(unsigned i=0;i<8;++i){
        if((choices[i].attr&1u) && native_alarm_TimeAfter(&choices[i],&now)){
            if(!have || native_alarm_TimeAfter(&AL_CURRENT,&choices[i])){
                native_runtime_memcpy(BBK_RETAINED_ADDR(alarm.time),AL_ADDR(&choices[i]),8);have=1;selected=(int)i;
            }
        }
    }
    if(selected==-1){
        for(unsigned i=0;i<8;++i)if(choices[i].attr&1u){
            if(!have || native_alarm_TimeAfter(&AL_CURRENT,&choices[i])){
                native_runtime_memcpy(BBK_RETAINED_ADDR(alarm.time),AL_ADDR(&choices[i]),8);have=1;selected=(int)i;
            }
        }
    }
    if(selected==-1){disable_selected();return 0;}
    return 1;
}
