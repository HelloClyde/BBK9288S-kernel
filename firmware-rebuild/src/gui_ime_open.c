/* SPDX-License-Identifier: Apache-2.0 - IME SDK/opening and mode transitions.
 * Unvalidated recovery WIP. Normal mode values are the nine entries in the
 * original read-only table. An invalid mode left saved registers undefined in
 * the factory index search; index zero is a deliberate deterministic fallback
 * for that unsupported domain, which is not exercised against factory code. */
#include "paint_abi.h"
#include "native_gui_ime.h"
#include "native_gui_lifecycle.h"
#include "native_recovered_calls.h"
#include "native_gui_bitblt.h"
#include "native_subsystems.h"
unsigned char native_settings_GetHandwrite(void);
unsigned native_gui_GetClientRect(unsigned,unsigned*);
unsigned native_gui_GetSysPixelIndex(unsigned);
unsigned native_gui_SetFocus(unsigned);
unsigned native_runtime_memset(unsigned,unsigned,unsigned);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define IW(a) (*(volatile unsigned*)(a))
#define IB(a) (*(volatile unsigned char*)(a))
#define IH(a) (*(volatile unsigned short*)(a))

static unsigned mode_index(unsigned mode)
{
    for(unsigned i=0;i!=9;++i)if(IW(0x21cd6e0u+i*4u)==mode)return i;
    return 0;
}
static void select_mode(unsigned requested)
{
    IB(0x22a4210u)=requested==16?2:requested==1?1:0;
    unsigned remembered=IW(0x3fd8u);
    IW(0x22a4264u)=((requested&14u)&&(remembered&14u)&&
                   (remembered&IW(0x22a4268u)))?remembered:requested;
}
static void set_handwriting_kind(unsigned mode)
{
    unsigned choice=IB(0x22a4210u),available=IW(0x22a420cu);
    if(choice==0)IB(0x22a4211u)=(unsigned char)available;
    else if(choice==1&&(available&(mode==64?2u:10u)))IB(0x22a4211u)=2;
    else if(choice==2&&(available&4u))IB(0x22a4211u)=4;
    native_pen_SetWord5fc0((int)IW(0x23806f0u+IB(0x22a4211u)*4u));
    IH(0x22a4238u)=0;IB(0x22a426du)=0;
}

FN(native_gui_SetCurIme)
void native_gui_SetCurIme(int requested)
{
    if(!IW(0x238073cu)){IW(0x22a4264u)=(unsigned)requested;return;}
    unsigned previous=mode_index(IW(0x22a4264u));
    select_mode((unsigned)requested);
    unsigned current=mode_index(IW(0x22a4264u));
    if(current!=previous){
        native_runtime_memset(0x22a4250u,0,12);
        native_runtime_memset(0x22a425cu,0,7);
        native_gui_ime_CopyCharacters(0,10,0x22a4238u);
        IW(0x22a4234u)=0;IB(0x22a426du)=60;IB(0x22a426cu)=0;
    }
    unsigned mode=IW(0x22a4264u);
    if(mode==64||mode==128){
        IB(0x23800bcu)=1;IW(0x22a4284u)=mode==64?0:1;
        native_pen_SetWord5fb8(mode==64?0:1);
        if(mode==64)native_pen_AppendFourWords((int)IW(0x21cd5d4u),
            (int)IW(0x21cd5d8u),(int)IW(0x21cd5dcu),(int)IW(0x21cd5e0u));
        set_handwriting_kind(mode);IB(0x22a4274u)=1;
    }else IB(0x22a4274u)=(unsigned char)mode;
    struct native_gui_rectangle rectangle;
    native_gui_GetClientRect(IW(0x22931e8u),(unsigned*)&rectangle);
    unsigned y=IH(0x21cd6ccu+current*2u);
    if(y!=IH(0x21cd6ccu+previous*2u))
        native_gui_MoveWindow((int)IW(0x22931e8u),0,(int)y,160,220-(int)y,1);
    else native_gui_InvalidateRect(IW(0x22931e8u),&rectangle,1);
    native_gui_SetFocus(IW(0x22a4218u));
    if(IW(0x2380668u))native_gui_SendMessage((int)IW(0x2380668u),0x7f7,current+1,IW(0x22a4264u));
    if(IW(0x22a4218u))native_gui_PostMessage((int)IW(0x22a4218u),0x7f7,current+1,IW(0x22a4264u));
}

FN(native_gui_OpenImeWindow)
unsigned native_gui_OpenImeWindow(int owner)
{
    if(!owner)owner=(int)IW(0x22a4218u);
    if(IW(0x238073cu)){
        native_gui_SendMessage((int)IW(0x238073cu),0x66,0,0);
        IW(0x238073cu)=0;
    }
    native_pen_SetWord5fbc((int)native_settings_GetHandwrite()*10);
    select_mode(IW(0x22a4264u));
    if(IW(0x2380730u)){
        IW(0x2380730u)=(unsigned)native_gui_ime_LoadDefaultPen();
        if(IW(0x2380730u)){
            unsigned current=IW(0x22a4264u);
            if(current==64||current==128)goto unavailable;
            IW(0x22a4268u)&=~192u;
            if(!IW(0x22a4268u)||IW(0x22a4268u)==256)goto unavailable;
        }
    }
    return native_gui_ime_CreateMain(owner)!=~0u;
unavailable:
    if(IW(0x2380668u))native_gui_SendMessage((int)IW(0x2380668u),0x7f7,9,256);
    if(IW(0x22a4218u))native_gui_PostMessage((int)IW(0x22a4218u),0x7f7,9,256);
    return 0;
}

FN(native_gui_ime_CreateMain)
unsigned native_gui_ime_CreateMain(int owner)
{
    native_gui_main_create create;
    create.style=0x08000000u;create.exstyle=8;create.caption=0x21cd7a8u;
    create.menu=0;create.icon=0;create.host=(unsigned)owner;
    create.callback=native_gui_ime_MainProc;
    create.left=0;create.right=159;create.bottom=219;
    unsigned mode=IW(0x22a4264u);
    if(mode==16||mode==1||mode==32)create.top=172;
    else if(mode==256){create.top=218;create.right=0;}
    else if(mode==64)create.top=164;
    else if(mode==128)create.top=184;
    else create.top=140;
    IW(0x22a420cu)=0;
    unsigned filter=IW(0x22a4268u);
    if(filter&14u)IW(0x22a420cu)=1;
    if(filter&1u)IW(0x22a420cu)|=2;
    if(filter&16u)IW(0x22a420cu)|=4;
    if(filter&32u)IW(0x22a420cu)|=8;
    create.background=native_gui_GetSysPixelIndex(15);create.additional_data=0;
    IW(0x238073cu)=native_gui_CreateMainWindow(&create);
    if(IW(0x238073cu)==~0u)return ~0u;
    if(native_gui_ime_GetConstructionResult()!=~0u)return IW(0x238073cu);
    IW(0x22931e8u)=0;IW(0x238073cu)=0;return ~0u;
}

FN(native_gui_ime_GetConstructionResult)
unsigned native_gui_ime_GetConstructionResult(void){return IW(0x22a427cu);}
