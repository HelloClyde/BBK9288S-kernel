/* SPDX-License-Identifier: Apache-2.0 - native Toolbar records and SDK calls. */
#ifndef NATIVE_GUI_TOOLBAR_H
#define NATIVE_GUI_TOOLBAR_H
#include "basic_controls_abi.h"
#include "native_gui_frames.h"
#include "native_gui_focus.h"
typedef struct native_toolbar_item ToolbarItem;
struct native_toolbar_item {
    Rect bounds;
    int duplicate_left,duplicate_bottom;
    unsigned id,position,type,enabled;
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
typedef struct native_toolbar_item_input {
    int position,id,type;
    T_GUI_Bitmap *bitmap;
    const signed char *hint,*caption;
    unsigned additional;
} ToolbarItemInput;
_Static_assert(sizeof(ToolbarState)==48,"Toolbar state48");
_Static_assert(sizeof(ToolbarItem)==116&&offsetof(ToolbarItem,caption)==95&&offsetof(ToolbarItem,next)==112,"Toolbar item116");
_Static_assert(sizeof(ToolbarItemInput)==28,"Toolbar SDK item input28");
#include "native_gui_control_text.h"
unsigned native_gui_GetWindowAdditionalData2(int);
unsigned native_gui_SetWindowAdditionalData2(int,unsigned);
unsigned native_gui_GetWindowAdditionalData(unsigned);
unsigned native_gui_GetWindowElementColor(unsigned);
void native_gui_GetTextExtent(int,const signed char*,int,T_GUI_Extent*);
void native_gui_DisabledTextOut(int,int,int,const signed char*);
int native_gui_TextOutLen(int,int,int,const signed char*,int);
void native_gui_FillBoxWithBitmapPart(int,int,int,int,int,int,int,T_GUI_Bitmap*,int,int);
int native_gui_LoadBitmapFromBmpMemory(int,T_GUI_Bitmap*,const unsigned char*);
unsigned native_runtime_strncpy(unsigned,unsigned,unsigned);
unsigned native_gui_toolbar_HitTest(int,int,unsigned);
unsigned native_gui_toolbar_FindPressed(unsigned);
void native_gui_toolbar_SetEnabled(unsigned,unsigned,unsigned);
void native_gui_toolbar_ErasePressed(unsigned);
void native_gui_toolbar_DrawUp(unsigned,unsigned);
void native_gui_toolbar_DrawDown(unsigned,unsigned);
void native_gui_toolbar_Paint(unsigned,unsigned,unsigned);
void native_gui_toolbar_LayoutItem(unsigned,unsigned,unsigned);
int native_gui_toolbar_proc(int,int,unsigned,unsigned);
#endif
