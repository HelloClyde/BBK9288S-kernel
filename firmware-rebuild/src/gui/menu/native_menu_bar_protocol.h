/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_MENU_BAR_PROTOCOL_H
#define NATIVE_MENU_BAR_PROTOCOL_H
#include "native_default_window_protocol.h"
#include "native_popup_drawing.h"

enum NativeMenuBarMetric {
    BAR_MWM_MENUBARY=8, BAR_MWM_MENUBAROFFX=9, BAR_MWM_MENUBAROFFY=10,
    BAR_MWM_INTERMENUITEMX=12, BAR_MWM_MENUSEPARATORX=21
};
enum NativeMenuBarColor { BAR_BKC_MENUBAR_NORMAL=9, BAR_FGC_MENUBAR_NORMAL=10 };
enum NativeSystemMenuCommand {
    BAR_SYSMNC_MINIMIZE=0xf020, BAR_SYSMNC_MAXIMIZE=0xf030,
    BAR_SYSMNC_RESTORE=0xf120
};
enum { BAR_TYPE_FLAG_MN_STRING=0, BAR_STA_FLAG_MN_ENABLED=0 };
#endif
