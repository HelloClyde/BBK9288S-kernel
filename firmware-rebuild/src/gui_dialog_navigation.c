/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_focus.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define W(a) ((volatile native_gui_window_fields*)(a))
#define C(a) ((volatile native_gui_control_fields*)(a))
static unsigned available(native_addr32 window){return (W(window)->style&0x0c000000)==0x08000000;}
FN(native_gui_GetDlgCtrlID)
unsigned native_gui_GetDlgCtrlID(native_addr32 window){return window?W(window)->id:~0u;}
FN(native_gui_GetDlgDefPushButton)
native_addr32 native_gui_GetDlgDefPushButton(native_addr32 window)
{
    native_addr32 child=W(window)->first_child;
    while(child){
        if((unsigned)native_gui_SendMessage(child,0x122,0,0)&0x100)return child;
        child=W(child)->next_sibling;
    }
    return 0;
}
FN(native_gui_GetNextDlgGroupItem)
native_addr32 native_gui_GetNextDlgGroupItem(native_addr32 dialog,native_addr32 current,unsigned previous)
{
    native_addr32 anchor=current;
    if(!anchor){
        anchor=W(dialog)->first_child;
        if(previous)while(W(anchor)->next_sibling)anchor=W(anchor)->next_sibling;
    }
    native_addr32 node;
    if(previous){
        node=anchor;
        if(W(anchor)->style&0x20000){
            node=W(anchor)->next_sibling;
            if(node && W(node)->next_sibling && !(W(node)->style&0x20000)){
                do{node=W(node)->next_sibling;}
                while(node && W(node)->next_sibling && !(W(node)->style&0x20000));
            }
        }
        if((W(node)->style&0x20000) || node==anchor)node=C(node)->previous_sibling;
        while(node){if(available(node))return node;node=C(node)->previous_sibling;}
    }else{
        node=W(anchor)->next_sibling;
        while(node && !(W(node)->style&0x20000)){
            if(available(node))return node;
            node=W(node)->next_sibling;
        }
        node=C(anchor)->previous_sibling;
        while(node && !(W(node)->style&0x20000))node=C(node)->previous_sibling;
        if(!node)return current;
        if(available(node))return node;
        node=W(node)->next_sibling;
        while(node){
            if(W(node)->style&0x20000)return current;
            if(available(node))return node;
            node=W(node)->next_sibling;
        }
    }
    return current;
}
