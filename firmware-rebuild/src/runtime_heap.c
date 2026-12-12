/* SPDX-License-Identifier: Apache-2.0
 * Fixed factory heap: data grows up, eight-byte descriptors grow down. */
#include "native_runtime.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define R(a) ((volatile native_heap_record*)(a))
extern volatile native_addr32 native_heap_start,native_heap_table_high,native_heap_data_end,native_heap_table_low;
extern volatile unsigned native_heap_count,native_runtime_errno;
extern int native_ros_twai_sem(int,int),native_ros_sig_sem(int);

FN(native_heap_init)
int native_heap_init(native_addr32 first,native_addr32 last)
{
    first=(first+3)&~3u;last=(last+3)&~3u;
    native_heap_start=first;native_heap_table_high=last;
    if(first+16>last)return 1;
    native_heap_data_end=first;native_heap_table_low=last-8;native_heap_count=0;return 0;
}
FN(native_heap_allocate)
native_addr32 native_heap_allocate(unsigned size)
{
    if(!size)return 0;
    native_addr32 record=native_heap_table_high-8;
    if((int)(native_heap_table_low-native_heap_data_end)<=7)goto fail;
    for(unsigned i=0;i<native_heap_count;++i,record-=8){
        unsigned available=R(record)->size_flags;
        if(available&1)continue;
        unsigned aligned=(size+3)&~3u;
        if(available<aligned)continue;
        unsigned remaining=available-aligned;R(record)->size_flags=aligned|1;
        native_addr32 data=R(record)->data;
        if(remaining){
            native_heap_shift_lower(native_heap_table_low,native_heap_count-i-1);
            record-=8;R(record)->size_flags=remaining;R(record)->data=data+aligned;
            native_heap_table_low-=8;native_heap_count+=1;
        }
        return data;
    }
    {
        native_addr32 low=native_heap_table_low,data=native_heap_data_end;
        unsigned aligned=(size+3)&~3u;
        if(low-data<aligned+8)goto fail;
        R(record)->data=data;R(record)->size_flags=aligned|1;
        native_heap_data_end=data+aligned;native_heap_count+=1;native_heap_table_low=low-8;
        return data;
    }
fail:
    native_runtime_errno=12;return 0;
}
FN(native_heap_block_size)
unsigned native_heap_block_size(native_addr32 data)
{
    native_addr32 record=native_heap_table_high-8;
    unsigned count=native_heap_count;
    /* Factory scans the unused descriptor too and keeps the low tag bit. */
    for(unsigned i=0;i<=count;++i,record-=8)if(R(record)->data==data)return R(record)->size_flags&0x7fffffff;
    return 0;
}
FN(native_heap_release)
void native_heap_release(native_addr32 data)
{
    if(!data)return;
    native_addr32 record=native_heap_table_high-8;
    for(unsigned i=0;i<native_heap_count;++i,record-=8){
        if(R(record)->data!=data)continue;
        unsigned count=native_heap_count,size=R(record)->size_flags&~1u;
        R(record)->size_flags=size;
        if(i==count-1){
            native_heap_count=i;
            native_addr32 low=native_heap_table_low+8;native_heap_table_low=low;
            native_addr32 end=native_heap_data_end-size;native_heap_data_end=end;
            if(i){
                record+=8;unsigned previous=R(record)->size_flags;
                if(!(previous&1)){
                    R(record)->size_flags=size+previous;native_heap_count=count-2;
                    native_heap_table_low=low+8;native_heap_data_end=end-previous;
                }
            }
            return;
        }
        if(i && !(R(record+8)->size_flags&1)){
            native_addr32 removed=record;record+=8;
            size+=R(record)->size_flags;R(record)->size_flags=size;
            native_heap_shift_higher(removed,native_heap_count-i-1);
            native_heap_count-=1;native_heap_table_low+=8;--i;
        }
        count=native_heap_count;
        if(i<count){
            native_addr32 next=record-8;unsigned following=R(next)->size_flags;
            if(!(following&1)){
                R(record)->size_flags=size+following;++i;
                native_heap_shift_higher(next,count-i-1);
                native_heap_count-=1;native_heap_table_low+=8;
            }
        }
        return;
    }
}
FN(native_runtime_malloc)
native_addr32 native_runtime_malloc(unsigned size)
{
    native_ros_twai_sem(4,-1);native_addr32 data=native_heap_allocate(size);native_ros_sig_sem(4);return data;
}
FN(native_runtime_free)
void native_runtime_free(native_addr32 data)
{
    native_ros_twai_sem(4,-1);native_heap_release(data);native_ros_sig_sem(4);
}
FN(native_runtime_calloc)
native_addr32 native_runtime_calloc(unsigned count,unsigned size)
{
    if(!count || !size)return 0;
    if(size>2)size=(size+3)&~3u;
    unsigned bytes=count*size;native_addr32 data=native_runtime_malloc(bytes);
    if(data)native_runtime_zero_bytes(data,bytes);
    return data;
}
FN(native_runtime_realloc)
native_addr32 native_runtime_realloc(native_addr32 old,unsigned size)
{
    if(!old)return size?native_runtime_malloc(size):0;
    if(!size){native_runtime_free(old);return 0;}
    native_addr32 data=native_runtime_malloc(size);
    if(!data)return 0;
    unsigned previous=native_heap_block_size(old);
    if(!previous)return 0; /* Native leaves the new allocation live. */
    unsigned aligned=(size+3)&~3u;
    native_runtime_memcpy(data,old,previous<aligned?previous:aligned);
    native_runtime_free(old);return data;
}
