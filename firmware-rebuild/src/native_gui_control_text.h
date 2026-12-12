/* SPDX-License-Identifier: Apache-2.0 - SDK extent and text service types. */
#ifndef NATIVE_GUI_CONTROL_TEXT_H
#define NATIVE_GUI_CONTROL_TEXT_H
#include "native_gui_extent.h"
_Static_assert(sizeof(T_GUI_Extent)==8,"SDK extent8");
void native_gui_GetTextExtent(int,const signed char*,int,T_GUI_Extent*);
void native_gui_DisabledTextOut(int,int,int,const signed char*);
#endif
