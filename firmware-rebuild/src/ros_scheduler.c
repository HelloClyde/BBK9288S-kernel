/* SPDX-License-Identifier: Apache-2.0
 * Factory ROS scheduler: three real entry paths share C policy logic.
 * The naked entries implement only CPU frame creation/restoration and SP/PSR
 * handoff. In particular, interrupt exits also enter save_context/select.
 */
#include "native_ros_sync.h"
#define FN(n) __attribute__((section(".c_" #n),naked))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
extern volatile native_u8 native_ros_pending;

BODY(native_ros_schedule)
int native_ros_schedule_gate_body(void)
{
    unsigned deferred=native_ros_status&7;
    if(deferred)native_ros_pending|=1;
    return deferred;
}
BODY(native_ros_schedule_save_context)
void native_ros_schedule_save_context_body(native_addr32 sp)
{
    volatile native_ros_sync_task *task=native_ros_current_task;
    task->saved_sp=sp;task->state|=2;
}
BODY(native_ros_schedule_select)
native_addr32 native_ros_schedule_select_body(void)
{
    native_ros_pending&=~1u;
    volatile native_ros_link *head=native_ros_ready_queues;
    native_ros_link *node=head->next;
    for(;;){
        if(node==(native_ros_link*)head){
            ++head;node=head->next;
            if((native_addr32)node==~0u){native_ros_current_task=0;return 0;}
            continue;
        }
        volatile native_ros_sync_task *task=(void*)node;
        if(task->state&8){node=node->next;continue;}
        native_ros_current_task=task;task->state=1;
        /* TCBs are word-aligned (72-byte records). This private return tag
         * selects the CPU restore frame; it is never stored in saved_sp or
         * exposed through a native API. The original context bit is cleared
         * only when restoring the full interrupted-register frame. */
        native_addr32 tag=task->context_flags&1;
        if(tag)task->context_flags&=~1u;
        return (native_addr32)task|tag;
    }
}

FN(native_ros_schedule)
int native_ros_schedule(void)
{
    __asm__ volatile(
      "sub %sp, 1\nld.w %r4, %psr\nld.w [%sp+0], %r4\n"
      "call native_ros_schedule_gate_body\ncmp %r4, 0\njreq .Lros_schedule_switch\nreti\n"
      ".Lros_schedule_switch:\npushn %r3\nsub %sp, 1\n"
      "jp native_ros_schedule_save_context\n");
}
FN(native_ros_schedule_save_context)
int native_ros_schedule_save_context(void)
{
    __asm__ volatile("ld.w %r6, %sp\ncall native_ros_schedule_save_context_body\n"
      "jp native_ros_schedule_select\n");
}
FN(native_ros_schedule_select)
int native_ros_schedule_select(void)
{
    __asm__ volatile(
      "call native_ros_schedule_select_body\ncmp %r4, 0\njrne .Lros_restore_selected\n"
      "ld.w %r0, 16\nld.w %psr, %r0\n"
      ".globl native_ros_schedule_idle\nnative_ros_schedule_idle:\njp native_ros_schedule_idle\n"
      ".Lros_restore_selected:\nld.w %r9, %r4\nand %r9, -2\n"
      "ext 16\nld.w %r8, [%r9]\nld.w %sp, %r8\nand %r4, 1\njreq .Lros_restore_normal\n"
      "popn %r1\nld.w %alr, %r1\nld.w %ahr, %r0\npopn %r15\nreti\n"
      ".Lros_restore_normal:\nld.w %r4, [%sp+0]\nadd %sp, 1\npopn %r3\nreti\n");
}
