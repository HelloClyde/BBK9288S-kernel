/* SPDX-License-Identifier: Apache-2.0 - original dialog item message forwarding. */
#include "native_gui_caret_dialog.h"
#include "basic_controls_abi.h"
#include "native_recovered_calls.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
unsigned native_gui_GetDlgItem(unsigned window,unsigned id);
FN(native_gui_SendDlgItemMessage)
int native_gui_SendDlgItemMessage(int window,int id,int message,unsigned wp,unsigned lp)
{
    unsigned child=native_gui_GetDlgItem((unsigned)window,(unsigned)id);
    if(!child)return -1;
    return native_gui_SendMessage((int)child,message,wp,lp);
}
