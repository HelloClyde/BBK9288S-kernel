/* SPDX-License-Identifier: Apache-2.0
 * Trace control from GUI slots +708, +70c. Start clears every record.
 * Stop leaves records readable, including when called twice. Neither
 * function writes code or relies on a count loaded from writable RAM.
 */
#include "native_heap_trace.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
FN(native_heap_TraceStart)
void native_heap_TraceStart(void)
{
    volatile unsigned *records=TRACE_RAM_Records.words;
    for(unsigned i=0;i<sizeof(TRACE_RAM_Records.words)/sizeof(*records);++i)records[i]=0;
    TRACE_SWITCH=TRACE_ON;
}
FN(native_start_RestoreHeapCode)
void native_start_RestoreHeapCode(void)
{
    TRACE_SWITCH=0;
}
