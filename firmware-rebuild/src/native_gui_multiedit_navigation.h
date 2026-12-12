/* SPDX-License-Identifier: Apache-2.0 - private multiline navigation ABI. */
#ifndef NATIVE_GUI_MULTIEDIT_NAVIGATION_H
#define NATIVE_GUI_MULTIEDIT_NAVIGATION_H
#include "native_gui_multiedit_lines.h"
int native_gui_multiedit_SetColumnsFromX(int,int,int,int);
void native_gui_multiedit_UpdateCaret(int);
void native_gui_multiedit_SetActiveCaret(int,unsigned);
int native_gui_multiedit_CountCharactersBeforeByte(const unsigned char*,int);
int native_gui_multiedit_PositionToWrappedCell(int,volatile NativeMultiEditState*,int,int*);
/* Separately owned normal dependencies, not native-entry forwarding. */
int native_gui_multiedit_LeftColumnForEnd(int,volatile NativeMultiEditLine*);
int native_gui_multiedit_ColumnAtX(int,volatile NativeMultiEditLine*,int);
#endif
