/* SPDX-License-Identifier: Apache-2.0 - window (not client) origin transform. */
#include "native_window_fields.h"
#include "paint_abi.h"
#include "gui_menu_records.h"
FN(native_gui_WindowToScreen)
void native_gui_WindowToScreen(int handle,int *x,int *y)
{
    unsigned window=(unsigned)handle;
    if(!window||*(volatile short*)window!=1)return;
    do{
        volatile int *px=x,*py=y;
        *px=add32(*px,(int)MWORD(window,offsetof(struct NativeWindowFields,outer.left)));
        *py=add32(*py,(int)MWORD(window,offsetof(struct NativeWindowFields,outer.top)));
        window=MWORD(window,offsetof(struct NativeWindowFields,parent));
    }while(window);
}
