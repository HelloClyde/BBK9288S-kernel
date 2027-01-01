/* SPDX-License-Identifier: Apache-2.0 - genuine IME callback and selector. */
#include "native_gui_window_calls.h"
#include "native_power_display_ram.h"
#include "native_ime_state_ram.h"
#include "native_ime_modes.h"
#include "native_gui_hit_test.h"
#include "native_window_fields.h"
#include "native_gui_ime.h"
#include "native_gui_lifecycle.h"
#include "native_gui_text_font.h"
#include "native_recovered_calls.h"
#include "native_subsystems.h"
#include "basic_controls_abi.h"
#include "native_runtime_bytes.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define HW(a) (*(volatile unsigned*)(a))
#define HI(a) (*(volatile int*)(a))
static int contains(int x,int y,unsigned rect)
{return native_gui_hit_inclusive(rect,x,y);}
FN(native_gui_GetHosting)
int native_gui_GetHosting(int window)
{
    unsigned main=native_gui_internal_CheckedMainWindow((unsigned)window);
    return main?*(volatile int*)GUI_WINDOW_ADDR(main,link.main.host):-1;
}
FN(native_gui_ime_MouseHook)
int native_gui_ime_MouseHook(int window,int message,unsigned unused,unsigned packed)
{
    (void)unused;unsigned mode=HW(IME_MODE_ADDR(mode));
    if(!native_ime_is_pen_mode(mode))return 1;
    if(native_gui_GetActiveWindow()==HW(IME_BOOT_ADDR(selector)))return 1;
    if(native_gui_GetCapture()||message!=BIM_MSG_LBUTTONDOWN)return 1;
    int x=(short)packed,y=(int)packed>>16;
    unsigned area=HW(IME_WINDOW_ADDR(area));
    if(!area){if(!contains(x,y,IME_KEY(key_areas[6])))return 1;}
    else if(area==1){
        if(contains(x,y,IME_KEY(key_areas[2])))return 1;
        if((unsigned)(x-143)<=15u&&y>3&&y<=18)return 1;
        if(PWR_DISPLAY.shell_mode==1){
            if((unsigned)(x-105)<=19u&&y>222&&y<=237)return 1;
            if((unsigned)(x-124)<=35u&&y>222&&y<=237)return 1;
        }else if((unsigned)x<=159u&&y>222&&y<=237)return 1;
    }
    unsigned result=native_pen_CaptureAndRecognize();
    if(result)native_gui_PostMessage(window,0x842,0,result);
    return 0;
}

FN(native_gui_ime_CreateSelector)
unsigned native_gui_ime_CreateSelector(int owner)
{
    TextLogFont font;native_runtime_memcpy((unsigned)&font,(unsigned)native_gui_GetSystemFont(),72);
    struct native_gui_rectangle unused;native_gui_GetClientRect((unsigned)owner,(unsigned*)&unused);
    unsigned count=0;
    for(unsigned i=0;i<IME_MODE_COUNT;++i)if(HW(IME_MODE_ADDR(filter))&HW(IME_KEY(mode_masks)+i*4u))++count;
    /* Factory width uses the first count labels, even for a sparse filter. */
    unsigned maximum=0;
    for(unsigned i=0;i<count;++i){
        unsigned length=native_runtime_strlen(IME_KEY(labels)+i*IME_LABEL_BYTES);
        if(maximum<=length)maximum=(unsigned char)length;
    }
    int width=(int)((unsigned)maximum*(unsigned)font.size)/2+font.size/2;
    int height=(int)((count+1u)*(unsigned)font.size)+4;
    native_gui_main_create create;
    create.style=BIM_WS_CHILD;create.exstyle=BIM_WS_EX_TOPMOST;create.caption=IME_KEY(empty_title);
    create.menu=0;create.icon=0;create.host=(unsigned)owner;
    create.callback=native_gui_ime_SelectorProc;
    create.left=width<=49?109:159-width;create.right=159;
    create.top=HW(IME_MODE_ADDR(filter))?219-height:0;
    create.bottom=HW(IME_MODE_ADDR(filter))?218:0;
    create.background=native_gui_GetSysPixelIndex(15);create.additional_data=0;
    unsigned result=native_gui_CreateMainWindow(&create);
    if(result==~0u||native_gui_ime_GetConstructionResult()==~0u)return ~0u;
    return result;
}
