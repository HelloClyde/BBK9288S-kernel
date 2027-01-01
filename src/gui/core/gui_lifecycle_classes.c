/* SPDX-License-Identifier: Apache-2.0
 * Original built-in class producers. As in the existing basic/edit classes,
 * additional_data is explicitly zero: the original leaves this consumed word
 * unwritten. Nonzero original caller-stack tails are a recorded correction,
 * never a claimed arbitrary-stack equivalence domain. */
#include "native_builtin_control_classes.h"
#include "native_rom_tail_views.h"
#include "native_gui_core_resources.h"
#include "basic_controls_abi.h"
#define LIFE_CLASS(n) __attribute__((used,noinline,section(".c_" #n)))
unsigned native_gui_GetWindowElementColor(unsigned);
LIFE_CLASS(native_gui_progressbar_register)
int native_gui_progressbar_register(void)
{
    volatile BasicClassInfo info;info.name=BBK_ROM_PROGRESS(progress_class);info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_GetSysPixelIndex(9);info.callback=native_gui_progressbar_proc;
    return native_gui_class_register(&info)==0;
}
LIFE_CLASS(native_gui_progressbar_unregister)
int native_gui_progressbar_unregister(void){return (int)native_gui_UnregisterWindowClass((const signed char *)BBK_ROM_PROGRESS(progress_class));}
LIFE_CLASS(native_gui_multiedit_register)
int native_gui_multiedit_register(void)
{
    volatile BasicClassInfo info;info.name=BBK_ROM_MULTIEDIT(short_class);info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_GetSysPixelIndex(15);info.callback=native_gui_multiedit_Proc;
    if(native_gui_class_register(&info))return 0;
    info.name=BBK_ROM_MULTIEDIT(long_class);info.style=0;info.background=native_gui_GetSysPixelIndex(15);
    info.callback=native_gui_multiedit_Proc;
    return native_gui_class_register(&info)==0;
}
LIFE_CLASS(native_gui_multiedit_unregister)
void native_gui_multiedit_unregister(void){}
LIFE_CLASS(native_gui_toolbar_register)
int native_gui_toolbar_register(void)
{
    volatile BasicClassInfo info;info.name=BBK_ROM_TREE(toolbar_class);info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_GetWindowElementColor(33);info.callback=native_gui_toolbar_proc;
    return native_gui_class_register(&info)==0;
}
LIFE_CLASS(native_gui_toolbar_unregister)
int native_gui_toolbar_unregister(void){return (int)native_gui_UnregisterWindowClass((const signed char *)BBK_ROM_TREE(toolbar_class));}
LIFE_CLASS(native_gui_treeview_register)
int native_gui_treeview_register(void)
{
    volatile BasicClassInfo info;info.name=BBK_ROM_TREE(treeview_class);info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_GetSysPixelIndex(15);info.callback=native_gui_treeview_proc;
    return native_gui_class_register(&info)==0;
}
LIFE_CLASS(native_gui_treeview_unregister)
int native_gui_treeview_unregister(void){return (int)native_gui_UnregisterWindowClass((const signed char *)BBK_ROM_TREE(treeview_class));}
LIFE_CLASS(native_gui_gif_register)
int native_gui_gif_register(void)
{
    volatile BasicClassInfo info;info.name=GUI_PAGE_DATA(class_name);info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_GetWindowElementColor(33);info.callback=native_gui_gif_proc;
    return native_gui_class_register(&info)==0;
}
LIFE_CLASS(native_gui_gif_unregister)
int native_gui_gif_unregister(void){return (int)native_gui_UnregisterWindowClass((const signed char *)GUI_PAGE_DATA(class_name));}
