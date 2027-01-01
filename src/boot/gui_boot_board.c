#include "native_clock_display.h"
#include "native_retained_ram.h"
#include "native_key_scan_ram.h"
#include "native_board_registers.h"
#include "native_service_ram.h"
#include "native_boot_io.h"
#include "native_battery_state.h"
#include "native_settings_record.h"
#include "usb_ram.h"
/* SPDX-License-Identifier: Apache-2.0 - 9288S board initialization. */
#include "native_gui_boot.h"
#include "physical_read_cpu.h"
#include "native_runtime_soft.h"
#include "rtc_driver_abi.h"

BOOT_FN(native_gui_boot_ReadMarker)
unsigned native_gui_boot_ReadMarker(void)
{
    return native_gui_TickCount;
}

BOOT_FN(native_gui_boot_ConfigureTimer)
void native_gui_boot_ConfigureTimer(void)
{
    C33_CLOCKS[9]=15;
    C33_TIMERS[2].control=2;
    C33_INTERRUPT.priority[7]&=0xf0;
    C33_INTERRUPT.priority[7]|=3;
    C33_TIMERS[2].second=0x124;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[3]),2);
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.enable[3]),2);
    physical_atomic_set(C33_REG_ADDR(C33_TIMERS[2].control),0);
}

BOOT_FN(native_gui_boot_InitFlags)
unsigned native_gui_boot_InitFlags(void)
{
    native_gui_BootResetWord=0;
    BBK_RETAINED.dictionary_installed=0;
    BBK_BOARD_AT.allow_power=1;
    BBK_BOARD_AT.enabled=1;
    native_key_hold.audio_pending=0;
    BBK_RETAINED.restart_flag=0;
    USB_DEVICE.active=0;
    return 0;
}

BOOT_FN(native_backlight_init)
void native_backlight_init(void)
{
    physical_atomic_clear(C33_REG_ADDR(BBK_PEN_SELECT),3);
    physical_atomic_set(C33_REG_ADDR(C33_PORTS.pins[10]),3);
    physical_atomic_set(C33_REG_ADDR(C33_PORTS.pins[9]),3);
}

/* Read the four threshold bytes in reverse order. The soft-float functions
 * take IEEE 754 register words, with a separate rounding at each step.
 * Scale by 1023. Do not clamp out-of-range retained bytes: the stock
 * conversion can exceed 1023. A zero byte produces 309 in this runtime. */
enum {
    BATTERY_LIMIT_COUNT=sizeof(BBK_RETAINED.battery_thresholds),
    RTC_SIGNATURE_BYTES=sizeof(BBK_RETAINED.signature),
    BATTERY_HUNDRED=0x42c80000u,      /* 100.0f */
    BATTERY_REFERENCE=0x40533333u,    /* 3.3f */
    BATTERY_ADC_SCALE=0x447fc000u     /* 1023.0f */
};
_Static_assert(BATTERY_LIMIT_COUNT==4 &&
    sizeof(native_gui_BatteryLimits)==BATTERY_LIMIT_COUNT*sizeof(unsigned),
    "retained threshold byte to ADC word mapping");
_Static_assert(RTC_SIGNATURE_BYTES==sizeof(BBK_CLOCK_DISPLAY.rtc_signature),
    "retained RTC signature length");

BOOT_FN(native_gui_boot_BatteryLimits)
int native_gui_boot_BatteryLimits(void)
{
    int limit=0;
    native_gui_BatteryState=0;
    for(unsigned i=0;i<BATTERY_LIMIT_COUNT;i++){
        unsigned bits=native_soft_int_to_float(BOOT_B(BBK_RETAINED_ADDR(battery_thresholds[BATTERY_LIMIT_COUNT-1])-i)+100);
        bits=native_soft_float_div(bits,BATTERY_HUNDRED);
        bits=native_soft_float_div(bits,BATTERY_REFERENCE);
        bits=native_soft_float_mul(bits,BATTERY_ADC_SCALE);
        limit=native_soft_float_to_int(bits);
        native_gui_BatteryLimits[i]=(unsigned)limit;
    }
    return limit;
}

BOOT_FN(native_gui_boot_Delay)
unsigned native_gui_boot_Delay(unsigned ticks)
{
    for(unsigned t=0;t<(unsigned short)ticks;t++)
        for(unsigned i=0;i<4000;i++)
            __asm__ volatile("nop":::"memory");
    return 0;
}

BOOT_FN(native_gui_boot_HasRTCSignature)
unsigned native_gui_boot_HasRTCSignature(void)
{
    for(unsigned i=0;i<RTC_SIGNATURE_BYTES;i++){
        unsigned actual=BOOT_B(BBK_RETAINED_ADDR(signature)+i);
        if(actual!=BOOT_B(BBK_CLOCK_ADDR(rtc_signature)+i))return 0;
    }
    return 1;
}

BOOT_FN(native_gui_boot_SetRTCSignature)
unsigned native_gui_boot_SetRTCSignature(void)
{
    for(unsigned i=0;i<RTC_SIGNATURE_BYTES;i++)BOOT_B(BBK_RETAINED_ADDR(signature)+i)=BOOT_B(BBK_CLOCK_ADDR(rtc_signature)+i);
    return RTC_SIGNATURE_BYTES;
}

BOOT_FN(native_gui_boot_InitRTC)
void native_gui_boot_InitRTC(void)
{
    BBK_BOARD_AT.periodic.remaining=1;
    BBK_BOARD_AT.periodic.pending=0;
    BBK_BOARD_AT.auto_power.remaining=native_settings_Record.auto_power;
    BBK_BOARD_AT.auto_power.pending=0;
    BBK_BOARD_AT.standby.remaining=native_settings_Record.auto_backlight;
    BBK_BOARD_AT.standby.pending=0;
    BBK_BOARD_AT.backlight.remaining=native_settings_Record.backlight;
    BBK_BOARD_AT.backlight.pending=0;
    if(BBK_RETAINED.boot_marker==0xaau){
        C33_RTC.counter_control=0;
        physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.enable[7]),1);
        native_rtc_ArmNextMinute();
        return;
    }
    native_runtime_memset(BBK_RETAINED_ADDR(alarm.time),0,8);
    BBK_RETAINED.alarm_pending=0;
    _Alignas(4) time_settings_rtc_time current;
    _Alignas(4) time_settings_rtc_date date;
    native_rtc_GetCurrDateTime(&current,&date);
    C33_RTC.counter_control=0;
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.enable[7]),1);
    C33_RTC.counter_control=2;
    for(unsigned reg=C33_REG_ADDR(C33_RTC.second);reg<=C33_REG_ADDR(C33_RTC.day_hi);reg++)RTC_B(reg)=0;
    C33_RTC.alarm_control|=0xe3u;
    physical_atomic_set(C33_REG_ADDR(C33_RTC.alarm_control),4);
    physical_atomic_set(C33_REG_ADDR(C33_RTC.alarm_control),2);
    physical_atomic_set(C33_REG_ADDR(C33_RTC.alarm_control),3);
    physical_atomic_clear(C33_REG_ADDR(C33_RTC.alarm_control),4);
    C33_RTC.alarm_control|=3;
    C33_INTERRUPT.priority[11]=5;
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.enable[7]),1);
    C33_RTC.counter_control=1;
    _Alignas(4) time_settings_rtc_time chosen;
    _Alignas(4) time_settings_rtc_date chosen_date;
    unsigned reset=!native_gui_boot_HasRTCSignature();
    if(reset)native_gui_boot_SetRTCSignature();
    native_runtime_memcpy((unsigned)&chosen,reset?BBK_CLOCK_ADDR(reset_time):(unsigned)&current,sizeof chosen);
    native_runtime_memcpy((unsigned)&chosen_date,reset?BBK_CLOCK_ADDR(reset_date):(unsigned)&date,sizeof chosen_date);
    native_rtc_SetCurrDateTime(chosen,chosen_date);
    if(reset)BOOT_B(BBK_IO_BOARD_RESET_SEEN)=1;
}

__attribute__((used,aligned(4),section(".bss.native_gui_BatteryLimits")))
__typeof__(native_gui_BatteryLimits) native_gui_BatteryLimits;
_Static_assert(sizeof(native_gui_BatteryLimits)==16,"gui_BatteryLimits extent");

__attribute__((used,aligned(4),section(".bss.native_gui_BootResetWord")))
__typeof__(native_gui_BootResetWord) native_gui_BootResetWord;
_Static_assert(sizeof(native_gui_BootResetWord)==4,"gui_BootResetWord extent");
