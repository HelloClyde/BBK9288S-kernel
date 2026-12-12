/* SPDX-License-Identifier: Apache-2.0 - partial IME state core, not accepted.
 * Full GUI, mouse-hook and PEN consumers must close before family validation. */
#include "paint_abi.h"
#include "native_gui_ime.h"
unsigned char native_settings_GetHandwrite(void);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define IW(a) (*(volatile unsigned*)(a))
#define IB(a) (*(volatile unsigned char*)(a))
#define IH(a) (*(volatile unsigned short*)(a))
unsigned native_gui_GetClientRect(unsigned,unsigned*);

FN(native_gui_InitIme)
void native_gui_InitIme(void)
{
    if(IB(0x2380742u))return;
    IW(0x22a421cu)=0;IB(0x22a4273u)=1;IB(0x22a426eu)=0;
    IH(0x22a4270u)=0;IW(0x22a4264u)=0;IB(0x2380740u)=0;
    IB(0x22a426cu)=0;IW(0x238073cu)=0;IW(0x22a4218u)=0;
    for(unsigned i=0;i<=10;++i)IH(0x22a4238u+i*2u)=0;
    /* The delayed back edge targets E1BA, after the r6=0 assignment E1B6;
     * r6 stays zero through the entire seven-byte clear loop. */
    for(unsigned i=0;i<=6;++i)IB(0x22a425cu+i)=0;
    native_pen_ResetState();unsigned value=native_settings_GetHandwrite();
    native_pen_SetWord5fbc((int)(value*10u));IB(0x2380742u)=1;
}
FN(native_gui_SetImeFilter)
void native_gui_SetImeFilter(int value){IW(0x22a4268u)=(unsigned)value;}
FN(native_gui_GetCurIme)
int native_gui_GetCurIme(void){return(int)IW(0x22a4264u);}
FN(native_gui_GetImeFilter)
int native_gui_GetImeFilter(void){return(int)IW(0x22a4268u);}
FN(native_gui_GetImeWindowRect)
void native_gui_GetImeWindowRect(T_GUI_Rect *out)
{if(IW(0x238073cu))native_gui_GetClientRect(IW(0x22931e8u),(unsigned*)out);}

FN(native_pen_ResetState)
void native_pen_ResetState(void)
{
    IW(0x2305f70u)=0;IW(0x2305fb4u)=0;IW(0x2305fb8u)=1;
    IW(0x2305fbcu)=500;IW(0x2305fc0u)=512;IW(0x23067c4u)=0;
}
FN(native_pen_SetWord5fb8)
void native_pen_SetWord5fb8(int value){IW(0x2305fb8u)=(unsigned)value;}
FN(native_pen_SetWord5fbc)
void native_pen_SetWord5fbc(int value){IW(0x2305fbcu)=(unsigned)value;}
FN(native_pen_AppendFourWords)
void native_pen_AppendFourWords(int a,int b,int c,int d)
{
    unsigned count=IW(0x2305fb4u);if(count==4)return;
    unsigned destination=0x2305f74u+count*16u;
    IW(destination)=(unsigned)a;IW(destination+4u)=(unsigned)b;
    IW(destination+8u)=(unsigned)c;IW(destination+12u)=(unsigned)d;
    IW(0x2305fb4u)=count+1u;
}
FN(native_pen_ContextSetWord1648)
int native_pen_ContextSetWord1648(unsigned value,volatile void *context)
{*(volatile unsigned*)((unsigned)context+1648u)=(unsigned short)value;return 0;}
