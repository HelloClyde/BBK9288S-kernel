/* SPDX-License-Identifier: Apache-2.0
 * Clock expiry and IRQ-entry state are C. CPU-only veneers retain the
 * factory PSR and saved-register contracts, including the special ent_int.
 */
#include "native_ros_irq.h"
#define FN(n) __attribute__((section(".c_" #n),naked))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
extern const volatile native_u16 native_ros_tick_step;

BODY(native_ros_sys_clk)
void native_ros_sys_clk_body(void)
{
    unsigned epoch=native_ros_tick_epoch,old=native_ros_tick;
    unsigned now=old+native_ros_tick_step;native_ros_tick=now;
    if(now<old){++epoch;native_ros_tick_epoch=epoch;}
    /* Keep the full register value 65536 after halfword epoch wrap. */
    for(;;){
        native_ros_link *timer=native_ros_timer_queue.next;
        if(timer==(native_ros_link*)&native_ros_timer_queue)break;
        volatile native_ros_sync_task *task=(void*)((native_u8*)timer-8);
        if((int)task->epoch>(int)epoch)break;
        if((int)task->epoch==(int)epoch && task->deadline>=now)break;
        task->state&=~4u;
        *(volatile unsigned*)task->saved_sp=task->wait_flags==2?0:(unsigned)-85;
        task->wait_flags=0;
        timer->next->previous=timer->previous;timer->previous->next=timer->next;
        timer->next=timer;timer->previous=timer;
        native_ros_link *node=(native_ros_link*)task;
        node->next->previous=node->previous;node->previous->next=node->next;
        volatile native_ros_link *head=&native_ros_ready_queues[task->priority];
        native_ros_link *last=head->previous;
        node->next=(native_ros_link*)head;node->previous=last;
        last->next=node;head->previous=node;
        native_ros_pending|=1;
    }
    for(;;){
        native_ros_link *node=native_ros_callback_queue.next;
        if(node==(native_ros_link*)&native_ros_callback_queue)break;
        volatile native_ros_callback *cb=(void*)node;
        if((int)cb->deadline_epoch>(int)epoch)break;
        if((int)cb->deadline_epoch==(int)epoch && cb->deadline>now)break;
        node->next->previous=node->previous;node->previous->next=node->next;
        volatile native_ros_link *head=&native_ros_pending_callbacks;
        native_ros_link *last=head->previous;
        node->next=(native_ros_link*)head;node->previous=last;
        last->next=node;head->previous=node;
    }
}
FN(native_ros_sys_clk)
void native_ros_sys_clk(void)
{
    __asm__ volatile("pushn %r5\nld.w %r0, %psr\npushn %r0\n"
      "ext 3\nand %r0, -1\next 28\nor %r0, 16\nld.w %psr, %r0\n"
      "call native_ros_sys_clk_body\npopn %r0\nld.w %psr, %r0\npopn %r5\nret\n");
}

BODY(native_ros_ent_int)
unsigned native_ros_ent_int_body(void)
{
    unsigned depth=(unsigned)native_cpu_lock_depth+1;
    native_cpu_lock_depth=depth;native_ros_status|=4;
    return depth;
}
FN(native_ros_ent_int)
void native_ros_ent_int(void)
{
    __asm__ volatile(
      "pushn %r1\nld.w %r1, %sp\next 70\next 1656\nld.w %r0, 12\nld.w %r0, [%r0]\n"
      "ld.w %sp, %r0\npushn %r14\nld.w %r2, %r1\nld.w %r0, [%r2]\nld.w [%sp+0], %r0\n"
      "ext 4\nld.w %r1, [%r2]\nld.w [%sp+1], %r1\nld.w %r0, %ahr\nld.w %r1, %alr\npushn %r1\n"
      "ext 70\next 1656\nld.w %r0, 12\nld.w %r1, %sp\nld.w [%r0], %r1\n"
      /* C runs below the saved IRQ frame, with IE off. Task scratch stays
       * the original eight bytes; no 60-byte C save frame on a task stack. */
      "ld.w %r3, %psr\nld.w %r5, %r3\nand %r5, -17\nld.w %psr, %r5\ncall native_ros_ent_int_body\n"
      "ld.w %r5, %r3\next 20\nld.w %r3, [%r1]\n"
      "ld.w %r6, [%r1]\nld.w %ahr, %r6\next 4\nld.w %r6, [%r1]\nld.w %alr, %r6\n"
      "ext 32\nld.w %r6, [%r1]\next 36\nld.w %r7, [%r1]\next 40\nld.w %r8, [%r1]\n"
      "ext 44\nld.w %r9, [%r1]\next 48\nld.w %r10, [%r1]\next 52\nld.w %r11, [%r1]\n"
      "ext 56\nld.w %r12, [%r1]\next 60\nld.w %r13, [%r1]\next 64\nld.w %r14, [%r1]\n"
      /* Factory ADD result is 1..256: C/Z/V/N are all clear. */
      "ld.w %sp, %r2\nadd %sp, 2\nand %r5, -16\nld.w %psr, %r5\next 28\nld.w %r5, [%r1]\nret\n");
}
