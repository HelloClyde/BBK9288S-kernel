/* SPDX-License-Identifier: Apache-2.0
 * The SDK reserves 64 bytes per allocator snapshot. Only bytes 0..11
 * hold saved entry words. Keep the enable word at +12 of slot zero.
 * This replaces the original live instruction changes with a data switch.
 */
#ifndef NATIVE_HEAP_TRACE_H
#define NATIVE_HEAP_TRACE_H
#include <stddef.h>
/* Four 64-byte snapshot slots, six halfwords copied per slot. Only slot
 * zero's +12 word is a switch. No writes to executable memory. */
struct trace_snapshot_words {
    unsigned short instruction[6];
    unsigned control;
    unsigned char reserved[48];
};
struct trace_request {
    unsigned in_calloc,in_realloc,caller,bytes,width,resized,count,pointer;
};
typedef struct { unsigned caller,bytes,pointer; } trace_record;
union trace_buffer {
    trace_record items[4096];
    unsigned words[4096*3];
};
struct trace_display {
    unsigned size;
    unsigned char text[4096];
};
_Static_assert(sizeof(struct trace_snapshot_words)==64 &&
               offsetof(struct trace_snapshot_words,control)==12,"snapshot switch");
_Static_assert(sizeof(trace_record)==12 && offsetof(trace_record,pointer)==8,"heap record");
_Static_assert(offsetof(struct trace_display,text)==4,"SDK trace display text");
_Static_assert(offsetof(struct trace_request,in_calloc)==0,"request in_calloc");
_Static_assert(offsetof(struct trace_request,in_realloc)==4,"request in_realloc");
_Static_assert(offsetof(struct trace_request,caller)==8,"request caller");
_Static_assert(offsetof(struct trace_request,bytes)==12,"request bytes");
_Static_assert(offsetof(struct trace_request,width)==16,"request width");
_Static_assert(offsetof(struct trace_request,resized)==20,"request resized");
_Static_assert(offsetof(struct trace_request,count)==24,"request count");
_Static_assert(offsetof(struct trace_request,pointer)==28,"request pointer");
/* These independent objects exactly cover the RAM interval between
 * the UART owner word and the first pen working record. The output buffer
 * extends to the next known slot, not a new formatter length contract. */
extern volatile struct trace_snapshot_words native_trace_Snapshots[4];
extern volatile unsigned native_trace_Lengths[4];
extern volatile struct trace_request native_trace_Request;
extern volatile union trace_buffer native_trace_Records;
extern volatile struct trace_display native_trace_Display;

/* Preserve the prior C33 code, especially the return-address capture. */
#define TRACE_RAM_Snapshots (*(__typeof__(native_trace_Snapshots) *)0x022f8e3cu)
#define TRACE_RAM_Lengths (*(__typeof__(native_trace_Lengths) *)0x022f8f3cu)
#define TRACE_RAM_Request (*(__typeof__(native_trace_Request) *)0x022f8f4cu)
#define TRACE_RAM_Records (*(__typeof__(native_trace_Records) *)0x022f8f6cu)
#define TRACE_RAM_Display (*(__typeof__(native_trace_Display) *)0x02304f6cu)
#define TRACE_SWITCH TRACE_RAM_Snapshots[0].control
#define TRACE_ON 0x54524331u
#define TRACE_CALLOC TRACE_RAM_Request.in_calloc
#define TRACE_REALLOC TRACE_RAM_Request.in_realloc
#define TRACE_CALLER TRACE_RAM_Request.caller
#define TRACE_BYTES TRACE_RAM_Request.bytes
#define TRACE_WIDTH TRACE_RAM_Request.width
#define TRACE_RESIZED TRACE_RAM_Request.resized
#define TRACE_COUNT TRACE_RAM_Request.count
#define TRACE_POINTER TRACE_RAM_Request.pointer
void native_heap_TraceRecord(void);
void native_heap_TraceForget(void);
#endif
