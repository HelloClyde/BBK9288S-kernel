/* SPDX-License-Identifier: Apache-2.0 - original modal procedure and cleanup. */
#include "native_gui_message_calls.h"
#include "native_gui_window_calls.h"
#include "native_gui_messagebox.h"
#include "native_messagebox_protocol.h"
#include "native_gui_dialog_state.h"
#include "native_gui_focus.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
unsigned native_gui_GetDlgDefPushButton(unsigned);
#include "native_gui_hook_calls.h"
static void stop_timer(unsigned window)
{
    if(native_gui_messagebox_auto_close){
        native_gui_messagebox_auto_close=0;native_gui_messagebox_timer_result=native_gui_KillTimer(window,MESSAGE_BOX_TIMER);
    }
}
static void remove_hook(void)
{
    native_gui_messagebox_UnregisterHook((int)native_gui_messagebox_hook);native_gui_messagebox_hook=0;
}
static void resume_system_message(void)
{
    if(native_gui_messagebox_deferred){
        native_gui_messagebox_deferred=0;native_gui_PostMessage(0,MESSAGE_BOX_DEFERRED,0,0);
    }
}
FN(native_gui_messagebox_Proc)
int native_gui_messagebox_Proc(int window,int message,unsigned wp,unsigned lp)
{
    unsigned target=(unsigned)window;
    switch(message){
    case MBOX_MSG_INITDIALOG:{
        unsigned button=native_gui_GetDlgDefPushButton(target);
        if(button)native_gui_SetFocus(button);
        if(native_gui_messagebox_auto_close)native_gui_messagebox_timer_result=native_gui_SetTimer(target,MESSAGE_BOX_TIMER,MESSAGE_BOX_INTERVAL);
        native_gui_SetWindowAdditionalData2(window,lp);return 0;
    }
    case BBK_MSG_PAINT:native_gui_UpdateWindow(target,1);break;
    case BBK_MSG_CLOSE:stop_timer(target);remove_hook();resume_system_message();break;
    case MBOX_MSG_TIMER:
        if(!native_gui_GetCapture()){
            remove_hook();native_gui_messagebox_auto_close=0;
            native_gui_messagebox_timer_result=native_gui_KillTimer(target,MESSAGE_BOX_TIMER);
            native_gui_EndDialog(target,0);resume_system_message();
        }
        break;
    case BBK_MSG_COMMAND:
        if(wp>=MBOX_IDOK&&wp<=MBOX_IDNO&&native_gui_GetDlgItem(target,wp)&&!native_gui_GetCapture()){
            stop_timer(target);remove_hook();native_gui_EndDialog(target,wp);resume_system_message();
        }
        break;
    case MBOX_MSG_SHOWWINDOW:
        native_gui_messagebox_hook=(unsigned)native_gui_messagebox_RegisterMouseHook(window,native_gui_messagebox_MouseHook);
        /* The original SHOWWINDOW path also tests its wParam as a character. */
        __attribute__((fallthrough));
    case BBK_MSG_CHAR:{
        if((wp>>8)&255)break;
        unsigned id=0;
        switch((unsigned char)wp){
        case '\x1b':
            if(!native_gui_GetCapture()){
                /* ID9 is the branch-delay-slot assignment in both paths. */
                id=MBOX_IDC_EXIT;if(native_gui_messagebox_auto_close)stop_timer(target);
                remove_hook();native_gui_EndDialog(target,id);resume_system_message();
            }
            break;
        case 'Y':case 'y':id=MBOX_IDYES;break;
        case 'N':case 'n':id=MBOX_IDNO;break;
        case 'A':case 'a':id=MBOX_IDABORT;break;
        case 'R':case 'r':id=MBOX_IDRETRY;break;
        case 'I':case 'i':id=MBOX_IDIGNORE;break;
        }
        if(id&&native_gui_GetDlgItem(target,id)&&!native_gui_GetCapture()){
            stop_timer(target);remove_hook();native_gui_EndDialog(target,id);resume_system_message();
        }
        break;
    }
    case BBK_MSG_DESTROY:if(native_gui_messagebox_hook)remove_hook();break;
    case MESSAGE_BOX_DEFERRED:native_gui_messagebox_deferred=1;return 0;
    }
    return native_gui_DefaultDialogProc(window,message,wp,lp);
}

/* The three adjacent flag bytes are initialized by the normal boot copy.
 * Timer results and hook handles are written by the modal procedure. */
__attribute__((used,aligned(1),section(".bss.native_gui_messagebox_auto_close")))
__typeof__(native_gui_messagebox_auto_close) native_gui_messagebox_auto_close;
_Static_assert(sizeof(native_gui_messagebox_auto_close)==1,"native_gui_messagebox_auto_close extent");
__attribute__((used,aligned(1),section(".bss.native_gui_messagebox_deferred")))
__typeof__(native_gui_messagebox_deferred) native_gui_messagebox_deferred;
_Static_assert(sizeof(native_gui_messagebox_deferred)==1,"native_gui_messagebox_deferred extent");
__attribute__((used,aligned(1),section(".bss.native_gui_messagebox_busy")))
__typeof__(native_gui_messagebox_busy) native_gui_messagebox_busy;
_Static_assert(sizeof(native_gui_messagebox_busy)==1,"native_gui_messagebox_busy extent");
__attribute__((used,aligned(4),section(".bss.native_gui_messagebox_timer_result")))
__typeof__(native_gui_messagebox_timer_result) native_gui_messagebox_timer_result;
_Static_assert(sizeof(native_gui_messagebox_timer_result)==4,"native_gui_messagebox_timer_result extent");
__attribute__((used,aligned(4),section(".bss.native_gui_messagebox_hook")))
__typeof__(native_gui_messagebox_hook) native_gui_messagebox_hook;
_Static_assert(sizeof(native_gui_messagebox_hook)==4,"native_gui_messagebox_hook extent");
