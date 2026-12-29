/* SPDX-License-Identifier: Apache-2.0
 * Shared key-wake vectors and hardware key debounce timer. */
#include "native_ros_flag_calls.h"
#include "native_interrupt_entry.h"
#include "native_key_scan_ram.h"
#include "native_boot_io.h"
#include "native_settings_record.h"
#include "native_gui_boot.h"
#include "physical_read_cpu.h"
#include "native_audio_input.h"

#define KEY_STATE BOOT_B(BBK_IO_POINTER_KEY_STATE)

static __attribute__((always_inline)) inline void start_timer(void)
{
    physical_atomic_set(0x40285u,1);
    physical_atomic_set(0x40164u,1);
    physical_atomic_set(0x40275u,1);
    physical_atomic_set(0x40164u,0);
}

C33_IRQ_BODY(native_timer_KeyWakeIRQ)
void native_timer_KeyWakeIRQ_body(void)
{
    physical_atomic_clear(0x40270u,4);
    BOOT_B(0x40277u)&=0xf3u;
    BOOT_B(0x40287u)|=0x0cu;
    physical_atomic_set(0x40280u,4);
    start_timer();
}

C33_LEAF_IRQ(native_timer_KeyWakeIRQ)

static __attribute__((always_inline)) inline void resume_wake(void)
{
    BOOT_B(0x40287u)|=0x0cu;
    physical_atomic_set(0x40280u,4);
    physical_atomic_set(0x40270u,4);
    BOOT_B(0x40277u)|=0x0cu;
}
static __attribute__((always_inline)) inline unsigned read_keys(void)
{
    unsigned low=BOOT_B(0x402c1u)&15u;
    return low | (BOOT_B(0x402d1u)&0x30u);
}
static __attribute__((always_inline)) inline void reset_inactivity(void)
{
    BOOT_B(BBK_IO_BOARD_INTERVAL2)=native_settings_Record.auto_power;
    BOOT_B(BBK_IO_BOARD_INTERVAL4)=native_settings_Record.auto_backlight;
    BOOT_B(BBK_IO_BOARD_INTERVAL6)=native_settings_Record.backlight;
    BOOT_B(BBK_IO_BOARD_EVENT4)=0;
    BOOT_B(BBK_IO_BOARD_EVENT6)=0;
    BOOT_B(BBK_IO_BOARD_EVENT8)=0;
}

C33_IRQ_BODY(native_timer_KeyScanIRQ)
void native_timer_KeyScanIRQ_body(void)
{
    physical_atomic_clear(0x40275u,1);
    physical_atomic_clear(0x40164u,0);
    physical_atomic_set(0x40285u,1);
    physical_atomic_set(0x40164u,1);
    /* Debouncing is active low. Only a matching second sample commits
     * a press. A stable scan releases it once none of the original
     * low bits remain low. The 100-tick counter belongs to bit 4. */
    if(!native_key_scan_started){
        unsigned first=read_keys();
        native_key_scan_sample=first;
        if(first!=0x3fu){
            KEY_STATE=1;
            native_key_scan_started=1;
            start_timer();
            return;
        }
    }else if(native_key_scan_stable){
        unsigned current=read_keys();
        unsigned first=native_key_scan_sample;
        unsigned combined=first|current;
        native_key_hold.combined=combined;
        if(combined==0x3fu){
            KEY_STATE=3;
            native_key_scan_started=0;
            native_key_scan_stable=0;
            native_key_scan_code=first;
            resume_wake();
            (void)native_ros_iset_flg(1,16);
        }else{
            if(!(native_key_hold.combined&16)){
                unsigned short count=(unsigned short)(native_key_hold.ticks+1u);
                native_key_hold.ticks=count;
                if(count>99u){
                    native_key_hold.audio_pending=1;
                    native_key_hold.ticks=0;
                    (void)native_ros_iset_flg(1,16);
                }
            }
            start_timer();
        }
        reset_inactivity();
        return;
    }else{
        unsigned previous=native_key_scan_sample;
        if(previous==read_keys()){
            KEY_STATE=2;
            native_key_scan_stable=1;
            native_key_hold.ticks=0;
            native_key_scan_code=native_key_scan_sample;
            start_timer();
            reset_inactivity();
            native_gui_power_PlayKeyToneIfEnabled();
            (void)native_ros_iset_flg(1,16);
            return;
        }
    }
    KEY_STATE=0;
    native_key_scan_started=0;
    native_key_scan_stable=0;
    resume_wake();
}

C33_ROS_IRQ(native_timer_KeyScanIRQ)

__attribute__((used,aligned(1),section(".bss.native_key_scan_code")))
__typeof__(native_key_scan_code) native_key_scan_code;
_Static_assert(sizeof(native_key_scan_code)==1,"native_key_scan_code extent");

__attribute__((used,aligned(1),section(".bss.native_key_scan_started")))
__typeof__(native_key_scan_started) native_key_scan_started;
_Static_assert(sizeof(native_key_scan_started)==1,"native_key_scan_started extent");

__attribute__((used,aligned(1),section(".bss.native_key_scan_sample")))
__typeof__(native_key_scan_sample) native_key_scan_sample;
_Static_assert(sizeof(native_key_scan_sample)==1,"native_key_scan_sample extent");

__attribute__((used,aligned(1),section(".bss.native_key_scan_stable")))
__typeof__(native_key_scan_stable) native_key_scan_stable;
_Static_assert(sizeof(native_key_scan_stable)==1,"native_key_scan_stable extent");

__attribute__((used,aligned(4),section(".bss.native_key_hold")))
__typeof__(native_key_hold) native_key_hold;
_Static_assert(sizeof(native_key_hold)==4,"native_key_hold extent");
