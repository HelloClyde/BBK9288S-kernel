/* SPDX-License-Identifier: Apache-2.0
 * Native dispatch and producer paths recovered from the pinned ROM.
 * No validation or locking is added where the original had none. */
#include "native_gui_queue.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define W(a) ((volatile native_gui_window_fields*)(a))
#define Q(a) ((volatile native_gui_queue_fields*)(a))
#define N(a) ((volatile native_gui_notify_fields*)(a))
#define U32(a) (*(volatile native_u32*)(a))
extern int native_gui_desktop_proc(int,int,native_u32,native_u32);
extern volatile native_u8 native_gui_desktop_queue_bytes[],native_gui_notify_heap_bytes[];
extern native_addr32 native_gui_block_alloc(native_addr32);
FN(native_gui_internal_MainWindow)
native_addr32 native_gui_internal_MainWindow(native_addr32 window)
{
    if(!window)return ~0u;
    if(window==~0u || W(window)->tag!=1)return 0;
    if(W(window)->kind==0x11)return window;
    /* owner_or_host at B8; the native helper follows exactly one owner. */
    return W(window)->owner_or_host;
}
FN(native_gui_internal_MessageQueue)
native_addr32 native_gui_internal_MessageQueue(native_addr32 window)
{
    if(!window)return (native_addr32)native_gui_desktop_queue_bytes;
    native_addr32 main=native_gui_internal_MainWindow(window);
    /* Integer-address access preserves the native read at DC for invalid
     * windows; no C null-object dereference is used to express that access. */
    return U32(main+offsetof(native_main_window_prefix,queue));
}
FN(native_gui_SendMessage)
int native_gui_SendMessage(int sdk_window,int sdk_message,native_u32 wp,native_u32 lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    native_addr32 window=(native_addr32)sdk_window; int message=(int)sdk_message;

    if(window==~0u)return window;
    native_proc4 callback=window?W(window)->callback:native_gui_desktop_proc;
    /* Original SendMessage does not check a null callback. Dispatch does. */
    return callback(window,(unsigned)message,wp,lp);
}
FN(native_gui_DispatchMessage)
int native_gui_DispatchMessage(native_message *message){
    volatile native_message *m=message;
    native_addr32 window=m->window;
    if(window==~0u)return window;
    native_proc4 callback=window?W(window)->callback:native_gui_desktop_proc;
    if(!callback)return 0;
    return callback(m->window,(unsigned)m->message,m->wp,m->lp);
}
FN(native_gui_PostMessage)
int native_gui_PostMessage(int sdk_window,int sdk_message,native_u32 wp,native_u32 lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    native_addr32 window=(native_addr32)sdk_window; int message=(int)sdk_message;

    native_addr32 queue=native_gui_internal_MessageQueue(window);
    if(!queue)return -1;
    if((unsigned)message==0xb1){Q(queue)->flags|=0x02000000;return 0;}
    int next=(int)native_runtime_signed_remainder((unsigned)Q(queue)->write_index+1,(unsigned)Q(queue)->capacity);
    if(next==Q(queue)->read_index)return -2;
    native_addr32 slot=Q(queue)->ring+(unsigned)Q(queue)->write_index*28;
    volatile native_message *entry=(volatile native_message*)slot;
    entry->window=window;entry->message=message;entry->wp=wp;entry->lp=lp;
    int index=(int)((unsigned)Q(queue)->write_index+1);
    Q(queue)->write_index=index;
    if(index>=Q(queue)->capacity)Q(queue)->write_index=0;
    Q(queue)->flags|=0x40000000;
    return 0;
}
FN(native_gui_PostQuitMessage)
int native_gui_PostQuitMessage(native_addr32 window)
{
    native_addr32 queue=native_gui_internal_MessageQueue(window);
    if(!queue)return -1;
    Q(queue)->flags|=0x80000000;
    return 0;
}
FN(native_gui_SendNotifyMessage)
int native_gui_SendNotifyMessage(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    native_addr32 window=(native_addr32)sdk_window; unsigned message=(unsigned)sdk_message;

    if(window==~0u)return 0;
    native_addr32 queue=native_gui_internal_MessageQueue(window);
    if(!queue)return ~0u;
    native_addr32 node=native_gui_block_alloc((native_addr32)native_gui_notify_heap_bytes);
    if(!node)return 0; /* The original reports zero on allocation failure. */
    N(node)->window=window;N(node)->message=message;N(node)->wp=wp;N(node)->lp=lp;
    N(node)->next=0;
    if(!Q(queue)->notify_head){Q(queue)->notify_tail=node;Q(queue)->notify_head=node;}
    else {N(Q(queue)->notify_tail)->next=node;Q(queue)->notify_tail=node;}
    Q(queue)->flags|=0x10000000;
    return 0;
}
FN(native_gui_PeekPostMessage)
unsigned native_gui_PeekPostMessage(native_message *output,native_addr32 window,
    unsigned minimum,unsigned maximum,unsigned remove)
{
    native_addr32 queue=native_gui_internal_MessageQueue(window);
    if(!queue)return 0;
    volatile native_u8 *bytes=(volatile native_u8*)output;
    for(unsigned i=0;i<28;++i)bytes[i]=0;
    if(!(Q(queue)->flags&0x40000000))return 0;
    int read=Q(queue)->read_index;
    if(read==Q(queue)->write_index)return 0;
    native_addr32 slot=Q(queue)->ring+(unsigned)read*28;
    if(minimum || maximum){
        int message=(int)U32(slot+4);
        if(message>(int)maximum || message<(int)minimum)return 0;
    }
    volatile native_u8 *source=(volatile native_u8*)slot;
    for(unsigned i=0;i<28;++i)bytes[i]=source[i];
    if(remove==1){
        int next=(int)((unsigned)Q(queue)->read_index+1);
        Q(queue)->read_index=next;
        if(next>=Q(queue)->capacity)Q(queue)->read_index=0;
    }
    return 1;
}
FN(native_gui_HavePendingMessage)
unsigned native_gui_HavePendingMessage(native_addr32 window)
{
    native_addr32 queue=native_gui_internal_MessageQueue(window);
    if(!queue)return 0;
    if((Q(queue)->flags&0x10000000) && Q(queue)->notify_head)return 1;
    if((Q(queue)->flags&0x40000000) && Q(queue)->read_index!=Q(queue)->write_index)return 1;
    return (Q(queue)->flags&0xa200ffff)!=0;
}
FN(native_gui_BroadcastMessage)
int native_gui_BroadcastMessage(int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned message=(unsigned)sdk_message;

    unsigned request[7];request[1]=message;request[2]=wp;request[3]=lp;
    return (unsigned)native_gui_SendMessage(0,0x166,0,(unsigned)request);
}
