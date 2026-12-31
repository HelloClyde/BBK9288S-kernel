/* SPDX-License-Identifier: Apache-2.0
 * Polled serial console. These routines are distinct from the GUI UART
 * API and its interrupt-driven queues. */
#include "native_board_registers.h"
#include "native_boot_state.h"
#include "native_gui_boot.h"
#include "physical_read_cpu.h"
#include "native_runtime_soft.h"

BOOT_FN(native_console_Read)
unsigned native_console_Read(int descriptor,unsigned char *out,unsigned size)
{
    (void)descriptor;
    unsigned copied=0;
    while(size && BOOT_INPUT.eof!=1){
        unsigned available=BOOT_INPUT.input.payload.count;
        if(available){
            *out++=BOOT_B(BBK_UART_IN+BOOT_CURSOR);
            --size;
            ++BOOT_CURSOR;
            BOOT_INPUT.input.payload.count=available-1u;
            ++copied;
        }else{
            if(!BOOT_INPUT.input.payload.count)BOOT_INPUT.eof=1;
            BOOT_CURSOR=1;
        }
    }
    return copied;
}

BOOT_FN(native_console_ConfigureUART)
void native_console_ConfigureUART(unsigned baud)
{
    C33_PORTS.pins[0]|=3;
    C33_CLOCKS[14]&=0xf0;
    C33_CLOCKS[14]|=9;
    sf_u64 value=native_soft_int_to_double((int)baud);
    if((int)baud<0)value=native_soft_double_add(value,0x41f0000000000000ull);
    sf_u64 scale=native_soft_double_div(0x4116e36000000000ull,value);
    C33_UART_BAUD[1]=native_soft_double_to_int(native_soft_double_sub(scale,0x3fe0000000000000ull));
    C33_UART_BAUD[0]=7;
    C33_INTERRUPT.priority[9]&=15u;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.priority[9]),6);
    C33_INTERRUPT.flags[6]|=6;
    C33_UART.status=0;
    C33_UART.mode=0;
    C33_UART.control=3;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[6]),2);
    physical_atomic_set(C33_REG_ADDR(C33_UART.control),7);
}

BOOT_FN(native_console_PutChar)
int native_console_PutChar(int value)
{
    if(value==10){
        while(!(C33_UART.status&2u)){}
        C33_UART.tx=13;
    }
    while(!(C33_UART.status&2u)){}
    C33_UART.tx=value;
    return value;
}

/* Volatile polling state. Only reset the input fields touched by the original boot path. */
volatile native_u32 native_console_cursor __attribute__((used,aligned(4),section(".bss.native_console_cursor")));
_Static_assert(sizeof(native_console_cursor)==4,"native_console_cursor size");
volatile NativeConsolePacket native_console_output __attribute__((used,aligned(4),section(".bss.native_console_output")));
_Static_assert(sizeof(native_console_output)==65,"native_console_output size");
volatile NativeConsoleInput native_console_input __attribute__((used,aligned(4),section(".bss.native_console_input")));
_Static_assert(sizeof(native_console_input)==66,"native_console_input size");
