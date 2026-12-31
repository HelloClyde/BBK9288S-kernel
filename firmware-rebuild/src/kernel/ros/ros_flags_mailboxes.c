/* SPDX-License-Identifier: Apache-2.0
 * Factory ROS event flags and pointer mailboxes. Policy is C; the veneers
 * implement the PSR/RETI ABI, including a C call with one stack argument.
 */
#include "native_ros_registry.h"
#include "native_ros_sync.h"
#define FN(n) __attribute__((section(".c_" #n)))
#include "native_ros_service.h"
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))

#include "native_ros_task_number.h"
typedef struct { unsigned waiting_task,value; } ros_sync_reference;
_Static_assert(sizeof(ros_event_flag)==20 && offsetof(ros_event_flag,mode)==16,"flag ABI");
_Static_assert(sizeof(ros_mailbox)==12,"mailbox ABI");

static __attribute__((always_inline)) inline void make_ready(volatile native_ros_sync_task *task)
{
    native_ros_queue_remove((native_ros_link *)&task->timer);
    native_ros_queue_move((native_ros_link *)&native_ros_ready_queues[task->priority],(native_ros_link *)task);
}
static __attribute__((always_inline)) inline void set_deadline(unsigned timeout)
{
    volatile native_ros_sync_task *task=native_ros_current_task;
    native_u16 epoch=native_ros_tick_epoch;task->epoch=epoch;
    unsigned now=native_ros_tick;
    if(now+timeout<now)task->epoch=(native_u16)(epoch+1);
    task=native_ros_current_task;task->deadline=native_ros_tick+timeout;
    native_ros_timer_insert((native_ros_link *)&task->timer);
}

BODY(native_ros_set_flg)
int native_ros_set_flg_body(int id,unsigned bits)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile ros_event_flag *flag=native_ros_flag_set_root+id;
    flag->pattern|=bits;
    native_ros_link *node=flag->wait.next;
    if(node==(native_ros_link *)flag)return 0;
    if(flag->mode&2){if(!(flag->requested&flag->pattern))return 0;}
    else if((flag->requested&flag->pattern)!=flag->requested)return 0;
    volatile native_ros_sync_task *task=(void *)flag->wait.next;
    task->state&=~ROS_TASK_WAITING;task->wait_flags&=~ROS_WAIT_EVENT;
    if(!task->context_flags)native_ros_write_wait_result(task,0);
    *task->flag_output=flag->pattern;
    if(flag->mode&1)flag->pattern=0;
    make_ready(task);native_ros_schedule();return 0;
}
BODY(native_ros_clr_flg)
int native_ros_clr_flg_body(int id,unsigned mask)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile ros_event_flag *flag=native_ros_flag_clear_root+id;
    flag->pattern&=mask;return 0;
}
BODY(native_ros_twai_flg)
int native_ros_twai_flg_body(volatile unsigned *output,int id,unsigned requested,unsigned mode,int timeout)
{
    if(native_cpu_lock_depth || (native_ros_status&ROS_DISPATCH_DISABLED))return -69;
    if(id<=0)return -35;
    if(id>8)return -52;
    if(!requested || mode>3 || timeout<=-2)return -33;
    volatile ros_event_flag *flag=native_ros_flag_wait_root+id;
    if(flag->wait.next!=(native_ros_link *)flag)return -63;
    flag->mode=(native_u8)mode;flag->requested=requested;
    *output=flag->pattern;
    if(mode&2 ? !!(requested&flag->pattern) : (flag->requested&flag->pattern)==flag->requested){
        if(flag->mode&1)flag->pattern=0;
        return 0;
    }
    if(timeout==0)return -85;
    volatile native_ros_sync_task *task=native_ros_current_task;
    task->state|=ROS_TASK_WAITING;
    task=native_ros_current_task;task->wait_flags|=ROS_WAIT_EVENT;
    task->flag_output=output;
    native_ros_queue_move((native_ros_link *)flag,(native_ros_link *)task);
    if(timeout!=-1)set_deadline((unsigned)timeout);
    return native_ros_schedule();
}
BODY(native_ros_ref_flg)
int native_ros_ref_flg_body(volatile ros_sync_reference *output,int id)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile ros_event_flag *flag=native_ros_flag_reference_root+id;
    native_ros_link *node=flag->wait.next;
    output->waiting_task=node==(native_ros_link *)flag?0:native_ros_task_number(node);
    output->value=flag->pattern;return 0;
}
BODY(native_ros_snd_msg)
int native_ros_snd_msg_body(int id,volatile ros_mail_message *message)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    if(message->next)return -33;
    volatile ros_mailbox *mail=native_ros_mail_send_root+id;
    volatile native_ros_sync_task *task=(void *)mail->wait.next;
    if((native_ros_link *)task!=(native_ros_link *)mail){
        *task->mail_output=(native_addr32)message;
        task->state&=~ROS_TASK_WAITING;task->wait_flags&=~ROS_WAIT_MAILBOX;
        if(!task->context_flags)native_ros_write_wait_result(task,0);
        make_ready(task);native_ros_schedule();return 0;
    }
    volatile ros_mail_message *last=mail->messages;
    if(!last){mail->messages=(ros_mail_message *)message;return 0;}
    while(last->next)last=last->next;
    last->next=(ros_mail_message *)message;return 0;
}
BODY(native_ros_trcv_msg)
int native_ros_trcv_msg_body(volatile native_addr32 *output,int id,int timeout)
{
    if(native_cpu_lock_depth || (native_ros_status&ROS_DISPATCH_DISABLED))return -69;
    if(id<=0)return -35;
    if(id>8)return -52;
    if(timeout<=-2)return -33;
    volatile ros_mailbox *mail=native_ros_mail_receive_root+id;
    ros_mail_message *message=mail->messages;
    if(message){*output=(native_addr32)message;mail->messages=mail->messages->next;return 0;}
    if(timeout==0)return -85;
    volatile native_ros_sync_task *task=native_ros_current_task;
    task->mail_output=output;task->state|=ROS_TASK_WAITING;
    task=native_ros_current_task;task->wait_flags|=ROS_WAIT_MAILBOX;
    native_ros_queue_move((native_ros_link *)mail,(native_ros_link *)task);
    if(timeout!=-1)set_deadline((unsigned)timeout);
    return native_ros_schedule();
}
BODY(native_ros_ref_mbx)
int native_ros_ref_mbx_body(volatile ros_sync_reference *output,int id)
{
    if(id<=0)return -35;
    if(id>8)return -52;
    volatile ros_mailbox *mail=native_ros_mail_reference_root+id;
    native_ros_link *node=mail->wait.next;
    output->waiting_task=node==(native_ros_link *)mail?0:native_ros_task_number(node);
    unsigned messages=(native_addr32)mail->messages;
    output->value=messages?messages:~0u;return 0;
}

ROS_SERVICE(native_ros_set_flg,(id,bits),int id,unsigned bits)
ROS_SERVICE(native_ros_clr_flg,(id,mask),int id,unsigned mask)
ROS_SERVICE(native_ros_ref_flg,(output,id),volatile ros_sync_reference *output,int id)
ROS_SERVICE(native_ros_snd_msg,(id,message),int id,volatile ros_mail_message *message)
ROS_SERVICE(native_ros_trcv_msg,(output,id,timeout),volatile native_addr32 *output,int id,int timeout)
ROS_SERVICE(native_ros_ref_mbx,(output,id),volatile ros_sync_reference *output,int id)
/* The timeout is the caller's fifth word. Its volatile qualification
 * keeps the read after masking interrupts. The compiler forwards it via
 * R4 into the single outgoing slot below the saved PSR. RETI must see
 * the saved PSR at SP, leaving the caller's timeout word untouched. */
__attribute__((noinline,section(".c_native_ros_twai_flg")))
int native_ros_twai_flg(volatile unsigned *output,int id,unsigned requested,
                        unsigned mode,volatile int timeout)
{
    ROS_CAPTURE_AND_MASK();
    register int forwarded __asm__("r4")=timeout;
    __asm__ volatile("" : "+r"(forwarded));
    register int result __asm__("r4")=native_ros_twai_flg_body(output,id,requested,mode,forwarded);
    __asm__ volatile("add %%sp, 1\nreti" :: "r"(result) : "memory","cc");
    return result;
}
FN(native_ros_iset_flg) int native_ros_iset_flg(int id,unsigned bits)
{ return native_ros_set_flg(id,bits); }
FN(native_ros_isnd_msg) int native_ros_isnd_msg(int id,volatile ros_mail_message *message)
{ return native_ros_snd_msg(id,message); }
