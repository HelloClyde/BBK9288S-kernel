/* SPDX-License-Identifier: Apache-2.0
 * Factory launcher power transition, 0200867c..02008754. The inherited
 * symbol name describes only its first call. Power policy is in C. */
#include "native_iram_layout.h"
#include "native_power_registers.h"
#include "native_settings_record.h"
#include "time_settings_rtc_types.h"
#include "native_runtime.h"
#include "native_audio_control.h"
#include "physical_read_cpu.h"
void native_rtc_SetAlarmTime(time_settings_rtc_time);
void native_rtc_ClearAlarmIRQ(void);

#define LAUNCH_FN(n) __attribute__((used,noinline,section(".c_" #n)))

unsigned native_settings_WriteRecord(unsigned);
void native_gui_boot_TouchCommand(unsigned);
unsigned native_gui_boot_TouchRead(void);
int native_alarm_GetNewestAlarmInfo(void);
int native_fs_flush_cache(void);
void native_launcher_iram_EnterPower(unsigned);

static __attribute__((always_inline)) inline void read_alarm_fields(void)
{
    (void)BBK_RETAINED.alarm.time.hour;
    (void)BBK_RETAINED.alarm.time.minute;
    (void)BBK_RETAINED.alarm.time.dayfrom1900;
    (void)BBK_RETAINED.alarm.time.attr;
}

__attribute__((used,noinline,section(".c_body_native_launcher_backend_audio")))
void native_launcher_backend_audio_body(void)
{
    (void)native_audio_CloseAll();
    (void)native_settings_WriteRecord((unsigned)&native_settings_Record);
    physical_atomic_clear(C33_REG_ADDR(C33_PORTS.pins[5]),1);
    native_gui_boot_TouchCommand(0x91u);
    (void)native_gui_boot_TouchRead();
    physical_atomic_set(C33_REG_ADDR(C33_PORTS.pins[5]),1);
    (void)native_alarm_GetNewestAlarmInfo();
    read_alarm_fields();
    if (BBK_RETAINED.alarm.time.attr&1u) {
        _Alignas(4) time_settings_rtc_time alarm;
        native_runtime_memcpy((unsigned)&alarm,BBK_RETAINED_ADDR(alarm.time),sizeof(alarm));
        native_rtc_SetAlarmTime(alarm);
    } else {
        C33_RTC.alarm_control|=3u;
        native_rtc_ClearAlarmIRQ();
    }
    read_alarm_fields();
    (void)native_fs_flush_cache();
}

/* Executed with interrupts masked on the internal stack. Both source and
 * destination are volatile, exactly 849 words starting at linker ROM data.
 * No generic memcpy here: the original copy makes no additional calls. */
__attribute__((used,noinline))
void native_launcher_power_Stage(void)
{
    const volatile unsigned *src=(const volatile unsigned *)BBK_WAKE_LOAD;
    volatile unsigned *dst=(volatile unsigned *)BBK_WAKE_RUN;
    do {
        *dst++=*src++;
    } while((unsigned)dst<BBK_WAKE_END);
}

/* R1 carries the shutdown reason across the first call on the old
 * stack and the staging call on the IRAM stack. The CPU frame check
 * requires PSR=0 before the switch, and exactly one shared CALL slot at
 * 0x3f7c. The new stack supplies R0, R1 and the final return address.
 * Keep LD.UB in the fixed prefix. A C cast emits EXT and AND instead. */
LAUNCH_FN(native_launcher_backend_audio)
void native_launcher_backend_audio(unsigned mode)
{
    register unsigned reason __asm__("r1");
    __asm__ volatile("sub %%sp, 2\nld.ub %0, %1"
                     : "=r"(reason) : "r"(mode) : "memory");
    native_launcher_backend_audio_body();
    register unsigned scratch __asm__("r4")=0;
    __asm__ volatile("ld.w %%psr, %0" :: "r"(scratch) : "cc","memory");
    scratch=BBK_IRAM_SYSTEM_SP;
    __asm__ volatile("ld.w %%sp, %0" :: "r"(scratch) : "memory");
    native_launcher_power_Stage();
    __asm__ volatile("" : "+r"(reason));
    native_launcher_iram_EnterPower(reason);
    __asm__ volatile("add %%sp, 2" ::: "memory");
}
