/* SPDX-License-Identifier: Apache-2.0
 * Internal power overlay, used while external RAM may be inaccessible.
 * None of these entries may call an external helper. The hardware vectors
 * rely on a pinned C33 prologue and RETI. The linker and machine audit
 * must verify every emitted byte, including implicit register saves.
 */
#include "native_iram_stages.h"
#include "native_wake_reason.h"
#include "native_power_registers.h"
#include "physical_read_cpu.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define B(a) (*(volatile unsigned char *)(a))
#define IRQ_RETURN(last) do { \
    __asm__ volatile("popn %%" #last "\n\treti" ::: "memory"); \
    __builtin_unreachable(); \
} while (0)

/* These three handlers save only R0. Keep the cause code in the low
 * byte of a retained-page address (e.g. 0x3f01 for code 1). C33 can
 * store that low byte directly at base + (0x3fc8 - 0x3f01), using R0
 * for both operands. A second scratch register would not be preserved. */
static __attribute__((always_inline)) inline void record_wake_reason(unsigned cause)
{
    const unsigned base=(BBK_WAKE_CAUSE_ADDRESS & ~255u) | cause;
    const unsigned displacement=BBK_WAKE_CAUSE_ADDRESS-base;
    register unsigned address __asm__("r0")=base;
    __asm__ volatile("" : "+r"(address) :: "memory");
    *(volatile unsigned char *)(address+displacement)=(unsigned char)address;
}

FN(native_launcher_iram_DefaultIRQ)
void native_launcher_iram_DefaultIRQ(void)
{
    record_wake_reason(BBK_WAKE_FALLBACK);
    IRQ_RETURN(r0);
}

FN(native_launcher_iram_WakeIRQ7)
void native_launcher_iram_WakeIRQ7(void)
{
    record_wake_reason(BBK_WAKE_VECTOR7);
    IRQ_RETURN(r0);
}

FN(native_launcher_iram_KeyIRQ)
void native_launcher_iram_KeyIRQ(void)
{
    register unsigned acknowledge __asm__("r0")=C33_REG_ADDR(C33_INTERRUPT.flags[7]);
    __asm__ volatile("bset [%0], 2"::"r"(acknowledge):"memory","cc");
    /* This vector already saves R0 and R1. Bind both operands so that
     * loading the retained byte address cannot corrupt a caller register.
     * The compiler must emit the address and the whole byte store. */
    register volatile unsigned char *target __asm__("r1")=&BBK_WAKE_CAUSE;
    register unsigned reason __asm__("r0")=BBK_WAKE_KEY_EDGE;
    __asm__ volatile("" : "+r"(target), "+r"(reason) :: "memory");
    *target=(unsigned char)reason;
    IRQ_RETURN(r1);
}

/* This body occupies the existing fourth slot. Neither the factory nor
 * the rebuilt vector producer assigns it to a hardware interrupt. Never
 * select it in place of the default handler or the identified vectors. */
FN(native_launcher_iram_Reason4IRQ)
void native_launcher_iram_Reason4IRQ(void)
{
    record_wake_reason(BBK_WAKE_NO_VECTOR);
    IRQ_RETURN(r0);
}

/* Vector 65. A compiler-saved R0 plus the complete IRQ bank consume
 * exactly 64 bytes below the hardware frame. No outgoing CALL, no
 * accumulator operations. The private stack contents are not input. */
FN(native_launcher_iram_RtcIRQ)
void native_launcher_iram_RtcIRQ(void)
{
    __asm__ volatile("pushn %%r14" ::: "r4","r5","r6","r7","r8","r9",
                     "r10","r11","r12","r13","r14","cc","memory");
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[7]),1);
    __asm__ volatile("nop":::"memory");
    if(C33_RTC.alarm_control&1u){
        BBK_WAKE_CAUSE=BBK_WAKE_RTC_EVENT;
        goto done;
    }
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.enable[7]),1);
    C33_RTC.counter_control=0;

    /* The register barriers keep the snapshot base available in a
     * register but avoid carrying the IRQ enable address across RTC I/O. */
    unsigned base=BBK_WAKE_RUN;
    __asm__ volatile("" : "+r"(base));
    unsigned char minute=C33_RTC.minute; B(base+offsetof(struct WakeState,minute))=minute;
    unsigned char hour=C33_RTC.hour;   B(base+offsetof(struct WakeState,hour))=hour;
    unsigned char dayLo=C33_RTC.day_lo;  B(base+offsetof(struct WakeState,day_low))=dayLo;
    unsigned char dayHi=C33_RTC.day_hi;  B(base+offsetof(struct WakeState,day_high))=dayHi;
    unsigned char low=C33_RTC.alarm_minute;    B(base+offsetof(struct WakeState,alarm_minute))=low;
    unsigned char high=C33_RTC.alarm_hour;   B(base+offsetof(struct WakeState,alarm_hour))=high;
    B(base+offsetof(struct WakeState,control))=C33_RTC.control;

    C33_RTC.counter_control=2;
    C33_RTC.minute=minute;
    C33_RTC.hour=hour;
    C33_RTC.day_lo=dayLo;
    C33_RTC.day_hi=dayHi;
    C33_RTC.alarm_minute=low;
    C33_RTC.alarm_hour=high;
    C33_RTC.control=0;
    C33_RTC.alarm_control|=0xe3;
    physical_atomic_set(C33_REG_ADDR(C33_RTC.alarm_control),4);
    physical_atomic_set(C33_REG_ADDR(C33_RTC.alarm_control),2);
    physical_atomic_set(C33_REG_ADDR(C33_RTC.alarm_control),3);
    physical_atomic_clear(C33_REG_ADDR(C33_RTC.alarm_control),4);
    C33_RTC.alarm_control|=3;
    C33_INTERRUPT.priority[11]=5;
    C33_RTC.counter_control=1;
    unsigned reg=C33_REG_ADDR(C33_RTC.alarm_control);
    __asm__ volatile("" : "+r"(reg));
    physical_atomic_set(reg+(C33_REG_ADDR(C33_INTERRUPT.enable[7])-C33_REG_ADDR(C33_RTC.alarm_control)),1);
    BBK_WAKE_CAUSE=BBK_WAKE_FALLBACK;
done:
    __asm__ volatile("popn %%r14\n\tpopn %%r0\n\treti" ::: "cc","memory");
    __builtin_unreachable();
}

/* Interruptible calibrated delays. The two branches reset R4 in the
 * delay slot on every path. Capture that value at the loop header.
 * C advances both counters and tests the long bound. Keep the
 * halfword truncations as one LD.UH each. A C cast can instead emit
 * a mask with two EXT words. iram_wake checks all three edges and
 * the compiler/CPU ownership of each word in addition to the bytes.
 */
static __attribute__((always_inline)) inline void timed_delay(unsigned ticks, unsigned count)
{
    const unsigned last=count-1u;
    register unsigned units __asm__("r6")=ticks;
    register unsigned outer __asm__("r5")=0;
    register unsigned counter __asm__("r4");
    register unsigned bound __asm__("r7");
    __asm__ goto volatile("cmp %1, %0\n\tjruge.d %l[done]\n\tld.w %%r4, 0"
        :: "r"(units),"r"(outer) : "r4","cc","memory" : done);
    if (last>3) {
        bound=last;
        __asm__ volatile("" : "+r"(bound) :: "memory");
    }
again:
    __asm__ volatile("" : "=r"(counter) :: "memory");
inner:
    __asm__ volatile("nop" : "+r"(counter) :: "memory");
    ++counter;
    __asm__ volatile("ld.uh %0, %0" : "+r"(counter) :: "cc");
    if (last>3) {
        if (counter <= bound) goto inner;
    } else {
        /* C folds <=3 to <4. Preserve the factory CMP and JRULE pair. */
        __asm__ goto volatile("cmp %0, %1\n\tjrule %l[inner]"
            :: "r"(counter),"i"(last) : "cc","memory" : inner);
    }
    counter=outer;
    __asm__ volatile("" : "+r"(counter) :: "memory");
    ++counter;
    __asm__ volatile("ld.uh %0, %1" : "=r"(outer) : "r"(counter));
    __asm__ goto volatile("cmp %1, %0\n\tjrult.d %l[again]\n\tld.w %%r4, 0"
        :: "r"(units),"r"(outer) : "r4","cc","memory" : again);
done:
    return;
}

FN(native_launcher_iram_Delay4000)
void native_launcher_iram_Delay4000(unsigned raw)
{
    register unsigned units __asm__("r6")=raw;
    __asm__ volatile("ld.uh %0, %0" : "+r"(units) :: "r5");
    timed_delay(units,4000);
}

FN(native_launcher_iram_Delay4)
void native_launcher_iram_Delay4(unsigned raw)
{
    register unsigned units __asm__("r6")=raw;
    __asm__ volatile("ld.uh %0, %0" : "+r"(units) :: "r5");
    timed_delay(units,4);
}
