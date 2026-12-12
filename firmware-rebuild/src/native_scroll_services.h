/* SPDX-License-Identifier: Apache-2.0 - original window scrollbar API contracts. */
#ifndef NATIVE_SCROLL_SERVICES_H
#define NATIVE_SCROLL_SERVICES_H
#include "native_subsystems.h"
#include "native_gui_rectangles.h"
#include "native_gui_scroll_info.h"
typedef struct native_scrollbar_state {
    int minimum,maximum,position,page,thumb_position,thumb_length;
    unsigned char flags,padding[3];
} native_scrollbar_state;
_Static_assert(sizeof(native_scrollbar_state)==28 && offsetof(native_scrollbar_state,flags)==24,"original scrollbar state");
volatile native_scrollbar_state *native_gui_scroll_select(int,int);
void native_gui_ScrollWindow(int,int,int);
unsigned native_gui_EnableScrollBar(int,int,unsigned);
unsigned native_gui_GetScrollPos(int,int,int*);
unsigned native_gui_GetScrollRange(int,int,int*,int*);
unsigned native_gui_SetScrollPos(int,int,int);
unsigned native_gui_SetScrollRange(int,int,int,int);
unsigned native_gui_SetScrollInfo(int,int,const T_GUI_ScrollInfo*,unsigned);
unsigned native_gui_GetScrollInfo(int,int,T_GUI_ScrollInfo*);
unsigned native_gui_ShowScrollBar(int,int,unsigned);
#endif
