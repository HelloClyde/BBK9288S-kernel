/* SPDX-License-Identifier: Apache-2.0
 * SDK GUI +0x6a4 and its synthetic UART TX interrupt frame.
 * The success path transfers directly to vector 58 without a CALL.
 * native_ros_ret_int consumes its own CALL PC and eventually restores
 * the saved PSR and the SDK caller PC via RETI. */
#include "native_board_registers.h"
#include "native_service_ram.h"
#include "native_gui_boot.h"
#include "physical_read_cpu.h"

#define UART_OPEN native_uart_Config.open
#define UART_COUNT native_uart_Transmit.count
#define UART_TX_IN native_uart_TransmitIndices.in
#define UART_TX_BUFFER ((unsigned)native_uart_Transmit.bytes)
#define UART_ENABLE C33_REG_ADDR(C33_INTERRUPT.enable[6])

/* This symbol is an address-only interrupt vector, never an ordinary
 * CALL. Returning its address in R5 avoids an out-of-range JP relocation.
 * R4 is the SDK result. The veneer retains R8 for the final pointer CMP. */
extern void native_uart_TransmitIRQ(void);
typedef unsigned long long uart_write_result;
_Static_assert(sizeof(uart_write_result)==8 && sizeof(void *)==4,"C33 register pair");

__attribute__((used,noinline,section(".c_body_native_gui_UARTWrite")))
uart_write_result native_gui_UARTWrite_body(const unsigned char *input,int size,int *written)
{
    if(!UART_OPEN){
        if(written)*written=0;
        return (unsigned)-4;
    }
    unsigned copied=0;
    for(unsigned left=(unsigned)size;left;--left){
        /* 0x206892c is a byte read, not a full-buffer check. */
        (void)BOOT_B((unsigned)&native_uart_Transmit.count);
        physical_atomic_clear(UART_ENABLE,2);
        unsigned char index=UART_TX_IN;
        UART_TX_IN=index+1u;
        BOOT_B(UART_TX_BUFFER+index)=*input++;
        ++UART_COUNT;
        physical_atomic_set(UART_ENABLE,2);
        ++copied;
    }
    if(written)*written=(int)copied;
    return (uart_write_result)(unsigned)native_uart_TransmitIRQ<<32;
}

/* R8 holds the caller's output pointer. On failure the volatile slot
 * belongs to the C frame, which returns normally. On success the same
 * word becomes the synthetic IRQ PSR slot. The terminal CPU sequence
 * saves R0 one word below it and transfers to R5 without another CALL.
 * Keep each path's R8 reload after the status check. The linked audit
 * verifies that neither branch changes flags after the final CMP. */
__attribute__((used,noinline,section(".c_native_gui_UARTWrite")))
int native_gui_UARTWrite(const unsigned char *input,int size,int *written)
{
    int * volatile saved=written;
    register uart_write_result pair __asm__("r4")=native_gui_UARTWrite_body(input,size,written);
    if((int)pair){
        __asm__ volatile("" ::: "memory");
        register int *output __asm__("r8")=saved;
        __asm__ volatile("cmp %0, 0" :: "r"(output), "r"(pair) : "cc");
        return (int)pair;
    }
    register int *output __asm__("r8")=saved;
    __asm__ volatile("cmp %0, 0\npushn %%r0\nld.w %%r0, %%psr\n"
        "ld.w [%%sp+1], %%r0\nld.w %%r0, 0\nld.w %%psr, %%r0\npopn %%r0\njp %%r5\n"
        :: "r"(output),"r"(pair) : "memory","cc");
    __builtin_unreachable();
}
