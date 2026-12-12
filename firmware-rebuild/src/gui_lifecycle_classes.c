/* SPDX-License-Identifier: Apache-2.0
 * Original built-in class producers. As in the existing basic/edit classes,
 * additional_data is explicitly zero: the original leaves this consumed word
 * unwritten. Nonzero original caller-stack tails are a recorded correction,
 * never a claimed arbitrary-stack equivalence domain. */
#include "basic_controls_abi.h"
#define LIFE_CLASS(n) __attribute__((used,noinline,section(".c_" #n)))
unsigned native_gui_GetWindowElementColor(unsigned);
int native_gui_lifecycle_ProgressBarProc(int,int,unsigned,unsigned);
int native_gui_lifecycle_MultiEditProc(int,int,unsigned,unsigned);
int native_gui_lifecycle_ToolbarProc(int,int,unsigned,unsigned);
int native_gui_lifecycle_TreeViewProc(int,int,unsigned,unsigned);
int native_gui_lifecycle_GifProc(int,int,unsigned,unsigned);
LIFE_CLASS(native_gui_progressbar_register)
int native_gui_progressbar_register(void)
{
    volatile BasicClassInfo info;info.name=0x2099a2c;info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_GetSysPixelIndex(9);info.callback=native_gui_lifecycle_ProgressBarProc;
    return native_gui_class_register(&info)==0;
}
LIFE_CLASS(native_gui_progressbar_unregister)
int native_gui_progressbar_unregister(void){return (int)native_gui_UnregisterWindowClass(0x2099a2c);}
LIFE_CLASS(native_gui_multiedit_register)
int native_gui_multiedit_register(void)
{
    volatile BasicClassInfo info;info.name=0x209983c;info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_GetSysPixelIndex(15);info.callback=native_gui_lifecycle_MultiEditProc;
    if(native_gui_class_register(&info))return 0;
    info.name=0x2099844;info.style=0;info.background=native_gui_GetSysPixelIndex(15);
    info.callback=native_gui_lifecycle_MultiEditProc;
    return native_gui_class_register(&info)==0;
}
LIFE_CLASS(native_gui_multiedit_unregister)
void native_gui_multiedit_unregister(void){}
LIFE_CLASS(native_gui_toolbar_register)
int native_gui_toolbar_register(void)
{
    volatile BasicClassInfo info;info.name=0x2099aa8;info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_GetWindowElementColor(33);info.callback=native_gui_lifecycle_ToolbarProc;
    return native_gui_class_register(&info)==0;
}
LIFE_CLASS(native_gui_toolbar_unregister)
int native_gui_toolbar_unregister(void){return (int)native_gui_UnregisterWindowClass(0x2099aa8);}
LIFE_CLASS(native_gui_treeview_register)
int native_gui_treeview_register(void)
{
    volatile BasicClassInfo info;info.name=0x2099ab0;info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_GetSysPixelIndex(15);info.callback=native_gui_lifecycle_TreeViewProc;
    return native_gui_class_register(&info)==0;
}
LIFE_CLASS(native_gui_treeview_unregister)
int native_gui_treeview_unregister(void){return (int)native_gui_UnregisterWindowClass(0x2099ab0);}
LIFE_CLASS(native_gui_gif_register)
int native_gui_gif_register(void)
{
    volatile BasicClassInfo info;info.name=0x20d40a0;info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_GetWindowElementColor(33);info.callback=native_gui_lifecycle_GifProc;
    return native_gui_class_register(&info)==0;
}
LIFE_CLASS(native_gui_gif_unregister)
int native_gui_gif_unregister(void){return (int)native_gui_UnregisterWindowClass(0x20d40a0);}
