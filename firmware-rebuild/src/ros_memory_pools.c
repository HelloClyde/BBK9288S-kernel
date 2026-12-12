/* SPDX-License-Identifier: Apache-2.0
 * ROS variable/fixed memory pools, descriptor allocation/coalescing, queries
 * and interrupt-side wrappers. Business algorithms are C; service entries
 * retain only the established PSR/RETI CPU calling convention.
 */
#include "native_ros_sync.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
#define SERVICE(n,...) \
 __attribute__((section(".c_" #n),naked)) int n(__VA_ARGS__) { \
 __asm__ volatile("ld.w %r4, %psr\nsub %sp, 1\nld.w [%sp+0], %r4\n" \
 "ext 3\nand %r4, -1\next 28\nor %r4, 0\nld.w %psr, %r4\ncall " #n "_body\nreti\n"); }
typedef struct {
    native_ros_link wait;
    native_addr32 start,end,frontier,table_low;
    unsigned count,fixed_size;
} ros_pool;
typedef struct { native_addr32 data;unsigned size_flags; } pool_record;
typedef struct { unsigned first_waiter,total_free,largest_free; } pool_query;
_Static_assert(sizeof(ros_pool)==32,"pool stride");
_Static_assert(offsetof(ros_pool,start)==8 && offsetof(ros_pool,count)==24,"pool fields");
_Static_assert(sizeof(pool_record)==8,"pool descriptor stride");
#define R(a) ((volatile pool_record*)(a))
#define TASK_WORD(t,o) (*(volatile unsigned*)((native_u8*)(t)+(o)))
extern volatile ros_pool *const native_ros_create_mpl_root,*const native_ros_create_mpf_root;
extern volatile ros_pool *const native_ros_get_mpl_root,*const native_ros_release_mpl_root;
extern volatile ros_pool *const native_ros_get_mpf_root,*const native_ros_release_mpf_root;
extern volatile ros_pool *const native_ros_ref_mpl_root,*const native_ros_ref_mpf_root;
extern volatile native_ros_sync_task native_ros_first_task;

FN(native_ros_vcre_mpl)
int native_ros_vcre_mpl(int id,unsigned start,unsigned end)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    start=(start+3)&~3u;end&=~3u;
    if(start+8>=end)return -33;
    volatile ros_pool *p=native_ros_create_mpl_root+id;
    p->start=start;p->end=end;p->frontier=start;p->table_low=end;p->count=0;p->fixed_size=0;
    return 0;
}
FN(native_ros_vcre_mpf)
int native_ros_vcre_mpf(int id,unsigned start,unsigned end,int block_size)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    if(block_size<=0)return -33;
    start=(start+3)&~3u;end&=~3u;
    unsigned aligned=((unsigned)block_size+3)&~3u;
    if(start+aligned+8>end)return -33;
    volatile ros_pool *p=native_ros_create_mpf_root+id;
    p->start=start;p->end=end;p->frontier=start;p->table_low=end;p->count=0;p->fixed_size=aligned;
    return 0;
}
FN(native_ros_pool_shift_lower)
void native_ros_pool_shift_lower(native_addr32 at,int count)
{
    at-=8;
    for(int i=0;i<count;++i,at+=8) {
        R(at)->data=R(at+8)->data;R(at)->size_flags=R(at+8)->size_flags;
    }
}
FN(native_ros_pool_shift_higher)
void native_ros_pool_shift_higher(native_addr32 at,int count)
{
    at-=8;
    for(int i=0;i<count;++i,at-=8) {
        R(at+8)->data=R(at)->data;R(at+8)->size_flags=R(at)->size_flags;
    }
}
FN(native_ros_pool_allocate)
int native_ros_pool_allocate(volatile ros_pool *p,volatile unsigned *output,unsigned size)
{
    unsigned at=p->end-8;
    if((int)(p->table_low-p->frontier)<=7)return -1;
    for(unsigned i=0;i<p->count;++i,at-=8) {
        unsigned available=R(at)->size_flags;
        if((int)available<0 || available<size)continue;
        unsigned remaining=available-size;R(at)->size_flags=size|0x80000000u;
        unsigned data=R(at)->data;
        if(remaining) {
            native_ros_pool_shift_lower(p->table_low,(int)(p->count-i-1));
            at-=8;R(at)->size_flags=remaining;R(at)->data=data+size;
            p->table_low-=8;p->count+=1;
        }
        *output=data;return 0;
    }
    unsigned low=p->table_low,data=p->frontier;
    if((int)(low-data)<(int)(size+8))return -1;
    R(at)->data=data;R(at)->size_flags=size|0x80000000u;
    p->frontier=p->frontier+size;p->table_low-=8;p->count+=1;
    *output=data;return 0;
}
FN(native_ros_pool_release)
int native_ros_pool_release(volatile ros_pool *p,unsigned data)
{
    unsigned at=p->end-8;
    for(unsigned i=0;i<p->count;++i,at-=8) {
        if(R(at)->data!=data)continue;
        unsigned size=R(at)->size_flags&0x7fffffffu;R(at)->size_flags=size;
        unsigned count=p->count;
        if(i==count-1) {
            p->count=i;unsigned low=p->table_low+8;p->table_low=low;
            unsigned frontier=p->frontier-size;p->frontier=frontier;
            if(i) {
                unsigned previous=R(at+8)->size_flags;
                if((int)previous>=0) {
                    p->count=count-2;p->table_low=low+8;p->frontier=frontier-previous;
                }
            }
            return 0;
        }
        if(i && (int)R(at+8)->size_flags>=0) {
            unsigned removed=at;at+=8;size+=R(at)->size_flags;R(at)->size_flags=size;
            native_ros_pool_shift_higher(removed,(int)(p->count-i-1));
            p->count-=1;p->table_low+=8;--i;
        }
        unsigned next=at-8,following=R(next)->size_flags;
        if((int)following>=0) {
            R(at)->size_flags=size+following;++i;
            native_ros_pool_shift_higher(next,(int)(p->count-i-1));
            p->count-=1;p->table_low+=8;
        }
        return 0;
    }
    return -1;
}
static void deadline(unsigned timeout)
{
    volatile native_ros_sync_task *t=native_ros_current_task;
    unsigned epoch=native_ros_tick_epoch;t->epoch=(short)epoch;
    unsigned now=native_ros_tick;
    if(now+timeout<now)t->epoch=(short)(epoch+1);
    native_ros_current_task->deadline=native_ros_tick+timeout;
}
static int wait_for_pool(volatile ros_pool *p,volatile unsigned *output,unsigned size,int timeout,unsigned flag)
{
    volatile native_ros_sync_task *t=native_ros_current_task;t->state|=4;
    t=native_ros_current_task;t->wait_flags|=flag;
    TASK_WORD(t,44)=(unsigned)output;TASK_WORD(t,48)=size;
    native_ros_queue_move((native_ros_link*)p,(native_ros_link*)t);
    if(timeout!=-1) {
        deadline((unsigned)timeout);
        native_ros_timer_insert((native_ros_link*)&native_ros_current_task->timer);
    }
    return native_ros_schedule();
}
BODY(native_ros_tget_blk)
int native_ros_tget_blk_body(volatile unsigned *output,int id,int size,int timeout)
{
    if((native_cpu_lock_depth || (native_ros_status&1)) && timeout)return -69;
    if(id<=0)return -35;
    if(id>8)return -52;
    if(size<=0 || timeout<=-2)return -33;
    volatile ros_pool *p=native_ros_get_mpl_root+id;
    if(!p->start)return -52;
    unsigned aligned=((unsigned)size+3)&~3u;
    if((int)(aligned+8)>(int)(p->end-p->start))return -33;
    if(!native_ros_pool_allocate(p,output,aligned))return 0;
    if(!timeout)return -85;
    return wait_for_pool(p,output,aligned,timeout,512);
}
BODY(native_ros_tget_blf)
int native_ros_tget_blf_body(volatile unsigned *output,int id,int timeout)
{
    if((native_cpu_lock_depth || (native_ros_status&1)) && timeout)return -69;
    if(id<=0)return -35;
    if(id>8)return -52;
    if(timeout<=-2)return -33;
    volatile ros_pool *p=native_ros_get_mpf_root+id;
    if(!p->start)return -52;
    unsigned size=p->fixed_size;
    if(!native_ros_pool_allocate(p,output,size))return 0;
    if(!timeout)return -85;
    return wait_for_pool(p,output,size,timeout,1024);
}
static int release_pool(volatile ros_pool *p,unsigned data,unsigned flag)
{
    if(!p->start)return -52;
    if(data<p->start || data>=p->end || native_ros_pool_release(p,data))return -33;
    if(p->wait.next==(native_ros_link*)p)return 0;
    volatile native_ros_sync_task *t=(void*)p->wait.next;
    while((void*)t!=(void*)p) {
        if(!native_ros_pool_allocate(p,(volatile unsigned*)TASK_WORD(t,44),TASK_WORD(t,48))) {
            t->state&=~4u;t->wait_flags&=~flag;
            *(volatile unsigned*)t->saved_sp=0;
            native_ros_sync_task *previous=(void*)t->ready_or_wait.previous;
            native_ros_queue_remove((native_ros_link*)&t->timer);
            native_ros_queue_move((native_ros_link*)&native_ros_ready_queues[t->priority],(native_ros_link*)t);
            t=previous;
        }
        t=(void*)t->ready_or_wait.next;
    }
    native_ros_schedule();return 0;
}
BODY(native_ros_rel_blk)
int native_ros_rel_blk_body(int id,unsigned data)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    return release_pool(native_ros_release_mpl_root+id,data,512);
}
BODY(native_ros_rel_blf)
int native_ros_rel_blf_body(int id,unsigned data)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    return release_pool(native_ros_release_mpf_root+id,data,1024);
}
static unsigned first_waiter(volatile ros_pool *p)
{
    native_ros_link *node=p->wait.next;
    if(node==(native_ros_link*)p)return 0;
    unsigned delta=(unsigned)node-(unsigned)&native_ros_first_task;
    return ((int)(delta*0x38e38e39u)>>3)+1;
}
BODY(native_ros_ref_mpl)
int native_ros_ref_mpl_body(volatile pool_query *output,int id)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile ros_pool *p=native_ros_ref_mpl_root+id;
    if(!p->start)return -52;
    output->first_waiter=first_waiter(p);
    if(!p->count) {
        unsigned total=p->end-p->start;output->total_free=total;output->largest_free=total-8;
        return 0;
    }
    unsigned total=p->table_low-p->frontier,largest=total-8,at=p->end-8;
    for(unsigned i=0;i<p->count;++i,at-=8) {
        unsigned size=R(at)->size_flags;
        if((int)size<0)continue;
        total+=size;if((int)largest<(int)size)largest=size;
    }
    output->total_free=total;output->largest_free=largest;return 0;
}
static unsigned capacity(unsigned available,unsigned block)
{
    unsigned count=0;
    while(available>=block+8) {available-=8;available-=block;++count;}
    return count;
}
BODY(native_ros_ref_mpf)
int native_ros_ref_mpf_body(volatile pool_query *output,int id)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile ros_pool *p=native_ros_ref_mpf_root+id;
    if(!p->start)return -52;
    output->first_waiter=first_waiter(p);
    unsigned count=p->count;
    if(!count) {output->total_free=capacity(p->end-p->start,p->fixed_size);return 0;}
    unsigned available=capacity(p->table_low-p->frontier,p->fixed_size),at=p->end-8;
    for(unsigned i=0;i<p->count;++i,at-=8) {
        unsigned size=R(at)->size_flags;
        if((int)size<0)continue;
        unsigned n=0,block=p->fixed_size;
        if(size>=block)do {size-=block;++n;}while(size>=block);
        available+=n;
    }
    output->total_free=available;return 0;
}
SERVICE(native_ros_tget_blk,volatile unsigned *output,int id,int size,int timeout)
SERVICE(native_ros_tget_blf,volatile unsigned *output,int id,int timeout)
SERVICE(native_ros_rel_blk,int id,unsigned data)
SERVICE(native_ros_rel_blf,int id,unsigned data)
SERVICE(native_ros_ref_mpl,volatile pool_query *output,int id)
SERVICE(native_ros_ref_mpf,volatile pool_query *output,int id)
FN(native_ros_ipget_blk)
int native_ros_ipget_blk(volatile unsigned *output,int id,int size) {return native_ros_tget_blk(output,id,size,0);}
FN(native_ros_ipget_blf)
int native_ros_ipget_blf(volatile unsigned *output,int id) {return native_ros_tget_blf(output,id,0);}
FN(native_ros_irel_blk)
int native_ros_irel_blk(int id,unsigned data) {return native_ros_rel_blk(id,data);}
FN(native_ros_irel_blf)
int native_ros_irel_blf(int id,unsigned data) {return native_ros_rel_blf(id,data);}
