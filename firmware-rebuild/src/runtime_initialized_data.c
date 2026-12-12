/* SPDX-License-Identifier: Apache-2.0 */
#include "native_runtime.h"
#define FN(n) __attribute__((section(".c_" #n)))

FN(native_runtime_initialize_data)
void native_runtime_initialize_data(void)
{
    const volatile unsigned *source=(const volatile unsigned*)0x0225270c;
    volatile unsigned *target=(volatile unsigned*)0x02380000;
    volatile unsigned *const end=(volatile unsigned*)0x02395978;
    while(target<end)*target++=*source++;
}
