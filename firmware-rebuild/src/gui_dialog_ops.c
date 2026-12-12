/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_dialog.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define W(a) ((volatile native_gui_window_fields*)(a))
#define C(a) ((volatile native_gui_control_fields*)(a))
#define WORD(a) (*(volatile unsigned*)(a))
#define HALF(a) (*(volatile native_u16*)(a))
extern volatile unsigned native_gui_element_colors[];
extern int native_gui_SendNotifyMessage(int,int,unsigned,unsigned);
extern unsigned native_gui_DestroyControl(native_addr32);

FN(native_gui_IsMainWindow)
unsigned native_gui_IsMainWindow(native_addr32 window){return HALF(window)==1 && HALF(window+2)==0x11;}
FN(native_gui_GetWindowAdditionalData)
native_addr32 native_gui_GetWindowAdditionalData(native_addr32 window)
{
    if(!window || W(window)->tag!=1)return 0;
    return WORD(window+108);
}
FN(native_gui_GetWindowElementColor)
unsigned native_gui_GetWindowElementColor(unsigned index)
{
    if(index>36)return 0;
    return native_gui_element_colors[index];
}
FN(native_gui_EnableWindow)
unsigned native_gui_EnableWindow(native_addr32 window,unsigned enable)
{
    unsigned old;
    if(native_gui_IsMainWindow(window))old=(unsigned)native_gui_SendMessage(0,0x100,window,enable);
    else old=((W(window)->style>>26)^1)&1;
    native_gui_SendNotifyMessage(window,0x135,enable,0);
    return old;
}
FN(native_gui_GetNextDlgTabItem)
native_addr32 native_gui_GetNextDlgTabItem(native_addr32 dialog,native_addr32 current,unsigned previous)
{
    native_addr32 first=W(dialog)->first_child;
    if(!first)return current;
    native_addr32 last=first;
    while(W(last)->next_sibling)last=W(last)->next_sibling;
    native_addr32 node=current?(previous?C(current)->previous_sibling:W(current)->next_sibling):(previous?last:first);
    while(node){
        if((W(node)->style&0x0c010000)==0x08010000)return node;
        node=previous?C(node)->previous_sibling:W(node)->next_sibling;
    }
    node=previous?last:first;
    while(node){
        if((W(node)->style&0x0c010000)==0x08010000)return node;
        node=previous?C(node)->previous_sibling:W(node)->next_sibling;
    }
    return current;
}
FN(native_gui_DestroyAllControls)
void native_gui_DestroyAllControls(native_addr32 dialog)
{
    native_addr32 child=W(dialog)->first_child;
    while(child){
        native_addr32 next=W(child)->next_sibling;
        native_gui_DestroyControl(child);
        child=next;
    }
}
FN(native_gui_EndDialog)
unsigned native_gui_EndDialog(native_addr32 dialog,unsigned result)
{
    native_addr32 data=native_gui_GetWindowAdditionalData(dialog);
    if(!data)return 0;
    WORD(WORD(data+44))=result;
    native_gui_PostQuitMessage(dialog);
    return 1;
}
