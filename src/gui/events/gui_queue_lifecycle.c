/* SPDX-License-Identifier: Apache-2.0
 * Queue creation/cleanup and pending-message invalidation, native order. */
#include "native_gui_queue_state.h"
#include "native_gui_queue.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define Q(a) ((volatile native_gui_queue_fields*)(a))
#define N(a) ((volatile native_gui_notify_fields*)(a))
#define WORD(a) (*(volatile native_u32*)(a))
extern native_addr32 native_runtime_malloc(unsigned);
extern void native_runtime_free(native_addr32);
extern void native_gui_block_free(native_addr32,native_addr32);
#include "native_gui_heap_storage.h"
extern volatile native_u32 native_gui_desk_tick_now;

FN(native_gui_internal_InitQueue)
unsigned native_gui_internal_InitQueue(native_addr32 queue,int capacity)
{
    native_gui_desk_tick_now=0;
    Q(queue)->flags=0;Q(queue)->notify_head=0;Q(queue)->notify_tail=0;
    Q(queue)->read_index=0;Q(queue)->write_index=0;
    if(capacity<=0)capacity=QUEUE_DEFAULT_DEPTH;
    Q(queue)->ring=native_runtime_malloc((unsigned)capacity*sizeof(native_message));
    if(Q(queue)->ring){
        Q(queue)->capacity=capacity;Q(queue)->free_timer_slots=QUEUE_TIMER_BITS;
        for(unsigned i=0;i<QUEUE_TIMER_SLOTS;++i){Q(queue)->timer_windows[i]=0;Q(queue)->timer_ids[i]=0;}
    }
    return Q(queue)->ring!=0;
}
FN(native_gui_internal_CleanupQueue)
unsigned native_gui_internal_CleanupQueue(native_addr32 queue)
{
    native_addr32 node=Q(queue)->notify_head;
    while(node){
        native_addr32 next=N(node)->next;
        native_gui_block_free((native_addr32)&native_gui_notify_heap,node);
        node=next;
    }
    native_runtime_free(Q(queue)->ring);Q(queue)->ring=0;
    return 0;
}
FN(native_gui_ThrowAwayMessages)
unsigned native_gui_ThrowAwayMessages(native_addr32 window)
{
    native_addr32 queue=native_gui_internal_MessageQueue(window);
    if(!queue)return ~0u;
    unsigned count=0;
    native_addr32 node=Q(queue)->notify_head;
    while(node){
        native_addr32 target=N(node)->payload.window;
        if(target==window || native_gui_internal_MainWindow(target)==window){N(node)->payload.window=~0u;++count;}
        node=N(node)->next;
    }
    int read=Q(queue)->read_index;
    while(read!=Q(queue)->write_index){
        native_addr32 slot=Q(queue)->ring+(unsigned)read*sizeof(native_message);
        native_addr32 target=WORD(slot+offsetof(native_message,window));
        if(target==window || native_gui_internal_MainWindow(target)==window){WORD(slot+offsetof(native_message,window))=~0u;++count;}
        read=(int)((unsigned)read+1);
        if(read>=Q(queue)->capacity)read=0;
    }
    return count;
}

/* Saved z-order roots for GetMessage and PollMessage. Each reader
 * resumes its own traversal across calls. The next stack or arena
 * starts after exactly 100 addresses. Both original producers use a
 * signed byte index without a length check. These sizes describe
 * physical ownership only, not an enforced window count. */
__attribute__((used,aligned(4),section(".bss.native_gui_paint_stack")))
volatile native_addr32 native_gui_paint_stack[100];
__attribute__((used,aligned(4),section(".bss.native_gui_poll_paint_stack")))
volatile native_addr32 native_gui_poll_paint_stack[100];
_Static_assert(0x22933e8u+sizeof(native_gui_paint_stack)==0x2293578u,
               "blocking and polling paint stacks");
_Static_assert(0x2293578u+sizeof(native_gui_poll_paint_stack)==0x2293708u,
               "polling paint stack and notification allocator");
