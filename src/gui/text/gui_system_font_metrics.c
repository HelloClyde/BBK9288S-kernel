/* SPDX-License-Identifier: Apache-2.0 - original system SBC name metrics. */
#include "native_gui_system_font_metrics.h"
#include "native_gui_font_lifecycle.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
FN(native_gui_GetSysCharWidth)
int native_gui_GetSysCharWidth(void)
{return native_gui_font_NameWidth((const signed char*)native_gui_font_system_logfont.sbc_devfont);}
FN(native_gui_GetSysCharHeight)
int native_gui_GetSysCharHeight(void)
{return native_gui_font_NameHeight((const signed char*)native_gui_font_system_logfont.sbc_devfont);}
