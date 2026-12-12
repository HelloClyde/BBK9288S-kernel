/* SPDX-License-Identifier: Apache-2.0 - window (not client) origin transform. */
#include "paint_abi.h"
#include "gui_menu_records.h"
FN(native_gui_WindowToScreen)
void native_gui_WindowToScreen(int handle,int *x,int *y)
{
    unsigned window=(unsigned)handle;
    if(!window||*(volatile short*)window!=1)return;
    do{
        volatile int *px=x,*py=y;
        *px=add32(*px,(int)MWORD(window,4));
        *py=add32(*py,(int)MWORD(window,8));
        window=MWORD(window,188);
    }while(window);
}
