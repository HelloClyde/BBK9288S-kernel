/* SPDX-License-Identifier: Apache-2.0
 * Factory ROS event flags and pointer mailboxes. Policy is C; the veneers
 * implement only the PSR/RETI service ABI and the fifth stack argument.
 */
#include "native_ros_sync.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
#define SERVICE(n,...) \
 FN(n) __attribute__((naked)) int n(__VA_ARGS__) { \
 __asm__ volatile("ld.w %r4, %psr\nsub %sp, 1\nld.w [%sp+0], %r4\n" \
 "ext 3\nand %r4, -1\next 28\nor %r4, 0\nld.w %psr, %r4\ncall " #n "_body\nreti\n"); }

typedef struct {
    native_ros_link wait;
    unsigned pattern,requested;
    native_u8 mode,opaque17[3];
} ros_event_flag;
typedef struct ros_mail_message { struct ros_mail_message *next; } ros_mail_message;
typedef struct { native_ros_link wait; ros_mail_message *messages; } ros_mailbox;
typedef struct { unsigned waiting_task,value; } ros_sync_reference;
_Static_assert(sizeof(ros_event_flag)==20 && offsetof(ros_event_flag,mode)==16,"flag ABI");
_Static_assert(sizeof(ros_mailbox)==12,"mailbox ABI");
extern volatile ros_event_flag *const native_ros_flag_set_root;
extern volatile ros_event_flag *const native_ros_flag_clear_root;
extern volatile ros_event_flag *const native_ros_flag_wait_root;
extern volatile ros_event_flag *const native_ros_flag_reference_root;
extern volatile ros_mailbox *const native_ros_mail_send_root;
extern volatile ros_mailbox *const native_ros_mail_receive_root;
extern volatile ros_mailbox *const native_ros_mail_reference_root;
extern volatile native_ros_sync_task native_ros_first_task;

/* TCB offsets 28/32 hold the caller's flag/message output pointer while
 * blocked. They remain separate from the scheduler's verified prefix. */
static __attribute__((always_inline)) inline volatile native_addr32 *wait_output(
    volatile native_ros_sync_task *task,unsigned offset)
{ return (volatile native_addr32 *)((volatile native_u8 *)task+offset); }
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
static __attribute__((always_inline)) inline unsigned waiting_id(native_ros_link *node)
{
    unsigned delta=(native_addr32)node-(native_addr32)&native_ros_first_task;
    /* Preserve the factory low-product and arithmetic-shift operation even
     * for synthetic, non-TCB pointers; C division would change that case. */
    return ((int)(delta*0x38e38e39u)>>3)+1;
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
    task->state&=~4u;task->wait_flags&=~0x10u;
    if(!task->context_flags)*(volatile unsigned *)task->saved_sp=0;
    *(volatile unsigned *)*wait_output(task,28)=flag->pattern;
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
    if(native_cpu_lock_depth || (native_ros_status&1))return -69;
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
    task->state|=4;
    task=native_ros_current_task;task->wait_flags|=0x10;
    *wait_output(task,28)=(native_addr32)output;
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
    output->waiting_task=node==(native_ros_link *)flag?0:waiting_id(node);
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
        *(volatile native_addr32 *)*wait_output(task,32)=(native_addr32)message;
        task->state&=~4u;task->wait_flags&=~0x40u;
        if(!task->context_flags)*(volatile unsigned *)task->saved_sp=0;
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
    if(native_cpu_lock_depth || (native_ros_status&1))return -69;
    if(id<=0)return -35;
    if(id>8)return -52;
    if(timeout<=-2)return -33;
    volatile ros_mailbox *mail=native_ros_mail_receive_root+id;
    ros_mail_message *message=mail->messages;
    if(message){*output=(native_addr32)message;mail->messages=mail->messages->next;return 0;}
    if(timeout==0)return -85;
    volatile native_ros_sync_task *task=native_ros_current_task;
    *wait_output(task,32)=(native_addr32)output;task->state|=4;
    task=native_ros_current_task;task->wait_flags|=0x40;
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
    output->waiting_task=node==(native_ros_link *)mail?0:waiting_id(node);
    unsigned messages=(native_addr32)mail->messages;
    output->value=messages?messages:~0u;return 0;
}

SERVICE(native_ros_set_flg,int id,unsigned bits)
SERVICE(native_ros_clr_flg,int id,unsigned mask)
SERVICE(native_ros_ref_flg,volatile ros_sync_reference *output,int id)
SERVICE(native_ros_snd_msg,int id,volatile ros_mail_message *message)
SERVICE(native_ros_trcv_msg,volatile native_addr32 *output,int id,int timeout)
SERVICE(native_ros_ref_mbx,volatile ros_sync_reference *output,int id)
FN(native_ros_twai_flg) __attribute__((naked))
int native_ros_twai_flg(volatile unsigned *output,int id,unsigned requested,unsigned mode,int timeout)
{
    /* After the PSR push, the caller's fifth argument is SP+8. Copy it to
     * the outgoing C argument slot before CALL; RETI still sees PSR/PC. */
    __asm__ volatile("ld.w %r4, %psr\nsub %sp, 1\nld.w [%sp+0], %r4\n"
        "ext 3\nand %r4, -1\next 28\nor %r4, 0\nld.w %psr, %r4\n"
        "ld.w %r4, [%sp+2]\nsub %sp, 1\nld.w [%sp+0], %r4\n"
        "call native_ros_twai_flg_body\nadd %sp, 1\nreti\n");
}
FN(native_ros_iset_flg) int native_ros_iset_flg(int id,unsigned bits)
{ return native_ros_set_flg(id,bits); }
FN(native_ros_isnd_msg) int native_ros_isnd_msg(int id,volatile ros_mail_message *message)
{ return native_ros_snd_msg(id,message); }
