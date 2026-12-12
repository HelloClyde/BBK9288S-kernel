/* SPDX-License-Identifier: Apache-2.0 */
#include "gui_event_internal.h"

EVENT_FN(native_gui_ial_UpdateMouse)
int native_gui_ial_UpdateMouse(void)
{
    unsigned buttons;int x,y;
    if(!native_gui_event_ReadTouchTransition(&buttons,&x,&y))return 0;
    LIFE_WORD(0x2268168)=buttons;EVENT_I32(0x2268150)=x;EVENT_I32(0x2268154)=y;
    if(EVENT_I32(0x2268150)<EVENT_I32(0x2268158))EVENT_I32(0x2268150)=EVENT_I32(0x2268158);
    if(EVENT_I32(0x2268150)>EVENT_I32(0x226815c))EVENT_I32(0x2268150)=EVENT_I32(0x226815c);
    if(EVENT_I32(0x2268154)<EVENT_I32(0x2268160))EVENT_I32(0x2268154)=EVENT_I32(0x2268160);
    if(EVENT_I32(0x2268154)>EVENT_I32(0x2268164))EVENT_I32(0x2268154)=EVENT_I32(0x2268164);
    return 1;
}
EVENT_FN(native_gui_ial_GetMouseX)
int native_gui_ial_GetMouseX(void){return EVENT_I32(0x2268150);}
EVENT_FN(native_gui_ial_GetMouseY)
int native_gui_ial_GetMouseY(void){return EVENT_I32(0x2268154);}
EVENT_FN(native_gui_ial_GetMouseButton)
int native_gui_ial_GetMouseButton(void){return EVENT_I32(0x2268168);}
EVENT_FN(native_gui_ial_SetMouseXY)
void native_gui_ial_SetMouseXY(int x,int y)
{
    if(x<EVENT_I32(0x2268158))x=EVENT_I32(0x2268158);
    if(x>EVENT_I32(0x226815c))x=EVENT_I32(0x226815c);
    if(y<EVENT_I32(0x2268160))y=EVENT_I32(0x2268160);
    if(y>EVENT_I32(0x2268164))y=EVENT_I32(0x2268164);
    if(x!=EVENT_I32(0x2268150) || y!=EVENT_I32(0x2268154)){
        EVENT_I32(0x2268150)=x;EVENT_I32(0x2268154)=y;
    }
}
EVENT_FN(native_gui_ial_SetMouseRange)
void native_gui_ial_SetMouseRange(int left,int top,int right,int bottom)
{
    EVENT_I32(0x2268158)=left;EVENT_I32(0x2268160)=top;
    EVENT_I32(0x226815c)=right;EVENT_I32(0x2268164)=bottom;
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
    ((volatile unsigned char*)0x226816c)[key]=LIFE_WORD(0x238006c)?1:0;return 1;
}

EVENT_FN(native_gui_ial_WaitEvent)
int native_gui_ial_WaitEvent(unsigned is_return)
{
    LIFE_BYTE(0x40283)|=64;LIFE_BYTE(0x40273)|=64;
    for(;;){
        unsigned pattern=0;int mouse=0,keyboard=0,system=0,timeout=0;
        native_ros_twai_flg(&pattern,1,0x1111,2,is_return?10:-1);
        if(pattern&1){
            LIFE_BYTE(0x40283)|=64;LIFE_BYTE(0x40273)&=~64u;
            mouse=1;native_ros_clr_flg(1,0x1110);
        }else if(pattern&16){keyboard=1;native_ros_clr_flg(1,0x1101);}
        else if(pattern&0x1000){system=1;native_ros_clr_flg(1,0x111);}
        else timeout=1;
        if(mouse){
            if(native_gui_ial_UpdateMouse())return 1;
            LIFE_WORD(0x2268168)=0;
        }
        if(keyboard){
            if(LIFE_BYTE(0x22681fb)){LIFE_BYTE(0x22681fb)=0;native_launcher_backend_audio(1);}
            if(native_gui_ial_UpdateKeyboard())return 2;
        }
        if(system){
            native_runtime_printf((const char*)0x2099100);
            native_addr32 message=0;native_ros_trcv_msg(&message,1,-1);
            native_gui_event_backend_62D26(message+4);return 1;
        }
        if(LIFE_BYTE(0x2380002)){
            native_gui_event_backend_678C8();
            unsigned mode=LIFE_WORD(0x2292360);
            if(mode==4){LIFE_BYTE(0x2380002)=0;native_gui_event_backend_680B8(1);native_launcher_backend_audio(0);return 0;}
            if(mode==1){LIFE_BYTE(0x2380002)=0;native_gui_event_backend_680B8(2);return 0;}
            if(mode==2 && LIFE_BYTE(0x2380002)==85)native_gui_event_backend_680B8(3);
            LIFE_BYTE(0x2380002)=0;return 0;
        }
        if(LIFE_BYTE(0x3fc9) && LIFE_BYTE(0x2380000)){
            LIFE_BYTE(0x3fc9)=0;native_gui_event_backend_680B8(6);return 0;
        }
        if(LIFE_BYTE(0x2380004)){LIFE_BYTE(0x2380004)=0;native_gui_event_backend_680B8(4);return 0;}
        if(LIFE_BYTE(0x2380006)){
            LIFE_BYTE(0x2380006)=0;
            if(LIFE_BYTE(0x2380009)){native_gui_event_backend_67A02();return 0;}
        }
        if(LIFE_BYTE(0x2380008)){LIFE_BYTE(0x2380008)=0;native_gui_event_backend_679F8();return 0;}
        if(timeout)return 0;
    }
}
