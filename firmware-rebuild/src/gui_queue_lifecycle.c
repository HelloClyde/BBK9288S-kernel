/* SPDX-License-Identifier: Apache-2.0
 * Queue creation/cleanup and pending-message invalidation, native order. */
#include "native_gui_queue.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define Q(a) ((volatile native_gui_queue_fields*)(a))
#define N(a) ((volatile native_gui_notify_fields*)(a))
#define WORD(a) (*(volatile native_u32*)(a))
extern native_addr32 native_runtime_malloc(unsigned);
extern void native_runtime_free(native_addr32);
extern void native_gui_block_free(native_addr32,native_addr32);
extern volatile native_u8 native_gui_notify_heap_bytes[];
extern volatile native_u32 native_gui_queue_init_global;

FN(native_gui_internal_InitQueue)
unsigned native_gui_internal_InitQueue(native_addr32 queue,int capacity)
{
    native_gui_queue_init_global=0;
    Q(queue)->flags=0;Q(queue)->notify_head=0;Q(queue)->notify_tail=0;
    Q(queue)->read_index=0;Q(queue)->write_index=0;
    if(capacity<=0)capacity=16;
    Q(queue)->ring=native_runtime_malloc((unsigned)capacity*28);
    if(Q(queue)->ring){
        Q(queue)->capacity=capacity;Q(queue)->free_timer_slots=0xffff;
        for(unsigned i=0;i<16;++i){Q(queue)->timer_windows[i]=0;Q(queue)->timer_ids[i]=0;}
    }
    return Q(queue)->ring!=0;
}
FN(native_gui_internal_CleanupQueue)
unsigned native_gui_internal_CleanupQueue(native_addr32 queue)
{
    native_addr32 node=Q(queue)->notify_head;
    while(node){
        native_addr32 next=N(node)->next;
        native_gui_block_free((native_addr32)native_gui_notify_heap_bytes,node);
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
        native_addr32 target=N(node)->window;
        if(target==window || native_gui_internal_MainWindow(target)==window){N(node)->window=~0u;++count;}
        node=N(node)->next;
    }
    int read=Q(queue)->read_index;
    while(read!=Q(queue)->write_index){
        native_addr32 slot=Q(queue)->ring+(unsigned)read*28;
        native_addr32 target=WORD(slot);
        if(target==window || native_gui_internal_MainWindow(target)==window){WORD(slot)=~0u;++count;}
        read=(int)((unsigned)read+1);
        if(read>=Q(queue)->capacity)read=0;
    }
    return count;
}
