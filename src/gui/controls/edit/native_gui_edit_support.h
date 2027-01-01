/* SPDX-License-Identifier: Apache-2.0 - exact SDK entries used by MultiEdit. */
#ifndef NATIVE_GUI_EDIT_SUPPORT_H
#define NATIVE_GUI_EDIT_SUPPORT_H
#include "native_gui_font_lifecycle.h"
#include "native_gui_window_calls.h"
#include "native_gui_system_font_metrics.h"
#include "native_gui_text_byte_boundary.h"
int native_gui_GetMaxFontWidth(int);
int native_gui_text_TextOutLenAlias(int,int,int,const signed char*,int);
int native_gui_multiedit_MeasureLine(int,const unsigned char*,int,int,int*,int*,int*,TextExtent*);
#endif
