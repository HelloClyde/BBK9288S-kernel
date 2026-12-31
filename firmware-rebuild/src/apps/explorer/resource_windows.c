/* SPDX-License-Identifier: Apache-2.0 - factory resource window geometry. */
#include "native_resource_window_rom.h"
#include "native_screen_layout.h"
#include "resource_manager_abi.h"
#include "resource_state.h"

static void main_create(volatile native_gui_main_create *c,unsigned caption,native_proc4 callback,unsigned bottom_border)
{
    c->style=BBK_WS_CAPTION|BBK_WS_VISIBLE;c->exstyle=0;c->caption=caption;c->menu=0;c->icon=0;
    c->callback=callback;c->left=0;c->top=0;
    c->right=(int)(RM_W(BBK_SCREEN_WIDTH_ADDR)-1u);
    c->bottom=(int)(RM_W(BBK_SCREEN_HEIGHT_ADDR)-bottom_border);
    c->background=native_gui_GetSysPixelIndex(15);c->additional_data=0;c->host=0;
}
RM_FN(native_resource_BuildPropertiesWindow)
void native_resource_BuildPropertiesWindow(volatile native_gui_main_create *c)
{main_create(c,BBK_FILES_TEXT(properties),native_resource_PropertiesWindowProc,RM_TITLE_HEIGHT+1);}
RM_FN(native_resource_BuildMainWindow)
void native_resource_BuildMainWindow(volatile native_gui_main_create *c)
{main_create(c,BBK_FILES_ACTION(title),native_resource_window_proc,RM_TITLE_HEIGHT+1);}
RM_FN(native_resource_BuildRenameWindow)
void native_resource_BuildRenameWindow(volatile native_gui_main_create *c)
{main_create(c,BBK_FILES_ACTION(rename),native_resource_RenameWindowProc,1);}

RM_FN(native_resource_HitToolbar)
int native_resource_HitToolbar(unsigned short x,unsigned short y)
{
    volatile unsigned short raw_x=x,raw_y=y;unsigned px=raw_x,py=raw_y;
    if ((unsigned short)(py - RM_BAR_TOP) >= RM_TOOL_HIT_HEIGHT) return -1;
    if (px - RM_TOOL_X(RM_TOOL_COPY) < RM_TOOL_HIT_WIDTH) return RM_TOOL_COPY;
    if (px - RM_TOOL_X(RM_TOOL_PASTE) < RM_TOOL_HIT_WIDTH) return RM_TOOL_PASTE;
    if (px - RM_TOOL_X(RM_TOOL_DELETE) < RM_TOOL_HIT_WIDTH) return RM_TOOL_DELETE;
    if (px - RM_TOOL_X(RM_TOOL_PROPERTIES) < RM_TOOL_HIT_WIDTH) return RM_TOOL_PROPERTIES;
    if (px - RM_TOOL_X(RM_TOOL_RENAME) < RM_TOOL_HIT_WIDTH) return RM_TOOL_RENAME;
    return -1;
}

RM_FN(native_resource_InvalidateBox)
int native_resource_InvalidateBox(unsigned window,unsigned short x,unsigned short y,unsigned short width,unsigned short height)
{
    volatile unsigned short raw_x=x,raw_y=y,raw_width=width,raw_height=height;
    unsigned px=raw_x,py=raw_y,pw=raw_width,ph=raw_height;
    struct native_gui_rectangle rectangle;
    native_gui_GetClientRect(window,(unsigned*)&rectangle);
    rectangle.left=px;rectangle.right=px+pw;
    rectangle.top=py;rectangle.bottom=py+ph;
    return native_gui_InvalidateRect(window,&rectangle,1);
}

RM_FN(native_resource_PaintBitmap)
unsigned native_resource_PaintBitmap(unsigned window,unsigned bitmap,unsigned short x,unsigned short y,unsigned short width,unsigned short height)
{
    volatile unsigned short raw_x=x,raw_y=y,raw_width=width,raw_height=height;
    unsigned px=raw_x,py=raw_y,pw=raw_width,ph=raw_height;
    volatile DC *dc=native_gui_BeginPaint(window);
    RM_DRAW_BITMAP((unsigned)dc,px,py,pw,ph,bitmap);
    native_gui_EndPaint(window,dc);return 1;
}

RM_FN(native_resource_PaintToolbar)
void native_resource_PaintToolbar(unsigned window,unsigned item)
{
    unsigned bitmap,x,width,height;
    switch(item){
    case RM_TOOL_COPY:
        bitmap = BBK_FILES_IMAGE(key0); x = RM_TOOL_X(RM_TOOL_COPY);
        width = RM_TOOL_STEP; height = RM_BAR_HEIGHT; break;
    case RM_TOOL_PASTE:
        bitmap = BBK_FILES_IMAGE(key1); x = RM_TOOL_X(RM_TOOL_PASTE);
        width = RM_TOOL_SMALL_WIDTH; height = RM_TOOL_CLIP_HEIGHT; break;
    case RM_TOOL_DELETE:
        bitmap = BBK_FILES_IMAGE(key2); x = RM_TOOL_X(RM_TOOL_DELETE);
        width = RM_TOOL_SMALL_WIDTH; height = RM_TOOL_CLIP_HEIGHT; break;
    case RM_TOOL_PROPERTIES:
        bitmap = BBK_FILES_IMAGE(key3); x = RM_TOOL_X(RM_TOOL_PROPERTIES);
        width = RM_TOOL_SMALL_WIDTH; height = RM_TOOL_CLIP_HEIGHT; break;
    case RM_TOOL_RENAME:
        bitmap = BBK_FILES_IMAGE(key4); x = RM_TOOL_X(RM_TOOL_RENAME);
        width = RM_TOOL_NAME_WIDTH; height = RM_TOOL_CLIP_HEIGHT; break;
    default:return;
    }
    volatile DC *dc=native_gui_BeginPaint(window);
    RM_DRAW_BITMAP((unsigned)dc,x,RM_BAR_TOP,width,height,bitmap);
    native_gui_EndPaint(window,dc);
    native_resource_InvalidateBox(window,0,RM_BAR_TOP,0,0);
}

RM_FN(native_resource_PaintBackground)
void native_resource_PaintBackground(unsigned window)
{
    volatile DC *dc=native_gui_BeginPaint(window);
    unsigned height=RM_W(BBK_SCREEN_HEIGHT_ADDR),width=RM_W(BBK_SCREEN_WIDTH_ADDR);
    RM_DRAW_BACKGROUND((unsigned)dc,0,0,width,height);
    native_gui_EndPaint(window,dc);
}

RM_FN(native_resource_CreateList)
unsigned native_resource_CreateList(unsigned window)
{
    native_gui_GetClientRect(window,(unsigned*)&RM_RAM.ListSetup.client[0]);
    unsigned width=RM_RAM.ListSetup.client[2]-RM_RAM.ListSetup.client[0]+1u;
    RM_RAM.ListSetup.width=width;
    unsigned list=native_gui_CreateWindowEx(BBK_FILES_TEXT(listbox),BBK_FILES_TEXT(listbox_capital),
        BBK_WS_VISIBLE | BBK_WS_THINFRAME | BBK_WS_VSCROLL |
        BBK_STY_LB_NOCHARFIND | BBK_STY_LB_MANUALPAINT | BBK_STY_LB_NOTIFY,
        0,RM_ID_LIST,0,RM_LIST_TOP,(int)width,RM_LIST_HEIGHT,window,0);
    RM_RAM.ListSetup.handle=list;
    if(list==0xffffffffu)return list;
    native_gui_SendMessage(list,BBK_MSG_LB_SETITEMHEIGHT,0,RM_LIST_LINE);native_gui_SetFocus(list);
    volatile DC *dc=native_gui_BeginPaint(window);
    RM_DRAW_BITMAP((unsigned)dc,0,RM_BAR_TOP,RM_BAR_WIDTH,RM_BAR_HEIGHT,BBK_FILES_IMAGE(toolbar));
    native_gui_EndPaint(window,dc);
    return RM_RAM.ListSetup.handle;
}
