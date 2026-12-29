/* SPDX-License-Identifier: Apache-2.0
 * Native shared control creation and destruction, including failure order. */
#include "native_gui_rom_views.h"
#include "native_gui_window_calls.h"
#include "native_gui_control_messages.h"
#include "native_gui_window_style.h"
#include "native_window_fields.h"
#include "native_gui_control.h"
#include "native_recovered_calls.h"
#include "native_gui_regions.h"
#include "native_gui_dc.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define W(a) ((volatile native_gui_window_fields*)(a))
#define C(a) ((volatile native_gui_control_fields*)(a))
#define CLASS(a) ((volatile native_gui_class_record*)(a))
#define WORD(a) (*(volatile native_u32*)(a))
#define HALF(a) (*(volatile native_u16*)(a))
#define BYTE(a) (*(volatile native_u8*)(a))
extern native_addr32 native_runtime_calloc(unsigned,unsigned),native_runtime_malloc(unsigned);
extern void native_runtime_free(native_addr32);
#include "native_runtime_bytes.h"
extern native_addr32 native_gui_caption_alloc(int);
extern unsigned native_gui_update_client_state(native_addr32);
extern unsigned native_gui_input_transition(unsigned,unsigned,unsigned,unsigned,unsigned);

FN(native_gui_IsControl)
unsigned native_gui_IsControl(int window)
{
    return HALF(window)==DESKTOP_WINDOW_TAG && HALF(GUI_WINDOW_ADDR(window,kind))==DESKTOP_CONTROL_KIND;
}
FN(native_gui_GetParent)
int native_gui_GetParent(int window)
{
    if(!window)return 0;
    if(W(window)->tag!=DESKTOP_WINDOW_TAG)return -1;
    return (int)W(window)->parent;
}
FN(native_gui_IsWindowVisible)
unsigned native_gui_IsWindowVisible(int window)
{
    native_addr32 main=native_gui_internal_CheckedMainWindow(window);
    if(main)return WORD(GUI_WINDOW_ADDR(main,style))&BBK_WS_VISIBLE;
    if(!native_gui_IsControl(window))return 0;
    if(!native_gui_IsWindowVisible(native_gui_GetParent(window)))return 0;
    return W(window)->style&BBK_WS_VISIBLE;
}
FN(native_gui_UpdateWindow)
void native_gui_UpdateWindow(int window,unsigned erase)
{
    if(erase)native_gui_SendMessage(window,BBK_MSG_CHANGESIZE,0,0);
    native_gui_SendMessage(window,BBK_MSG_NCPAINT,0,0);
    native_gui_InvalidateRect(window,0,erase!=0);
}
FN(native_gui_CreateWindowEx)
native_addr32 native_gui_CreateWindowEx(native_addr32 class_name,native_addr32 caption,
    unsigned style,unsigned exstyle,unsigned id,int x,int y,int width,int height,
    native_addr32 parent,unsigned additional_data)
{
    native_addr32 owner=native_gui_internal_MainWindow(parent);
    if(!owner)return ~0u;
    native_addr32 cls=(unsigned)native_gui_SendMessage(0,BBK_MSG_GETCTRLCLASSINFO,0,class_name);
    if(!cls)return ~0u;
    native_addr32 window=native_runtime_calloc(sizeof(native_gui_control_fields),1);
    if(!window)return ~0u;
    W(window)->tag=DESKTOP_WINDOW_TAG;W(window)->kind=DESKTOP_CONTROL_KIND;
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
    }else W(window)->caption=(native_addr32)GUI_EMPTY_CAPTION;
    W(window)->style=style|BBK_WS_CHILD;W(window)->exstyle=exstyle;
    W(window)->background=CLASS(cls)->background;
    WORD(GUI_WINDOW_ADDR(window,menu))=0;WORD(GUI_WINDOW_ADDR(window,icon))=0;WORD(GUI_WINDOW_ADDR(window,system_menu))=0;
    W(window)->id=id;WORD(GUI_WINDOW_ADDR(window,auxiliary.caret))=0;WORD(GUI_WINDOW_ADDR(window,additional_data))=additional_data;WORD(GUI_WINDOW_ADDR(window,control_state))=0;
    W(window)->callback=CLASS(cls)->callback;
    if(W(window)->style&BBK_WS_VSCROLL){
        WORD(GUI_WINDOW_ADDR(window,vertical.minimum))=0;
        WORD(GUI_WINDOW_ADDR(window,vertical.maximum))=100;
        WORD(GUI_WINDOW_ADDR(window,vertical.position))=0;
        WORD(GUI_WINDOW_ADDR(window,vertical.page))=0;
        WORD(GUI_WINDOW_ADDR(window,vertical.thumb_position))=0;
        WORD(GUI_WINDOW_ADDR(window,vertical.thumb_length))=10;
        BYTE(GUI_WINDOW_ADDR(window,vertical.flags))=0;
    }else BYTE(GUI_WINDOW_ADDR(window,vertical.flags))=3;
    if(W(window)->style&BBK_WS_HSCROLL){
        WORD(GUI_WINDOW_ADDR(window,horizontal.minimum))=0;
        WORD(GUI_WINDOW_ADDR(window,horizontal.maximum))=100;
        WORD(GUI_WINDOW_ADDR(window,horizontal.position))=0;
        WORD(GUI_WINDOW_ADDR(window,horizontal.page))=0;
        WORD(GUI_WINDOW_ADDR(window,horizontal.thumb_position))=0;
        WORD(GUI_WINDOW_ADDR(window,horizontal.thumb_length))=10;
        BYTE(GUI_WINDOW_ADDR(window,horizontal.flags))=0;
    }else BYTE(GUI_WINDOW_ADDR(window,horizontal.flags))=3;
    W(window)->first_child=0;WORD(GUI_WINDOW_ADDR(window,keyboard_focus))=0;WORD(GUI_WINDOW_ADDR(window,hover))=0;
    W(window)->owner_or_host=owner;W(window)->parent=parent;
    W(window)->next_sibling=0;WORD(GUI_WINDOW_ADDR(window,focused_child))=0;C(window)->window_class=cls;
    if(exstyle&BBK_WS_EX_CTRLASMAINWIN){
        WORD(GUI_WINDOW_ADDR(window,visible_clip))=native_runtime_malloc(32);
        if(!WORD(GUI_WINDOW_ADDR(window,visible_clip)))goto fail;
        WORD(GUI_WINDOW_ADDR(window,z_node))=native_runtime_malloc(8);
        if(!WORD(GUI_WINDOW_ADDR(window,z_node)))goto fail;
    }else WORD(GUI_WINDOW_ADDR(window,visible_clip))=WORD(GUI_WINDOW_ADDR(owner,visible_clip));
    W(window)->private_dc=(CLASS(cls)->style&BBK_CS_OWNDC)?(native_addr32)native_gui_CreatePrivateClientDC(window):0;
    if((unsigned)native_gui_SendMessage(window,BBK_MSG_NCCREATE,0,window))goto fail;
    native_gui_SendMessage(0,BBK_MSG_NEWCTRLINSTANCE,parent,window);
    if((unsigned)native_gui_SendMessage(window,BBK_MSG_CREATE,parent,additional_data)){
        native_gui_SendMessage(0,BBK_MSG_REMOVECTRLINSTANCE,parent,window);goto fail;
    }
    native_gui_SendMessage(window,BBK_MSG_SIZECHANGING,(unsigned)rectangle,GUI_WINDOW_ADDR(window,outer.left));
    native_gui_SendMessage(window,BBK_MSG_CHANGESIZE,GUI_WINDOW_ADDR(window,outer.left),0);
    native_gui_update_client_state(window);
    if((W(parent)->style&BBK_WS_VISIBLE) && (W(window)->style&BBK_WS_VISIBLE))native_gui_UpdateWindow(window,1);
    native_gui_input_transition(0,0x165,0,0,0);
    return window;
fail:
    if(WORD(GUI_WINDOW_ADDR(window,visible_clip)))native_runtime_free(WORD(GUI_WINDOW_ADDR(window,visible_clip)));
    if(WORD(GUI_WINDOW_ADDR(window,z_node)))native_runtime_free(WORD(GUI_WINDOW_ADDR(window,z_node)));
    if(W(window)->private_dc)native_gui_DeletePrivateDC((volatile native_gui_device_context *)W(window)->private_dc);
    native_runtime_free(window);
    return ~0u;
}
FN(native_gui_DestroyControl)
unsigned native_gui_DestroyControl(int handle)
{
    native_addr32 window=(native_addr32)handle;
    if(!native_gui_IsControl(window))return 0;
    if((unsigned)native_gui_SendMessage(window,BBK_MSG_DESTROY,0,0))return 0;
    native_addr32 parent=W(window)->parent;
    if(WORD(GUI_WINDOW_ADDR(parent,keyboard_focus))==window)WORD(GUI_WINDOW_ADDR(parent,keyboard_focus))=0;
    if(WORD(GUI_WINDOW_ADDR(parent,hover))==window)WORD(GUI_WINDOW_ADDR(parent,hover))=0;
    if(WORD(GUI_WINDOW_ADDR(parent,focused_child))==window)WORD(GUI_WINDOW_ADDR(parent,focused_child))=0;
    if((unsigned)native_gui_SendMessage(0,BBK_MSG_REMOVECTRLINSTANCE,parent,window))return 0;
    native_gui_input_transition(0,0x165,0,0,0);
    W(window)->style&=(~(unsigned)BBK_WS_VISIBLE);
    if(native_gui_IsWindowVisible(parent))native_gui_InvalidateRect(parent,(const volatile struct native_gui_rectangle*)(GUI_WINDOW_ADDR(window,outer.left)),1);
    if(W(window)->private_dc)native_gui_DeletePrivateDC((volatile native_gui_device_context *)W(window)->private_dc);
    native_gui_ThrowAwayMessages(window);
    if(W(window)->exstyle&BBK_WS_EX_CTRLASMAINWIN){
        native_gui_EmptyClipRgn((native_gui_clip_region *)WORD(GUI_WINDOW_ADDR(window,visible_clip)));
        native_runtime_free(WORD(GUI_WINDOW_ADDR(window,visible_clip)));native_runtime_free(WORD(GUI_WINDOW_ADDR(window,z_node)));
    }
    native_gui_EmptyClipRgn((native_gui_clip_region *)(GUI_WINDOW_ADDR(window,invalid_region)));
    if(W(window)->caption)native_gui_caption_free(W(window)->caption);
    native_runtime_free(window);
    return 1;
}
