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
#define AUDIO_QUEUE_SLOT(index) (NATIVE_AUDIO_RAM_REGISTERS_SLOTS+(index)*sizeof(native_audio_register_entry))
#define AUDIO_QUEUE_FIELD(index,field) (AUDIO_QUEUE_SLOT(index)+__builtin_offsetof(native_audio_register_entry,field))
#endif
