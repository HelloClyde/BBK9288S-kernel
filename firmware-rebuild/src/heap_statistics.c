/* SPDX-License-Identifier: Apache-2.0
 * 0205E9AE..0205EA1C: inspect real allocator descriptors and count free/used
 * records. The descriptor low bit marks ownership; remaining bits are kept
 * as native unsigned words. No diagnostic label argument is consumed.
 */
#include "native_service_ram.h"
#include "native_heap_statistics.h"
#include "native_heap_state.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
FN(native_heap_UpdateFreeStatistics)
unsigned native_heap_UpdateFreeStatistics(void)
{
    unsigned free_bytes=0;
    native_heap_RecordCounts.free=0;native_heap_RecordCounts.used=0;
    unsigned record=HEAP_METER.table_high-HEAP_STRIDE,count=HEAP_METER.count;
    if(count){
        unsigned free_records=0,used_records=0;
        for(unsigned i=0;i<count;++i,record-=HEAP_STRIDE){
            unsigned flags=*(const volatile unsigned *)(record+offsetof(native_heap_record,size_flags));
            if(flags&HEAP_USED)++used_records;
            else{free_bytes+=flags&~(unsigned)HEAP_USED;++free_records;}
        }
        native_heap_RecordCounts.used=used_records;native_heap_RecordCounts.free=free_records;
    }
    unsigned table_low=HEAP_METER.table_low,data_end=HEAP_METER.data_end;
    return free_bytes+(table_low-data_end);
}
FN(native_heap_GetFreeBytes)
unsigned native_heap_GetFreeBytes(void)
{return native_heap_UpdateFreeStatistics();}

__attribute__((used,aligned(4),section(".bss.native_heap_RecordCounts")))
__typeof__(native_heap_RecordCounts) native_heap_RecordCounts;
_Static_assert(sizeof(native_heap_RecordCounts)==8,"heap_RecordCounts extent");
