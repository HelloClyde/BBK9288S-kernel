/* SPDX-License-Identifier: Apache-2.0
 * Original four mapping-point setters. Both input coordinates are read before
 * either DC store, including when the Point aliases either destination field.
 * A null DC returns before touching the Point; nonnull DC and Point must name
 * valid objects. Coordinate values are full32-bit words, including negative.
 */
#include "native_gui_mapping.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
FN(native_gui_SetViewportExt)
void native_gui_SetViewportExt(int handle,T_GUI_Point *point)
{
    if(!handle)return;
    const volatile T_GUI_Point *input=point;
    int x=input->x,y=input->y;
    volatile int *destination=(volatile int*)((unsigned)handle+124u);
    destination[0]=x;destination[1]=y;
}
FN(native_gui_SetViewportOrg)
void native_gui_SetViewportOrg(int handle,T_GUI_Point *point)
{
    if(!handle)return;
    const volatile T_GUI_Point *input=point;
    int x=input->x,y=input->y;
    volatile int *destination=(volatile int*)((unsigned)handle+116u);
    destination[0]=x;destination[1]=y;
}
FN(native_gui_SetWindowExt)
void native_gui_SetWindowExt(int handle,T_GUI_Point *point)
{
    if(!handle)return;
    const volatile T_GUI_Point *input=point;
    int x=input->x,y=input->y;
    volatile int *destination=(volatile int*)((unsigned)handle+140u);
    destination[0]=x;destination[1]=y;
}
FN(native_gui_SetWindowOrg)
void native_gui_SetWindowOrg(int handle,T_GUI_Point *point)
{
    if(!handle)return;
    const volatile T_GUI_Point *input=point;
    int x=input->x,y=input->y;
    volatile int *destination=(volatile int*)((unsigned)handle+132u);
    destination[0]=x;destination[1]=y;
}
