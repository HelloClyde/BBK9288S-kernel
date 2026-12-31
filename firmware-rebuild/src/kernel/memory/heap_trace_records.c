/* SPDX-License-Identifier: Apache-2.0
 * 9288S factory heap trace. Native wrappers save r0..r11 and publish
 * arguments via these RAM words before invoking the two record helpers.
 * The SDK display result points at a length word followed by text. */
#include "native_time_city_rom.h"
#include "runtime_format_abi.h"

#include "native_heap_trace.h"
#define TRACE_RECORDS TRACE_RAM_Records.items
#define TRACE_SIZE TRACE_RAM_Display.size
#define TRACE_TEXT ((unsigned)TRACE_RAM_Display.text)

FORMAT_FN(native_heap_TraceRecord)
void native_heap_TraceRecord(void)
{
    unsigned width=TRACE_WIDTH;
    unsigned count=TRACE_COUNT;
    unsigned in_calloc=TRACE_CALLOC;
    unsigned size=TRACE_BYTES;
    unsigned in_realloc=TRACE_REALLOC;
    unsigned resized=TRACE_RESIZED;
    unsigned caller=TRACE_CALLER;
    unsigned pointer=TRACE_POINTER;
    for(unsigned i=0;i<4096;++i){
        if(TRACE_RECORDS[i].pointer)continue;
        if(in_calloc)size=width*count;
        if(in_realloc)size=resized;
        TRACE_RECORDS[i].caller=caller;
        TRACE_RECORDS[i].bytes=size;
        TRACE_RECORDS[i].pointer=pointer;
        break;
    }
    TRACE_BYTES=size;
}

FORMAT_FN(native_heap_TraceForget)
void native_heap_TraceForget(void)
{
    unsigned pointer=TRACE_POINTER;
    for(unsigned i=0;i<4096;++i){
        if(TRACE_RECORDS[i].pointer!=pointer)continue;
        TRACE_RECORDS[i].pointer=0;
        break;
    }
}

FORMAT_FN(native_heap_TraceDisplay)
int *native_heap_TraceDisplay(void)
{
    TRACE_SIZE=0;
    int n=native_runtime_sprintf((char *)TRACE_TEXT,(const char *)BBK_EVENT_TEXT(heap_title));
    unsigned header=TRACE_SIZE+(unsigned)n;
    TRACE_SIZE=header;
    n=native_runtime_sprintf((char *)(TRACE_TEXT+header),(const char *)BBK_EVENT_TEXT(heap_columns));
    TRACE_SIZE+=(unsigned)n;
    for(unsigned i=0;i<4096;++i){
        unsigned pointer=TRACE_RECORDS[i].pointer;
        if(!pointer)continue;
        unsigned pos=TRACE_SIZE;
        unsigned caller=TRACE_RECORDS[i].caller;
        int bytes=(int)TRACE_RECORDS[i].bytes;
        n=native_runtime_sprintf((char *)(TRACE_TEXT+pos),(const char *)BBK_EVENT_TEXT(heap_line),
                                 pointer,caller,bytes);
        unsigned length=TRACE_SIZE+(unsigned)n;
        TRACE_SIZE=length;
        if((int)length>0xf80){
            native_runtime_strcpy(TRACE_TEXT+length,BBK_EVENT_TEXT(heap_full));
            TRACE_SIZE+=22;
            break;
        }
    }
    ++TRACE_SIZE;
    return (int *)&TRACE_RAM_Display.size;
}

/* The loader does not initialize these NOLOAD objects. */
__attribute__((used,aligned(4),section(".bss.native_trace_Snapshots")))
__typeof__(native_trace_Snapshots) native_trace_Snapshots;
_Static_assert(sizeof(native_trace_Snapshots)==256,"native_trace_Snapshots extent");
__attribute__((used,aligned(4),section(".bss.native_trace_Lengths")))
__typeof__(native_trace_Lengths) native_trace_Lengths;
_Static_assert(sizeof(native_trace_Lengths)==16,"native_trace_Lengths extent");
__attribute__((used,aligned(4),section(".bss.native_trace_Request")))
__typeof__(native_trace_Request) native_trace_Request;
_Static_assert(sizeof(native_trace_Request)==32,"native_trace_Request extent");
__attribute__((used,aligned(4),section(".bss.native_trace_Records")))
__typeof__(native_trace_Records) native_trace_Records;
_Static_assert(sizeof(native_trace_Records)==49152,"native_trace_Records extent");
__attribute__((used,aligned(4),section(".bss.native_trace_Display")))
__typeof__(native_trace_Display) native_trace_Display;
_Static_assert(sizeof(native_trace_Display)==4100,"native_trace_Display extent");
