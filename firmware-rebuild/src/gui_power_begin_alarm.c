/* SPDX-License-Identifier: Apache-2.0
 * Complete original 0206732C..020675F8 algorithm.
 * Unproduced local/short-read/racing alarm domains are not filled with zeros.
 */
#include "native_fault_alarm_rom.h"
#include "native_retained_ram.h"
#include "native_screen_layout.h"
#include "native_service_ram.h"
#include "native_gui_power_begin_alarm.h"

BEGIN_ALARM_FN(native_gui_power_BeginAlarm)
int native_gui_power_BeginAlarm(int selector)
{
    _Alignas(4) time_settings_rtc_date date;
    _Alignas(4) time_settings_rtc_time time;
    alarm_settings_record record;
    char rows[3][20];
    native_rtc_GetCurrDateTime(&time,&date);
    if(selector==0){
        native_runtime_strcpy(BEGIN_ALARM_ADDR(rows[0]),BBK_ALARM_FIELD(review_today));
        unsigned position=native_alarm_Dispatch.position;
        unsigned quotient=native_runtime_map_divide(position,5u)+1u;
        unsigned remainder=native_runtime_signed_remainder(position,5u)+1u;
        native_runtime_sprintf(rows[1],(const char *)BBK_ALARM_FIELD(review_group),quotient,remainder);
        native_runtime_sprintf(rows[2],(const char *)BBK_ALARM_FIELD(month_day),(unsigned)date.month,(unsigned)date.day);
        native_alarm_Dispatch.pending=1u;
    }else{
        if(BBK_RETAINED.alarm.time.dayfrom1900!=time.dayfrom1900)return 0;
        if(BBK_RETAINED.alarm.hour_minute!=(unsigned short)((unsigned)time.hour|((unsigned)time.minute<<8)))return 0;
        if(BBK_RETAINED.alarm.time.attr&128u){
            native_runtime_strcpy(BEGIN_ALARM_ADDR(rows[0]),BBK_ALARM_FIELD(daily));
            unsigned level=((BBK_RETAINED.alarm.time.attr&127u)>>5)+1u;
            native_runtime_sprintf(rows[1],(const char *)BBK_ALARM_FIELD(repeat),level);
            native_runtime_sprintf(rows[2],(const char *)BBK_ALARM_FIELD(hour_minute),(unsigned)time.hour,(unsigned)time.minute);
            native_gui_power_PlayDefaultAlarm();
            native_alarm_Dispatch.pending=0u;
        }else{
            unsigned index=(BBK_RETAINED.alarm.time.attr&15u)>>1;
            if(native_gui_power_LoadAlarmRecord(&record,index)!=1)return -1;
            if(((unsigned)record.time.hour|((unsigned)record.time.minute<<8))!=
               ((unsigned)time.hour|((unsigned)time.minute<<8)))return 0;
            unsigned eligible=(record.time.attr&192u)==64u;
            if(!eligible && record.date.year==date.year && record.date.month==date.month){
                record.date.day=date.day;
                eligible=date.day!=0;
            }
            if(!eligible)return 0;
            native_runtime_strcpy(BEGIN_ALARM_ADDR(rows[0]),BBK_ALARM_FIELD(due));
            native_runtime_sprintf(rows[1],(const char *)BBK_ALARM_FIELD(hour_minute),(unsigned)time.hour,(unsigned)time.minute);
            native_runtime_strcpy(BEGIN_ALARM_ADDR(rows[2]),BEGIN_ALARM_ADDR(record.label));
        }
    }
    unsigned rotated=BEGIN_ALARM_W(BBK_LCD_MODE_ADDR);
    volatile unsigned char *framebuffer=(volatile unsigned char *)BEGIN_ALARM_W(BBK_LCD_SHADOW_ADDR);
    if(!rotated){
        native_input_BlitCalibrationBox(framebuffer,20,50,120,80,(const unsigned char *)BBK_ALARM_FIELD(panel));
        for(unsigned row=0;row<=2u;++row){
            unsigned length=native_runtime_strlen(BEGIN_ALARM_ADDR(rows[row]));
            native_input_DrawCalibrationText(80u-length*4u,60u+row*22u,(const unsigned char *)rows[row]);
        }
    }else{
        native_input_BlitCalibrationBox(framebuffer,60,40,120,80,(const unsigned char *)BBK_ALARM_FIELD(panel));
        for(unsigned row=0;row<=2u;++row){
            unsigned length=native_runtime_strlen(BEGIN_ALARM_ADDR(rows[row]));
            native_input_DrawCalibrationText(120u-length*4u,50u+row*22u,(const unsigned char *)rows[row]);
        }
    }
    if(selector==-1 && !(BBK_RETAINED.alarm.time.attr>>7))native_gui_power_PlayAlarmPath(record.path);
    return 1;
}
