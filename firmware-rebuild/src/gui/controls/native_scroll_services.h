/* SPDX-License-Identifier: Apache-2.0 - original window scrollbar API contracts. */
#ifndef NATIVE_SCROLL_SERVICES_H
#define NATIVE_SCROLL_SERVICES_H
#include "native_subsystems.h"
#include "native_gui_rectangles.h"
#include "native_gui_scroll_info.h"
#include "native_scrollbar_state.h"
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
