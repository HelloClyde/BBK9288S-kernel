#include "native_ros_flag_calls.h"
#include "native_interrupt_entry.h"
#include "native_retained_ram.h"
#include "native_key_scan_ram.h"
#include "native_board_registers.h"
#include "native_service_ram.h"
#include "native_boot_io.h"
#include "native_settings_record.h"
#include "usb_ram.h"
/* SPDX-License-Identifier: Apache-2.0
 * Stock minute alarm, activity counters, key tone, scheduler and tick IRQs.
 * Only CPU save/return sequences reside outside the C bodies. */
#include "native_gui_boot.h"
#include "rtc_driver_abi.h"
#include "physical_read_cpu.h"
#include "native_audio_input.h"

void native_ros_sys_clk(void);
void native_rtc_RestoreCounters(void);


C33_IRQ_BODY(native_timer_TickIRQ)
void native_timer_TickIRQ_body(void)
{
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[4]),6);
    ++native_gui_TickCount;
}

/* Pinned leaf. The compiler uses R10/R11 instead of the original R0/R1. */
C33_LEAF_IRQ(native_timer_TickIRQ)

C33_IRQ_BODY(native_timer_KeyToneIRQ)
void native_timer_KeyToneIRQ_body(void)
{
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[2]),2);
    unsigned previous=native_key_tone_ticks;
    if((int)previous>100){
        native_gui_power_StopKeyTone();
        native_key_tone_ticks=0;
    }else native_key_tone_ticks=previous+1u;
}
C33_TIMER_IRQ(native_timer_KeyToneIRQ)

C33_IRQ_BODY(native_timer_ClockIRQ)
void native_timer_ClockIRQ_body(void)
{
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[3]),2);
    (void)native_ros_iset_flg(1,0x100);
    native_ros_sys_clk();
}
C33_ROS_IRQ(native_timer_ClockIRQ)

/* A live counter is reread before decrement. The reload and expiry
 * indication occur on the interrupt after reaching zero. */
static __attribute__((always_inline)) inline void countdown(
    volatile struct BoardCountdown *timer,const volatile unsigned char *period)
{
    if(timer->remaining)--timer->remaining;
    else {
        timer->remaining=*period;
        timer->pending=1;
    }
}

C33_IRQ_BODY(native_rtc_MinuteIRQ)
void native_rtc_MinuteIRQ_body(void)
{
    BOOT_B(RTC_SUPPRESS_IRQ_FLAG)=1;
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.enable[7]),1);
    if(BOOT_B(RTC_MATCHED_ALARM_FLAG)){
        BOOT_B(RTC_MATCHED_ALARM_FLAG)=0;
        C33_RTC.alarm_control|=3;
        physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[7]),1);
    }else{
        if(!(C33_RTC.alarm_control&3)){
            native_rtc_RestoreCounters();
            physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[7]),1);
            C33_RTC.alarm_control|=3;
        }else{
            /* A fresh register read at 02004a1a tests the minute bit. */
            if(C33_RTC.alarm_control&1){
                (void)C33_RTC.second;
                unsigned minute=C33_RTC.minute;
                unsigned hour=C33_RTC.hour;
                unsigned day=C33_RTC.day_lo;
                day|=(unsigned)C33_RTC.day_hi<<8;
                if(BBK_RETAINED.alarm.time.dayfrom1900==day && BBK_RETAINED.alarm.time.minute==minute &&
                   BBK_RETAINED.alarm.time.hour==hour && (BBK_RETAINED.alarm.time.attr&1)){
                    physical_atomic_clear(BBK_RETAINED_ADDR(alarm.time.attr),0);
                    BBK_RETAINED.alarm_pending=1;
                }
            }
            C33_RTC.alarm_control|=3;
            physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[7]),1);
            if(USB_DEVICE.active){
                BBK_BOARD_AT.periodic.remaining=1;
                BBK_BOARD_AT.periodic.pending=0;
                BBK_BOARD_AT.auto_power.remaining=NATIVE_SETTINGS_AT.auto_power;
                BBK_BOARD_AT.auto_power.pending=0;
                BBK_BOARD_AT.standby.remaining=NATIVE_SETTINGS_AT.auto_backlight;
                BBK_BOARD_AT.standby.pending=0;
                BBK_BOARD_AT.backlight.remaining=NATIVE_SETTINGS_AT.backlight;
                BBK_BOARD_AT.backlight.pending=0;
            }else{
                if(BBK_BOARD_AT.periodic.remaining)--BBK_BOARD_AT.periodic.remaining;
                else {
                    BBK_BOARD_AT.periodic.remaining=1;
                    BBK_BOARD_AT.periodic.pending=1;
                }
                countdown(&BBK_BOARD_AT.auto_power,&NATIVE_SETTINGS_AT.auto_power);
                countdown(&BBK_BOARD_AT.standby,&NATIVE_SETTINGS_AT.auto_backlight);
                if(NATIVE_SETTINGS_AT.backlight)countdown(&BBK_BOARD_AT.backlight,&NATIVE_SETTINGS_AT.backlight);
            }
        }
        native_rtc_ArmNextMinute();
    }
    BOOT_B(RTC_SUPPRESS_IRQ_FLAG)=0;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.enable[7]),1);
}
C33_TIMER_IRQ(native_rtc_MinuteIRQ)

__attribute__((used,aligned(4),section(".bss.native_key_tone_ticks")))
__typeof__(native_key_tone_ticks) native_key_tone_ticks;
_Static_assert(sizeof(native_key_tone_ticks)==4,"native_key_tone_ticks extent");
