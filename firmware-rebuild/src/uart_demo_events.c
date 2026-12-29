/* SPDX-License-Identifier: Apache-2.0
 * Factory TestApp UART notification handlers, message 0x7f5.
 * The window procedure puts its window in R6 in both CALL delay slots.
 * The receive side gets its own edit target from the original value in RAM.
 * Only these two event handlers are defined here. The sender and the
 * window constructor are separate native entries. */
#include "native_gui_text_calls.h"
#include "native_diagnostic_rom.h"
#include "native_diagnostic_ram.h"
#include "native_launcher.h"
#include "native_recovered_calls.h"

struct T_GUI_LogFont;
struct T_GUI_LogFont *native_gui_SetHdcFont(int,unsigned char);
int native_gui_UARTRead(unsigned char *,int,int *);

#define DEMO_RECEIVED DIAG_VIEW.controls.received
#define DEMO_IN_EDIT DIAG_VIEW.controls.in_edit
#define DEMO_MESSAGE_BUFFER DIAG_AT(message)

LAUNCH_FN(native_uart_demo_Receive)
void native_uart_demo_Receive(unsigned window)
{
    (void)window;
    unsigned used=DEMO_RECEIVED;
    int count;
    int result=native_gui_UARTRead((unsigned char *)(DEMO_MESSAGE_BUFFER+used),
                                   (int)(128u-used),&count);
    if (result)
        DEMO_RECEIVED=0;
    else
        DEMO_RECEIVED=DEMO_RECEIVED+(unsigned)count;
    if (DEMO_RECEIVED==128u) {
        DEMO_RECEIVED=0;
        (void)native_gui_SendMessage(DEMO_IN_EDIT,0x134,0,DEMO_MESSAGE_BUFFER);
    }
}

LAUNCH_FN(native_uart_demo_Sent)
void native_uart_demo_Sent(unsigned window)
{
    native_gui_SetInstantPaint(1);
    volatile DC *dc=native_gui_GetClientDC(window);
    (void)native_gui_SetHdcFont((int)dc,0);
    (void)native_gui_TextOutLen((int)dc,116,90,(const signed char *)BBK_DIAG_TEXT(sent),-1);
    native_gui_ReleaseDC(dc);
    native_gui_SetInstantPaint(0);
}
