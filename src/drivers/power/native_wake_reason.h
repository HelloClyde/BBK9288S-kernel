/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_WAKE_REASON_H
#define NATIVE_WAKE_REASON_H
#include "native_retained_ram.h"

/* One byte survives the interval with the external memory bus switched
 * off. A latched RTC event still requires alarm_fired() before setting
 * alarm_pending. The fourth handler has no vector assignment. */
enum BbkWakeReason {
    BBK_WAKE_CLEAR=0, BBK_WAKE_FALLBACK=1, BBK_WAKE_VECTOR7=2,
    BBK_WAKE_KEY_EDGE=3, BBK_WAKE_NO_VECTOR=4, BBK_WAKE_RTC_EVENT=5
};

#define BBK_WAKE_CAUSE BBK_RETAINED.wake_reason
#define BBK_WAKE_CAUSE_ADDRESS BBK_RETAINED_ADDR(wake_reason)
_Static_assert(sizeof(BBK_WAKE_CAUSE)==1 && BBK_WAKE_CAUSE_ADDRESS==0x3fc8u,
               "wake IRQ retained byte");
#endif
