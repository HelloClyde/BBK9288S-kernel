/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_DESKTOP_REQUESTS_H
#define NATIVE_DESKTOP_REQUESTS_H
#include "native_subsystems.h"

enum NativeDesktopRequest {
    DESK_SCROLL_CLIENT=0xfd,
    DESK_SET_TIMER=0x162,
    DESK_KILL_TIMER=0x163,
    DESK_RESET_TIMER=0x164,
    DESK_POST_BROADCAST=0x166
};
/* ScrollWindow sends this stack record synchronously between the two
 * caret calls. wp holds the window itself. */
struct NativeScrollDelta { int dx,dy; };
_Static_assert(sizeof(struct NativeScrollDelta)==8 &&
               offsetof(struct NativeScrollDelta,dx)==0 &&
               offsetof(struct NativeScrollDelta,dy)==4,"client displacement");
/* Each timer request occupies four stack words. Only two are sent for a
 * cancellation and three for a set or reset. The tail is never read here. */
struct NativeTimerRequest {
    native_addr32 window;
    unsigned id,ticks;
    unsigned unused;
};
_Static_assert(sizeof(struct NativeTimerRequest)==16 &&
               offsetof(struct NativeTimerRequest,window)==0 &&
               offsetof(struct NativeTimerRequest,id)==4 &&
               offsetof(struct NativeTimerRequest,ticks)==8 &&
               offsetof(struct NativeTimerRequest,unused)==12,
               "timer request stack layout");
/* Broadcast sends only the message number and the two payload words.
 * The desktop picks each target from the live z-order lists. */
_Static_assert(sizeof(native_message)==28 && offsetof(native_message,message)==4 &&
               offsetof(native_message,wp)==8 && offsetof(native_message,lp)==12,
               "broadcast fields in a message record");
#endif
