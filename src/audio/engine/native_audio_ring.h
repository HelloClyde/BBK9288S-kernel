/* SPDX-License-Identifier: Apache-2.0
 * The driver always uses one empty slot to distinguish full from empty.
 * Read the index again at every volatile access, as the ISR and worker
 * can see the queue at different times. */
#ifndef NATIVE_AUDIO_RING_H
#define NATIVE_AUDIO_RING_H
#include "native_audio_ram.h"
enum {
    AUDIO_QUEUE_BYTES=sizeof(((native_audio_register_queue*)0)->slots),
    AUDIO_QUEUE_COUNT=AUDIO_QUEUE_BYTES/sizeof(native_audio_register_entry)
};
_Static_assert(AUDIO_QUEUE_COUNT==16 && AUDIO_QUEUE_BYTES==128 &&
               __builtin_offsetof(native_audio_register_entry,reg)==0 &&
               __builtin_offsetof(native_audio_register_entry,value)==4,
               "codec register pairs");
/* Read the current index before taking a slot address. The producer and
 * consumer both implement signed remainder in unsigned C33 arithmetic.
 * Valid heads and tails are 0..15. Keep the wrapped-word behavior too. */
static inline __attribute__((always_inline))
unsigned native_audio_queue_next(unsigned index)
{
    unsigned next=index+1u;
    unsigned rounded=(int)next<0 ? index+AUDIO_QUEUE_COUNT : next;
    return next-(rounded&~(AUDIO_QUEUE_COUNT-1u));
}

static inline __attribute__((always_inline))
native_audio_address32 native_audio_queue_address(unsigned index)
{
    return (native_audio_address32)AUDIO_REGISTER_FIFO.slots+
           index*sizeof(native_audio_register_entry);
}
static inline __attribute__((always_inline))
volatile native_audio_register_entry *native_audio_queue_slot(unsigned index)
{
    return (volatile native_audio_register_entry *)native_audio_queue_address(index);
}

/* The consumer loads each member relative to the queue head, not a
 * cached slot pointer. Keep both volatile head reads in the caller. */
#define AUDIO_QUEUE_READ(index,member) \
    (*(volatile unsigned *)(native_audio_queue_address(index)+ \
                            __builtin_offsetof(native_audio_register_entry,member)))
#endif
