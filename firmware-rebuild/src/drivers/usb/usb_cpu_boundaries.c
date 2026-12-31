/* SPDX-License-Identifier: Apache-2.0
 * Three independent waits. A single interrupt resumes at the next HALT.
 * The compiler supplies RET. There is no task policy in this CPU leaf. */
__attribute__((noinline,section(".c_native_usb_halt3")))
void native_usb_halt3(unsigned ignored)
{
    (void)ignored;
    __asm__ volatile("halt\nhalt\nhalt" ::: "memory");
}
#include "native_cpu_ie.h"
C33_IE_LEAF(native_usb_ie_set,1)
C33_IE_LEAF(native_usb_ie_clear,0)
