/* SPDX-License-Identifier: Apache-2.0 - actual desktop hook registration. */
#include "native_gui_messagebox.h"
#include "native_gui_rectangles.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
unsigned native_gui_GetCapture(void);
_Static_assert(sizeof(native_proc4)==4,"native hook payload is one address word");

FN(native_gui_messagebox_RegisterMouseHook)
int native_gui_messagebox_RegisterMouseHook(int window,native_proc4 hook)
{
    return native_gui_SendMessage(0,0x16e,(unsigned)window,(unsigned)hook);
}

FN(native_gui_messagebox_MouseHook)
int native_gui_messagebox_MouseHook(int window,int message,unsigned wp,unsigned lp)
{
    (void)message;(void)wp;
    if(native_gui_GetCapture())return 1;
    /* Invalid HWND leaves the original local rectangle unwritten. The C
     * invalid-window correction is reported separately from valid windows. */
    native_gui_rectangle rectangle={0,0,0,0};
    native_gui_GetWindowRect((unsigned)window,(unsigned*)&rectangle);
    return native_gui_PtInRect(&rectangle,(short)lp,(short)(lp>>16));
}
