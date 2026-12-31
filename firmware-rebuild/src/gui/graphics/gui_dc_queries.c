/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_dc_fields.h"
#include "native_gui_mapping.h"
#include "native_sdk_rectangle.h"
#include "native_gui_frames.h"
#include "native_gui_rectangles.h"
#include "native_runtime.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define DC_WORD(base,offset) (*(volatile unsigned *)((base)+(offset)))
int native_gui_DoesIntersect(const volatile native_gui_rectangle *,const volatile native_gui_rectangle *);

/* A zero HDC denotes the screen. The logical clip region begins at +148. */
static inline unsigned dc_base(int hdc)
{
    return hdc ? (unsigned)hdc : BBK_DC_SCREEN_ADDR;
}

FN(native_gui_GetBkColor)
unsigned native_gui_GetBkColor(int hdc)
{
    return (unsigned)DC_WORD(dc_base(hdc),BBK_DC_AT(background));
}

FN(native_gui_GetBkMode)
int native_gui_GetBkMode(int hdc)
{
    return (int)DC_WORD(dc_base(hdc),BBK_DC_AT(background_mode));
}

FN(native_gui_GetTextColor)
unsigned native_gui_GetTextColor(int hdc)
{
    return (unsigned)DC_WORD(dc_base(hdc),BBK_DC_AT(text_colour));
}

FN(native_gui_GetTabStop)
int native_gui_GetTabStop(int hdc)
{
    return (int)DC_WORD(dc_base(hdc),BBK_DC_AT(tab_stop));
}

FN(native_gui_SetTabStop)
int native_gui_SetTabStop(int hdc,int value)
{
    unsigned dc=dc_base(hdc);
    int previous=(int)DC_WORD(dc,BBK_DC_AT(tab_stop));
    DC_WORD(dc,BBK_DC_AT(tab_stop))=(unsigned)value;
    return previous;
}

FN(native_gui_GetPenColor)
unsigned native_gui_GetPenColor(int hdc)
{
    return (unsigned)DC_WORD(dc_base(hdc),BBK_DC_AT(pen_colour));
}

FN(native_gui_GetBrushColor)
unsigned native_gui_GetBrushColor(int hdc)
{
    return (unsigned)DC_WORD(dc_base(hdc),BBK_DC_AT(brush_colour));
}

FN(native_gui_GetPenType)
int native_gui_GetPenType(int hdc)
{
    return (int)DC_WORD(dc_base(hdc),BBK_DC_AT(pen_type));
}

FN(native_gui_GetBrushType)
int native_gui_GetBrushType(int hdc)
{
    return (int)DC_WORD(dc_base(hdc),BBK_DC_AT(brush_type));
}

FN(native_gui_SetPenType)
int native_gui_SetPenType(int hdc,int value)
{
    unsigned dc=dc_base(hdc);
    int previous=(int)DC_WORD(dc,BBK_DC_AT(pen_type));
    DC_WORD(dc,BBK_DC_AT(pen_type))=(unsigned)value;
    return previous;
}

FN(native_gui_SetBrushType)
int native_gui_SetBrushType(int hdc,int value)
{
    unsigned dc=dc_base(hdc);
    int previous=(int)DC_WORD(dc,BBK_DC_AT(brush_type));
    DC_WORD(dc,BBK_DC_AT(brush_type))=(unsigned)value;
    return previous;
}

FN(native_gui_GetTextCharacterExtra)
int native_gui_GetTextCharacterExtra(int hdc)
{
    return (int)DC_WORD(dc_base(hdc),BBK_DC_AT(character_extra));
}

FN(native_gui_GetTextAboveLineExtra)
int native_gui_GetTextAboveLineExtra(int hdc)
{
    return (int)DC_WORD(dc_base(hdc),BBK_DC_AT(above_extra));
}

FN(native_gui_SetTextAboveLineExtra)
int native_gui_SetTextAboveLineExtra(int hdc,int value)
{
    unsigned dc=dc_base(hdc);
    int previous=(int)DC_WORD(dc,BBK_DC_AT(above_extra));
    DC_WORD(dc,BBK_DC_AT(above_extra))=(unsigned)value;
    return previous;
}

FN(native_gui_GetTextBellowLineExtra)
int native_gui_GetTextBellowLineExtra(int hdc)
{
    return (int)DC_WORD(dc_base(hdc),BBK_DC_AT(below_extra));
}

FN(native_gui_SetTextBellowLineExtra)
int native_gui_SetTextBellowLineExtra(int hdc,int value)
{
    unsigned dc=dc_base(hdc);
    int previous=(int)DC_WORD(dc,BBK_DC_AT(below_extra));
    DC_WORD(dc,BBK_DC_AT(below_extra))=(unsigned)value;
    return previous;
}

FN(native_gui_GetMapMode)
int native_gui_GetMapMode(int hdc)
{
    return (int)DC_WORD(dc_base(hdc),BBK_DC_AT(map_mode));
}

FN(native_gui_GetViewportExt)
void native_gui_GetViewportExt(int hdc,T_GUI_Point *out)
{
    unsigned dc=dc_base(hdc);
    int x=(int)DC_WORD(dc,BBK_DC_AT(viewport_width));
    int y=(int)DC_WORD(dc,BBK_DC_AT(viewport_height));
    out->x=x;
    out->y=y;
}

FN(native_gui_GetViewportOrg)
void native_gui_GetViewportOrg(int hdc,T_GUI_Point *out)
{
    unsigned dc=dc_base(hdc);
    int x=(int)DC_WORD(dc,BBK_DC_AT(viewport_x));
    int y=(int)DC_WORD(dc,BBK_DC_AT(viewport_y));
    out->x=x;
    out->y=y;
}

FN(native_gui_GetWindowExt)
void native_gui_GetWindowExt(int hdc,T_GUI_Point *out)
{
    unsigned dc=dc_base(hdc);
    int x=(int)DC_WORD(dc,BBK_DC_AT(logical_width));
    int y=(int)DC_WORD(dc,BBK_DC_AT(logical_height));
    out->x=x;
    out->y=y;
}

FN(native_gui_GetWindowOrg)
void native_gui_GetWindowOrg(int hdc,T_GUI_Point *out)
{
    unsigned dc=dc_base(hdc);
    int x=(int)DC_WORD(dc,BBK_DC_AT(logical_x));
    int y=(int)DC_WORD(dc,BBK_DC_AT(logical_y));
    out->x=x;
    out->y=y;
}

FN(native_gui_GetBoundsRect)
void native_gui_GetBoundsRect(int hdc,T_GUI_Rect *out)
{
    native_runtime_memcpy((unsigned)out,dc_base(hdc)+BBK_DC_LOGICAL,sizeof(native_gui_rectangle));
}

FN(native_gui_PtVisible)
unsigned native_gui_PtVisible(int hdc,const T_GUI_Point *point)
{
    unsigned dc=dc_base(hdc);
    int x=point->x,y=point->y;
    unsigned node=DC_WORD(dc,BBK_DC_LOGICAL_HEAD);
    if (!node) return native_gui_PtInRect((const native_gui_rectangle *)(dc+BBK_DC_AT(bounds)),x,y);
    do {
        if (native_gui_PtInRect((const native_gui_rectangle *)node,x,y)) return 1;
        node=DC_WORD(node,BBK_DC_NODE_NEXT);
    } while (node);
    return 0;
}

FN(native_gui_RectVisible)
unsigned native_gui_RectVisible(int hdc,const T_GUI_Rect *rect)
{
    native_gui_rectangle copy;
    native_runtime_memcpy((unsigned)&copy,(unsigned)rect,16);
    unsigned dc=dc_base(hdc),node=DC_WORD(dc,BBK_DC_LOGICAL_HEAD);
    if (!node) return native_gui_DoesIntersect((const native_gui_rectangle *)(dc+BBK_DC_AT(bounds)),&copy);
    do {
        if (native_gui_DoesIntersect(&copy,(const native_gui_rectangle *)node)) return 1;
        node=DC_WORD(node,BBK_DC_NODE_NEXT);
    } while (node);
    return 0;
}

FN(native_gui_Polyline)
void native_gui_Polyline(int hdc,T_GUI_Point *points,int count)
{
    /* Stock code always moves to the first point, including count <= 1. */
    native_gui_MoveTo(hdc,points->x,points->y);
    for (int i=1;i<count;i++) native_gui_LineTo(hdc,points[i].x,points[i].y);
}

