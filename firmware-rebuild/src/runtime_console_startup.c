/* SPDX-License-Identifier: Apache-2.0 */
#include "native_heap_state.h"
#include "native_heap_trace.h"
#include "native_runtime_console.h"
#define FN(n) __attribute__((section(".c_" #n)))
/* Private compiler console records; not the SDK's filesystem u_FAT_FILE. */
struct native_console_record {
    unsigned short flags;
    unsigned char reserved;
    unsigned char padding;
    unsigned descriptor;
};
_Static_assert(sizeof(struct native_console_record)==8,"console record stride");
_Static_assert(__builtin_offsetof(struct native_console_record,descriptor)==4,"console descriptor offset");
__attribute__((used,section(".bss.native_console_records")))
volatile struct native_console_record native_console_records[3];
__attribute__((used,section(".bss.native_console_stdin")))
struct native_console_stream *volatile native_console_stdin;
__attribute__((used,section(".bss.native_console_stdout")))
struct native_console_stream *volatile native_console_stdout;
__attribute__((used,section(".bss.native_console_stderr")))
struct native_console_stream *volatile native_console_stderr;
__attribute__((used,section(".bss.native_runtime_initialized")))
volatile unsigned native_runtime_initialized;
__attribute__((used,section(".bss.native_runtime_errno")))
volatile unsigned native_runtime_errno;
__attribute__((used,section(".bss.native_runtime_console_state")))
volatile int native_runtime_console_state;

/* Runtime heap control words owned alongside console startup. */
__attribute__((used,aligned(4),section(".bss.native_heap_start")))
volatile native_addr32 native_heap_start;
_Static_assert(sizeof(native_heap_start)==4,"heap_start ABI");
__attribute__((used,aligned(4),section(".bss.native_heap_table_high")))
volatile native_addr32 native_heap_table_high;
_Static_assert(sizeof(native_heap_table_high)==4,"heap_table_high ABI");
__attribute__((used,aligned(4),section(".bss.native_heap_data_end")))
volatile native_addr32 native_heap_data_end;
_Static_assert(sizeof(native_heap_data_end)==4,"heap_data_end ABI");
__attribute__((used,aligned(4),section(".bss.native_heap_table_low")))
volatile native_addr32 native_heap_table_low;
_Static_assert(sizeof(native_heap_table_low)==4,"heap_table_low ABI");
__attribute__((used,aligned(4),section(".bss.native_heap_count")))
volatile unsigned native_heap_count;
_Static_assert(sizeof(native_heap_count)==4,"heap_count ABI");

FN(native_runtime_initialize)
int native_runtime_initialize(void)
{
    TRACE_SWITCH=0; /* A warm restart does not inherit a live trace. */
    native_runtime_errno=0;
    for(unsigned i=0;i<3;++i){
        native_console_records[i].flags=69;
        native_console_records[i].reserved=0;
        native_console_records[i].descriptor=i;
    }
    native_console_stdin=(struct native_console_stream*)&native_console_records[0];
    native_console_stdout=(struct native_console_stream*)&native_console_records[1];
    native_console_stderr=(struct native_console_stream*)&native_console_records[2];
    /* Preserve the original unaligned endpoints: heap_init aligns both. */
    (void)native_heap_init(BBK_HEAP_FIRST_ARG,BBK_HEAP_LAST_ARG);
    native_runtime_initialized=1;
    native_runtime_console_state=-1;
    return -1;
}
