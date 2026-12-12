/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_MESSAGEBOX_H
#define NATIVE_GUI_MESSAGEBOX_H
#include "native_gui_dialog.h"
#include "native_gui_messagebox_api.h"

/* Private word-address APIs used by the factory message-box implementation.
 * Published GUI table signatures remain the SDK adapter's responsibility. */
const unsigned char *native_gui_messagebox_Translate(const unsigned char *);
int native_gui_messagebox_GetSmallSystemIcon(int);
unsigned native_gui_messagebox_InputFiltered(void);
void native_gui_messagebox_CloseIME(void);
int native_gui_messagebox_UnregisterHook(int);
unsigned native_gui_GetWindowAdditionalData2(int);
unsigned native_gui_SetWindowAdditionalData2(int,unsigned);
int native_gui_messagebox_GetMainWinMetrics(int);
void native_gui_messagebox_Position(int,unsigned,native_gui_dialog_template*);
unsigned native_gui_GetWindowRect(unsigned,unsigned*);
int native_gui_messagebox_RegisterMouseHook(int,native_proc4);
int native_gui_messagebox_MouseHook(int,int,unsigned,unsigned);
int native_gui_messagebox_Proc(int,int,unsigned,unsigned);

#endif
