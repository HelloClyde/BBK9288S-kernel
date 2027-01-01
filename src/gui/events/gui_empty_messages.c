/* SPDX-License-Identifier: Apache-2.0
 * Complete original 2037DC6..2037E48. Static/compile draft only.
 */
#include "native_gui_queue.h"
#include "native_gui_message_calls.h"
#include "clip_abi.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#include "native_gui_heap_storage.h"

FN(native_gui_EmptyMessages)
unsigned native_gui_EmptyMessages(int window)
{
    volatile native_gui_queue_fields *queue=(void*)native_gui_internal_MessageQueue((unsigned)window);
    if(!queue)return 0;
    unsigned node=queue->notify_head;
    while(node){
        /* next is read while this notify32 object is still owned. */
        unsigned next=((volatile native_gui_notify_fields*)node)->next;
        native_gui_block_free((unsigned)&native_gui_notify_heap,node);
        node=next;
    }
    queue->notify_head=0;queue->notify_tail=0;
    queue->read_index=0;queue->write_index=0;
    if(window==0){
        for(unsigned i=0;i<QUEUE_TIMER_SLOTS;++i){
            queue->timer_windows[i]=0;queue->timer_ids[i]=0;
        }
        queue->free_timer_slots=QUEUE_TIMER_BITS;
    }
    queue->flags=0;return 1;
}
