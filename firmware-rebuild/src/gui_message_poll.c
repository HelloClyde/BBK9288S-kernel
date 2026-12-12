/* SPDX-License-Identifier: Apache-2.0
 * Full one-pass message acquisition. The existing GetMessage is blocking;
 * this private routine calls the actual queue wait procedure once, then
 * returns0. Both routines retain their own original behavior. */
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
extern volatile native_addr32 native_gui_paint_roots_a,native_gui_paint_roots_b;
extern volatile native_u8 native_gui_poll_paint_active,native_gui_poll_paint_index;
extern volatile int native_gui_screen_width,native_gui_screen_height;
extern volatile native_u8 native_gui_notify_heap_bytes[];
void native_gui_block_free(native_addr32,native_addr32);
native_addr32 native_gui_internal_FindPaintWindow(native_addr32);
void native_gui_MemToScreen(int,int,int,int);
unsigned native_runtime_memset(unsigned,unsigned,unsigned);

static const unsigned timer_masks[16]={
    0xfffffffe,0xfffffffd,0xfffffffb,0xfffffff7,
    0xffffffef,0xffffffdf,0xffffffbf,0xffffff7f,
    0xfffffeff,0xfffffdff,0xfffffbff,0xfffff7ff,
    0xffffefff,0xffffdfff,0xffffbfff,0xffff7fff
};
static unsigned append_roots(native_addr32 node,int right,int bottom)
{
    while(node){
        native_addr32 window=WORD(node);
        native_gui_poll_paint_stack[(signed char)native_gui_poll_paint_index]=window;
        native_gui_poll_paint_index=(native_u8)(native_gui_poll_paint_index+1);
        if((WIN(window)->style&0x08000000u)&&(int)WIN(window)->outer[0]<=0&&
            (int)WIN(window)->outer[1]<=0&&(int)WIN(window)->outer[2]>=right&&
            (int)WIN(window)->outer[3]>=bottom)return 1;
        node=WORD(node+4u);
    }
    return 0;
}
FN(native_gui_internal_RedirectCapturedMessage)
void native_gui_internal_RedirectCapturedMessage(native_message *message)
{
    if((unsigned)(message->message-1u)>14u)return;
    unsigned capture=WORD(0x22931e0);
    if(capture&&capture!=0xffffffffu&&message->window)message->window=WORD(0x22931e0);
}
FN(native_gui_internal_PollMessage)
int native_gui_internal_PollMessage(native_message *message,native_addr32 window)
{
    native_addr32 queue=native_gui_internal_MessageQueue(window);
    if(!queue)return -1;
    native_runtime_memset((unsigned)message,0,28);
    volatile native_message *out=message;
    unsigned initial_flags=Q(queue)->flags;
    if((int)initial_flags<0){
        out->window=window;out->message=0x140;out->wp=0;out->lp=0;
        Q(queue)->flags&=0x7fffffffu;return 1;
    }
    if(initial_flags&0x10000000u){
        unsigned node=Q(queue)->notify_head;
        if(node){
            Q(queue)->notify_head=WORD(node+28u);
            native_runtime_memcpy((unsigned)message,node,28);
            native_gui_block_free((unsigned)native_gui_notify_heap_bytes,node);return 1;
        }
        Q(queue)->flags&=0xefffffffu;
    }
    if(Q(queue)->flags&0x40000000u){
        int read=Q(queue)->read_index;
        if(read!=Q(queue)->write_index){
            native_runtime_memcpy((unsigned)message,Q(queue)->ring+(unsigned)read*28u,28);
            native_gui_internal_RedirectCapturedMessage(message);
            int next=(int)((unsigned)Q(queue)->read_index+1u);Q(queue)->read_index=next;
            if(next>=Q(queue)->capacity)Q(queue)->read_index=0;
            return 1;
        }
        Q(queue)->flags&=0xbfffffffu;
    }
    if(Q(queue)->flags&0x02000000u){
        if(!native_gui_poll_paint_active){
            int right=(int)((unsigned)native_gui_screen_width-1u),bottom=(int)((unsigned)native_gui_screen_height-1u);
            if(!append_roots(native_gui_paint_roots_a,right,bottom))append_roots(native_gui_paint_roots_b,right,bottom);
            native_gui_poll_paint_active=1;native_gui_poll_paint_index=(native_u8)(native_gui_poll_paint_index-1);
        }
        out->message=0xb1;out->wp=0;out->lp=0;
        while((signed char)native_gui_poll_paint_index>=0){
            native_addr32 found=native_gui_internal_FindPaintWindow(native_gui_poll_paint_stack[(signed char)native_gui_poll_paint_index]);
            if(found){out->window=found;return 1;}
            native_gui_poll_paint_index=(native_u8)(native_gui_poll_paint_index-1);
        }
        native_gui_poll_paint_active=0;native_gui_poll_paint_index=0;
        Q(queue)->flags&=0xfdffffffu;
        native_gui_MemToScreen(0,0,(int)((unsigned)native_gui_screen_width-1u),(int)((unsigned)native_gui_screen_height-1u));
    }
    if(Q(queue)->flags&0x20000000u){
        out->window=0;out->message=0x144;out->wp=0;out->lp=0;
        Q(queue)->flags&=0xdfffffffu;return 1;
    }
    unsigned timer_flags=Q(queue)->flags;
    if(timer_flags&0xffffu){
        unsigned index=0;
        if(!(timer_flags&1u))for(index=1;index<16;++index)if(Q(queue)->flags&(1u<<index))break;
        if(index!=16){
            out->window=Q(queue)->timer_windows[index];out->message=0x144;
            out->wp=Q(queue)->timer_ids[index];out->lp=0;
            Q(queue)->flags&=((volatile const unsigned*)timer_masks)[index];return 1;
        }
        Q(queue)->flags&=0xffff0000u;
    }
    Q(queue)->wait_proc((struct T_MSG_MsgQueue*)queue,1);
    return 0;
}
