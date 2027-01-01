/* Exact atomic bit operation retained at the two original sampling sites. */
#ifndef CALIBRATION_CPU_H
#define CALIBRATION_CPU_H
static __attribute__((always_inline)) inline void calibration_clear_control_bit0(void)
{
    __asm__ volatile("bclr [%0], 0"::"r"((unsigned)0x4819eu):"cc","memory");
}
#endif
