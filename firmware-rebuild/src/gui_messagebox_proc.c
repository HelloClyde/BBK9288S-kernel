/* SPDX-License-Identifier: Apache-2.0 - original modal procedure and cleanup. */
#include "native_gui_messagebox.h"
#include "native_gui_focus.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define BYTE(a) (*(volatile unsigned char*)(a))
#define WORD(a) (*(volatile unsigned*)(a))
unsigned native_gui_GetDlgItem(unsigned,unsigned);
unsigned native_gui_GetDlgDefPushButton(unsigned);
unsigned native_gui_SetFocus(unsigned);
unsigned native_gui_GetCapture(void);
unsigned native_gui_SetTimer(unsigned,unsigned,unsigned);
unsigned native_gui_KillTimer(unsigned,unsigned);
static void stop_timer(unsigned window)
{
    if(BYTE(0x2380244)){
        BYTE(0x2380244)=0;WORD(0x2292f10)=native_gui_KillTimer(window,12);
    }
}
static void remove_hook(void)
{
    native_gui_messagebox_UnregisterHook((int)WORD(0x2292f14));WORD(0x2292f14)=0;
}
static void resume_system_message(void)
{
    if(BYTE(0x2380245)){
        BYTE(0x2380245)=0;native_gui_PostMessage(0,0x7fe,0,0);
    }
}
FN(native_gui_messagebox_Proc)
int native_gui_messagebox_Proc(int window,int message,unsigned wp,unsigned lp)
{
    unsigned target=(unsigned)window;
    switch(message){
    case 0x123:{
        unsigned button=native_gui_GetDlgDefPushButton(target);
        if(button)native_gui_SetFocus(button);
        if(BYTE(0x2380244))WORD(0x2292f10)=native_gui_SetTimer(target,12,1200);
        native_gui_SetWindowAdditionalData2(window,lp);return 0;
    }
    case 0xb1:native_gui_UpdateWindow(target,1);break;
    case 0x66:stop_timer(target);remove_hook();resume_system_message();break;
    case 0x144:
        if(!native_gui_GetCapture()){
            remove_hook();BYTE(0x2380244)=0;
            WORD(0x2292f10)=native_gui_KillTimer(target,12);
            native_gui_EndDialog(target,0);resume_system_message();
        }
        break;
    case 0x120:
        if(wp>=1&&wp<=7&&native_gui_GetDlgItem(target,wp)&&!native_gui_GetCapture()){
            stop_timer(target);remove_hook();native_gui_EndDialog(target,wp);resume_system_message();
        }
        break;
    case 0xa0:
        WORD(0x2292f14)=(unsigned)native_gui_messagebox_RegisterMouseHook(window,native_gui_messagebox_MouseHook);
        /* The original activation path also tests its wParam as a character. */
        __attribute__((fallthrough));
    case 0x11:{
        if((wp>>8)&255)break;
        unsigned id=0;
        switch((unsigned char)wp){
        case 27:
            if(!native_gui_GetCapture()){
                /* ID9 is the branch-delay-slot assignment in both paths. */
                id=9;if(BYTE(0x2380244))stop_timer(target);
                remove_hook();native_gui_EndDialog(target,id);resume_system_message();
            }
            break;
        case 'Y':case 'y':id=6;break;
        case 'N':case 'n':id=7;break;
        case 'A':case 'a':id=3;break;
        case 'R':case 'r':id=4;break;
        case 'I':case 'i':id=5;break;
        }
        if(id&&native_gui_GetDlgItem(target,id)&&!native_gui_GetCapture()){
            stop_timer(target);remove_hook();native_gui_EndDialog(target,id);resume_system_message();
        }
        break;
    }
    case 0x64:if(WORD(0x2292f14))remove_hook();break;
    case 0x7fe:BYTE(0x2380245)=1;return 0;
    }
    return native_gui_DefaultDialogProc(window,message,wp,lp);
}
