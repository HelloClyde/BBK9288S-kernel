/* SPDX-License-Identifier: Apache-2.0
 * 0205E9AE..0205EA1C: inspect real allocator descriptors and count free/used
 * records. The descriptor low bit marks ownership; remaining bits are kept
 * as native unsigned words. No diagnostic label argument is consumed.
 */
#include "native_heap_statistics.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(unsigned)(a))
FN(native_heap_UpdateFreeStatistics)
unsigned native_heap_UpdateFreeStatistics(void)
{
    unsigned free_bytes=0;
    WORD(0x22f8510u)=0;WORD(0x22f8514u)=0;
    unsigned record=WORD(0x231a794u)-8u,count=WORD(0x231a7a0u);
    if(count){
        unsigned free_records=0,used_records=0;
        for(unsigned i=0;i<count;++i,record-=8u){
            unsigned flags=WORD(record+4u);
            if(flags&1u)++used_records;
            else{free_bytes+=flags&~1u;++free_records;}
        }
        WORD(0x22f8514u)=used_records;WORD(0x22f8510u)=free_records;
    }
    unsigned table_low=WORD(0x231a79cu),data_end=WORD(0x231a798u);
    return free_bytes+(table_low-data_end);
}
FN(native_heap_GetFreeBytes)
unsigned native_heap_GetFreeBytes(void)
{return native_heap_UpdateFreeStatistics();}
