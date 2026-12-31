/* SPDX-License-Identifier: Apache-2.0
 * Factory serial-port demonstration built into TestApp. The constructor
 * stores an ordinary window procedure. UARTWrite retains its interrupt
 * handoff internally. Registering this demo in a launcher is out of scope. */
#include "native_gui_message_calls.h"
#include "native_gui_text_calls.h"
#include "native_diagnostic_rom.h"
#include "native_diagnostic_ram.h"
#include "native_launcher.h"
#include "native_gui_ime.h"
#include "native_recovered_calls.h"
struct T_GUI_LogFont;
struct T_GUI_LogFont *native_gui_SetHdcFont(int,unsigned char);
int native_gui_UARTOpen(int,int,int,int);
void native_gui_UARTClose(void);
int native_gui_UARTRead(unsigned char *,int,int *);
int native_gui_UARTWrite(const unsigned char *,int,int *);
extern volatile int native_gui_screen_width,native_gui_screen_height;

#define RECEIVED DIAG_VIEW.controls.received
#define OUT_EDIT DIAG_VIEW.controls.out_edit
#define IN_EDIT DIAG_VIEW.controls.in_edit
#define MESSAGE_BUFFER DIAG_AT(message)

/* Existing message callbacks both receive the window in R6. */
void native_uart_demo_Receive(unsigned window);
void native_uart_demo_Sent(unsigned window);

static __attribute__((always_inline)) inline void show_status(unsigned window,unsigned text)
{
    native_gui_SetInstantPaint(1);
    volatile DC *dc=native_gui_GetClientDC(window);
    (void)native_gui_SetHdcFont((int)dc,0);
    (void)native_gui_TextOutLen((int)dc,116,90,(const signed char *)text,-1);
    native_gui_ReleaseDC(dc);
    native_gui_SetInstantPaint(0);
}

LAUNCH_FN(native_uart_demo_Send)
int native_uart_demo_Send(unsigned window)
{
    /* MEDIT can append CR, LF and NUL after the requested count. */
    _Alignas(4) unsigned char text[516];
    (void)native_gui_SendMessage(native_uart_demo_Controls.out_edit,0x133,512,(unsigned)text);
    show_status(window,BBK_DIAG_TEXT(blank));
    (void)native_gui_SetFocus(native_uart_demo_Controls.out_edit);
    unsigned length=native_runtime_strlen((unsigned)text);
    /* Preserve the original LF then CR padding for valid lengths. At or
     * above capacity only the first 128 bytes are relevant to transmission. */
    if(length<=511u){
        text[length]=10;
        (void)native_runtime_memset((unsigned)text+length+1u,13,511u-length);
    }
    return native_gui_UARTWrite(text,128,0);
}

LAUNCH_FN(native_uart_demo_WindowProc)
int native_uart_demo_WindowProc(int window,int message,unsigned wp,unsigned lp)
{
    _Alignas(4) unsigned char scratch[516];
    if(message==0x60){
        native_gui_SetImeFilter(65535);
        native_gui_SetCurIme(1);
        (void)native_gui_OpenImeWindow(window);
        OUT_EDIT=native_gui_CreateWindowEx(BBK_DIAG_TEXT(multiline),BBK_DIAG_TEXT(outgoing),0x8483000u,0,0,4,80,156,64,window,0);
        IN_EDIT=native_gui_CreateWindowEx(BBK_DIAG_TEXT(edit),0,0x8403000u,0,1,4,10,144,64,window,0);
        volatile DC *dc=native_gui_GetClientDC(window);
        DIAG_VIEW.old_font=(unsigned)native_gui_SetHdcFont((int)dc,0);
        (void)native_gui_SendMessage(OUT_EDIT,0x132,0,0);
        (void)native_gui_SendMessage(OUT_EDIT,0x133,512,(unsigned)scratch);
        (void)native_gui_SetFocus(OUT_EDIT);
        native_gui_ReleaseDC(dc);
        RECEIVED=0;
        (void)native_gui_UARTOpen(window,0,2,0);
    }else if(message==0x120 && wp==2){
        (void)native_uart_demo_Send(window);
    }else if(message==0x7f5){
        if(!wp)native_uart_demo_Receive(window);
        else if(wp==1)native_uart_demo_Sent(window);
    }else if(message==0x10 && (unsigned short)wp==28){
        (void)native_gui_SendMessage(OUT_EDIT,0x132,0,0);
        (void)native_gui_SendMessage(OUT_EDIT,0x133,512,(unsigned)scratch);
    }else if(message==0x66){
        native_gui_UARTClose();
        (void)native_gui_DestroyMainWindow(window);
        (void)native_gui_PostQuitMessage(window);
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

_Static_assert(__builtin_types_compatible_p(__typeof__(&native_uart_demo_WindowProc),native_proc4)
               && offsetof(native_gui_main_create,callback)==24,"actual procedure slot");
LAUNCH_FN(native_uart_demo_Build)
void native_uart_demo_Build(volatile native_gui_main_create *create)
{
    create->style=0x28400000u;
    create->exstyle=0;
    create->caption=BBK_DIAG_TEXT(serial_title);
    create->menu=0;
    create->icon=0;
    create->callback=native_uart_demo_WindowProc;
    create->left=0;
    create->top=0;
    create->right=native_gui_screen_width;
    create->bottom=native_gui_screen_height;
    create->background=native_gui_GetSysPixelIndex(15);
    create->additional_data=0;
    create->host=0;
}

LAUNCH_FN(native_uart_demo_Run)
int native_uart_demo_Run(void)
{
    native_gui_main_create create;
    native_message message;
    native_uart_demo_Build(&create);
    unsigned window=native_gui_CreateMainWindow(&create);
    if(window==(unsigned)-1)return -1;
    while(native_gui_GetMessage(&message,window)){
        (void)native_gui_TranslateMessage(&message);
        (void)native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
    native_launcher_visibility(1,1);
    return 0;
}

__attribute__((used,aligned(4),section(".bss.native_uart_demo_PreviousFont")))
__typeof__(native_uart_demo_PreviousFont) native_uart_demo_PreviousFont;
_Static_assert(sizeof(native_uart_demo_PreviousFont)==4,"native_uart_demo_PreviousFont extent");

__attribute__((used,aligned(4),section(".bss.native_uart_demo_ReceivedMessage")))
__typeof__(native_uart_demo_ReceivedMessage) native_uart_demo_ReceivedMessage;
_Static_assert(sizeof(native_uart_demo_ReceivedMessage)==128,"native_uart_demo_ReceivedMessage extent");

__attribute__((used,aligned(4),section(".bss.native_uart_demo_Controls")))
__typeof__(native_uart_demo_Controls) native_uart_demo_Controls;
_Static_assert(sizeof(native_uart_demo_Controls)==12,"native_uart_demo_Controls extent");
