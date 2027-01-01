/* SPDX-License-Identifier: Apache-2.0
 * Fixed factory heap: data grows up, eight-byte descriptors grow down. */
#include "native_ros_semaphore.h"
#include "native_heap_state.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define R(a) ((volatile native_heap_record*)(a))
extern volatile unsigned native_runtime_errno;

FN(native_heap_init)
int native_heap_init(native_addr32 first,native_addr32 last)
{
    first=BBK_HEAP_ALIGN(first);last=BBK_HEAP_ALIGN(last);
    native_heap_start=first;native_heap_table_high=last;
    if(first+2u*HEAP_STRIDE>last)return 1;
    native_heap_data_end=first;native_heap_table_low=last-HEAP_STRIDE;native_heap_count=0;return 0;
}
FN(native_heap_allocate)
native_addr32 native_heap_allocate(unsigned size)
{
    if(!size)return 0;
    native_addr32 record=native_heap_table_high-HEAP_STRIDE;
    if((int)(native_heap_table_low-native_heap_data_end)<(int)HEAP_STRIDE)goto fail;
    for(unsigned i=0;i<native_heap_count;++i,record-=HEAP_STRIDE){
        unsigned available=R(record)->size_flags;
        if(available&HEAP_USED)continue;
        unsigned aligned=BBK_HEAP_ALIGN(size);
        if(available<aligned)continue;
        unsigned remaining=available-aligned;R(record)->size_flags=aligned|HEAP_USED;
        native_addr32 data=R(record)->data;
        if(remaining){
            native_heap_shift_lower(native_heap_table_low,native_heap_count-i-1);
            record-=HEAP_STRIDE;R(record)->size_flags=remaining;R(record)->data=data+aligned;
            native_heap_table_low-=HEAP_STRIDE;native_heap_count+=1;
        }
        return data;
    }
    {
        native_addr32 low=native_heap_table_low,data=native_heap_data_end;
        unsigned aligned=BBK_HEAP_ALIGN(size);
        if(low-data<aligned+HEAP_STRIDE)goto fail;
        R(record)->data=data;R(record)->size_flags=aligned|HEAP_USED;
        native_heap_data_end=data+aligned;native_heap_count+=1;native_heap_table_low=low-HEAP_STRIDE;
        return data;
    }
fail:
    native_runtime_errno=12;return 0;
}
FN(native_heap_block_size)
unsigned native_heap_block_size(native_addr32 data)
{
    native_addr32 record=native_heap_table_high-HEAP_STRIDE;
    unsigned count=native_heap_count;
    /* Factory scans the unused descriptor too and keeps the low tag bit. */
    for(unsigned i=0;i<=count;++i,record-=HEAP_STRIDE)if(R(record)->data==data)return R(record)->size_flags&0x7fffffff;
    return 0;
}
FN(native_heap_release)
void native_heap_release(native_addr32 data)
{
    if(!data)return;
    native_addr32 record=native_heap_table_high-HEAP_STRIDE;
    for(unsigned i=0;i<native_heap_count;++i,record-=HEAP_STRIDE){
        if(R(record)->data!=data)continue;
        unsigned count=native_heap_count,size=R(record)->size_flags&~(unsigned)HEAP_USED;
        R(record)->size_flags=size;
        if(i==count-1){
            native_heap_count=i;
            native_addr32 low=native_heap_table_low+HEAP_STRIDE;native_heap_table_low=low;
            native_addr32 end=native_heap_data_end-size;native_heap_data_end=end;
            if(i){
                record+=HEAP_STRIDE;unsigned previous=R(record)->size_flags;
                if(!(previous&HEAP_USED)){
                    R(record)->size_flags=size+previous;native_heap_count=count-2;
                    native_heap_table_low=low+HEAP_STRIDE;native_heap_data_end=end-previous;
                }
            }
            return;
        }
        if(i && !(R(record+HEAP_STRIDE)->size_flags&HEAP_USED)){
            native_addr32 removed=record;record+=HEAP_STRIDE;
            size+=R(record)->size_flags;R(record)->size_flags=size;
            native_heap_shift_higher(removed,native_heap_count-i-1);
            native_heap_count-=1;native_heap_table_low+=HEAP_STRIDE;--i;
        }
        count=native_heap_count;
        if(i<count){
            native_addr32 next=record-HEAP_STRIDE;unsigned following=R(next)->size_flags;
            if(!(following&HEAP_USED)){
                R(record)->size_flags=size+following;++i;
                native_heap_shift_higher(next,count-i-1);
                native_heap_count-=1;native_heap_table_low+=HEAP_STRIDE;
            }
        }
        return;
    }
}
#include "native_heap_trace.h"
/* The C33 stack address is the live SP in this compiler. The final
 * machine-frame audit verifies that each load reads the incoming return
 * word above the saved registers. The SDK subtracts six even for delayed
 * calls. Offsets are in 32-bit words. */
#define RETURN_PC(reg,offset) ((reg)=((const volatile unsigned *)__builtin_stack_address())[offset])
#define TRACE_ALLOCATION(data,offset) do { \
    unsigned return_pc; \
    RETURN_PC(return_pc,offset); \
    TRACE_POINTER=(data); \
    TRACE_CALLER=return_pc-6u; \
    native_heap_TraceRecord(); \
} while(0)

FN(native_runtime_malloc)
native_addr32 native_runtime_malloc(unsigned size)
{
    int trace=TRACE_SWITCH==TRACE_ON;
    if(trace)TRACE_BYTES=size;
    native_ros_twai_sem(ROS_SEM_HEAP,ROS_SEM_WAIT_FOREVER);
    native_addr32 data=native_heap_allocate(size);
    native_ros_sig_sem(ROS_SEM_HEAP);
    if(trace && TRACE_CALLOC!=1 && TRACE_REALLOC!=1 && data)
        TRACE_ALLOCATION(data,5);
    return data;
}
FN(native_runtime_free)
void native_runtime_free(native_addr32 data)
{
    int trace=TRACE_SWITCH==TRACE_ON;
    if(trace)TRACE_POINTER=data;
    native_ros_twai_sem(ROS_SEM_HEAP,ROS_SEM_WAIT_FOREVER);
    native_heap_release(data);
    native_ros_sig_sem(ROS_SEM_HEAP);
    if(trace)native_heap_TraceForget();
}
FN(native_runtime_calloc)
native_addr32 native_runtime_calloc(unsigned count,unsigned size)
{
    int trace=TRACE_SWITCH==TRACE_ON;
    if(trace){TRACE_CALLOC=1;TRACE_COUNT=count;TRACE_WIDTH=size;}
    native_addr32 data=0;
    if(count && size){
        if(size>2)size=BBK_HEAP_ALIGN(size);
        unsigned bytes=count*size;
        data=native_runtime_malloc(bytes);
        if(data)native_runtime_zero_bytes(data,bytes);
    }
    if(trace){
        if(data)TRACE_ALLOCATION(data,5);
        TRACE_CALLOC=0;
    }
    return data;
}
FN(native_runtime_realloc)
native_addr32 native_runtime_realloc(native_addr32 old,unsigned size)
{
    int trace=TRACE_SWITCH==TRACE_ON;
    if(trace){TRACE_REALLOC=1;TRACE_RESIZED=size;}
    native_addr32 data=0;
    if(!size){
        if(old)native_runtime_free(old);
    }else{
        data=native_runtime_malloc(size);
        if(data && old){
            unsigned previous=native_heap_block_size(old);
            if(!previous)data=0; /* Original leaves the new block live. */
            else{
                unsigned aligned=BBK_HEAP_ALIGN(size);
                native_runtime_memcpy(data,old,previous<aligned?previous:aligned);
                native_runtime_free(old);
            }
        }
    }
    if(trace){
        if(data)TRACE_ALLOCATION(data,6);
        TRACE_REALLOC=0;
    }
    return data;
}
