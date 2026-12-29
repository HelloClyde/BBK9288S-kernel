/* SPDX-License-Identifier: Apache-2.0
 * SDK _trace_init. Keep the public six-halfword snapshots and counts.
 * The trace enable flag replaces live instruction edits in this build.
 */
#include "native_runtime.h"
#include "native_heap_trace.h"
#define TRACE_FN(n) __attribute__((used,noinline,section(".c_" #n)))

static inline __attribute__((always_inline)) void trace_snapshot(unsigned slot,unsigned address)
{
    volatile unsigned short *to=TRACE_RAM_Snapshots[slot].instruction;
    const volatile unsigned short *from=(const volatile unsigned short *)address;
    /* Each template occupies exactly 12 bytes at 0x2068d2a + 12 * slot. */
    for(unsigned i=0;i<6u;++i)to[i]=from[i];
    TRACE_RAM_Lengths[slot]=6u;
}

TRACE_FN(native_heap_TraceInit)
void native_heap_TraceInit(void)
{
    TRACE_SWITCH=0;
    trace_snapshot(0,(unsigned)native_runtime_realloc);
    trace_snapshot(1,(unsigned)native_runtime_calloc);
    trace_snapshot(2,(unsigned)native_runtime_malloc);
    trace_snapshot(3,(unsigned)native_runtime_free);
    TRACE_CALLOC=0;
    TRACE_REALLOC=0;
}
