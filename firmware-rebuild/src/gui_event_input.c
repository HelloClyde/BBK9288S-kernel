/* SPDX-License-Identifier: Apache-2.0 */
#include "native_rom_tail_views.h"
#include "native_retained_ram.h"
#include "native_key_scan_ram.h"
#include "native_power_registers.h"
#include "native_boot_io.h"
#include "native_battery_state.h"
#include "gui_event_internal.h"
#include "native_gui_connection_mail.h"

EVENT_FN(native_gui_ial_UpdateMouse)
int native_gui_ial_UpdateMouse(void)
{
    unsigned buttons;int x,y;
    if(!native_gui_event_ReadTouchTransition(&buttons,&x,&y))return 0;
    native_gui_live_input.buttons=buttons;native_gui_live_input.x=x;native_gui_live_input.y=y;
    if(native_gui_live_input.x<native_gui_live_input.left)native_gui_live_input.x=native_gui_live_input.left;
    if(native_gui_live_input.x>native_gui_live_input.right)native_gui_live_input.x=native_gui_live_input.right;
    if(native_gui_live_input.y<native_gui_live_input.top)native_gui_live_input.y=native_gui_live_input.top;
    if(native_gui_live_input.y>native_gui_live_input.bottom)native_gui_live_input.y=native_gui_live_input.bottom;
    return 1;
}
EVENT_FN(native_gui_ial_GetMouseX)
int native_gui_ial_GetMouseX(void){return native_gui_live_input.x;}
EVENT_FN(native_gui_ial_GetMouseY)
int native_gui_ial_GetMouseY(void){return native_gui_live_input.y;}
EVENT_FN(native_gui_ial_GetMouseButton)
int native_gui_ial_GetMouseButton(void){return (int)native_gui_live_input.buttons;}
EVENT_FN(native_gui_ial_SetMouseXY)
void native_gui_ial_SetMouseXY(int x,int y)
{
    if(x<native_gui_live_input.left)x=native_gui_live_input.left;
    if(x>native_gui_live_input.right)x=native_gui_live_input.right;
    if(y<native_gui_live_input.top)y=native_gui_live_input.top;
    if(y>native_gui_live_input.bottom)y=native_gui_live_input.bottom;
    if(x!=native_gui_live_input.x || y!=native_gui_live_input.y){
        native_gui_live_input.x=x;native_gui_live_input.y=y;
    }
}
EVENT_FN(native_gui_ial_SetMouseRange)
void native_gui_ial_SetMouseRange(int left,int top,int right,int bottom)
{
    native_gui_live_input.left=left;native_gui_live_input.top=top;
    native_gui_live_input.right=right;native_gui_live_input.bottom=bottom;
    unsigned x=(unsigned)left+(unsigned)right,y=(unsigned)top+(unsigned)bottom;
    native_gui_ial_SetMouseXY((int)(x+(x>>31))>>1,(int)(y+(y>>31))>>1);
}
EVENT_FN(native_gui_ial_SuspendMouse)
void native_gui_ial_SuspendMouse(void){}
EVENT_FN(native_gui_ial_ResumeMouse)
void native_gui_ial_ResumeMouse(void){}
EVENT_FN(native_gui_ial_SuspendKeyboard)
void native_gui_ial_SuspendKeyboard(void){}
EVENT_FN(native_gui_ial_ResumeKeyboard)
void native_gui_ial_ResumeKeyboard(void){}
EVENT_FN(native_gui_event_KeyboardNoop)
void native_gui_event_KeyboardNoop(void){}
EVENT_FN(native_gui_ial_SetLeds)
void native_gui_ial_SetLeds(unsigned leds){(void)leds;native_gui_event_KeyboardNoop();}

EVENT_FN(native_gui_ial_UpdateKeyboard)
int native_gui_ial_UpdateKeyboard(void)
{
    unsigned char key;
    if(!native_gui_event_ReadKeyboard(&key))return 0;
    /* ReadKeyCode maps all 256 raw scan bytes into keys 1 through 8. */
    native_gui_live_input.keys[key]=native_input_activity.key_down?1:0;return 1;
}

EVENT_FN(native_gui_ial_WaitEvent)
int native_gui_ial_WaitEvent(unsigned is_return)
{
    C33_INTERRUPT.flags[3]|=64;C33_INTERRUPT.enable[3]|=64;
    for(;;){
        unsigned pattern=0;int mouse=0,keyboard=0,system=0,timeout=0;
        native_ros_twai_flg(&pattern,BBK_INPUT_FLAGS,BBK_INPUT_ALL,BBK_INPUT_ANY,
                            is_return?10:BBK_SYSTEM_WAIT_FOREVER);
        if(pattern&BBK_INPUT_PEN){
            C33_INTERRUPT.flags[3]|=64;C33_INTERRUPT.enable[3]&=~64u;
            mouse=1;native_ros_clr_flg(BBK_INPUT_FLAGS,BBK_INPUT_KEEP_EXCEPT(BBK_INPUT_PEN));
        }else if(pattern&BBK_INPUT_KEY){keyboard=1;native_ros_clr_flg(BBK_INPUT_FLAGS,BBK_INPUT_KEEP_EXCEPT(BBK_INPUT_KEY));}
        else if(pattern&BBK_INPUT_SYSTEM){system=1;native_ros_clr_flg(BBK_INPUT_FLAGS,BBK_INPUT_KEEP_EXCEPT(BBK_INPUT_SYSTEM));}
        else timeout=1;
        if(mouse){
            if(native_gui_ial_UpdateMouse())return BBK_IAL_POINTER;
            native_gui_live_input.buttons=BBK_IAL_NONE;
        }
        if(keyboard){
            if(native_key_hold.audio_pending){native_key_hold.audio_pending=0;native_launcher_backend_audio(1);}
            if(native_gui_ial_UpdateKeyboard())return BBK_IAL_KEY;
        }
        if(system){
            native_runtime_printf((const char*)BBK_ROM_INPUT(event_error));
            native_addr32 message = 0;
            native_gui_connection_ReceiveNotice(&message);
            /* The system-notice case also returns the pointer flag. */
            return BBK_IAL_POINTER;
        }
        if(LIFE_BYTE(((int)BBK_IO_BOARD_EVENT2))){
            native_gui_event_backend_678C8();
            unsigned mode=native_gui_BatteryState;
            if(mode==4){LIFE_BYTE(((int)BBK_IO_BOARD_EVENT2))=0;native_gui_event_backend_680B8(1);native_launcher_backend_audio(0);return BBK_IAL_TIMEOUT;}
            if(mode==1){LIFE_BYTE(((int)BBK_IO_BOARD_EVENT2))=0;native_gui_event_backend_680B8(2);return BBK_IAL_TIMEOUT;}
            if(mode==2 && LIFE_BYTE(((int)BBK_IO_BOARD_EVENT2))==85)native_gui_event_backend_680B8(3);
            LIFE_BYTE(((int)BBK_IO_BOARD_EVENT2))=0;return BBK_IAL_TIMEOUT;
        }
        if(BBK_RETAINED.alarm_pending && LIFE_BYTE(((int)BBK_IO_BOARD_ENABLED))){
            BBK_RETAINED.alarm_pending=0;native_gui_event_backend_680B8(6);return BBK_IAL_TIMEOUT;
        }
        if(LIFE_BYTE(((int)BBK_IO_BOARD_EVENT4))){LIFE_BYTE(((int)BBK_IO_BOARD_EVENT4))=0;native_gui_event_backend_680B8(4);return BBK_IAL_TIMEOUT;}
        if(LIFE_BYTE(((int)BBK_IO_BOARD_EVENT6))){
            LIFE_BYTE(((int)BBK_IO_BOARD_EVENT6))=0;
            if(LIFE_BYTE(((int)BBK_IO_BOARD_ALLOW_POWER))){native_gui_event_backend_67A02();return BBK_IAL_TIMEOUT;}
        }
        if(LIFE_BYTE(((int)BBK_IO_BOARD_EVENT8))){LIFE_BYTE(((int)BBK_IO_BOARD_EVENT8))=0;native_gui_event_backend_679F8();return BBK_IAL_TIMEOUT;}
        if(timeout)return BBK_IAL_TIMEOUT;
    }
}

__attribute__((used,aligned(4),section(".bss.native_gui_live_input")))
__typeof__(native_gui_live_input) native_gui_live_input;
_Static_assert(sizeof(native_gui_live_input)==156,"native_gui_live_input extent");
