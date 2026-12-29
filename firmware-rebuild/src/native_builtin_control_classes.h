/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_BUILTIN_CONTROL_CLASSES_H
#define NATIVE_BUILTIN_CONTROL_CLASSES_H
/* Registration stops on first failure. Teardown visits all ten classes,
 * in registration order, then frees the registry. Three cleanup callbacks
 * return void. The button cleanup and first two initializers are unsigned. */
unsigned native_gui_static_register(void);
void native_gui_static_unregister(void);
unsigned native_gui_button_register(void);
unsigned native_gui_button_unregister(void);
int native_gui_edit_register(void);
void native_gui_edit_unregister(void);
int native_gui_progressbar_proc(int,int,unsigned,unsigned);
int native_gui_progressbar_register(void);
int native_gui_progressbar_unregister(void);
int native_gui_listbox_register(void);
int native_gui_listbox_unregister(void);
int native_gui_multiedit_Proc(int window,int message,unsigned wparam,unsigned lparam);
int native_gui_multiedit_register(void);
void native_gui_multiedit_unregister(void);
int native_gui_toolbar_proc(int,int,unsigned,unsigned);
int native_gui_toolbar_register(void);
int native_gui_toolbar_unregister(void);
int native_gui_combobox_register(void);
int native_gui_combobox_unregister(void);
int native_gui_treeview_proc(int,int,unsigned,unsigned);
int native_gui_treeview_register(void);
int native_gui_treeview_unregister(void);
int native_gui_gif_proc(int window,int message,unsigned wparam,unsigned lparam);
int native_gui_gif_register(void);
int native_gui_gif_unregister(void);
#endif
