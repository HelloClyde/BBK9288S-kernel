/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_MAPPING_H
#define NATIVE_GUI_MAPPING_H
#if !defined(GUI_MAPPING_USE_SDK_POINT) && !defined(_GUICOMMON_H)
typedef struct T_GUI_Point {int x,y;} T_GUI_Point;
#endif
_Static_assert(sizeof(T_GUI_Point)==8 && __builtin_offsetof(T_GUI_Point,x)==0 && __builtin_offsetof(T_GUI_Point,y)==4,"SDK point two32-bit values");
void native_gui_SetViewportExt(int,T_GUI_Point*);
void native_gui_SetViewportOrg(int,T_GUI_Point*);
void native_gui_SetWindowExt(int,T_GUI_Point*);
void native_gui_SetWindowOrg(int,T_GUI_Point*);
#endif
