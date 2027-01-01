/* SPDX-License-Identifier: Apache-2.0
 * Native priority order: quit, notification, posted, paint, timer, wait. */
#include "native_gui_window_style.h"
#include "native_gui_queue_state.h"
#include "native_gui_queue.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define Q(a) ((volatile native_gui_queue_fields*)(a))
#define W(a) ((volatile native_gui_window_fields*)(a))
#define WORD(a) (*(volatile native_u32*)(a))
extern volatile native_addr32 native_gui_paint_stack[];
#include "native_gui_z_order.h"
extern volatile native_u8 native_gui_paint_active,native_gui_paint_index;
extern volatile int native_gui_screen_width,native_gui_screen_height;
#include "native_gui_heap_storage.h"
extern void native_gui_block_free(native_addr32,native_addr32);
#include "native_recovered_calls.h"

static void clear_message(volatile native_u8 *p){for(unsigned i=0;i<sizeof(native_message);++i)p[i]=0;}
static void copy_message(volatile native_u8 *out,volatile native_u8 *in){for(unsigned i=0;i<sizeof(native_message);++i)out[i]=in[i];}
/* The pinned backend folds ~(1u<<index) into a variable RL, which fails for
 * counts >8 on the current C33 target. A volatile const lookup keeps this
 * 16-slot bitmap operation a word load/AND. Slot 9 exposed the difference. */
static const unsigned timer_clear_masks[QUEUE_TIMER_SLOTS]=QUEUE_TIMER_CLEAR_VALUES;
FN(native_gui_internal_FindPaintWindow)
native_addr32 native_gui_internal_FindPaintWindow(native_addr32 window)
{
    if(W(window)->invalid.head)return window;
    native_addr32 child=W(window)->first_child;
    while(child){
        native_addr32 found=native_gui_internal_FindPaintWindow(child);
        if(found)return found;
        child=W(child)->next_sibling;
    }
    return 0;
}
static unsigned append_paint_list(native_addr32 node,int right,int bottom)
{
    while(node){
        native_addr32 window=WORD(node+offsetof(ZNode,window));
        int index=(signed char)native_gui_paint_index;
        native_gui_paint_stack[index]=window;
        native_gui_paint_index=(native_u8)(native_gui_paint_index+1);
        if((W(window)->style&BBK_WS_VISIBLE) && (int)W(window)->outer[0]<=0 &&
            (int)W(window)->outer[1]<=0 && (int)W(window)->outer[2]>=right &&
            (int)W(window)->outer[3]>=bottom)return 1;
        node=WORD(node+offsetof(ZNode,link));
    }
    return 0;
}
FN(native_gui_GetMessage)
int native_gui_GetMessage(native_message *message,native_addr32 window)
{
    native_addr32 queue=native_gui_internal_MessageQueue(window);
    if(!queue)return -1;
    volatile native_message *out=message;
    clear_message((volatile native_u8*)out);
    for(;;){
        unsigned initial_flags=Q(queue)->flags;
        if((int)initial_flags<0){
            out->window=window;out->message=QUEUED_QUIT;out->wp=0;out->lp=0;
            Q(queue)->flags&=~QUEUE_QUIT;
            return 0;
        }
        if(initial_flags&QUEUE_NOTIFY){
            native_addr32 node=Q(queue)->notify_head;
            if(node){
                Q(queue)->notify_head=WORD(node+offsetof(native_gui_notify_fields,next));
                copy_message((volatile native_u8*)out,(volatile native_u8*)node);
                native_gui_block_free((native_addr32)&native_gui_notify_heap,node);
                return 1;
            }
            Q(queue)->flags&=~QUEUE_NOTIFY;
        }
        if(Q(queue)->flags&QUEUE_POSTED){
            int read=Q(queue)->read_index;
            if(read!=Q(queue)->write_index){
                native_addr32 slot=Q(queue)->ring+(unsigned)read*sizeof(native_message);
                copy_message((volatile native_u8*)out,(volatile native_u8*)slot);
                int next=(int)((unsigned)Q(queue)->read_index+1);
                Q(queue)->read_index=next;
                if(next>=Q(queue)->capacity)Q(queue)->read_index=0;
                return 1;
            }
            Q(queue)->flags&=~QUEUE_POSTED;
        }
        if(Q(queue)->flags&QUEUE_PAINT){
            if(!native_gui_paint_active){
                int right=(int)((unsigned)native_gui_screen_width-1);
                int bottom=(int)((unsigned)native_gui_screen_height-1);
                if(!append_paint_list((unsigned)native_gui_z_topmost.root,right,bottom))
                    append_paint_list((unsigned)native_gui_z_normal.root,right,bottom);
                native_gui_paint_active=1;
                native_gui_paint_index=(native_u8)(native_gui_paint_index-1);
            }
            out->message=QUEUED_PAINT;out->wp=0;out->lp=0;
            while((signed char)native_gui_paint_index>=0){
                int index=(signed char)native_gui_paint_index;
                native_addr32 found=native_gui_internal_FindPaintWindow(native_gui_paint_stack[index]);
                if(found){out->window=found;return 1;}
                native_gui_paint_index=(native_u8)(native_gui_paint_index-1);
            }
            native_gui_paint_active=0;native_gui_paint_index=0;
            Q(queue)->flags&=~QUEUE_PAINT;
            native_gui_MemToScreen(0,0,(int)((unsigned)native_gui_screen_width-1),(int)((unsigned)native_gui_screen_height-1));
        }
        if(Q(queue)->flags&QUEUE_TICK){
            out->window=0;out->message=QUEUED_TIMER;out->wp=0;out->lp=0;
            Q(queue)->flags&=~QUEUE_TICK;return 1;
        }
        unsigned timer_flags=Q(queue)->flags;
        if(timer_flags&QUEUE_TIMER_BITS){
            unsigned index=0;
            if(!(timer_flags&1))for(index=1;index<QUEUE_TIMER_SLOTS;++index)if(Q(queue)->flags&(1u<<index))break;
            if(index!=QUEUE_TIMER_SLOTS){
                out->window=Q(queue)->timer_windows[index];out->message=QUEUED_TIMER;
                out->wp=Q(queue)->timer_ids[index];out->lp=0;
                Q(queue)->flags&=((volatile const unsigned*)timer_clear_masks)[index];return 1;
            }
            /* Blocking GetMessage keeps only bits 16..18 when a timer
             * disappears during the scan. PollMessage has a different mask. */
            Q(queue)->flags&=0x70000;
        }
        Q(queue)->wait_proc((struct T_MSG_MsgQueue*)queue,1);
    }
}

__attribute__((used,aligned(1),section(".bss.native_gui_paint_active")))
__typeof__(native_gui_paint_active) native_gui_paint_active;
_Static_assert(sizeof(native_gui_paint_active)==1,"native_gui_paint_active RAM extent");

__attribute__((used,aligned(1),section(".bss.native_gui_paint_index")))
__typeof__(native_gui_paint_index) native_gui_paint_index;
_Static_assert(sizeof(native_gui_paint_index)==1,"native_gui_paint_index RAM extent");
