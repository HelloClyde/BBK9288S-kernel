/* SPDX-License-Identifier: Apache-2.0
 * Shared default procedure: preserve message bands and signed coordinates. */
#include "native_gui_control_messages.h"
#include "native_subsystems.h"
#define FN(n) __attribute__((section(".c_" #n)))
extern unsigned native_gui_input_transition(unsigned,unsigned,unsigned,unsigned,unsigned);
extern unsigned native_gui_default_08_0f(unsigned,unsigned,unsigned,unsigned,unsigned);
extern unsigned native_gui_default_10_1f(unsigned,unsigned,unsigned,unsigned);
extern unsigned native_gui_default_20_5f(unsigned,unsigned,unsigned,unsigned);
extern unsigned native_gui_default_60_9f(unsigned,unsigned,unsigned,unsigned);
extern unsigned native_gui_default_a0_cf(unsigned,unsigned,unsigned,unsigned);
extern unsigned native_gui_default_d0_ef(unsigned,unsigned,unsigned,unsigned);
extern unsigned native_gui_default_120_13f(unsigned,unsigned,unsigned,unsigned);
extern unsigned native_gui_default_140_16f(unsigned,unsigned,unsigned,unsigned);

FN(native_gui_DefaultMainWinProc)
int native_gui_DefaultMainWinProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    if(message-1<=6)return native_gui_input_transition(window,message,wp,
        (unsigned)(int)(short)lp,(unsigned)(int)(short)(lp>>16));
    if(message-8<=7)return native_gui_default_08_0f(window,message,wp,
        (unsigned)(int)(short)lp,(unsigned)(int)(short)(lp>>16));
    if(message-BBK_MSG_FIRSTKEYMSG<=BBK_MSG_LASTKEYMSG-BBK_MSG_FIRSTKEYMSG)return native_gui_default_10_1f(window,message,wp,lp);
    if(message-BBK_MSG_FIRSTPOSTMSG<=BBK_MSG_LASTPOSTMSG-BBK_MSG_FIRSTPOSTMSG)return native_gui_default_20_5f(window,message,wp,lp);
    if(message-BBK_MSG_FIRSTCREATEMSG<=BBK_MSG_LASTCREATEMSG-BBK_MSG_FIRSTCREATEMSG)return native_gui_default_60_9f(window,message,wp,lp);
    if(message-BBK_MSG_FIRSTPAINTMSG<=BBK_MSG_LASTPAINTMSG-BBK_MSG_FIRSTPAINTMSG)return native_gui_default_a0_cf(window,message,wp,lp);
    if(message-BBK_MSG_FIRSTSESSIONMSG<=BBK_MSG_LASTSESSIONMSG-BBK_MSG_FIRSTSESSIONMSG)return native_gui_default_d0_ef(window,message,wp,lp);
    if(message-BBK_MSG_FIRSTCONTROLMSG<=BBK_MSG_LASTCONTROLMSG-BBK_MSG_FIRSTCONTROLMSG)return native_gui_default_120_13f(window,message,wp,lp);
    if(message-BBK_MSG_FIRSTSYSTEMMSG<=BBK_MSG_LASTSYSTEMMSG-BBK_MSG_FIRSTSYSTEMMSG)return native_gui_default_140_16f(window,message,wp,lp);
    if(message==0x7fe){
        native_gui_PostMessage(0,0x7fe,0,0);
        native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
    }
    return 0;
}
FN(native_gui_DefaultControlProc)
int native_gui_DefaultControlProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    if(message==BBK_MSG_SETTEXT)return 0;
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
