/* SPDX-License-Identifier: Apache-2.0
 * Original vector70,02009D00..02009EEA. GPIO/ADC command and deferred timer
 * setup are ordinary C. Only the hardware frame save/restore needs assembly.
 * This candidate is unvalidated until actual IRQ source/exit tests pass.
 */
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
    IRQ_BYTE(0x40287u)=16;
    IRQ_BYTE(0x40277u)&=239;
    IRQ_BYTE(0x4819eu)&=254;
    unsigned period;
    if(IRQ_BYTE(0x23800bcu)==1)period=468;
    else if(IRQ_BYTE(0x23800bcu)==2)period=1875;
    else period=937;
    IRQ_HALF(0x4819au)=(unsigned short)period;
    IRQ_BYTE(0x4819eu)|=2;
    IRQ_BYTE(0x40283u)|=64;
    IRQ_BYTE(0x40273u)|=64;
    IRQ_BYTE(0x4819eu)|=1;
    IRQ_BYTE(0x23800b9u)=0;
    IRQ_BYTE(0x229230du)=0;
    IRQ_BYTE(0x23800bau)=1;
    IRQ_BYTE(0x23800b8u)=16;

    IRQ_BYTE(0x402d5u)&=253;
    unsigned char command=147;
    settle_serial_bus();
    for(unsigned bit=0;bit<8;++bit){
        IRQ_BYTE(0x300020u)&=127;
        settle_serial_bus();
        unsigned char output=IRQ_BYTE(0x402d5u);
        if(command&128u)output|=8;
        else output&=247;
        IRQ_BYTE(0x402d5u)=output;
        settle_serial_bus();
        command=(unsigned char)(command<<1);
        IRQ_BYTE(0x300020u)|=128;
        settle_serial_bus();
    }
    IRQ_BYTE(0x402d5u)&=247;
    IRQ_BYTE(0x300020u)&=127;
    settle_serial_bus();
    IRQ_BYTE(0x300020u)|=128;
    settle_serial_bus();
    IRQ_BYTE(0x300020u)&=127;
    settle_serial_bus();
    /* The second low write is a separate native MMIO operation. */
    IRQ_BYTE(0x300020u)&=127;
    for(unsigned cycle=0;cycle<12;++cycle){
        settle_serial_bus();
        IRQ_BYTE(0x300020u)|=128;
        (void)IRQ_BYTE(0x300020u);
        settle_serial_bus();
        IRQ_BYTE(0x300020u)&=127;
        settle_serial_bus();
    }
    for(unsigned cycle=0;cycle<3;++cycle){
        IRQ_BYTE(0x300020u)|=128;
        settle_serial_bus();
        IRQ_BYTE(0x300020u)&=127;
    }
}

/* Preserve every task GPR plus ALR/AHR before an ordinary C call. The CPU
 * already supplied the PSR/PC frame; RETI consumes that actual hardware frame.
 * This is the same complete CPU register-frame pattern as the proven USB IRQ
 * entry, and does not embed any original ordinary business instructions. */
__attribute__((used,naked,section(".c_native_input_irq70")))
void native_input_irq70(void)
{
    __asm__ volatile(
        "pushn %r15\nld.w %r0, %alr\nld.w %r1, %ahr\npushn %r1\n"
        "call native_input_irq70_body\npopn %r1\nld.w %ahr, %r1\n"
        "ld.w %alr, %r0\npopn %r15\nreti\n");
}
