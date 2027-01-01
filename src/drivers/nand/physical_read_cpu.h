/* Necessary CPU/atomic-MMIO operations only. No command, DMA or polling logic
 * is hidden here. Full saved PSR is restored, never unconditional IE enable. */
#ifndef PHYSICAL_READ_CPU_H
#define PHYSICAL_READ_CPU_H
#include "native_cpu_ie.h"
static __attribute__((always_inline)) inline void physical_atomic_set(unsigned address,unsigned bit)
{__asm__ volatile("bset [%0], %1"::"r"(address),"i"(bit):"cc","memory");}
static __attribute__((always_inline)) inline void physical_atomic_clear(unsigned address,unsigned bit)
{__asm__ volatile("bclr [%0], %1"::"r"(address),"i"(bit):"cc","memory");}
/* Save all PSR bits and mask interrupts before starting a NAND DMA.
 * The cleared PSR is a normal C input, also used by the compiler to
 * clear the length register. Early-clobber keeps it out of saved.
 * Reserve the old scratch register at each site. Otherwise Clang can
 * hoist later DMA setup across the snapshot and change the saved flags.
 * The two transfers must remain adjacent. Both exits restore saved. */
#define NAND_DMA_ENTRY(name, scratch) \
static __attribute__((always_inline)) inline unsigned name(void) \
{ \
    unsigned saved; \
    __asm__ volatile("ld.w %0, %%psr\n\tld.w %%psr, %1" \
                     : "=&r"(saved) : "r"(C33_PSR_CLEARED) \
                     : scratch,"cc","memory"); \
    return saved; \
}
NAND_DMA_ENTRY(physical_begin_nand_read, "r14")
NAND_DMA_ENTRY(physical_begin_nand_program, "r5")
#undef NAND_DMA_ENTRY

static __attribute__((always_inline)) inline void physical_restore_psr(unsigned saved)
{__asm__ volatile("ld.w %%psr, %0"::"r"(saved):"cc","memory");}
#endif
