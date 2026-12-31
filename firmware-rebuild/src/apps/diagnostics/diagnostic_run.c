/* SPDX-License-Identifier: Apache-2.0
 * Factory diagnostic AppEntry, 0205a29a..0205a2f8. Its address is stored in
 * the PFUN field of 17 attr=2/3 course records. Those records are launched
 * by filename. Nothing here selects them or adds a diagnostic menu item. */
#include "native_gui_message_calls.h"
#include "native_diagnostic_ram.h"
#include "native_gui_lifecycle.h"
#include "native_registry.h"


int native_uart_demo_Run(void);
void native_diagnostic_Build(volatile native_gui_main_create *);

__attribute__((used,noinline,section(".c_native_diagnostic_Run")))
int native_diagnostic_Run(int owner)
{
    native_message message;
    native_gui_main_create create;
    (void)owner;
    /* The UART demonstration is a separate window with its own message
     * filter. The original continues even when that window could not open. */
    (void)native_uart_demo_Run();
    native_diagnostic_Build(&create);
    unsigned window=native_gui_CreateMainWindow(&create);
    DIAG_VIEW.full=0;
    if(window==(unsigned)-1)return -1;
    while(native_gui_GetMessage(&message,0)){
        (void)native_gui_TranslateMessage(&message);
        (void)native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
    return 0;
}

_Static_assert(__builtin_types_compatible_p(native_app_entry,__typeof__(&native_diagnostic_Run)),
               "AppEntry PFUN int(int)");


__attribute__((used,aligned(4),section(".bss.native_diagnostic_FullMode")))
__typeof__(native_diagnostic_FullMode) native_diagnostic_FullMode;
_Static_assert(sizeof(native_diagnostic_FullMode)==4,"native_diagnostic_FullMode extent");
