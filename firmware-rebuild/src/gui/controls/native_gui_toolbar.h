/* SPDX-License-Identifier: Apache-2.0 - native Toolbar records and SDK calls. */
#ifndef NATIVE_GUI_TOOLBAR_H
#define NATIVE_GUI_TOOLBAR_H
#include "basic_controls_abi.h"
#include "native_builtin_control_classes.h"
#include "native_gui_frames.h"
#include "native_gui_focus.h"
#include "native_gui_toolbar_api.h"
typedef struct native_toolbar_item ToolbarItem;
struct native_toolbar_item {
    Rect bounds;
    int duplicate_left,duplicate_bottom;
    unsigned id,position,type;
    /* MSG_TB_ENABLE clears this word. Nonzero selects DisabledTextOut.
     * The original hit test accepts text items regardless of this flag. */
    unsigned draw_disabled;
    T_GUI_Bitmap *bitmap;
    signed char hint[51],caption[11];
    unsigned char padding[6];
    ToolbarItem *next;
};
typedef struct native_toolbar_state {
    int count,width,height;
    T_GUI_Bitmap *background;
    ToolbarItem *first,*last;
    unsigned opaque24;
    int pressed;
    unsigned opaque32,opaque36,opaque40,opaque44;
} ToolbarState;
_Static_assert(sizeof(ToolbarState)==48,"Toolbar state48");
_Static_assert(sizeof(ToolbarItem)==116&&offsetof(ToolbarItem,caption)==95&&offsetof(ToolbarItem,next)==112,"Toolbar item116");
_Static_assert(offsetof(ToolbarItem,draw_disabled)==36 &&
               offsetof(ToolbarItem,bitmap)==40 && offsetof(ToolbarItem,hint)==44,
               "Toolbar display and hint offsets");
#include "native_gui_control_text.h"
#include "native_gui_window_calls.h"
#include "native_gui_text_calls.h"
void native_gui_FillBoxWithBitmapPart(int,int,int,int,int,int,int,T_GUI_Bitmap*,int,int);
int native_gui_LoadBitmapFromBmpMemory(int,T_GUI_Bitmap*,const unsigned char*);
#include "native_runtime_bytes.h"
unsigned native_gui_toolbar_HitTest(int,int,unsigned);
unsigned native_gui_toolbar_FindPressed(unsigned);
void native_gui_toolbar_SetEnabled(unsigned,unsigned,unsigned);
void native_gui_toolbar_ErasePressed(unsigned);
void native_gui_toolbar_DrawUp(unsigned,unsigned);
void native_gui_toolbar_DrawDown(unsigned,unsigned);
void native_gui_toolbar_Paint(unsigned,unsigned,unsigned);
void native_gui_toolbar_LayoutItem(unsigned,unsigned,unsigned);
#endif
