/* SPDX-License-Identifier: Apache-2.0
 * Shared default procedure: preserve message bands and signed coordinates. */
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
    if(message-0x10<=0xf)return native_gui_default_10_1f(window,message,wp,lp);
    if(message-0x20<=0x3f)return native_gui_default_20_5f(window,message,wp,lp);
    if(message-0x60<=0x3f)return native_gui_default_60_9f(window,message,wp,lp);
    if(message-0xa0<=0x2f)return native_gui_default_a0_cf(window,message,wp,lp);
    if(message-0xd0<=0x1f)return native_gui_default_d0_ef(window,message,wp,lp);
    if(message-0x120<=0x1f)return native_gui_default_120_13f(window,message,wp,lp);
    if(message-0x140<=0x2f)return native_gui_default_140_16f(window,message,wp,lp);
    if(message==0x7fe){
        native_gui_PostMessage(0,0x7fe,0,0);
        native_gui_SendMessage(window,0x66,0,0);
    }
    return 0;
}
FN(native_gui_DefaultControlProc)
int native_gui_DefaultControlProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    if(message==0x134)return 0;
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
