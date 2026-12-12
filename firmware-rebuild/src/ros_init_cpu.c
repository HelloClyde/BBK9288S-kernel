/* SPDX-License-Identifier: Apache-2.0
 * Factory ROS initialization and CPU-lock policy. Only the final PSR.IE
 * update is assembly; resource initialization and dispatch policy are C.
 * Unknown fields are deliberately preserved, including structure padding.
 */
#include "native_ros_irq.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))

typedef struct {
    native_ros_link wait;
    native_u32 initialized_word8,initialized_word12;
    native_u8 initialized_byte16,opaque17[3];
} init_record20;
typedef struct {
    native_ros_link wait;
    native_u32 initialized_word8;
} init_record12;
typedef struct {
    native_ros_link send_wait,receive_wait;
    native_u32 initialized_words16_32[5];
    native_u8 initialized_byte36,opaque37[3];
} init_record40;
typedef struct {
    native_ros_link wait;
    native_u32 initialized_words8_28[6];
} init_record32;
_Static_assert(sizeof(init_record20)==20,"initialization record stride");
_Static_assert(sizeof(init_record12)==12,"initialization record stride");
_Static_assert(sizeof(init_record40)==40,"initialization record stride");
_Static_assert(sizeof(init_record32)==32,"initialization record stride");
_Static_assert(offsetof(init_record20,initialized_byte16)==16,"byte store");
_Static_assert(offsetof(init_record40,initialized_byte36)==36,"byte store");

extern volatile int native_ros_ready_sentinel;
extern volatile init_record20 native_ros_init_records20[];
extern volatile init_record12 native_ros_init_records12[];
extern volatile init_record40 native_ros_init_records40[];
extern volatile init_record32 native_ros_init_pool_a[],native_ros_init_pool_b[];
extern volatile native_ros_callback native_ros_init_cyclic[],native_ros_init_alarm[];
extern volatile native_ros_sync_task native_ros_first_task;

static void empty(volatile native_ros_link *head)
{
    head->next=(native_ros_link*)head;
    head->previous=(native_ros_link*)head;
}

BODY(native_ros_loc_cpu)
int native_ros_loc_cpu_body(void)
{
    if(native_cpu_lock_depth)return -69;
    native_ros_status|=3;
    return 0;
}

BODY(native_ros_unl_cpu)
int native_ros_unl_cpu_body(void)
{
    if(native_cpu_lock_depth)return -69;
    native_ros_status&=~3u;
    if(native_ros_pending&1)native_ros_schedule();
    return 0;
}

/* The C result selects whether the CPU operation is permitted. No resource
 * address, status flag, interrupt depth or scheduling policy is in veneers.
 * These APIs return normally and intentionally change IE, unlike RETI APIs.
 */
#define CPU_IE(n,operation) \
 __attribute__((section(".c_" #n),naked)) int n(void) { \
 __asm__ volatile("call " #n "_body\ncmp %r4, 0\njrne 1f\n" \
 "ld.w %r5, %psr\n" operation "\nld.w %psr, %r5\n1:\nret\n"); }
CPU_IE(native_ros_loc_cpu,"and %r5, -17")
CPU_IE(native_ros_unl_cpu,"or %r5, 16")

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
    empty(&native_ros_timer_queue);
    for(unsigned i=0;i<8;++i)empty(&native_ros_ready_queues[i]);
    native_ros_ready_sentinel=-1;
    empty(&native_ros_callback_queue);
    empty(&native_ros_pending_callbacks);
    for(unsigned i=0;i<8;++i) {
        volatile native_ros_semaphore *p=&native_ros_semaphores[i];
        empty(&p->wait);p->maximum=1;p->count=1;
    }
    for(unsigned i=0;i<8;++i) {
        volatile init_record20 *p=&native_ros_init_records20[i];
        empty(&p->wait);p->initialized_word8=0;
        p->initialized_word12=0;p->initialized_byte16=0;
    }
    for(unsigned i=0;i<8;++i) {
        volatile init_record12 *p=&native_ros_init_records12[i];
        empty(&p->wait);p->initialized_word8=0;
    }
    for(unsigned i=0;i<8;++i) {
        volatile init_record40 *p=&native_ros_init_records40[i];
        empty(&p->send_wait);empty(&p->receive_wait);
        for(unsigned j=0;j<5;++j)p->initialized_words16_32[j]=0;
        p->initialized_byte36=1;
    }
    for(unsigned i=0;i<8;++i) {
        volatile init_record32 *p=&native_ros_init_pool_a[i];
        empty(&p->wait);
        for(unsigned j=0;j<6;++j)p->initialized_words8_28[j]=0;
    }
    for(unsigned i=0;i<8;++i) {
        volatile init_record32 *p=&native_ros_init_pool_b[i];
        empty(&p->wait);
        for(unsigned j=0;j<6;++j)p->initialized_words8_28[j]=0;
    }
    for(unsigned i=0;i<8;++i) {
        volatile native_ros_callback *p=&native_ros_init_cyclic[i];
        empty(&p->link);p->handler=0;p->enabled=0;p->mode=0;
        p->period_tick=0;p->period_epoch=0;p->deadline=0;
        p->deadline_epoch=0;p->flags=0;
    }
    for(unsigned i=0;i<8;++i) {
        volatile native_ros_callback *p=&native_ros_init_alarm[i];
        empty(&p->link);p->handler=0;p->enabled=0;p->mode=0;
        p->period_tick=0;p->period_epoch=0;p->deadline=0;
        p->deadline_epoch=0;p->flags=0;
    }
    for(unsigned i=0;i<8;++i) {
        volatile native_ros_sync_task *p=&native_ros_first_task+i;
        empty(&p->ready_or_wait);empty(&p->timer);
        p->saved_sp=0;p->stack_top=0;p->entry=0;p->deadline=0;
        p->epoch=0;p->wake_count=0;p->priority=0;p->initial_priority=0;
        p->context_flags=0;p->state=0;p->wait_flags=0;
    }
}
