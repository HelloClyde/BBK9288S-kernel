/* Complete original0200881E..02008950, all state branches retained. */
#include "native_retained_ram.h"
#include "native_power_display_ram.h"
#include "native_key_scan_ram.h"
#include "native_pointer_state.h"
#include "native_calibration_sampler.h"
#include "native_battery_state.h"
#define CAL_EVENT_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define CAL_BYTE(a) (*(volatile unsigned char *)(a))

CAL_EVENT_FN(native_input_ServiceCalibrationEvents)
void native_input_ServiceCalibrationEvents(void)
{
    if(native_input_pointer_state.key_state==CAL_TOGGLE_LIGHT){
        native_input_pointer_state.key_state=0;
        (void)native_backlight_set(native_input_pointer_state.backlight?0:1);
        unsigned toggled=(unsigned char)(native_input_pointer_state.backlight^1u);
        native_input_pointer_state.backlight=(unsigned char)toggled;
        PWR_LIGHT.backlight.word=toggled;
    }
    if(native_key_hold.audio_pending){
        native_key_hold.audio_pending=0;
        BBK_RETAINED.restart_flag=0x55;
        BBK_RETAINED.alarm.time.attr=0;
        native_launcher_backend_audio(1);
    }
    if(CAL_BYTE(BBK_IO_BOARD_EVENT4)){
        CAL_BYTE(BBK_IO_BOARD_EVENT4)=0;
        BBK_RETAINED.restart_flag=0x55;
        BBK_RETAINED.alarm.time.attr=0;
        native_gui_event_backend_680B8(4);
        native_gui_event_AcknowledgeTouch();
    }
    if(CAL_BYTE(BBK_IO_BOARD_EVENT2)){
        CAL_BYTE(BBK_IO_BOARD_EVENT2)=0;
        native_gui_event_backend_678C8();
        unsigned reason=native_gui_BatteryState;
        if(reason==2)native_gui_event_backend_680B8(3);
        else if(reason==1)native_gui_event_backend_680B8(2);
        else if(reason==4){
            BBK_RETAINED.restart_flag=0x55;
            native_gui_event_backend_680B8(1);
            native_launcher_backend_audio(0);
        }
        native_gui_event_AcknowledgeTouch();
    }
    if(CAL_BYTE(BBK_IO_BOARD_EVENT8)){
        CAL_BYTE(BBK_IO_BOARD_EVENT8)=0;
        native_input_pointer_state.backlight=(unsigned char)(native_input_pointer_state.backlight^1u);
        PWR_LIGHT.backlight.word=0;
        /* Preserve the original WORD0 then fresh BYTE load, even though that
         * normally makes the following backlight operation disabled. */
        (void)native_backlight_set(PWR_LIGHT.backlight.low);
    }
    native_input_EnterIdleHalt2();
}
