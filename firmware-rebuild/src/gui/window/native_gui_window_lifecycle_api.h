/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_WINDOW_LIFECYCLE_API_H
#define NATIVE_GUI_WINDOW_LIFECYCLE_API_H

void native_gui_TerminateGUI(void);

/* The SDK uses T_WORD (signed) for HWND and enable/show commands.
 * T_BOOL is unsigned. A visible window can return WS_VISIBLE, so do
 * not narrow these results to a byte or convert them to C _Bool. */
unsigned native_gui_DestroyMainWindow(int window);
void native_gui_MainWindowCleanup(int window);
void native_gui_UpdateWindow(int window, unsigned erase);
unsigned native_gui_ShowWindow(int window, int command);
unsigned native_gui_EnableWindow(int window, int enable);
unsigned native_gui_IsWindowEnabled(int window);

unsigned native_gui_IsMainWindow(int window);
unsigned native_gui_IsControl(int window);
unsigned native_gui_IsWindow(int window);
int native_gui_GetParent(int window);
unsigned native_gui_IsWindowVisible(int window);
int native_gui_GetHosting(int window);
int native_gui_GetFirstHosted(int window);
int native_gui_GetNextHosted(int host, int child);

/* SDK DestroyWindow, 0x1a8 in T_GUI_RelocationTable, handles a control.
 * DestroyMainWindow and MainWindowCleanup above are separate operations. */
unsigned native_gui_DestroyControl(int window);
#endif
