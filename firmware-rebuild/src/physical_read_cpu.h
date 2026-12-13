/* Necessary CPU/atomic-MMIO operations only. No command, DMA or polling logic
 * is hidden here. Full saved PSR is restored, never unconditional IE enable. */
#ifndef PHYSICAL_READ_CPU_H
#define PHYSICAL_READ_CPU_H
static __attribute__((always_inline)) inline void physical_atomic_set(unsigned address,unsigned bit)
{__asm__ volatile("bset [%0], %1"::"r"(address),"i"(bit):"cc","memory");}
static __attribute__((always_inline)) inline void physical_atomic_clear(unsigned address,unsigned bit)
{__asm__ volatile("bclr [%0], %1"::"r"(address),"i"(bit):"cc","memory");}
static __attribute__((always_inline)) inline unsigned physical_save_clear_psr(void)
{
    unsigned saved,scratch;
    /* Both outputs early-clobber: saved must not alias the zero scratch. */
    __asm__ volatile("ld.w %0, %%psr\n\tld.w %1, 0\n\tld.w %%psr, %1"
        :"=&r"(saved),"=&r"(scratch)::"cc","memory");
    return saved;
}
static __attribute__((always_inline)) inline void physical_restore_psr(unsigned saved)
{__asm__ volatile("ld.w %%psr, %0"::"r"(saved):"cc","memory");}
#endif
