/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_CARET_DIALOG_H
#define NATIVE_GUI_CARET_DIALOG_H
unsigned native_gui_BlinkCaret(int window);
unsigned native_gui_ChangeCaretSize(int window,int width,int height);
int native_gui_SendDlgItemMessage(int window,int id,int message,unsigned wp,unsigned lp);
#endif
