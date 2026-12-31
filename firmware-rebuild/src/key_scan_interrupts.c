/* SPDX-License-Identifier: Apache-2.0
 * Shared key-wake vectors and hardware key debounce timer. */
#include "native_ros_flag_calls.h"
#include "native_interrupt_entry.h"
#include "native_key_scan_ram.h"
#include "native_key_scan_hw.h"
#include "native_system_notice.h"
#include "native_board_countdown.h"
#include "native_gui_boot.h"
#include "physical_read_cpu.h"
#include "native_audio_input.h"

#define KEY_STATE BOOT_B(BBK_IO_POINTER_KEY_STATE)
enum {
    KEY_IDLE = 0,
    KEY_FIRST_SAMPLE = 1,
    KEY_CONFIRMED = 2,
    KEY_RELEASED = 3
};

static __attribute__((always_inline)) inline void start_timer(void)
{
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[5]),BBK_SCAN_IRQ_BIT);
    physical_atomic_set(C33_REG_ADDR(BBK_SCAN_TIMER.control),C33_T8_PRESET_BIT);
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.enable[5]),BBK_SCAN_IRQ_BIT);
    physical_atomic_set(C33_REG_ADDR(BBK_SCAN_TIMER.control),C33_T8_RUN_BIT);
}

C33_IRQ_BODY(native_timer_KeyWakeIRQ)
void native_timer_KeyWakeIRQ_body(void)
{
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.enable[0]),BBK_WAKE_BANK0_BIT);
    C33_INTERRUPT.enable[7]&=~BBK_WAKE_BANK7;
    C33_INTERRUPT.flags[7]|=BBK_WAKE_BANK7;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[0]),BBK_WAKE_BANK0_BIT);
    start_timer();
}

C33_LEAF_IRQ(native_timer_KeyWakeIRQ)

static __attribute__((always_inline)) inline void resume_wake(void)
{
    C33_INTERRUPT.flags[7]|=BBK_WAKE_BANK7;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[0]),BBK_WAKE_BANK0_BIT);
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.enable[0]),BBK_WAKE_BANK0_BIT);
    C33_INTERRUPT.enable[7]|=BBK_WAKE_BANK7;
}

C33_IRQ_BODY(native_timer_KeyScanIRQ)
void native_timer_KeyScanIRQ_body(void)
{
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.enable[5]),BBK_SCAN_IRQ_BIT);
    physical_atomic_clear(C33_REG_ADDR(BBK_SCAN_TIMER.control),C33_T8_RUN_BIT);
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[5]),BBK_SCAN_IRQ_BIT);
    physical_atomic_set(C33_REG_ADDR(BBK_SCAN_TIMER.control),C33_T8_PRESET_BIT);
    /* Debouncing is active low. Only a matching second sample commits
     * a press. A stable scan releases it once none of the original
     * low bits remain low. The 100-tick counter belongs to bit 4. */
    if(!native_key_scan_started){
        unsigned first=read_keys();
        native_key_scan_sample=first;
        if(first!=BBK_SCAN_RELEASED){
            KEY_STATE=KEY_FIRST_SAMPLE;
            native_key_scan_started=1;
            start_timer();
            return;
        }
    }else if(native_key_scan_stable){
        unsigned current=read_keys();
        unsigned first=native_key_scan_sample;
        unsigned combined=first|current;
        native_key_hold.combined=combined;
        if(combined==BBK_SCAN_RELEASED){
            KEY_STATE=KEY_RELEASED;
            native_key_scan_started=0;
            native_key_scan_stable=0;
            native_key_scan_code=first;
            resume_wake();
            (void)native_ros_iset_flg(BBK_INPUT_FLAGS,BBK_INPUT_KEY);
        }else{
            if(!(native_key_hold.combined&BBK_SCAN_HOLD_LINE)){
                unsigned short count=(unsigned short)(native_key_hold.ticks+1u);
                native_key_hold.ticks=count;
                if(count>=BBK_SCAN_HOLD_TICKS){
                    native_key_hold.audio_pending=1;
                    native_key_hold.ticks=0;
                    (void)native_ros_iset_flg(BBK_INPUT_FLAGS,BBK_INPUT_KEY);
                }
            }
            start_timer();
        }
        native_board_ResetInactivity();
        return;
    }else{
        unsigned previous=native_key_scan_sample;
        if(previous==read_keys()){
            KEY_STATE=KEY_CONFIRMED;
            native_key_scan_stable=1;
            native_key_hold.ticks=0;
            native_key_scan_code=native_key_scan_sample;
            start_timer();
            native_board_ResetInactivity();
            native_gui_power_PlayKeyToneIfEnabled();
            (void)native_ros_iset_flg(BBK_INPUT_FLAGS,BBK_INPUT_KEY);
            return;
        }
    }
    KEY_STATE=KEY_IDLE;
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
