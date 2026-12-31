/* SPDX-License-Identifier: Apache-2.0
 * ROS variable/fixed memory pools, descriptor allocation/coalescing, queries
 * and interrupt-side wrappers. Business algorithms are C; service entries
 * retain only the established PSR/RETI CPU calling convention.
 */
#include "native_ros_task_contract.h"
#define FN(n) __attribute__((section(".c_" #n)))
#include "native_ros_service.h"
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
#include "native_ros_task_number.h"
/* Payload grows upwards from start. Descriptors grow down from end.
 * A descriptor's high bit marks an allocated block. The low 31 bits
 * contain the payload size, without the descriptor itself. */
typedef struct { native_addr32 data; native_u32 size_flags; } pool_record;
typedef struct { native_u32 first_waiter,total_free,largest_free; } variable_pool_query;
typedef struct { native_u32 first_waiter,free_blocks; } fixed_pool_query;
enum {
    POOL_BANK_COUNT=ROS_ELEMENT_COUNT(native_ros_init_pool_a),
    RECORD_BYTES=sizeof(pool_record),
    POOL_ALIGN_MASK=sizeof(native_u32)-1
};
#define POOL_ALLOCATED (1u<<31)
_Static_assert(POOL_BANK_COUNT==8 && POOL_BANK_COUNT==ROS_ELEMENT_COUNT(native_ros_init_pool_b),
               "ROS pool registry extents");
_Static_assert(sizeof(ros_pool)==32 && offsetof(ros_pool,wait)==0 &&
               offsetof(ros_pool,start)==8 && offsetof(ros_pool,end)==12 &&
               offsetof(ros_pool,frontier)==16 && offsetof(ros_pool,table_low)==20 &&
               offsetof(ros_pool,count)==24 && offsetof(ros_pool,fixed_size)==28,
               "ROS pool control block");
_Static_assert(RECORD_BYTES==8 && offsetof(pool_record,size_flags)==4 &&
               POOL_ALIGN_MASK==3,"ROS descriptor stride and alignment");
_Static_assert(sizeof(variable_pool_query)==12 && offsetof(variable_pool_query,total_free)==4 &&
               offsetof(variable_pool_query,largest_free)==8,"variable pool byte query");
_Static_assert(sizeof(fixed_pool_query)==8 && offsetof(fixed_pool_query,free_blocks)==4,
               "fixed pool block query");

static __attribute__((always_inline)) inline unsigned align_pool_word(unsigned bytes)
{
    return (bytes+POOL_ALIGN_MASK)&~(unsigned)POOL_ALIGN_MASK;
}

/* Keep arithmetic in the guest's 32-bit address space. A shift must
 * perform the two volatile word transfers in their original order. */
static __attribute__((always_inline)) inline volatile pool_record *record_at(native_addr32 address)
{
    return (volatile pool_record *)address;
}

FN(native_ros_vcre_mpl)
int native_ros_vcre_mpl(int id,unsigned start,unsigned end)
{
    if(id<=0)return ROS_E_ID;
    if(id>POOL_BANK_COUNT)return ROS_E_NOEXS;
    start=align_pool_word(start);
    end&=~(unsigned)POOL_ALIGN_MASK;
    if(start+RECORD_BYTES>=end)return ROS_E_PAR;
    volatile ros_pool *p=native_ros_create_mpl_root+id;
    p->start=start;
    p->end=end;
    p->frontier=start;
    p->table_low=end;
    p->count=0;
    p->fixed_size=0;
    return 0;
}
FN(native_ros_vcre_mpf)
int native_ros_vcre_mpf(int id,unsigned start,unsigned end,int block_size)
{
    if(id<=0)return ROS_E_ID;
    if(id>POOL_BANK_COUNT)return ROS_E_NOEXS;
    if(block_size<=0)return ROS_E_PAR;
    start=align_pool_word(start);
    end&=~(unsigned)POOL_ALIGN_MASK;
    unsigned aligned=align_pool_word((unsigned)block_size);
    if(start+aligned+RECORD_BYTES>end)return ROS_E_PAR;
    volatile ros_pool *p=native_ros_create_mpf_root+id;
    p->start=start;
    p->end=end;
    p->frontier=start;
    p->table_low=end;
    p->count=0;
    p->fixed_size=aligned;
    return 0;
}
FN(native_ros_pool_shift_lower)
void native_ros_pool_shift_lower(native_addr32 at,int count)
{
    at-=RECORD_BYTES;
    for(int i=0;i<count;++i,at+=RECORD_BYTES) {
        record_at(at)->data=record_at(at+RECORD_BYTES)->data;
        record_at(at)->size_flags=record_at(at+RECORD_BYTES)->size_flags;
    }
}
FN(native_ros_pool_shift_higher)
void native_ros_pool_shift_higher(native_addr32 at,int count)
{
    at-=RECORD_BYTES;
    for(int i=0;i<count;++i,at-=RECORD_BYTES) {
        record_at(at+RECORD_BYTES)->data=record_at(at)->data;
        record_at(at+RECORD_BYTES)->size_flags=record_at(at)->size_flags;
    }
}
FN(native_ros_pool_allocate)
int native_ros_pool_allocate(volatile ros_pool *p,volatile unsigned *output,unsigned size)
{
    unsigned at=p->end-RECORD_BYTES;
    /* The firmware tests descriptor space before even an exact reuse. */
    if((int)(p->table_low-p->frontier)<RECORD_BYTES)return -1;
    for(unsigned i=0;i<p->count;++i,at-=RECORD_BYTES) {
        unsigned available=record_at(at)->size_flags;
        if((int)available<0 || available<size)continue;
        unsigned remaining=available-size;
        record_at(at)->size_flags=size|POOL_ALLOCATED;
        unsigned data=record_at(at)->data;
        if(remaining) {
            native_ros_pool_shift_lower(p->table_low,(int)(p->count-i-1));
            at-=RECORD_BYTES;
            record_at(at)->size_flags=remaining;
            record_at(at)->data=data+size;
            p->table_low-=RECORD_BYTES;
            p->count+=1;
        }
        *output=data;
        return 0;
    }
    unsigned low=p->table_low,data=p->frontier;
    if((int)(low-data)<(int)(size+RECORD_BYTES))return -1;
    record_at(at)->data=data;
    record_at(at)->size_flags=size|POOL_ALLOCATED;
    p->frontier=p->frontier+size;
    p->table_low-=RECORD_BYTES;
    p->count+=1;
    *output=data;
    return 0;
}
FN(native_ros_pool_release)
int native_ros_pool_release(volatile ros_pool *p,unsigned data)
{
    unsigned at=p->end-RECORD_BYTES;
    for(unsigned i=0;i<p->count;++i,at-=RECORD_BYTES) {
        if(record_at(at)->data!=data)continue;
        unsigned size=record_at(at)->size_flags&~POOL_ALLOCATED;
        record_at(at)->size_flags=size;
        unsigned count=p->count;
        /* Tail reclamation moves both frontiers and may absorb a free
         * predecessor. Released descriptor words are deliberately retained. */
        if(i==count-1) {
            p->count=i;
            unsigned low=p->table_low+RECORD_BYTES;
            p->table_low=low;
            unsigned frontier=p->frontier-size;
            p->frontier=frontier;
            if(i) {
                unsigned previous=record_at(at+RECORD_BYTES)->size_flags;
                if((int)previous>=0) {
                    p->count=count-2;
                    p->table_low=low+RECORD_BYTES;
                    p->frontier=frontier-previous;
                }
            }
            return 0;
        }
        if(i && (int)record_at(at+RECORD_BYTES)->size_flags>=0) {
            unsigned removed=at;
            at+=RECORD_BYTES;
            size+=record_at(at)->size_flags;
            record_at(at)->size_flags=size;
            native_ros_pool_shift_higher(removed,(int)(p->count-i-1));
            p->count-=1;
            p->table_low+=RECORD_BYTES;
            --i;
        }
        unsigned next=at-RECORD_BYTES,following=record_at(next)->size_flags;
        if((int)following>=0) {
            record_at(at)->size_flags=size+following;
            ++i;
            native_ros_pool_shift_higher(next,(int)(p->count-i-1));
            p->count-=1;
            p->table_low+=RECORD_BYTES;
        }
        return 0;
    }
    return -1;
}
static void deadline(unsigned timeout)
{
    volatile native_ros_sync_task *t=native_ros_current_task;
    unsigned epoch=native_ros_tick_epoch;
    t->epoch=(short)epoch;
    unsigned now=native_ros_tick;
    if(now+timeout<now)t->epoch=(short)(epoch+1);
    native_ros_current_task->deadline=native_ros_tick+timeout;
}
static int wait_for_pool(volatile ros_pool *p,volatile unsigned *output,unsigned size,int timeout,unsigned flag)
{
    volatile native_ros_sync_task *t=native_ros_current_task;
    t->state|=ROS_TASK_WAITING;
    t=native_ros_current_task;
    t->wait_flags|=flag;
    t->pool_output=output;
    t->pool_size=size;
    native_ros_queue_move((native_ros_link*)&p->wait,(native_ros_link*)&t->ready_or_wait);
    if(timeout!=ROS_TMO_FEVR) {
        deadline((unsigned)timeout);
        native_ros_timer_insert((native_ros_link*)&native_ros_current_task->timer);
    }
    return native_ros_schedule();
}
BODY(native_ros_tget_blk)
int native_ros_tget_blk_body(volatile unsigned *output,int id,int size,int timeout)
{
    if((native_cpu_lock_depth || (native_ros_status&ROS_DISPATCH_DISABLED)) && timeout!=ROS_TMO_POL)return ROS_E_CTX;
    if(id<=0)return ROS_E_ID;
    if(id>POOL_BANK_COUNT)return ROS_E_NOEXS;
    if(size<=0 || timeout<ROS_TMO_FEVR)return ROS_E_PAR;
    volatile ros_pool *p=native_ros_get_mpl_root+id;
    if(!p->start)return ROS_E_NOEXS;
    unsigned aligned=align_pool_word((unsigned)size);
    if((int)(aligned+RECORD_BYTES)>(int)(p->end-p->start))return ROS_E_PAR;
    if(!native_ros_pool_allocate(p,output,aligned))return 0;
    if(timeout==ROS_TMO_POL)return ROS_E_TMOUT;
    return wait_for_pool(p,output,aligned,timeout,ROS_WAIT_VARIABLE_POOL);
}
BODY(native_ros_tget_blf)
int native_ros_tget_blf_body(volatile unsigned *output,int id,int timeout)
{
    if((native_cpu_lock_depth || (native_ros_status&ROS_DISPATCH_DISABLED)) && timeout!=ROS_TMO_POL)return ROS_E_CTX;
    if(id<=0)return ROS_E_ID;
    if(id>POOL_BANK_COUNT)return ROS_E_NOEXS;
    if(timeout<ROS_TMO_FEVR)return ROS_E_PAR;
    volatile ros_pool *p=native_ros_get_mpf_root+id;
    if(!p->start)return ROS_E_NOEXS;
    unsigned size=p->fixed_size;
    if(!native_ros_pool_allocate(p,output,size))return 0;
    if(timeout==ROS_TMO_POL)return ROS_E_TMOUT;
    return wait_for_pool(p,output,size,timeout,ROS_WAIT_FIXED_POOL);
}
static int release_pool(volatile ros_pool *p,unsigned data,unsigned flag)
{
    if(!p->start)return ROS_E_NOEXS;
    if(data<p->start || data>=p->end || native_ros_pool_release(p,data))return ROS_E_PAR;
    if(p->wait.next==&p->wait)return 0;
    volatile native_ros_link *node=p->wait.next;
    while(node!=&p->wait) {
        volatile native_ros_sync_task *t=(void *)node;
        if(!native_ros_pool_allocate(p,t->pool_output,t->pool_size)) {
            t->state&=~ROS_TASK_WAITING;
            t->wait_flags&=~flag;
            native_ros_write_wait_result(t,0);
            /* A successful wake removes this node. Continue from the
             * preceding link, which may be the pool's queue sentinel. */
            native_ros_link *previous=t->ready_or_wait.previous;
            native_ros_queue_remove((native_ros_link*)&t->timer);
            native_ros_queue_move((native_ros_link*)&native_ros_ready_queues[t->priority],(native_ros_link*)&t->ready_or_wait);
            node=previous;
        }
        node=node->next;
    }
    native_ros_schedule();
    return 0;
}
BODY(native_ros_rel_blk)
int native_ros_rel_blk_body(int id,unsigned data)
{
    if(id<=0)return ROS_E_ID;
    if(id>POOL_BANK_COUNT)return ROS_E_NOEXS;
    return release_pool(native_ros_release_mpl_root+id,data,ROS_WAIT_VARIABLE_POOL);
}
BODY(native_ros_rel_blf)
int native_ros_rel_blf_body(int id,unsigned data)
{
    if(id<=0)return ROS_E_ID;
    if(id>POOL_BANK_COUNT)return ROS_E_NOEXS;
    return release_pool(native_ros_release_mpf_root+id,data,ROS_WAIT_FIXED_POOL);
}
static unsigned first_waiter(volatile ros_pool *p)
{
    native_ros_link *node=p->wait.next;
    if(node==&p->wait)return 0;
    return native_ros_task_number(node);
}
BODY(native_ros_ref_mpl)
int native_ros_ref_mpl_body(volatile variable_pool_query *output,int id)
{
    if(id<=0)return ROS_E_ID;
    if(id>POOL_BANK_COUNT)return ROS_E_NOEXS;
    volatile ros_pool *p=native_ros_ref_mpl_root+id;
    if(!p->start)return ROS_E_NOEXS;
    output->first_waiter=first_waiter(p);
    if(!p->count) {
        unsigned total=p->end-p->start;
        output->total_free=total;
        output->largest_free=total-RECORD_BYTES;
        return 0;
    }
    unsigned total=p->table_low-p->frontier,largest=total-RECORD_BYTES,at=p->end-RECORD_BYTES;
    for(unsigned i=0;i<p->count;++i,at-=RECORD_BYTES) {
        unsigned size=record_at(at)->size_flags;
        if((int)size<0)continue;
        total+=size;
        if((int)largest<(int)size)largest=size;
    }
    output->total_free=total;
    output->largest_free=largest;
    return 0;
}
static unsigned capacity(unsigned available,unsigned block)
{
    unsigned count=0;
    /* Unused frontier space pays for one new descriptor per block.
     * A free record already owns its descriptor and only pays payload. */
    while(available>=block+RECORD_BYTES) {
        available-=RECORD_BYTES;
        available-=block;
        ++count;
    }
    return count;
}
BODY(native_ros_ref_mpf)
int native_ros_ref_mpf_body(volatile fixed_pool_query *output,int id)
{
    if(id<=0)return ROS_E_ID;
    if(id>POOL_BANK_COUNT)return ROS_E_NOEXS;
    volatile ros_pool *p=native_ros_ref_mpf_root+id;
    if(!p->start)return ROS_E_NOEXS;
    output->first_waiter=first_waiter(p);
    unsigned count=p->count;
    if(!count) {output->free_blocks=capacity(p->end-p->start,p->fixed_size);return 0;}
    unsigned available=capacity(p->table_low-p->frontier,p->fixed_size),at=p->end-RECORD_BYTES;
    for(unsigned i=0;i<p->count;++i,at-=RECORD_BYTES) {
        unsigned size=record_at(at)->size_flags;
        if((int)size<0)continue;
        unsigned n=0,block=p->fixed_size;
        if(size>=block)do {size-=block;++n;}while(size>=block);
        available+=n;
    }
    output->free_blocks=available;
    return 0;
}
ROS_SERVICE(native_ros_tget_blk,(output,id,size,timeout),volatile unsigned *output,int id,int size,int timeout)
ROS_SERVICE(native_ros_tget_blf,(output,id,timeout),volatile unsigned *output,int id,int timeout)
ROS_SERVICE(native_ros_rel_blk,(id,data),int id,unsigned data)
ROS_SERVICE(native_ros_rel_blf,(id,data),int id,unsigned data)
ROS_SERVICE(native_ros_ref_mpl,(output,id),volatile variable_pool_query *output,int id)
ROS_SERVICE(native_ros_ref_mpf,(output,id),volatile fixed_pool_query *output,int id)
FN(native_ros_ipget_blk)
int native_ros_ipget_blk(volatile unsigned *output,int id,int size) {return native_ros_tget_blk(output,id,size,ROS_TMO_POL);}
FN(native_ros_ipget_blf)
int native_ros_ipget_blf(volatile unsigned *output,int id) {return native_ros_tget_blf(output,id,ROS_TMO_POL);}
FN(native_ros_irel_blk)
int native_ros_irel_blk(int id,unsigned data) {return native_ros_rel_blk(id,data);}
FN(native_ros_irel_blf)
int native_ros_irel_blf(int id,unsigned data) {return native_ros_rel_blf(id,data);}
