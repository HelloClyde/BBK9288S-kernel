/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_message_calls.h"
#include "native_gui_window_calls.h"
#include "native_gui_control_messages.h"
#include "native_service_ram.h"
#include "native_runtime.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
int native_gui_font_Strtol(const signed char *,signed char **,int);
unsigned native_runtime_strtoul(const signed char *,signed char **,int);

FN(native_gui_GetDlgItemInt)
unsigned native_gui_GetDlgItemInt(int window,int id,unsigned *translated,unsigned flag)
{
    signed char text[104];
    unsigned item=native_gui_GetDlgItem(window,id);
    if (!item || !native_gui_SendMessage(item,BBK_MSG_GETTEXT,100,(unsigned)text)) {
        if (translated) *translated=0;
        return 0;
    }
    /* On this ROM a nonzero flag selects the unsigned parser. */
    unsigned value=flag ? native_runtime_strtoul(text,0,0) : (unsigned)native_gui_font_Strtol(text,0,0);
    if (translated) *translated=1;
    return value;
}

FN(native_gui_AttachEnable)
void native_gui_AttachEnable(unsigned char state)
{
    /* One RET in the 20060802 ROM. */
    (void)state;
}

FN(native_gui_UARTReceivedSize)
int native_gui_UARTReceivedSize(void)
{
    return (int)native_uart_Receive.count;
}

