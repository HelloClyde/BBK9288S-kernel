/* SPDX-License-Identifier: Apache-2.0 - exact class producer/consumer ABI. */
#include "native_builtin_control_classes.h"
#include "native_rom_tail_views.h"
#include "native_listbox.h"
#include "native_gui_class_records.h"
LB_FN(native_gui_listbox_register)
int native_gui_listbox_register(void)
{
    /* Factory leaves additional_data at old stack+20. Explicit zero is the
     * same documented deterministic candidate as button/static registration;
     * only original-tail0 is strict, nonzero old tails are separate evidence. */
    struct native_gui_class_info info;native_runtime_memset((unsigned)&info,0,sizeof(info));info.name=BBK_ROM_EDIT(listbox_class);
    info.background=native_gui_GetSysPixelIndex(15);info.callback=native_gui_listbox_proc;
    return native_gui_class_register(&info)==0;
}
LB_FN(native_gui_listbox_unregister)
int native_gui_listbox_unregister(void){return (int)native_gui_UnregisterWindowClass((const signed char *)BBK_ROM_EDIT(listbox_class));}
