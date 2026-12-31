/* SPDX-License-Identifier: Apache-2.0
 * Synchronous and asynchronous message delivery keep distinct SDK
 * return types. The native queue carries addresses as native_addr32. */
#ifndef NATIVE_GUI_MESSAGE_CALLS_H
#define NATIVE_GUI_MESSAGE_CALLS_H
#include "native_subsystems.h"

int native_gui_SendNotifyMessage(int window, int message, unsigned wp, unsigned lp);
int native_gui_PostQuitMessage(native_addr32 window);
unsigned native_gui_TranslateMessage(native_message *message);
unsigned native_gui_ThrowAwayMessages(native_addr32 window);
/* EmptyMessages clears the whole window queue, including notify nodes. */
unsigned native_gui_EmptyMessages(int window);
int native_gui_DefaultMainWinProc(int window, int message, unsigned wp, unsigned lp);
unsigned native_gui_desk_MenuDispatch(unsigned handle, unsigned message, unsigned wp, unsigned lp);

native_addr32 native_gui_internal_MainWindow(native_addr32 window);
native_addr32 native_gui_internal_CheckedMainWindow(native_addr32 window);
#include "native_gui_window_lifecycle_api.h"
native_addr32 native_gui_SetFocus(native_addr32 window);

unsigned native_gui_SetTimer(native_addr32 window, unsigned id, unsigned ticks);
unsigned native_gui_KillTimer(native_addr32 window, unsigned id);
#endif
