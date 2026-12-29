/* SPDX-License-Identifier: Apache-2.0
 * Original vector70,02009D00..02009EEA. GPIO/ADC command and deferred timer
 * setup are ordinary C. Only the hardware frame save/restore needs assembly.
 * This candidate is unvalidated until actual IRQ source/exit tests pass.
 */
#include "native_interrupt_entry.h"
#include "native_touch_state.h"
#include "native_power_registers.h"
#include "native_boot_io.h"
#include "native_input_irq70.h"
#define IRQ_BYTE(a) (*(volatile unsigned char*)(a))
#define IRQ_HALF(a) (*(volatile unsigned short*)(a))

/* The native bus sequences contain ten NOP settling intervals. A volatile
 * C delay keeps the pause from being eliminated without retaining business
 * assembly. Exact physical bus timing is not established by QEMU testing. */
static void settle_serial_bus(void)
{
    for(volatile unsigned remaining=10;remaining;--remaining){}
}

__attribute__((used,noinline,section(".c_body_native_input_irq70")))
void native_input_irq70_body(void)
{
    C33_INTERRUPT.flags[7]=16;
    C33_INTERRUPT.enable[7]&=239;
    C33_TIMERS[3].control&=254;
    unsigned period;
    if(IRQ_BYTE(BBK_IO_POINTER_SAMPLING_MODE)==1)period=468;
    else if(IRQ_BYTE(BBK_IO_POINTER_SAMPLING_MODE)==2)period=1875;
    else period=937;
    C33_TIMERS[3].second=(unsigned short)period;
    C33_TIMERS[3].control|=2;
    C33_INTERRUPT.flags[3]|=64;
    C33_INTERRUPT.enable[3]|=64;
    C33_TIMERS[3].control|=1;
    IRQ_BYTE(BBK_IO_POINTER_ADC9)=0;
    native_input_TouchPacket.state=0;
    IRQ_BYTE(BBK_IO_POINTER_PHASE)=1;
    IRQ_BYTE(BBK_IO_POINTER_THRESHOLD)=16;

    C33_PORTS.pins[5]&=253;
    unsigned char command=147;
    settle_serial_bus();
    for(unsigned bit=0;bit<8;++bit){
        BBK_PEN_BUS.lines&=127;
        settle_serial_bus();
        unsigned char output=C33_PORTS.pins[5];
        if(command&128u)output|=8;
        else output&=247;
        C33_PORTS.pins[5]=output;
        settle_serial_bus();
        command=(unsigned char)(command<<1);
        BBK_PEN_BUS.lines|=128;
        settle_serial_bus();
    }
    C33_PORTS.pins[5]&=247;
    BBK_PEN_BUS.lines&=127;
    settle_serial_bus();
    BBK_PEN_BUS.lines|=128;
    settle_serial_bus();
    BBK_PEN_BUS.lines&=127;
    settle_serial_bus();
    /* The second low write is a separate native MMIO operation. */
    BBK_PEN_BUS.lines&=127;
    for(unsigned cycle=0;cycle<12;++cycle){
        settle_serial_bus();
        BBK_PEN_BUS.lines|=128;
        (void)BBK_PEN_BUS.lines;
        settle_serial_bus();
        BBK_PEN_BUS.lines&=127;
        settle_serial_bus();
    }
    for(unsigned cycle=0;cycle<3;++cycle){
        BBK_PEN_BUS.lines|=128;
        settle_serial_bus();
        BBK_PEN_BUS.lines&=127;
    }
}

/* Preserve every task GPR plus ALR/AHR before an ordinary C call. The CPU
 * already supplied the PSR/PC frame; RETI consumes that actual hardware frame.
 * This is the same complete CPU register-frame pattern as the proven USB IRQ
 * entry, and does not embed any original ordinary business instructions. */
C33_IRQ_CHECK(native_input_irq70_body);
C33_IRQ_ENTRY(native_input_irq70)
{
    __asm__ volatile("pushn %%r15\nld.w %%r0, %%alr\nld.w %%r1, %%ahr\npushn %%r1" ::: "memory");
    native_input_irq70_body();
    __asm__ volatile("popn %%r1\nld.w %%ahr, %%r1\nld.w %%alr, %%r0\npopn %%r15\nreti" ::: "memory");
    __builtin_unreachable();
}
