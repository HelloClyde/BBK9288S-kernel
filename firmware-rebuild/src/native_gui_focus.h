/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_FOCUS_H
#define NATIVE_GUI_FOCUS_H
#include "native_gui_dialog.h"
native_addr32 native_gui_SetFocus(native_addr32);
native_addr32 native_gui_GetFocus(void);
native_addr32 native_gui_GetFocusChild(native_addr32);
native_addr32 native_gui_SetActiveWindow(native_addr32);
unsigned native_gui_ShowWindow(native_addr32,int);
unsigned native_gui_ExcludeWindowStyle(native_addr32,unsigned);
unsigned native_gui_IncludeWindowStyle(native_addr32,unsigned);
native_addr32 native_gui_GetDlgDefPushButton(native_addr32);
unsigned native_gui_GetDlgCtrlID(native_addr32);
native_addr32 native_gui_GetNextDlgGroupItem(native_addr32,native_addr32,unsigned);
int native_gui_DefaultDialogProc(int,int,unsigned,unsigned);
#endif
