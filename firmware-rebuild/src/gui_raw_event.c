/* SPDX-License-Identifier: Apache-2.0
 * Full2067FE4..20680B8 raw wake-event selector. This source is a draft until
 * the actual ROS consumer and shared power closure have been validated. */
#include "native_gui_raw_event.h"
#include "gui_event_internal.h"
#define RAW_EVENT_FN(n) __attribute__((used,noinline,section(".c_" #n)))
RAW_EVENT_FN(native_gui_event_WaitRawEvent)
unsigned native_gui_event_WaitRawEvent(unsigned can_return)
{
    LIFE_BYTE(0x40283)|=64;LIFE_BYTE(0x40273)|=64;
    for(;;){
        unsigned pattern;unsigned mouse=0,keyboard=0,system=0,timeout=0;
        native_ros_twai_flg(&pattern,1,0x1011,3,can_return?10:-1);
        if(pattern&1){
            LIFE_BYTE(0x40283)|=64;LIFE_BYTE(0x40273)&=0xbf;
            mouse=1;native_ros_clr_flg(1,0x1110);
        }else if(pattern&16){keyboard=1;native_ros_clr_flg(1,0x1101);}
        else if(pattern&0x1000){system=1;native_ros_clr_flg(1,0x111);}
        else timeout=1;
        if(mouse)return 1;
        if(keyboard){
            if(LIFE_BYTE(0x22681fb)){
                LIFE_BYTE(0x22681fb)=0;native_launcher_backend_audio(1);
            }
            return 2;
        }
        if(system)return 0x20;
        if(timeout)return 0;
    }
}
