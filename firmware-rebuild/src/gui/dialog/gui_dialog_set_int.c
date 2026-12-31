/* SPDX-License-Identifier: Apache-2.0 */
#include "native_sprintf.h"
#include "native_gui_message_calls.h"
#include "native_gui_window_calls.h"
#include "native_gui_control_messages.h"
#include "native_gui_core_resources.h"
#include "native_runtime.h"

/* 0202a02e pushes 100, then the format string, then the value. The pinned
 * supplier at 020962b4 is sprintf: its first stack argument is a pointer.
 * Retain that original low-memory dependency and the explicit byte at 100.
 * This interface is not a recommendation to use a low address as a string. */
__attribute__((used,noinline,section(".c_native_gui_SetDlgItemInt")))
unsigned native_gui_SetDlgItemInt(int window,int id,unsigned value,unsigned is_signed)
{
    unsigned control=native_gui_GetDlgItem((unsigned)window,(unsigned)id);
    if(!control)return 0;
    char text[104];
    const char *format=(const char *)(is_signed ? GUI_NUMBER(signed_format) : GUI_NUMBER(unsigned_format));
    native_runtime_sprintf(text,(const char *)100u,format,value);
    text[100]=0;
    return native_gui_SendMessage((int)control,BBK_MSG_SETTEXT,0,(unsigned)text)==0;
}
