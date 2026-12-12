/* SPDX-License-Identifier: Apache-2.0 - exact class producer/consumer ABI. */
#include "native_listbox.h"
struct native_gui_class_info {
    unsigned name,mask,style,background;
    native_proc4 callback;
    unsigned additional_data;
};
_Static_assert(sizeof(struct native_gui_class_info)==24 && offsetof(struct native_gui_class_info,callback)==16,"class registration descriptor");
LB_FN(native_gui_listbox_register)
int native_gui_listbox_register(void)
{
    /* Factory leaves additional_data at old stack+20. Explicit zero is the
     * same documented deterministic candidate as button/static registration;
     * only original-tail0 is strict, nonzero old tails are separate evidence. */
    struct native_gui_class_info info;native_runtime_memset((unsigned)&info,0,sizeof(info));info.name=0x2099808;
    info.background=native_gui_GetSysPixelIndex(15);info.callback=native_gui_listbox_proc;
    return native_gui_class_register(&info)==0;
}
LB_FN(native_gui_listbox_unregister)
int native_gui_listbox_unregister(void){return (int)native_gui_UnregisterWindowClass(0x2099808);}
