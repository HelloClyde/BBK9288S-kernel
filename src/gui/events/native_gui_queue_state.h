/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_QUEUE_STATE_H
#define NATIVE_GUI_QUEUE_STATE_H
/* Queue and notify allocator defaults use different SDK limits. */
enum { QUEUE_DEFAULT_DEPTH=16, QUEUE_NOTIFY_BLOCKS=64 };
/* Low bits are individual timer slots. The tick bit generates a separate
 * timer message with a null window and timer ID zero. */
#define QUEUE_TIMER_SLOTS 16u
#define QUEUE_TIMER_BITS  0x0000ffffu
#define QUEUE_PAINT       0x02000000u
#define QUEUE_NOTIFY      0x10000000u
#define QUEUE_TICK        0x20000000u
#define QUEUE_POSTED      0x40000000u
#define QUEUE_QUIT        0x80000000u
/* The notification and post flags require their own nonempty checks. */
#define QUEUE_PENDING_DIRECT (QUEUE_QUIT|QUEUE_TICK|QUEUE_PAINT|QUEUE_TIMER_BITS)
enum NativeQueuedMessage { QUEUED_PAINT=0xb1, QUEUED_QUIT=0x140, QUEUED_TIMER=0x144 };
_Static_assert(QUEUE_PENDING_DIRECT==0xa200ffffu &&
               QUEUE_TIMER_BITS==((1u<<QUEUE_TIMER_SLOTS)-1u),"pending queue bits");
/* Keep one table per reader. A variable rotate for ~(1u << slot)
 * miscompiles high slots with the pinned C33 backend. */
#define QUEUE_TIMER_CLEAR_VALUES { \
    0xfffffffeu,0xfffffffdu,0xfffffffbu,0xfffffff7u, \
    0xffffffefu,0xffffffdfu,0xffffffbfu,0xffffff7fu, \
    0xfffffeffu,0xfffffdffu,0xfffffbffu,0xfffff7ffu, \
    0xffffefffu,0xffffdfffu,0xffffbfffu,0xffff7fffu }
#endif
