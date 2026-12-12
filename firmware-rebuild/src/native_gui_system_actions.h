/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_SYSTEM_ACTIONS_H
#define NATIVE_GUI_SYSTEM_ACTIONS_H
#include "native_gui_queue.h"
unsigned char native_gui_SaveScreen(void);
unsigned char native_gui_RestoreScreen(void);
int native_gui_WaitPainted(int window);
void native_gui_Sys_ClearRepeatMsg(void);
int native_gui_internal_PollMessage(native_message*,native_addr32);
void native_gui_internal_RedirectCapturedMessage(native_message*);
#endif
