/* SPDX-License-Identifier: Apache-2.0
 * 02067FE4..020680B8. The raw wait uses ANY_CLEAR, unlike the input driver.
 * A combined pattern selects one event, with PEN ahead of KEY and SYSTEM. */
#include "native_key_scan_ram.h"
#include "native_power_registers.h"
#include "native_gui_raw_event.h"
#include "gui_event_internal.h"
#define RAW_EVENT_FN(n) __attribute__((used,noinline,section(".c_" #n)))
RAW_EVENT_FN(native_gui_event_WaitRawEvent)
unsigned native_gui_event_WaitRawEvent(unsigned can_return)
{
    C33_INTERRUPT.flags[3]|=64;C33_INTERRUPT.enable[3]|=64;
    for(;;){
        unsigned pattern;unsigned mouse=0,keyboard=0,system=0,timeout=0;
        native_ros_twai_flg(&pattern,BBK_INPUT_FLAGS,BBK_INPUT_WAKE,BBK_INPUT_ANY_CLEAR,
                            can_return?10:BBK_SYSTEM_WAIT_FOREVER);
        if(pattern&BBK_INPUT_PEN){
            C33_INTERRUPT.flags[3]|=64;C33_INTERRUPT.enable[3]&=0xbf;
            mouse=1;native_ros_clr_flg(BBK_INPUT_FLAGS,BBK_INPUT_KEEP_EXCEPT(BBK_INPUT_PEN));
        }else if(pattern&BBK_INPUT_KEY){keyboard=1;native_ros_clr_flg(BBK_INPUT_FLAGS,BBK_INPUT_KEEP_EXCEPT(BBK_INPUT_KEY));}
        else if(pattern&BBK_INPUT_SYSTEM){system=1;native_ros_clr_flg(BBK_INPUT_FLAGS,BBK_INPUT_KEEP_EXCEPT(BBK_INPUT_SYSTEM));}
        else timeout=1;
        if(mouse)return 1;
        if(keyboard){
            if(native_key_hold.audio_pending){
                native_key_hold.audio_pending=0;native_launcher_backend_audio(1);
            }
            return 2;
        }
        if(system)return BBK_RAW_SYSTEM_NOTICE;
        if(timeout)return 0;
    }
}
