/* SPDX-License-Identifier: Apache-2.0 - actual secondary IME WndProc.
 * The private selector rows are fixed native data, populated by the real
 * ListBox control. Invalid row/index/failed-allocation domains are not native
 * runtime test cases. The original nine-byte clear (not nine words) remains. */
#include "native_gui_ime.h"
#include "native_gui_lifecycle.h"
#include "basic_controls_abi.h"
#include "native_gui_control.h"
#include "native_gui_focus.h"
#include "native_gui_bitblt.h"
#include "native_recovered_calls.h"
#include "native_subsystems.h"
unsigned native_runtime_memset(unsigned,unsigned,unsigned);
unsigned native_gui_GetClientRect(unsigned,unsigned*);
unsigned native_gui_CreateWindowEx(unsigned,unsigned,unsigned,unsigned,unsigned,int,int,int,int,unsigned,unsigned);
unsigned native_gui_DestroyControl(unsigned);
void native_gui_WindowToScreen(int,int*,int*);
int native_gui_DefaultMainWinProc(int,int,unsigned,unsigned);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define SW(a) (*(volatile unsigned*)(a))
#define SB(a) (*(volatile unsigned char*)(a))
#define SH(a) (*(volatile unsigned short*)(a))
static unsigned selector_mode_index(unsigned mode)
{
    for(unsigned i=0;i<=8;++i)if(SW(0x21cd6e0u+i*4u)==mode)return i;
    /* Factory misses left a saved value undefined; not an ordinary mode. */
    return 0;
}
static void selector_handwriting(unsigned mode)
{
    unsigned area=mode==64?0:1;SW(0x22a4284u)=area;
    native_pen_SetWord5fb8((int)area);
    if(mode==64)native_pen_AppendFourWords((int)SW(0x21cd5d4u),(int)SW(0x21cd5d8u),
                                        (int)SW(0x21cd5dcu),(int)SW(0x21cd5e0u));
    unsigned choice=SB(0x22a4210u),available=SW(0x22a420cu);
    if(!choice)SB(0x22a4211u)=(unsigned char)available;
    else if(choice==1&&(available&2u))SB(0x22a4211u)=2;
    else if(choice==2&&(available&4u))SB(0x22a4211u)=4;
    native_pen_SetWord5fc0((int)SW(0x23806f0u+SB(0x22a4211u)*4u));
    SH(0x22a4238u)=0;SB(0x22a426du)=0;
}
static void selector_close_post(int window)
{native_gui_PostMessage(window,0x31,0,0);}

FN(native_gui_ime_SelectorProc)
int native_gui_ime_SelectorProc(int window,int message,unsigned wparam,unsigned lparam)
{
    switch(message){
    case 0x60:{
        SW(0x2380734u)=0;SB(0x22a41c4u)=0;SW(0x22a41d8u)=0;SW(0x22a41dcu)=0;
        struct native_gui_rectangle client;
        native_gui_GetClientRect((unsigned)window,(unsigned*)&client);
        native_runtime_memset(0x22a41a0u,0,9);
        unsigned list=native_gui_CreateWindowEx(0x21cd718u,0,0x08100001u,0,200,
            0,0,client.right-client.left+1,client.bottom-client.top+1,(unsigned)window,0);
        SW(0x2380734u)=list;
        if(list==~0u){
            SW(0x2380734u)=0;native_gui_SendMessage(window,0x66,0,0);SW(0x22a427cu)=list;
            break;
        }
        for(unsigned i=0;i<=8;++i){
            unsigned mode=SW(0x21cd6e0u+i*4u);
            if(SW(0x22a4268u)&mode){
                unsigned row=SB(0x22a41c4u);SB(0x22a41c4u)=(unsigned char)(row+1u);
                SW(0x22a41a0u+row*4u)=mode;
                native_gui_SendMessage((int)SW(0x2380734u),0xf180,0,0x21cd670u+i*10u);
            }
        }
        break;
    }
    case 0xb1:native_gui_UpdateWindow(SW(0x2380734u),1);break;
    case 0x120:{
        unsigned notification=wparam>>16,id=(unsigned short)wparam;
        native_gui_GetClientRect(SW(0x22931e8u),(unsigned*)0x22a41c8u);
        if(id!=200||notification!=7)break;
        int selected=native_gui_SendMessage((int)SW(0x2380734u),0xf188,0,0);
        if(selected==-1)break;
        unsigned chosen=SW(0x22a41a0u+(unsigned)selected*4u);
        if(SW(0x22a4264u)!=chosen){
            native_runtime_memset(0x22a4250u,0,12);
            native_runtime_memset(0x22a425cu,0,notification);
            native_runtime_memset(0x22a4238u,0,22);
            native_gui_ime_ResetCharacterPage();SB(0x22a4272u)=0;SH(0x22a4270u)=0;
            SB(0x2380740u)=0;SB(0x22a4273u)=0;SB(0x22a4280u)=1;
        }
        SW(0x22a4264u)=chosen;SB(0x22a4280u)=1;
        unsigned current=selector_mode_index(chosen);
        unsigned previous=selector_mode_index(SW(0x22a41a0u+SB(0x22a419cu)*4u));
        SB(0x23800bcu)=(unsigned char)(chosen==64||chosen==128);
        if(current!=previous&&(chosen==64||chosen==128))selector_handwriting(chosen);
        native_gui_WindowToScreen(window,(int*)0x22a41d8u,(int*)0x22a41dcu);
        SB(0x22a4274u)=1;SB(0x22a4273u)=0;
        unsigned y=SH(0x21cd6ccu+current*2u);
        if(y!=SH(0x21cd6ccu+previous*2u))
            native_gui_MoveWindow((int)SW(0x22931e8u),0,(int)y,160,220-(int)y,1);
        native_gui_PostMessage((int)SW(0x22931e8u),0x7f7,current+1,SW(0x22a4264u));
        selector_close_post(window);break;
    }
    case 0x30:
        SB(0x2380741u)=1;SB(0x22a4282u)=1;
        for(unsigned i=0;i<=8;++i){
            if(SW(0x22a41a0u+i*4u)==SW(0x22a4264u)){SB(0x22a419cu)=(unsigned char)i;break;}
        }
        native_gui_SendMessage((int)SW(0x2380734u),0xf186,SB(0x22a419cu),0);
        native_gui_SetFocus(SW(0x2380734u));break;
    case 0x10:if(wparam==1)selector_close_post(window);break;
    case 0x31:
        SB(0x2380741u)=0;native_gui_ShowWindow((unsigned)window,0);SB(0x22a4274u)=1;
        native_gui_UpdateWindow(SW(0x22a4218u),1);native_gui_SetFocus(SW(0x22a4218u));
        native_gui_InvalidateRect(SW(0x22931e8u),0,0);
        native_gui_ShowWindow(SW(0x22931e8u),0x100);break;
    case 0x66:
        if(SW(0x2380734u)){native_gui_DestroyControl(SW(0x2380734u));SW(0x2380734u)=0;}
        native_gui_DestroyMainWindow((unsigned)window);native_gui_ThrowAwayMessages((unsigned)window);
        native_gui_MainWindowCleanup((unsigned)window);SW(0x2380738u)=0;return 0;
    default:break;
    }
    return native_gui_DefaultMainWinProc(window,message,wparam,lparam);
}
