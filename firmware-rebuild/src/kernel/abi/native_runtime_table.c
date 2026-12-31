/* SPDX-License-Identifier: Apache-2.0
 * Fixed CRTL ABI at 0200021C, cross-checked with SDK RelocationTable.h. */
#include "native_runtime.h"
typedef struct native_runtime_api {
    native_addr32(*malloc_entry)(unsigned);
    void(*free_entry)(native_addr32);
    native_addr32(*calloc_entry)(unsigned,unsigned);
    native_addr32(*realloc_entry)(native_addr32,unsigned);
    int(*init_entry)(native_addr32,native_addr32);
    native_addr32 reserved;
} native_runtime_api;
_Static_assert(sizeof(native_runtime_api)==24,"six native CRTL slots");
_Static_assert(offsetof(native_runtime_api,free_entry)==4,"CRTL void free slot");
__attribute__((used,aligned(4),section(".native_runtime_table")))
const native_runtime_api native_runtime_table={native_runtime_malloc,native_runtime_free,
    native_runtime_calloc,native_runtime_realloc,native_heap_init,0};
