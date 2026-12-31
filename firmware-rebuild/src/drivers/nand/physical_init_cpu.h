/* Necessary single CPU timing instruction at original20804F2. Atomic bit
 * helpers are borrowed unchanged from the separately frozen Read7 source. */
#ifndef PHYSICAL_INIT_CPU_H
#define PHYSICAL_INIT_CPU_H
#include "physical_read_cpu.h"
static __attribute__((always_inline)) inline void physical_read_id_settle(void)
{__asm__ volatile("nop":::"memory");}
#endif
