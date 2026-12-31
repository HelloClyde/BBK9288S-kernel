/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_message_calls.h"
#include "native_gui_control_messages.h"
#include "native_gui_window_style.h"
#include "native_window_fields.h"
#include "native_gui_dialog.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define W(a) ((volatile native_gui_window_fields*)(a))
#define C(a) ((volatile native_gui_control_fields*)(a))
#define WORD(a) (*(volatile unsigned*)(a))
#define HALF(a) (*(volatile native_u16*)(a))
#include "native_gui_metric_palette.h"

FN(native_gui_IsMainWindow)
unsigned native_gui_IsMainWindow(int window){return HALF(window)==DESKTOP_WINDOW_TAG && HALF(GUI_WINDOW_ADDR(window,kind))==DESKTOP_MAIN_KIND;}
FN(native_gui_GetWindowAdditionalData)
native_addr32 native_gui_GetWindowAdditionalData(native_addr32 window)
{
    if(!window || W(window)->tag!=DESKTOP_WINDOW_TAG)return 0;
    return WORD(GUI_WINDOW_ADDR(window,additional_data));
}
FN(native_gui_GetWindowElementColor)
unsigned native_gui_GetWindowElementColor(unsigned index)
{
    if(index>=GUI_ELEMENT_PIXEL_COUNT)return 0;
    return native_gui_element_colors[index];
}
FN(native_gui_EnableWindow)
unsigned native_gui_EnableWindow(int window,int enable)
{
    unsigned old;
    if(native_gui_IsMainWindow(window))old=(unsigned)native_gui_SendMessage(0,BBK_MSG_ENABLEMAINWIN,window,enable);
    else old=((W(window)->style>>26)^1)&1;
    native_gui_SendNotifyMessage(window,BBK_MSG_ENABLE,enable,0);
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
        if((W(node)->style&(BBK_WS_VISIBLE | BBK_WS_DISABLED | BBK_WS_TABSTOP))==(BBK_WS_VISIBLE | BBK_WS_TABSTOP))return node;
        node=previous?C(node)->previous_sibling:W(node)->next_sibling;
    }
    node=previous?last:first;
    while(node){
        if((W(node)->style&(BBK_WS_VISIBLE | BBK_WS_DISABLED | BBK_WS_TABSTOP))==(BBK_WS_VISIBLE | BBK_WS_TABSTOP))return node;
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
    WORD(WORD(data+offsetof(native_gui_dialog_template,additional_data)))=result;
    native_gui_PostQuitMessage(dialog);
    return 1;
}
