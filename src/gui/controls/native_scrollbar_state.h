/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_SCROLLBAR_STATE_H
#define NATIVE_SCROLLBAR_STATE_H
#include <stddef.h>
typedef struct native_scrollbar_state {
    int minimum,maximum,position,page,thumb_position,thumb_length;
    unsigned char flags,padding[3];
} native_scrollbar_state;
_Static_assert(sizeof(native_scrollbar_state)==28 && offsetof(native_scrollbar_state,flags)==24,"original scrollbar state");
#endif
