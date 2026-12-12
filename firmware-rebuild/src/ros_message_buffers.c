/* SPDX-License-Identifier: Apache-2.0
 * ROS message-buffer policy and circular packet storage, recovered as C.
 * Only the shared service entry PSR/RETI ABI uses assembly.
 */
#include "native_ros_sync.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
#define INLINE static __attribute__((always_inline)) inline
#define SERVICE(n,...) \
 FN(n) __attribute__((naked)) int n(__VA_ARGS__) { \
 __asm__ volatile("ld.w %r4, %psr\nsub %sp, 1\nld.w [%sp+0], %r4\n" \
 "ext 3\nand %r4, -1\next 28\nor %r4, 0\nld.w %psr, %r4\ncall " #n "_body\nreti\n"); }
typedef struct {
    native_ros_link receivers,senders;
    native_addr32 begin,end,read,write;
    int maximum;
    native_u8 empty,opaque37[3];
} message_buffer;
_Static_assert(sizeof(message_buffer)==40,"ROS message-buffer ABI");
_Static_assert(offsetof(message_buffer,empty)==36,"ROS message-buffer empty byte");
extern volatile message_buffer *const native_ros_create_mbf_root;
extern volatile message_buffer *const native_ros_send_mbf_root;
extern volatile message_buffer *const native_ros_receive_mbf_root;
extern volatile message_buffer *const native_ros_query_mbf_root;
extern volatile native_ros_sync_task native_ros_first_task;
/* Verified message-wait payload words in the existing opaque TCB area. */
INLINE volatile native_u32 *message_pointer(volatile native_ros_sync_task *task)
{ return (volatile native_u32*)((volatile native_u8*)task+36); }
INLINE volatile native_u32 *message_size(volatile native_ros_sync_task *task)
{ return (volatile native_u32*)((volatile native_u8*)task+40); }
FN(native_ros_vcre_mbf)
int native_ros_vcre_mbf(int id,native_addr32 begin,int size,int maximum)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    if(maximum<=0)return -33;
    if(size<(int)((unsigned)maximum+4u) && size!=0)return -33;
    volatile message_buffer *mbf=native_ros_create_mbf_root+id;
    mbf->begin=begin;mbf->end=begin+(unsigned)size;
    mbf->read=begin;mbf->write=begin;mbf->maximum=maximum;return 0;
}
FN(native_ros_mbf_ring_send)
int native_ros_mbf_ring_send(volatile message_buffer *mbf,volatile native_u8 *source,int size)
{
    native_addr32 begin=mbf->begin,end=mbf->end,read=mbf->read,write=mbf->write;
    if(begin==end)return -2;
    if(write==read && mbf->empty==0)return -1;
    unsigned free=write>=read?(end-begin)-(write-read):read-write;
    if((int)((unsigned)size+4u)>(int)free)return -1;
    int remaining=size;
    for(unsigned count=0;count<4;++count){
        *(volatile native_u8*)write=(native_u8)remaining;++write;
        if(write>=end)write=begin;
        remaining>>=8;
    }
    for(unsigned count=(unsigned)size;count;--count){
        *(volatile native_u8*)write=*source++;++write;
        if(write>=end)write=begin;
    }
    mbf->write=write;mbf->empty=0;return 1;
}
FN(native_ros_mbf_ring_receive)
int native_ros_mbf_ring_receive(volatile message_buffer *mbf,volatile native_u8 *destination)
{
    native_addr32 begin=mbf->begin,end=mbf->end,read=mbf->read,write=mbf->write;
    if(begin==end)return -2;
    if(mbf->empty==1)return -1;
    unsigned size=0;
    for(unsigned shift=0;shift<32;shift+=8){
        size|=(unsigned)*(volatile native_u8*)read<<shift;++read;
        if(read>=end)read=begin;
    }
    for(unsigned count=size;count;--count){
        *destination++=*(volatile native_u8*)read;++read;
        if(read>=end)read=begin;
    }
    mbf->read=read;if(read==write)mbf->empty=1;return (int)size;
}
INLINE void finish_wait(volatile native_ros_sync_task *task,unsigned flag)
{
    task->state&=~4u;task->wait_flags&=~flag;
    *(volatile unsigned*)task->saved_sp=0;
    native_ros_queue_remove((native_ros_link*)&task->timer);
    native_ros_queue_move((native_ros_link*)&native_ros_ready_queues[task->priority],(native_ros_link*)task);
}
INLINE void set_timeout(unsigned timeout)
{
    volatile native_ros_sync_task *task=native_ros_current_task;
    unsigned epoch=native_ros_tick_epoch;task->epoch=epoch;
    unsigned now=native_ros_tick;
    if(now+timeout<now)task->epoch=(native_u16)(epoch+1);
    task=native_ros_current_task;task->deadline=native_ros_tick+timeout;
    native_ros_timer_insert((native_ros_link*)&task->timer);
}
BODY(native_ros_tsnd_mbf)
int native_ros_tsnd_mbf_body(int id,volatile native_u8 *source,int size,int timeout)
{
    if((native_cpu_lock_depth || (native_ros_status&1)) && timeout!=0)return -69;
    if(id<=0)return -35;
    if(id>8)return -52;
    if(size<=0 || timeout<=-2)return -33;
    volatile message_buffer *mbf=native_ros_send_mbf_root+id;
    if(!mbf->maximum)return -52;
    if(size>mbf->maximum)return -33;
    native_ros_link *node=mbf->receivers.next;
    if(node!=(native_ros_link*)mbf){
        volatile native_ros_sync_task *task=(void*)node;
        *(volatile unsigned*)*message_size(task)=(unsigned)size;
        for(unsigned count=(unsigned)size;count;--count){
            native_addr32 at=*message_pointer(task);
            *(volatile native_u8*)at=*source++;*message_pointer(task)=at+1;
        }
        finish_wait(task,0x100);native_ros_schedule();return 0;
    }
    if(native_ros_mbf_ring_send(mbf,source,size)==1)return 0;
    if(!timeout)return -85;
    volatile native_ros_sync_task *task=native_ros_current_task;
    task->state|=4;task->wait_flags|=0x80;
    *message_pointer(task)=(native_addr32)source;*message_size(task)=(unsigned)size;
    native_ros_queue_move((native_ros_link*)&mbf->senders,(native_ros_link*)task);
    if(timeout!=-1)set_timeout((unsigned)timeout);
    return native_ros_schedule();
}
BODY(native_ros_trcv_mbf)
int native_ros_trcv_mbf_body(volatile native_u8 *destination,volatile unsigned *size_out,int id,int timeout)
{
    if(native_cpu_lock_depth || (native_ros_status&1))return -69;
    if(id<=0)return -35;
    if(id>8)return -52;
    if(timeout<=-2)return -33;
    volatile message_buffer *mbf=native_ros_receive_mbf_root+id;
    if(!mbf->maximum)return -52;
    int size=native_ros_mbf_ring_receive(mbf,destination);
    if(size>0){
        *size_out=(unsigned)size;
        native_ros_link *head=(native_ros_link*)&mbf->senders;
        native_ros_link *node=mbf->senders.next;
        if(node==head)return 0;
        do{
            volatile native_ros_sync_task *task=(void*)node;
            if(native_ros_mbf_ring_send(mbf,(volatile native_u8*)*message_pointer(task),(int)*message_size(task))!=-1){
                native_ros_link *previous=node->previous;
                finish_wait(task,0x80);node=previous;
            }
            node=node->next;
        }while(node!=head);
        native_ros_schedule();return 0;
    }
    if(size==-2 && mbf->senders.next!=(native_ros_link*)&mbf->senders){
        volatile native_ros_sync_task *task=(void*)mbf->senders.next;
        *size_out=*message_size(task);
        for(unsigned count=*message_size(task);count;--count){
            native_addr32 at=*message_pointer(task);
            *destination++=*(volatile native_u8*)at;*message_pointer(task)=at+1;
        }
        finish_wait(task,0x80);native_ros_schedule();return 0;
    }
    if(!timeout)return -85;
    volatile native_ros_sync_task *task=native_ros_current_task;
    *message_pointer(task)=(native_addr32)destination;*message_size(task)=(native_addr32)size_out;
    task->state|=4;native_ros_current_task->wait_flags|=0x100;
    native_ros_queue_move((native_ros_link*)mbf,(native_ros_link*)native_ros_current_task);
    if(timeout!=-1)set_timeout((unsigned)timeout);
    return native_ros_schedule();
}
INLINE unsigned task_number(native_ros_link *node)
{
    unsigned delta=(native_addr32)node-(native_addr32)&native_ros_first_task;
    return (unsigned)(((int)(delta*0x38e38e39u)>>3)+1);
}
BODY(native_ros_ref_mbf)
int native_ros_ref_mbf_body(volatile unsigned *output,int id)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile message_buffer *mbf=native_ros_query_mbf_root+id;
    if(!mbf->maximum)return -52;
    native_ros_link *node=mbf->receivers.next;
    output[0]=node==(native_ros_link*)mbf?0:task_number(node);
    node=mbf->senders.next;
    output[1]=node==(native_ros_link*)&mbf->senders?0:task_number(node);
    if(mbf->begin==mbf->end){
        node=mbf->senders.next;
        output[2]=node==(native_ros_link*)&mbf->senders?0:*message_size((void*)node);
        output[3]=0;return 0;
    }
    if(mbf->empty==1){output[2]=0;output[3]=mbf->end-mbf->begin-4;return 0;}
    native_addr32 read=mbf->read;
    unsigned value=*(volatile native_u8*)read;++read;
    if(read>=mbf->end)read=mbf->begin;
    output[2]=value;
    for(unsigned shift=8;shift<32;shift+=8){
        value=*(volatile native_u8*)read;
        if(shift!=24){++read;if(read>=mbf->end)read=mbf->begin;}
        output[2]=(value<<shift)|output[2];
    }
    unsigned read_at=mbf->read,write_at=mbf->write,free;
    if(read_at<write_at)free=(read_at-mbf->begin)+(mbf->end-write_at);
    else free=read_at-write_at;
    output[3]=(int)free<=3?0:free-4;return 0;
}
SERVICE(native_ros_tsnd_mbf,int id,volatile native_u8 *source,int size,int timeout)
SERVICE(native_ros_trcv_mbf,volatile native_u8 *destination,volatile unsigned *size_out,int id,int timeout)
SERVICE(native_ros_ref_mbf,volatile unsigned *output,int id)
FN(native_ros_ipsnd_mbf)
int native_ros_ipsnd_mbf(int id,volatile native_u8 *source,int size)
{ return native_ros_tsnd_mbf(id,source,size,0); }
