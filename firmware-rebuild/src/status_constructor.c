/* SPDX-License-Identifier: Apache-2.0 - complete28+8 ordinary instructions. */
#include "native_status_constructor.h"
STATUS_CTOR_FN(native_status_main_create)
void native_status_main_create(volatile native_gui_main_create *out)
{
    out->style=0x08000000u;
    out->exstyle=8;
    out->caption=0x21e59c0u;
    out->menu=0;
    out->icon=0;
    out->callback=native_status_proc;
    out->left=0;
    unsigned height=STATUS_CTOR_W(0x23806d8u);
    out->top=(int)(height-20u);
    out->right=(int)STATUS_CTOR_W(0x23806d4u);
    out->bottom=(int)height;
    out->background=native_gui_GetSysPixelIndex(15);
    out->additional_data=0;
    out->host=0;
}
STATUS_CTOR_FN(native_status_create)
unsigned native_status_create(void)
{
    native_gui_main_create create;
    native_status_main_create(&create);
    unsigned window=native_gui_CreateMainWindow(&create);
    STATUS_CTOR_W(0x2380668u)=window;
    return window;
}
