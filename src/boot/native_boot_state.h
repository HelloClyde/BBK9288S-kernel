/* SPDX-License-Identifier: Apache-2.0 */
#ifndef BBK_NATIVE_BOOT_STATE_H
#define BBK_NATIVE_BOOT_STATE_H
#include "native_subsystems.h"

/* vcre_tsk takes a top, not a size. All four addresses are observed at
 * cold boot. Distances between tops are not proven usable stack budgets. */
enum {
    BBK_GUI_SP   = 0x2280280u,
    BBK_IDLE_SP  = 0x2283280u,
    BBK_AUDIO_SP = 0x2286280u,
    BBK_USB_SP   = 0x2292280u,
    BBK_UART_CURSOR = 0x2292280u,
    BBK_UART_OUT = 0x2292284u,
    BBK_UART_IN = 0x22922c8u
};

/* Layout consumed by popn r1 / popn r15 / reti. Register order is the
 * hardware save order. Only the full context has the two accumulator words. */
typedef struct {
    native_u32 ahr, alr, registers[16], psr;
    native_addr32 pc;
} NativeTaskInitialFrame;
_Static_assert(offsetof(NativeTaskInitialFrame,registers)==8,"skip saved accumulators");
_Static_assert(offsetof(NativeTaskInitialFrame,psr)==72,"interrupt return status");
_Static_assert(offsetof(NativeTaskInitialFrame,pc)==76 && sizeof(NativeTaskInitialFrame)==80,"interrupt return PC");

enum { BBK_CONSOLE_CHUNK = 64 };
typedef union {
    struct { native_u8 count, data[BBK_CONSOLE_CHUNK]; } payload;
    native_u8 bytes[1+BBK_CONSOLE_CHUNK];
} NativeConsolePacket;
typedef struct {
    NativeConsolePacket input;
    native_u8 eof;
} NativeConsoleInput;
extern volatile native_u32 native_console_cursor;
extern volatile NativeConsolePacket native_console_output;
extern volatile NativeConsoleInput native_console_input;
_Static_assert(BBK_USB_SP==BBK_UART_CURSOR,"shared stack boundary");
_Static_assert(BBK_UART_CURSOR+sizeof(native_console_cursor)==BBK_UART_OUT,"console cursor");
_Static_assert(BBK_UART_OUT+sizeof(native_console_output)<=BBK_UART_IN,"separate serial buffers");
_Static_assert(BBK_UART_IN+offsetof(NativeConsoleInput,eof)==0x2292309u,"console EOF byte");
_Static_assert(sizeof(NativeConsoleInput)==66,"console input range");
/* Tied by the linker to the named owners. Fixed base access retains the
 * C33 instruction sequence of the polling and cold-start routines. */
#define BOOT_CURSOR (*(volatile native_u32 *)BBK_UART_CURSOR)
#define BOOT_OUTPUT (*(volatile NativeConsolePacket *)BBK_UART_OUT)
#define BOOT_INPUT (*(volatile NativeConsoleInput *)BBK_UART_IN)
#endif
