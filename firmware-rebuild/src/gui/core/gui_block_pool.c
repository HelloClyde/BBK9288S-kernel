/* SPDX-License-Identifier: Apache-2.0
 * Original fixed-block pool. Four tag bytes precede each returned payload. */
#include "native_subsystems.h"
#define FN(n) __attribute__((section(".c_" #n)))
typedef struct { unsigned unit_size; int count,cursor; native_addr32 arena; } native_gui_block_pool;
extern native_addr32 native_runtime_calloc(unsigned,unsigned);
extern void native_runtime_free(native_addr32);
#include "native_runtime_integer.h"
static unsigned tag(volatile native_u8 *p){return (unsigned)p[0]|((unsigned)p[1]<<8)|((unsigned)p[2]<<16)|((unsigned)p[3]<<24);}
static void write_tag(volatile native_u8 *p,unsigned value){p[0]=value;p[1]=0;p[2]=0;p[3]=0;}

FN(native_gui_block_alloc)
native_addr32 native_gui_block_alloc(native_addr32 address)
{
    volatile native_gui_block_pool *pool=(volatile native_gui_block_pool*)address;
    if(!pool->arena){
        native_addr32 area=native_runtime_calloc((unsigned)pool->count,pool->unit_size);
        pool->arena=area;
        if(!area)return 0;
        pool->cursor=0;
    }
    int cursor=pool->cursor;
    native_addr32 block=pool->arena+pool->unit_size*(unsigned)cursor;
    int count=pool->count;
    for(;cursor<count;++cursor,block+=pool->unit_size){
        if(!tag((volatile native_u8*)block)){
            pool->cursor=(int)((unsigned)cursor+1);
            write_tag((volatile native_u8*)block,2);
            return block+4;
        }
    }
    block=native_runtime_calloc(1,pool->unit_size);
    if(!block)return 0;
    write_tag((volatile native_u8*)block,1);
    return block+4;
}
FN(native_gui_block_free)
void native_gui_block_free(native_addr32 address,native_addr32 payload)
{
    volatile native_gui_block_pool *pool=(volatile native_gui_block_pool*)address;
    native_addr32 block=payload-4;
    unsigned value=tag((volatile native_u8*)block);
    if(value==1){native_runtime_free(block);return;}
    if(value==2){
        write_tag((volatile native_u8*)block,0);
        int index=(int)native_runtime_signed_divide((unsigned)(block-pool->arena),pool->unit_size);
        int old=pool->cursor;
        if(old>index)pool->cursor=index;
    }
}
