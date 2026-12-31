/* SPDX-License-Identifier: Apache-2.0
 * Factory ROS initialization and CPU-lock policy. Only the final PSR.IE
 * update is assembly; resource initialization and dispatch policy are C.
 * Unknown fields are deliberately preserved, including structure padding.
 */
#include "native_ros_irq.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))

#include "native_ros_task_contract.h"
/* One definition per RAM object. The reset routine writes only documented fields. */
__attribute__((used,aligned(4),section(".bss.native_ros_current_task")))
volatile native_ros_sync_task *volatile native_ros_current_task;
_Static_assert(sizeof(native_ros_current_task)==4,"ros_current_task ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_current_callback")))
volatile native_ros_callback *volatile native_ros_current_callback;
_Static_assert(sizeof(native_ros_current_callback)==4,"ros_current_callback ABI");
__attribute__((used,aligned(1),section(".bss.native_cpu_lock_depth")))
volatile native_u8 native_cpu_lock_depth;
_Static_assert(sizeof(native_cpu_lock_depth)==1,"cpu_lock_depth ABI");
__attribute__((used,aligned(1),section(".bss.native_ros_status")))
volatile native_u8 native_ros_status;
_Static_assert(sizeof(native_ros_status)==1,"ros_status ABI");
__attribute__((used,aligned(1),section(".bss.native_ros_pending")))
volatile native_u8 native_ros_pending;
_Static_assert(sizeof(native_ros_pending)==1,"ros_pending ABI");
__attribute__((used,aligned(2),section(".bss.native_ros_tick_epoch")))
volatile native_u16 native_ros_tick_epoch;
_Static_assert(sizeof(native_ros_tick_epoch)==2,"ros_tick_epoch ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_tick")))
volatile native_u32 native_ros_tick;
_Static_assert(sizeof(native_ros_tick)==4,"ros_tick ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_irq_stack")))
volatile native_addr32 native_ros_irq_stack;
_Static_assert(sizeof(native_ros_irq_stack)==4,"ros_irq_stack ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_timer_queue")))
volatile native_ros_link native_ros_timer_queue;
_Static_assert(sizeof(native_ros_timer_queue)==8,"ros_timer_queue ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_ready_queues")))
volatile native_ros_link native_ros_ready_queues[ROS_PRIORITY_COUNT];
_Static_assert(sizeof(native_ros_ready_queues)==64,"ros_ready_queues ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_ready_sentinel")))
volatile int native_ros_ready_sentinel;
_Static_assert(sizeof(native_ros_ready_sentinel)==4,"ros_ready_sentinel ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_callback_queue")))
volatile native_ros_link native_ros_callback_queue;
_Static_assert(sizeof(native_ros_callback_queue)==8,"ros_callback_queue ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_pending_callbacks")))
volatile native_ros_link native_ros_pending_callbacks;
_Static_assert(sizeof(native_ros_pending_callbacks)==8,"ros_pending_callbacks ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_init_records12")))
volatile ros_mailbox native_ros_init_records12[8];
_Static_assert(sizeof(native_ros_init_records12)==96,"ros_init_records12 ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_semaphores")))
volatile native_ros_semaphore native_ros_semaphores[8];
_Static_assert(sizeof(native_ros_semaphores)==96,"ros_semaphores ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_init_records20")))
volatile ros_event_flag native_ros_init_records20[8];
_Static_assert(sizeof(native_ros_init_records20)==160,"ros_init_records20 ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_init_records40")))
volatile message_buffer native_ros_init_records40[8];
_Static_assert(sizeof(native_ros_init_records40)==320,"ros_init_records40 ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_init_pool_a")))
volatile ros_pool native_ros_init_pool_a[8];
_Static_assert(sizeof(native_ros_init_pool_a)==256,"ros_init_pool_a ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_init_pool_b")))
volatile ros_pool native_ros_init_pool_b[8];
_Static_assert(sizeof(native_ros_init_pool_b)==256,"ros_init_pool_b ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_first_task")))
volatile native_ros_sync_task native_ros_first_task[ROS_TASK_LIMIT];
_Static_assert(sizeof(native_ros_first_task)==576,"ros_first_task ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_init_cyclic")))
volatile native_ros_callback native_ros_init_cyclic[8];
_Static_assert(sizeof(native_ros_init_cyclic)==288,"ros_init_cyclic ABI");
__attribute__((used,aligned(4),section(".bss.native_ros_init_alarm")))
volatile native_ros_callback native_ros_init_alarm[8];
_Static_assert(sizeof(native_ros_init_alarm)==288,"ros_init_alarm ABI");

BODY(native_ros_loc_cpu)
int native_ros_loc_cpu_body(void)
{
    if(native_cpu_lock_depth)return ROS_E_CTX;
    native_ros_status|=ROS_CPU_LOCKED;
    return 0;
}

BODY(native_ros_unl_cpu)
int native_ros_unl_cpu_body(void)
{
    if(native_cpu_lock_depth)return ROS_E_CTX;
    native_ros_status&=~ROS_CPU_LOCKED;
    if(native_ros_pending&ROS_RESCHEDULE)native_ros_schedule();
    return 0;
}

/* Access to the processor status register is ISA-specific. C computes
 * the interrupt-enable bit and preserves all other PSR fields.
 * The assembly reads and writes have memory barriers and a fixed R5
 * operand; the fit and exact instruction order are checked after link.
 * The success path must leave the value in R4 exactly as returned.
 * Failed requests never change IE. */
#define CPU_IE(n,enable) \
    __attribute__((noinline,section(".c_" #n))) int n(void) { \
        int reply=n##_body(); \
        if (__builtin_expect(reply==0,1)) { \
            register unsigned psr __asm__("r5"); \
            __asm__ volatile("ld.w %0, %%psr" : "=r"(psr) :: "memory"); \
            psr=(enable) ? psr|C33_PSR_IE : psr&~C33_PSR_IE; \
            __asm__ volatile("ld.w %%psr, %0" :: "r"(psr) : "memory","cc"); \
        } \
        return reply; \
    }
__attribute__((used)) int native_ros_loc_cpu(void);
CPU_IE(native_ros_loc_cpu,0)
CPU_IE(native_ros_unl_cpu,1)

FN(native_ros_sys_ini)
void native_ros_sys_ini(void)
{
    native_ros_irq_stack=0;
    native_ros_tick_epoch=0;
    native_ros_tick=0;
    native_cpu_lock_depth=0;
    native_ros_pending=0;
    native_ros_status=0;
    native_ros_loc_cpu();
    native_ros_link_init(&native_ros_timer_queue);
    for(unsigned i=0;i<ROS_PRIORITY_COUNT;++i)native_ros_link_init(&native_ros_ready_queues[i]);
    native_ros_ready_sentinel=ROS_READY_STOP;
    native_ros_link_init(&native_ros_callback_queue);
    native_ros_link_init(&native_ros_pending_callbacks);
    for(unsigned i=0;i<ROS_ELEMENT_COUNT(native_ros_semaphores);++i) {
        volatile native_ros_semaphore *p=&native_ros_semaphores[i];
        native_ros_link_init(&p->wait);p->maximum=1;p->count=1;
    }
    for(unsigned i=0;i<ROS_ELEMENT_COUNT(native_ros_init_records20);++i) {
        volatile ros_event_flag *p=&native_ros_init_records20[i];
        native_ros_link_init(&p->wait);p->pattern=0;
        p->requested=0;p->mode=0;
    }
    for(unsigned i=0;i<ROS_ELEMENT_COUNT(native_ros_init_records12);++i) {
        volatile ros_mailbox *p=&native_ros_init_records12[i];
        native_ros_link_init(&p->wait);p->messages=0;
    }
    for(unsigned i=0;i<ROS_ELEMENT_COUNT(native_ros_init_records40);++i) {
        volatile message_buffer *p=&native_ros_init_records40[i];
        native_ros_link_init(&p->receivers);native_ros_link_init(&p->senders);
        p->begin=0;p->end=0;p->read=0;p->write=0;
        p->maximum=0;p->empty=1;
    }
    for(unsigned i=0;i<ROS_ELEMENT_COUNT(native_ros_init_pool_a);++i) {
        volatile ros_pool *p=&native_ros_init_pool_a[i];
        native_ros_link_init(&p->wait);
        p->start=0;p->end=0;p->frontier=0;p->table_low=0;
        p->count=0;p->fixed_size=0;
    }
    for(unsigned i=0;i<ROS_ELEMENT_COUNT(native_ros_init_pool_b);++i) {
        volatile ros_pool *p=&native_ros_init_pool_b[i];
        native_ros_link_init(&p->wait);
        p->start=0;p->end=0;p->frontier=0;p->table_low=0;
        p->count=0;p->fixed_size=0;
    }
    for(unsigned i=0;i<ROS_ELEMENT_COUNT(native_ros_init_cyclic);++i) {
        volatile native_ros_callback *p=&native_ros_init_cyclic[i];
        native_ros_link_init(&p->link);p->handler=0;p->enabled=0;p->mode=0;
        p->period_tick=0;p->period_epoch=0;p->deadline=0;
        p->deadline_epoch=0;p->flags=0;
    }
    for(unsigned i=0;i<ROS_ELEMENT_COUNT(native_ros_init_alarm);++i) {
        volatile native_ros_callback *p=&native_ros_init_alarm[i];
        native_ros_link_init(&p->link);p->handler=0;p->enabled=0;p->mode=0;
        p->period_tick=0;p->period_epoch=0;p->deadline=0;
        p->deadline_epoch=0;p->flags=0;
    }
    for(unsigned i=0;i<ROS_TASK_LIMIT;++i) {
        volatile native_ros_sync_task *p=&native_ros_first_task[i];
        native_ros_link_init(&p->ready_or_wait);native_ros_link_init(&p->timer);
        p->saved_sp=0;p->stack_top=0;p->entry=0;p->deadline=0;
        p->epoch=0;p->wake_count=0;p->priority=0;p->initial_priority=0;
        p->context_flags=0;p->state=0;p->wait_flags=0;
    }
}
