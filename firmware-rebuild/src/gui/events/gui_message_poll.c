/* SPDX-License-Identifier: Apache-2.0
 * Full one-pass message acquisition. The existing GetMessage is blocking;
 * this private routine calls the actual queue wait procedure once, then
 * returns0. Both routines retain their own original behavior. */
#include "native_gui_window_style.h"
#include "native_gui_queue_state.h"
#include "native_gui_system_actions.h"
#include "native_runtime.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define Q(a) ((volatile native_gui_queue_fields*)(a))
#define WIN(a) ((volatile native_gui_window_fields*)(a))
#define WORD(a) (*(volatile unsigned*)(unsigned)(a))
/* This private poller has a separate iterator from blocking GetMessage.
 * The two fixed data objects must never be aliases. */
extern volatile native_addr32 native_gui_poll_paint_stack[];
#include "native_gui_z_order.h"
#include "native_gui_hook_calls.h"
extern volatile native_u8 native_gui_poll_paint_active,native_gui_poll_paint_index;
extern volatile int native_gui_screen_width,native_gui_screen_height;
#include "native_gui_heap_storage.h"
void native_gui_block_free(native_addr32,native_addr32);
native_addr32 native_gui_internal_FindPaintWindow(native_addr32);
void native_gui_MemToScreen(int,int,int,int);
#include "native_runtime_bytes.h"

static const unsigned timer_masks[QUEUE_TIMER_SLOTS]=QUEUE_TIMER_CLEAR_VALUES;
static unsigned append_roots(native_addr32 node,int right,int bottom)
{
    while(node){
        native_addr32 window=WORD(node+offsetof(ZNode,window));
        native_gui_poll_paint_stack[(signed char)native_gui_poll_paint_index]=window;
        native_gui_poll_paint_index=(native_u8)(native_gui_poll_paint_index+1);
        if((WIN(window)->style&(unsigned)BBK_WS_VISIBLE)&&(int)WIN(window)->outer[0]<=0&&
            (int)WIN(window)->outer[1]<=0&&(int)WIN(window)->outer[2]>=right&&
            (int)WIN(window)->outer[3]>=bottom)return 1;
        node=WORD(node+offsetof(ZNode,link));
    }
    return 0;
}
FN(native_gui_internal_RedirectCapturedMessage)
void native_gui_internal_RedirectCapturedMessage(native_message *message)
{
    if((unsigned)message->message-DESK_MSG_FIRSTMOUSEMSG >
       DESK_MSG_LASTMOUSEMSG-DESK_MSG_FIRSTMOUSEMSG)return;
    unsigned capture=native_gui_desk_capture;
    if(capture&&capture!=0xffffffffu&&message->window)message->window=native_gui_desk_capture;
}
FN(native_gui_internal_PollMessage)
int native_gui_internal_PollMessage(native_message *message,native_addr32 window)
{
    native_addr32 queue=native_gui_internal_MessageQueue(window);
    if(!queue)return -1;
    native_runtime_memset((unsigned)message,0,sizeof(*message));
    volatile native_message *out=message;
    unsigned initial_flags=Q(queue)->flags;
    if((int)initial_flags<0){
        out->window=window;out->message=QUEUED_QUIT;out->wp=0;out->lp=0;
        Q(queue)->flags&=~QUEUE_QUIT;return 1;
    }
    if(initial_flags&QUEUE_NOTIFY){
        unsigned node=Q(queue)->notify_head;
        if(node){
            Q(queue)->notify_head=WORD(node+offsetof(native_gui_notify_fields,next));
            native_runtime_memcpy((unsigned)message,node,sizeof(*message));
            native_gui_block_free((unsigned)&native_gui_notify_heap,node);return 1;
        }
        Q(queue)->flags&=~QUEUE_NOTIFY;
    }
    if(Q(queue)->flags&QUEUE_POSTED){
        int read=Q(queue)->read_index;
        if(read!=Q(queue)->write_index){
            native_runtime_memcpy((unsigned)message,Q(queue)->ring+(unsigned)read*sizeof(*message),sizeof(*message));
            native_gui_internal_RedirectCapturedMessage(message);
            int next=(int)((unsigned)Q(queue)->read_index+1u);Q(queue)->read_index=next;
            if(next>=Q(queue)->capacity)Q(queue)->read_index=0;
            return 1;
        }
        Q(queue)->flags&=~QUEUE_POSTED;
    }
    if(Q(queue)->flags&QUEUE_PAINT){
        if(!native_gui_poll_paint_active){
            int right=(int)((unsigned)native_gui_screen_width-1u),bottom=(int)((unsigned)native_gui_screen_height-1u);
            if(!append_roots((unsigned)native_gui_z_topmost.root,right,bottom))append_roots((unsigned)native_gui_z_normal.root,right,bottom);
            native_gui_poll_paint_active=1;native_gui_poll_paint_index=(native_u8)(native_gui_poll_paint_index-1);
        }
        out->message=QUEUED_PAINT;out->wp=0;out->lp=0;
        while((signed char)native_gui_poll_paint_index>=0){
            native_addr32 found=native_gui_internal_FindPaintWindow(native_gui_poll_paint_stack[(signed char)native_gui_poll_paint_index]);
            if(found){out->window=found;return 1;}
            native_gui_poll_paint_index=(native_u8)(native_gui_poll_paint_index-1);
        }
        native_gui_poll_paint_active=0;native_gui_poll_paint_index=0;
        Q(queue)->flags&=~QUEUE_PAINT;
        native_gui_MemToScreen(0,0,(int)((unsigned)native_gui_screen_width-1u),(int)((unsigned)native_gui_screen_height-1u));
    }
    if(Q(queue)->flags&QUEUE_TICK){
        out->window=0;out->message=QUEUED_TIMER;out->wp=0;out->lp=0;
        Q(queue)->flags&=~QUEUE_TICK;return 1;
    }
    unsigned timer_flags=Q(queue)->flags;
    if(timer_flags&QUEUE_TIMER_BITS){
        unsigned index=0;
        if(!(timer_flags&1u))for(index=1;index<QUEUE_TIMER_SLOTS;++index)if(Q(queue)->flags&(1u<<index))break;
        if(index!=QUEUE_TIMER_SLOTS){
            out->window=Q(queue)->timer_windows[index];out->message=QUEUED_TIMER;
            out->wp=Q(queue)->timer_ids[index];out->lp=0;
            Q(queue)->flags&=((volatile const unsigned*)timer_masks)[index];return 1;
        }
        Q(queue)->flags&=~QUEUE_TIMER_BITS;
    }
    Q(queue)->wait_proc((struct T_MSG_MsgQueue*)queue,1);
    return 0;
}

__attribute__((used,aligned(1),section(".bss.native_gui_poll_paint_active")))
__typeof__(native_gui_poll_paint_active) native_gui_poll_paint_active;
_Static_assert(sizeof(native_gui_poll_paint_active)==1,"native_gui_poll_paint_active RAM extent");

__attribute__((used,aligned(1),section(".bss.native_gui_poll_paint_index")))
__typeof__(native_gui_poll_paint_index) native_gui_poll_paint_index;
_Static_assert(sizeof(native_gui_poll_paint_index)==1,"native_gui_poll_paint_index RAM extent");
