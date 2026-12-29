/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_HEAP_STATE_H
#define NATIVE_HEAP_STATE_H
#include "native_runtime.h"
#include "native_program_memory.h"
#include <stddef.h>
/* Separate linker-owned words. The diagnostic snapshot starts at the
 * second word (table_high). It must not include the heap start address. */
extern volatile native_addr32 native_heap_start, native_heap_table_high;
extern volatile native_addr32 native_heap_data_end, native_heap_table_low;
extern volatile unsigned native_heap_count;
struct native_heap_meter {
    native_addr32 table_high, data_end, table_low;
    unsigned count;
};
#define BBK_HEAP_WORDS 0x0231a790u
#define HEAP_METER (*(const volatile struct native_heap_meter *)(BBK_HEAP_WORDS+4u))
enum { HEAP_STRIDE=sizeof(native_heap_record), HEAP_USED=1 };
_Static_assert(sizeof(struct native_heap_meter)==16 &&
               offsetof(struct native_heap_meter,data_end)==4 &&
               offsetof(struct native_heap_meter,table_low)==8 &&
               offsetof(struct native_heap_meter,count)==12 &&
               offsetof(native_heap_record,size_flags)==4 &&
               HEAP_STRIDE==8,"factory heap offsets");
#endif
