/* SPDX-License-Identifier: Apache-2.0
 * Native shared control creation and destruction, including failure order. */
#include "native_gui_control.h"
#include "native_recovered_calls.h"
#include "native_gui_regions.h"
#include "native_gui_dc.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define W(a) ((volatile native_gui_window_fields*)(a))
#define C(a) ((volatile native_gui_control_fields*)(a))
#define CLASS(a) ((volatile native_gui_control_class_prefix*)(a))
#define WORD(a) (*(volatile native_u32*)(a))
#define HALF(a) (*(volatile native_u16*)(a))
#define BYTE(a) (*(volatile native_u8*)(a))
extern native_addr32 native_runtime_calloc(unsigned,unsigned),native_runtime_malloc(unsigned);
extern void native_runtime_free(native_addr32);
extern unsigned native_runtime_strlen(native_addr32);
extern native_addr32 native_runtime_strcpy(native_addr32,native_addr32),native_gui_caption_alloc(int);
extern void native_gui_caption_free(native_addr32);
extern unsigned native_gui_update_client_state(native_addr32);
extern unsigned native_gui_input_transition(unsigned,unsigned,unsigned,unsigned,unsigned);
extern const native_u8 native_gui_empty_caption[];

FN(native_gui_IsControl)
unsigned native_gui_IsControl(native_addr32 window)
{
    return HALF(window)==1 && HALF(window+2)==0x12;
}
FN(native_gui_GetParent)
native_addr32 native_gui_GetParent(native_addr32 window)
{
    if(!window)return 0;
    if(W(window)->tag!=1)return ~0u;
    return W(window)->parent;
}
FN(native_gui_IsWindowVisible)
unsigned native_gui_IsWindowVisible(native_addr32 window)
{
    native_addr32 main=native_gui_internal_CheckedMainWindow(window);
    if(main)return WORD(main+36)&0x08000000;
    if(!native_gui_IsControl(window))return 0;
    if(!native_gui_IsWindowVisible(native_gui_GetParent(window)))return 0;
    return W(window)->style&0x08000000;
}
FN(native_gui_UpdateWindow)
void native_gui_UpdateWindow(native_addr32 window,unsigned erase)
{
    if(erase)native_gui_SendMessage(window,0x22,0,0);
    native_gui_SendMessage(window,0xb2,0,0);
    native_gui_InvalidateRect(window,0,erase!=0);
}
FN(native_gui_CreateWindowEx)
native_addr32 native_gui_CreateWindowEx(native_addr32 class_name,native_addr32 caption,
    unsigned style,unsigned exstyle,unsigned id,int x,int y,int width,int height,
    native_addr32 parent,unsigned additional_data)
{
    native_addr32 owner=native_gui_internal_MainWindow(parent);
    if(!owner)return ~0u;
    native_addr32 cls=(unsigned)native_gui_SendMessage(0,0x16b,0,class_name);
    if(!cls)return ~0u;
    native_addr32 window=native_runtime_calloc(220,1);
    if(!window)return ~0u;
    W(window)->tag=1;W(window)->kind=0x12;
    W(window)->outer[0]=(unsigned)x;W(window)->outer[1]=(unsigned)y;
    W(window)->outer[2]=(unsigned)x+(unsigned)width-1;
    W(window)->outer[3]=(unsigned)y+(unsigned)height-1;
    unsigned rectangle[4];
    for(unsigned i=0;i<4;++i)W(window)->client[i]=W(window)->outer[i];
    for(unsigned i=0;i<4;++i)rectangle[i]=W(window)->outer[i];
    if(caption){
        int length=(int)native_runtime_strlen(caption);
        native_addr32 text=native_gui_caption_alloc(length);
        W(window)->caption=text;
        if(length>0)native_runtime_strcpy(text,caption);
    }else W(window)->caption=(native_addr32)native_gui_empty_caption;
    W(window)->style=style|0x40000000;W(window)->exstyle=exstyle;
    W(window)->background=CLASS(cls)->background;
    WORD(window+48)=0;WORD(window+52)=0;WORD(window+56)=0;
    W(window)->id=id;WORD(window+104)=0;WORD(window+108)=additional_data;WORD(window+112)=0;
    W(window)->callback=CLASS(cls)->callback;
    if(W(window)->style&0x80000){
        WORD(window+128)=0;WORD(window+132)=100;WORD(window+136)=0;
        WORD(window+140)=0;WORD(window+144)=0;WORD(window+148)=10;BYTE(window+152)=0;
    }else BYTE(window+152)=3;
    if(W(window)->style&0x40000){
        WORD(window+156)=0;WORD(window+160)=100;WORD(window+164)=0;
        WORD(window+168)=0;WORD(window+172)=0;WORD(window+176)=10;BYTE(window+180)=0;
    }else BYTE(window+180)=3;
    W(window)->first_child=0;WORD(window+196)=0;WORD(window+200)=0;
    W(window)->owner_or_host=owner;W(window)->parent=parent;
    W(window)->next_sibling=0;WORD(window+204)=0;C(window)->window_class=cls;
    if(exstyle&0x40000000){
        WORD(window+96)=native_runtime_malloc(32);
        if(!WORD(window+96))goto fail;
        WORD(window+100)=native_runtime_malloc(8);
        if(!WORD(window+100))goto fail;
    }else WORD(window+96)=WORD(owner+96);
    W(window)->private_dc=(CLASS(cls)->class_flags&32)?(native_addr32)native_gui_CreatePrivateClientDC(window):0;
    if((unsigned)native_gui_SendMessage(window,0x61,0,window))goto fail;
    native_gui_SendMessage(0,0x169,parent,window);
    if((unsigned)native_gui_SendMessage(window,0x60,parent,additional_data)){
        native_gui_SendMessage(0,0x16a,parent,window);goto fail;
    }
    native_gui_SendMessage(window,0x25,(unsigned)rectangle,window+4);
    native_gui_SendMessage(window,0x22,window+4,0);
    native_gui_update_client_state(window);
    if((W(parent)->style&0x08000000) && (W(window)->style&0x08000000))native_gui_UpdateWindow(window,1);
    native_gui_input_transition(0,0x165,0,0,0);
    return window;
fail:
    if(WORD(window+96))native_runtime_free(WORD(window+96));
    if(WORD(window+100))native_runtime_free(WORD(window+100));
    if(W(window)->private_dc)native_gui_DeletePrivateDC((volatile native_gui_device_context *)W(window)->private_dc);
    native_runtime_free(window);
    return ~0u;
}
FN(native_gui_DestroyControl)
unsigned native_gui_DestroyControl(native_addr32 window)
{
    if(!native_gui_IsControl(window))return 0;
    if((unsigned)native_gui_SendMessage(window,0x64,0,0))return 0;
    native_addr32 parent=W(window)->parent;
    if(WORD(parent+196)==window)WORD(parent+196)=0;
    if(WORD(parent+200)==window)WORD(parent+200)=0;
    if(WORD(parent+204)==window)WORD(parent+204)=0;
    if((unsigned)native_gui_SendMessage(0,0x16a,parent,window))return 0;
    native_gui_input_transition(0,0x165,0,0,0);
    W(window)->style&=0xf7ffffff;
    if(native_gui_IsWindowVisible(parent))native_gui_InvalidateRect(parent,(const volatile struct native_gui_rectangle*)(window+4),1);
    if(W(window)->private_dc)native_gui_DeletePrivateDC((volatile native_gui_device_context *)W(window)->private_dc);
    native_gui_ThrowAwayMessages(window);
    if(W(window)->exstyle&0x40000000){
        native_gui_EmptyClipRgn((native_gui_clip_region *)WORD(window+96));
        native_runtime_free(WORD(window+96));native_runtime_free(WORD(window+100));
    }
    native_gui_EmptyClipRgn((native_gui_clip_region *)(window+64));
    if(W(window)->caption)native_gui_caption_free(W(window)->caption);
    native_runtime_free(window);
    return 1;
}
