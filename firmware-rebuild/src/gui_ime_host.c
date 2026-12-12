/* SPDX-License-Identifier: Apache-2.0 - genuine IME callback and selector. */
#include "native_gui_ime.h"
#include "native_gui_lifecycle.h"
#include "native_gui_text_font.h"
#include "native_recovered_calls.h"
#include "native_subsystems.h"
#include "basic_controls_abi.h"
unsigned native_runtime_memcpy(unsigned,unsigned,unsigned);
unsigned native_runtime_strlen(unsigned);
unsigned native_gui_GetClientRect(unsigned,unsigned*);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define HW(a) (*(volatile unsigned*)(a))
#define HI(a) (*(volatile int*)(a))
static int contains(int x,int y,unsigned rect)
{return x>=HI(rect)&&x<=HI(rect+8u)&&y>=HI(rect+4u)&&y<=HI(rect+12u);}
FN(native_gui_GetHosting)
int native_gui_GetHosting(int window)
{
    unsigned main=native_gui_internal_CheckedMainWindow((unsigned)window);
    return main?*(volatile int*)(main+208u):-1;
}
FN(native_gui_ime_MouseHook)
int native_gui_ime_MouseHook(int window,int message,unsigned unused,unsigned packed)
{
    (void)unused;unsigned mode=HW(0x22a4264u);
    if(mode!=64&&mode!=128)return 1;
    if(native_gui_GetActiveWindow()==HW(0x2380738u))return 1;
    if(native_gui_GetCapture()||message!=1)return 1;
    int x=(short)packed,y=(int)packed>>16;
    unsigned area=HW(0x22a4284u);
    if(!area){if(!contains(x,y,0x21cd5d4u))return 1;}
    else if(area==1){
        if(contains(x,y,0x21cd594u))return 1;
        if((unsigned)(x-143)<=15u&&y>3&&y<=18)return 1;
        if(HW(0x2380780u)==1){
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
    for(unsigned i=0;i<=8;++i)if(HW(0x22a4268u)&HW(0x21cd6e0u+i*4u))++count;
    unsigned maximum=0;
    for(unsigned i=0;i<count;++i){
        unsigned length=native_runtime_strlen(0x21cd670u+i*10u);
        if(maximum<=length)maximum=(unsigned char)length;
    }
    int width=(int)((unsigned)maximum*(unsigned)font.size)/2+font.size/2;
    int height=(int)((count+1u)*(unsigned)font.size)+4;
    native_gui_main_create create;
    create.style=0x40000000u;create.exstyle=8;create.caption=0x21cd720u;
    create.menu=0;create.icon=0;create.host=(unsigned)owner;
    create.callback=native_gui_ime_SelectorProc;
    create.left=width<=49?109:159-width;create.right=159;
    create.top=HW(0x22a4268u)?219-height:0;
    create.bottom=HW(0x22a4268u)?218:0;
    create.background=native_gui_GetSysPixelIndex(15);create.additional_data=0;
    unsigned result=native_gui_CreateMainWindow(&create);
    if(result==~0u||native_gui_ime_GetConstructionResult()==~0u)return ~0u;
    return result;
}
