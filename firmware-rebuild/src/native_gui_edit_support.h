/* SPDX-License-Identifier: Apache-2.0 - exact SDK entries used by MultiEdit. */
#ifndef NATIVE_GUI_EDIT_SUPPORT_H
#define NATIVE_GUI_EDIT_SUPPORT_H
#include "native_gui_font_lifecycle.h"
unsigned native_gui_GetWindowAdditionalData2(int);
unsigned native_gui_SetWindowAdditionalData2(int,unsigned);
int native_gui_GetSysCharWidth(void);
int native_gui_GetSysCharHeight(void);
int native_gui_GetMainWinMetrics(int);
#include "native_gui_text_byte_boundary.h"
int native_gui_GetMaxFontWidth(int);
int native_gui_text_TextOutLenAlias(int,int,int,const signed char*,int);
int native_gui_multiedit_MeasureLine(int,const unsigned char*,int,int,int*,int*,int*,TextExtent*);
#endif
