/* SPDX-License-Identifier: Apache-2.0
 * Native priority order: quit, notification, posted, paint, timer, wait. */
#include "native_gui_queue.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define Q(a) ((volatile native_gui_queue_fields*)(a))
#define W(a) ((volatile native_gui_window_fields*)(a))
#define WORD(a) (*(volatile native_u32*)(a))
extern volatile native_addr32 native_gui_paint_stack[];
extern volatile native_addr32 native_gui_paint_roots_a,native_gui_paint_roots_b;
extern volatile native_u8 native_gui_paint_active,native_gui_paint_index;
extern volatile int native_gui_screen_width,native_gui_screen_height;
extern volatile native_u8 native_gui_notify_heap_bytes[];
extern void native_gui_block_free(native_addr32,native_addr32);
#include "native_recovered_calls.h"

static void clear_message(volatile native_u8 *p){for(unsigned i=0;i<28;++i)p[i]=0;}
static void copy_message(volatile native_u8 *out,volatile native_u8 *in){for(unsigned i=0;i<28;++i)out[i]=in[i];}
/* The pinned backend folds ~(1u<<index) into a variable RL, which fails for
 * counts >8 on the current C33 target. A volatile const lookup keeps this
 * 16-slot bitmap operation a word load/AND. Slot 9 exposed the difference. */
static const unsigned timer_clear_masks[16]={
    0xfffffffe,0xfffffffd,0xfffffffb,0xfffffff7,
    0xffffffef,0xffffffdf,0xffffffbf,0xffffff7f,
    0xfffffeff,0xfffffdff,0xfffffbff,0xfffff7ff,
    0xffffefff,0xffffdfff,0xffffbfff,0xffff7fff
};
FN(native_gui_internal_FindPaintWindow)
native_addr32 native_gui_internal_FindPaintWindow(native_addr32 window)
{
    if(W(window)->invalid_region_head)return window;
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
        native_addr32 window=WORD(node);
        int index=(signed char)native_gui_paint_index;
        native_gui_paint_stack[index]=window;
        native_gui_paint_index=(native_u8)(native_gui_paint_index+1);
        if((W(window)->style&0x08000000) && (int)W(window)->outer[0]<=0 &&
            (int)W(window)->outer[1]<=0 && (int)W(window)->outer[2]>=right &&
            (int)W(window)->outer[3]>=bottom)return 1;
        node=WORD(node+4);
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
            out->window=window;out->message=0x140;out->wp=0;out->lp=0;
            Q(queue)->flags&=0x7fffffff;
            return 0;
        }
        if(initial_flags&0x10000000){
            native_addr32 node=Q(queue)->notify_head;
            if(node){
                Q(queue)->notify_head=WORD(node+28);
                copy_message((volatile native_u8*)out,(volatile native_u8*)node);
                native_gui_block_free((native_addr32)native_gui_notify_heap_bytes,node);
                return 1;
            }
            Q(queue)->flags&=0xefffffff;
        }
        if(Q(queue)->flags&0x40000000){
            int read=Q(queue)->read_index;
            if(read!=Q(queue)->write_index){
                native_addr32 slot=Q(queue)->ring+(unsigned)read*28;
                copy_message((volatile native_u8*)out,(volatile native_u8*)slot);
                int next=(int)((unsigned)Q(queue)->read_index+1);
                Q(queue)->read_index=next;
                if(next>=Q(queue)->capacity)Q(queue)->read_index=0;
                return 1;
            }
            Q(queue)->flags&=0xbfffffff;
        }
        if(Q(queue)->flags&0x02000000){
            if(!native_gui_paint_active){
                int right=(int)((unsigned)native_gui_screen_width-1);
                int bottom=(int)((unsigned)native_gui_screen_height-1);
                if(!append_paint_list(native_gui_paint_roots_a,right,bottom))
                    append_paint_list(native_gui_paint_roots_b,right,bottom);
                native_gui_paint_active=1;
                native_gui_paint_index=(native_u8)(native_gui_paint_index-1);
            }
            out->message=0xb1;out->wp=0;out->lp=0;
            while((signed char)native_gui_paint_index>=0){
                int index=(signed char)native_gui_paint_index;
                native_addr32 found=native_gui_internal_FindPaintWindow(native_gui_paint_stack[index]);
                if(found){out->window=found;return 1;}
                native_gui_paint_index=(native_u8)(native_gui_paint_index-1);
            }
            native_gui_paint_active=0;native_gui_paint_index=0;
            Q(queue)->flags&=0xfdffffff;
            native_gui_MemToScreen(0,0,(int)((unsigned)native_gui_screen_width-1),(int)((unsigned)native_gui_screen_height-1));
        }
        if(Q(queue)->flags&0x20000000){
            out->window=0;out->message=0x144;out->wp=0;out->lp=0;
            Q(queue)->flags&=0xdfffffff;return 1;
        }
        unsigned timer_flags=Q(queue)->flags;
        if(timer_flags&0xffff){
            unsigned index=0;
            if(!(timer_flags&1))for(index=1;index<16;++index)if(Q(queue)->flags&(1u<<index))break;
            if(index!=16){
                out->window=Q(queue)->timer_windows[index];out->message=0x144;
                out->wp=Q(queue)->timer_ids[index];out->lp=0;
                Q(queue)->flags&=((volatile const unsigned*)timer_clear_masks)[index];return 1;
            }
            Q(queue)->flags&=0x70000;
        }
        Q(queue)->wait_proc((struct T_MSG_MsgQueue*)queue,1);
    }
}
