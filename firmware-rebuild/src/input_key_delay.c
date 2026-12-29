/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_boot.h"

/* 02007f98 through 02007fa3 comprise four NOPs, ld.w r4,1 and RET. */
BOOT_FN(native_input_KeyDelayReady)
unsigned native_input_KeyDelayReady(void)
{
    __asm__ volatile("nop\n\tnop\n\tnop\n\tnop":::"memory");
    return 1;
}
