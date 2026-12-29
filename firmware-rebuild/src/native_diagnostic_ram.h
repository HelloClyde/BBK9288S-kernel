/* SPDX-License-Identifier: Apache-2.0
 * Only the 128 bytes requested by UARTRead are described here. No claim
 * about the gap preceding the received count or implicit termination.
 * The stock count and destination arithmetic are both unsigned words.
 */
#ifndef NATIVE_DIAGNOSTIC_RAM_H
#define NATIVE_DIAGNOSTIC_RAM_H
struct native_uart_demo_controls {
    unsigned received, out_edit, in_edit;
};
extern volatile unsigned native_uart_demo_PreviousFont;
extern volatile unsigned native_diagnostic_FullMode;
extern volatile unsigned char native_uart_demo_ReceivedMessage[128];
extern volatile struct native_uart_demo_controls native_uart_demo_Controls;
/* Literal base arithmetic is retained only at original shared-address sites.
 * The unnamed intervals are layout gaps, not owned or initialized bytes. */
struct native_diagnostic_view {
    unsigned old_font,full;
    unsigned char unclaimed10[8],message[128],unclaimed98[384];
    struct native_uart_demo_controls controls;
};
#define DIAG_VIEW (*(volatile struct native_diagnostic_view *)0x22f7408u)
#define DIAG_AT(member) (0x22f7408u+(unsigned)__builtin_offsetof(struct native_diagnostic_view,member))
_Static_assert(DIAG_AT(full)==0x22f740cu && DIAG_AT(message)==0x22f7418u,"diagnostic offsets");
_Static_assert(DIAG_AT(controls)==0x22f7618u && sizeof(struct native_diagnostic_view)==540,"diagnostic controls");

_Static_assert(__builtin_offsetof(struct native_uart_demo_controls,out_edit)==4,"UART send editor");
_Static_assert(__builtin_offsetof(struct native_uart_demo_controls,in_edit)==8,"UART receive editor");
#endif
