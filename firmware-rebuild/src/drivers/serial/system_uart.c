/* SPDX-License-Identifier: Apache-2.0
 * Factory build stamp and ordinary UART services. The write entry uses
 * a native PSR/interrupt-return continuation, which stays outside this TU. */
#include "native_time_city_rom.h"
#include "native_power_registers.h"
#include "native_service_ram.h"
#include "native_gui_boot.h"
#include "physical_read_cpu.h"
#include "runtime_format_abi.h"

#define UART_OWNER native_uart_Owner
#define UART_OPEN native_uart_Config.open
#define UART_MODE native_uart_Config.mode
#define UART_ERROR native_uart_Config.error
#define UART_THRESHOLD native_uart_Config.threshold
#define UART_RECEIVED native_uart_Receive.count
#define UART_TX_COUNT native_uart_Transmit.count
#define UART_RX_IN native_uart_ReceiveIndices.in
#define UART_RX_OUT native_uart_ReceiveIndices.out
#define UART_TX_IN native_uart_TransmitIndices.in
#define UART_TX_OUT native_uart_TransmitIndices.out
#define UART_IRQ_ENABLE C33_REG_ADDR(C33_INTERRUPT.enable[6])
#define UART_CTRL C33_UART.control
#define UART_CLOCK C33_UART_BAUD[0]

BOOT_FN(native_system_GetBuildStamp)
int native_system_GetBuildStamp(char *out)
{
    if(!out)return 0;
    native_runtime_sprintf(out,(const char *)BBK_FONT_TEXT(build_format),
        (const char *)BBK_FONT_TEXT(build_date),(const char *)BBK_FONT_TEXT(build_time));
    return 1;
}
static void clear_queues(void)
{
    UART_THRESHOLD=1;
    UART_RECEIVED=0;
    UART_TX_COUNT=0;
    UART_RX_IN=0;
    UART_RX_OUT=0;
    UART_TX_IN=0;
    UART_TX_OUT=0;
}

BOOT_FN(native_gui_UARTInit)
void native_gui_UARTInit(void)
{
    UART_OWNER=0;
    clear_queues();
    UART_OPEN=0;
    UART_ERROR=0;
    physical_atomic_set(C33_REG_ADDR(BBK_IO_LATCHES[2]),5);
    physical_atomic_set(C33_REG_ADDR(BBK_IO_LATCHES[3]),5);
    BBK_IO_SELECTORS[11]|=12;
    physical_atomic_clear(C33_REG_ADDR(BBK_IO_SELECTORS[11]),3);
}

/* RT_GUI 0x698. The baud table has five 32-bit words. Preserve the
 * original single-precision conversions and rounding of the divisor. */
BOOT_FN(native_gui_UARTOpen)
int native_gui_UARTOpen(int window,int mode,int baud,int parity)
{
    if(UART_OPEN)return -5;
    if(mode || parity || (unsigned)baud>4u)return -6;
    UART_OWNER=window;
    UART_MODE=mode;
    clear_queues();
    UART_ERROR=0;
    physical_atomic_clear(C33_REG_ADDR(BBK_IO_LATCHES[2]),5);
    UART_CTRL=0;
    BOOT_B(UART_IRQ_ENABLE)&=0xf8;
    UART_CLOCK=0;
    C33_PORTS.pins[0]|=3;
    C33_CLOCKS[14]&=0xf0;
    C33_CLOCKS[14]|=9;
    unsigned rate=native_soft_int_to_float(BOOT_W(BBK_SERIAL_RATE(baud)));
    unsigned ratio=native_soft_float_div(0x48b71b00u,rate);
    unsigned adjusted=native_soft_float_sub(ratio,0x3f000000u);
    C33_UART_BAUD[1]=native_soft_float_to_int(adjusted);
    UART_CLOCK=7;
    C33_UART.status=0;
    C33_UART.mode=0;
    UART_CTRL=3;
    C33_INTERRUPT.priority[9]&=15;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.priority[9]),6);
    C33_INTERRUPT.flags[6]|=7;
    BOOT_B(UART_IRQ_ENABLE)|=7;
    UART_CTRL|=0xc0;
    UART_OPEN=1;
    return 0;
}

BOOT_FN(native_gui_UARTClose)
void native_gui_UARTClose(void)
{
    UART_CTRL=0;
    BOOT_B(UART_IRQ_ENABLE)&=0xf8;
    UART_CLOCK=0;
    physical_atomic_set(C33_REG_ADDR(BBK_IO_LATCHES[2]),5);
    UART_OPEN=0;
}

BOOT_FN(native_gui_UARTRead)
int native_gui_UARTRead(unsigned char *out,int request,int *read_count)
{
    if(!UART_OPEN){
        if(read_count)*read_count=0;
        return -4;
    }
    if((int)UART_ERROR==-7){
        UART_THRESHOLD=request;
        UART_RECEIVED=0;
        UART_RX_IN=0;
        UART_RX_OUT=0;
        UART_ERROR=0;
        if(read_count)*read_count=0;
        return -7;
    }
    physical_atomic_clear(UART_IRQ_ENABLE,1);
    int available=UART_RECEIVED;
    if(request>available){
        unsigned pending=(unsigned)request-(unsigned)available;
        UART_THRESHOLD=pending;
        if((int)pending>256)UART_THRESHOLD=256;
        request=available;
    }else UART_THRESHOLD=1;
    UART_RECEIVED-=(unsigned)request;
    if(read_count)*read_count=request;
    for(unsigned n=(unsigned)request;n;--n){
        unsigned char index=UART_RX_OUT;
        UART_RX_OUT=index+1u;
        *out++=BOOT_B((unsigned)native_uart_Receive.bytes+index);
    }
    physical_atomic_set(UART_IRQ_ENABLE,1);
    int error=UART_ERROR;
    UART_ERROR=0;
    return error;
}

__attribute__((used,aligned(4),section(".bss.native_uart_Config")))
__typeof__(native_uart_Config) native_uart_Config;
_Static_assert(sizeof(native_uart_Config)==16,"uart_Config extent");

__attribute__((used,aligned(4),section(".bss.native_uart_Transmit")))
__typeof__(native_uart_Transmit) native_uart_Transmit;
_Static_assert(sizeof(native_uart_Transmit)==260,"uart_Transmit extent");

__attribute__((used,aligned(2),section(".bss.native_uart_TransmitIndices")))
__typeof__(native_uart_TransmitIndices) native_uart_TransmitIndices;
_Static_assert(sizeof(native_uart_TransmitIndices)==2,"uart_TransmitIndices extent");

__attribute__((used,aligned(4),section(".bss.native_uart_Receive")))
__typeof__(native_uart_Receive) native_uart_Receive;
_Static_assert(sizeof(native_uart_Receive)==260,"uart_Receive extent");

__attribute__((used,aligned(2),section(".bss.native_uart_ReceiveIndices")))
__typeof__(native_uart_ReceiveIndices) native_uart_ReceiveIndices;
_Static_assert(sizeof(native_uart_ReceiveIndices)==2,"uart_ReceiveIndices extent");

__attribute__((used,aligned(4),section(".bss.native_uart_Owner")))
__typeof__(native_uart_Owner) native_uart_Owner;
_Static_assert(sizeof(native_uart_Owner)==4,"uart_Owner extent");
