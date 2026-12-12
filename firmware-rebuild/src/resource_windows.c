/* SPDX-License-Identifier: Apache-2.0 - factory resource window geometry. */
#include "resource_manager_abi.h"

static void main_create(volatile native_gui_main_create *c,unsigned caption,native_proc4 callback,unsigned bottom_border)
{
    c->style=0x28000000;c->exstyle=0;c->caption=caption;c->menu=0;c->icon=0;
    c->callback=callback;c->left=0;c->top=0;
    c->right=(int)(RM_W(0x23806d4)-1u);
    c->bottom=(int)(RM_W(0x23806d8)-bottom_border);
    c->background=native_gui_GetSysPixelIndex(15);c->additional_data=0;c->host=0;
}
RM_FN(native_resource_BuildPropertiesWindow)
void native_resource_BuildPropertiesWindow(volatile native_gui_main_create *c)
{main_create(c,0x2232018,native_resource_PropertiesWindowProc,21);}
RM_FN(native_resource_BuildMainWindow)
void native_resource_BuildMainWindow(volatile native_gui_main_create *c)
{main_create(c,0x223223c,native_resource_window_proc,21);}
RM_FN(native_resource_BuildRenameWindow)
void native_resource_BuildRenameWindow(volatile native_gui_main_create *c)
{main_create(c,0x22322b0,native_resource_RenameWindowProc,1);}

RM_FN(native_resource_HitToolbar)
int native_resource_HitToolbar(unsigned short x,unsigned short y)
{
    volatile unsigned short raw_x=x,raw_y=y;unsigned px=raw_x,py=raw_y;
    if((unsigned short)(py-180u)>17)return -1;
    if(px<=30)return 0;
    if(px-32u<=30)return 1;
    if(px-64u<=30)return 2;
    if(px-96u<=30)return 3;
    if(px-128u<=30)return 4;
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
    case 0:bitmap=0x2231a60;x=0;width=32;height=20;break;
    case 1:bitmap=0x2231b10;x=32;width=14;height=19;break;
    case 2:bitmap=0x2231bc0;x=64;width=14;height=19;break;
    case 3:bitmap=0x2231c70;x=96;width=14;height=19;break;
    case 4:bitmap=0x2231d20;x=128;width=28;height=19;break;
    default:return;
    }
    volatile DC *dc=native_gui_BeginPaint(window);
    RM_DRAW_BITMAP((unsigned)dc,x,180,width,height,bitmap);
    native_gui_EndPaint(window,dc);
    native_resource_InvalidateBox(window,0,180,0,0);
}

RM_FN(native_resource_PaintBackground)
void native_resource_PaintBackground(unsigned window)
{
    volatile DC *dc=native_gui_BeginPaint(window);
    unsigned height=RM_W(0x23806d8),width=RM_W(0x23806d4);
    RM_DRAW_BACKGROUND((unsigned)dc,0,0,width,height);
    native_gui_EndPaint(window,dc);
}

RM_FN(native_resource_CreateList)
unsigned native_resource_CreateList(unsigned window)
{
    native_gui_GetClientRect(window,(unsigned*)0x230702c);
    unsigned width=RM_W(0x2307034)-RM_W(0x230702c)+1u;
    RM_W(0x2307028)=width;
    unsigned list=native_gui_CreateWindowEx(0x2232210,0x2232218,0x8198001,0,130,0,21,(int)width,159,window,0);
    RM_W(0x2307024)=list;
    if(list==0xffffffffu)return list;
    native_gui_SendMessage(list,0xf1a0,0,20);native_gui_SetFocus(list);
    volatile DC *dc=native_gui_BeginPaint(window);
    RM_DRAW_BITMAP((unsigned)dc,0,180,160,20,0x2231730);
    native_gui_EndPaint(window,dc);
    return RM_W(0x2307024);
}
