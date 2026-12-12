/* SPDX-License-Identifier: Apache-2.0
 * Semantic recovery of 0202c1ac..0202c682 and 0202c81e..0202ca94.
 * The header-row and early-return quirks below are factory behavior. */
#include "native_gui_menu_popup.h"
#include "native_gui_menu_support.h"
#include "native_gui_frames.h"
#include "native_gui_image_area.h"

int native_gui_messagebox_GetMainWinMetrics(int);
unsigned native_gui_GetWindowElementColor(unsigned);
unsigned native_gui_SetBkColor(unsigned,unsigned);
unsigned native_gui_SetBkMode(unsigned,unsigned);
unsigned native_gui_SetTextColor(unsigned,unsigned);
unsigned native_gui_SetPenColor(unsigned,unsigned);
unsigned native_gui_SetBrushColor(unsigned,unsigned);
void native_gui_FillBox(int,int,int,int,int);
int native_gui_TextOutLen(int,int,int,const signed char*,int);

static int metric(int index){return native_gui_messagebox_GetMainWinMetrics(index);}
static T_GUI_Bitmap *row_image(const volatile native_gui_menu_item *p)
{return p->state&8u?p->image_a:p->image_b;}
static void bitmap_row(T_GUI_Bitmap *b,int x,int y)
{native_gui_FillBoxWithBitmap(0,x,y,b->wWidth,b->wHeight,b);}
static void separator(volatile native_gui_menu_track *t,
                      const volatile native_gui_menu_item *p,
                      int x,int y,int pad,int right_pad)
{
    native_gui_SetPenColor(0,native_gui_GetWindowElementColor(32));
    int at=sub32(add32(y,p->cached_width>>1),pad);
    native_gui_MoveTo(0,x,add32(at,1));
    native_gui_LineTo(0,sub32(t->right,right_pad),add32(at,1));
    native_gui_SetPenColor(0,native_gui_GetWindowElementColor(30));
    native_gui_MoveTo(0,x,add32(at,2));
    native_gui_LineTo(0,sub32(t->right,right_pad),add32(at,2));
}
static void check_image(const volatile native_gui_menu_item *p,T_GUI_Bitmap *b,
                        int x,int y)
{
    int offset=sub32(p->cached_width,b->wHeight)>>1;
    native_gui_PutImageArea(0,x,add32(y,offset),b->wWidth,
        sub32(p->cached_width,(int)((unsigned)offset*2u)),(unsigned char*)b);
}
static void arrow_image(volatile native_gui_menu_track *t,
                        const volatile native_gui_menu_item *p,
                        int y,int extra,int right_pad)
{
    if(p->private36){
        T_GUI_Bitmap *b=native_gui_menu_ArrowBitmap(p);
        check_image(p,b,sub32(sub32(t->right,extra),right_pad),y);
    }
}
static void text_row(const volatile native_gui_menu_item *p,int x,int y,int color)
{
    unsigned old_mode=native_gui_SetBkMode(0,1);
    native_gui_SetTextColor(0,native_gui_GetWindowElementColor((unsigned)color));
    native_gui_TextOutLen(0,x,y,p->text,-1);
    native_gui_SetBkMode(0,old_mode);
}

FN(native_gui_menu_PaintPopup)
void native_gui_menu_PaintPopup(volatile native_gui_menu_track *t)
{
    volatile native_gui_menu_item *header=t->menu;
    native_gui_SetInstantPaint(1);
    t->saved=native_gui_SaveCoveredScreenBox(t->left,t->top,
        add32(sub32(t->right,t->left),1),add32(sub32(t->bottom,t->top),1));
    /* Factory save failure returns with instant painting still enabled. */
    if(!t->saved)return;
    int pad=metric(13),extra=metric(14),left_pad=metric(17),right_pad=metric(18);
    int top_pad=metric(15);
    int color=(int)native_gui_GetWindowElementColor(14);
    native_gui_Draw3DUpFrame(0,t->left,t->top,t->right,t->bottom,color);
    int x=add32(t->left,left_pad),y=add32(t->top,top_pad);
    if(header->flags&4u)bitmap_row(row_image(header),x,y);
    else if(header->flags&0x800u)separator(t,header,x,y,pad,right_pad);
    else if(!(header->flags&0x100u)){
        native_gui_SetBkColor(0,native_gui_GetWindowElementColor(14));
        if(menu_subkind((unsigned)header)!=34){
            int reserved=extra;
            T_GUI_Bitmap *b=native_gui_menu_CheckBitmap(header);
            if(b){
                check_image(header,b,x,y);
                if(reserved<b->wWidth)reserved=b->wWidth;
            }
            text_row(header,add32(x,reserved),add32(y,pad),15);
            arrow_image(t,header,y,extra,right_pad);
            y=add32(y,header->cached_width);
        }
    }
    /* The original only advances a non-popup header's row for ordinary
     * text; bitmap/separator/owner-draw headers do not advance it. */
    volatile native_gui_menu_item *p=menu_subkind((unsigned)header)==34?
        item(header->private36):header->next;
    while(p){
        if(p->flags&4u)bitmap_row(row_image(p),x,y);
        else if(p->flags&0x800u)separator(t,p,x,y,pad,right_pad);
        /* The factory tests the header's owner-draw flag here. */
        else if(!(header->flags&0x100u)){
            int reserved=extra>>1;
            T_GUI_Bitmap *b=native_gui_menu_CheckBitmap(p);
            if(b){
                check_image(p,b,x,y);
                reserved=extra;
                if(reserved<b->wWidth)reserved=b->wWidth;
            }
            native_gui_SetBkColor(0,native_gui_GetWindowElementColor(14));
            text_row(p,add32(x,reserved),add32(y,pad),p->state&3u?18:15);
            arrow_image(t,p,y,extra,right_pad);
        }
        y=add32(y,p->cached_width);
        p=p->next;
    }
    native_gui_SetInstantPaint(0);
}

FN(native_gui_menu_PaintSelected)
void native_gui_menu_PaintSelected(volatile native_gui_menu_track *t,
                                   volatile native_gui_menu_item *target,int on)
{
    volatile native_gui_menu_item *p=t->menu;
    native_gui_SetInstantPaint(1);
    if(menu_subkind((unsigned)target)==34)return;
    int pad=metric(13),extra=metric(14),left_pad=metric(17),right_pad=metric(18);
    int left=t->left,right=t->right,y=add32(t->top,metric(15));
    if(p!=target){
        if(menu_subkind((unsigned)p)==34)p=item(p->private36);
        else{
            p=p->next;
            /* C89c reads the successor row's height before the scan. */
            y=add32(y,p->cached_width);
        }
        while(p!=target){y=add32(y,p->cached_width);p=p->next;}
    }
    int bottom=add32(y,p->cached_width);
    /* As with the popup-header early return, this leaves instant=1. */
    if(p->flags&0x800u)return;
    unsigned old_state=p->state;
    p->state=on?old_state|0x80u:old_state&~0x80u;
    native_gui_SetBrushColor(0,native_gui_GetWindowElementColor(on?16u:14u));
    int width=sub32(sub32(sub32(right,left),sub32(left_pad,1)),right_pad);
    native_gui_FillBox(0,add32(left,left_pad),y,width,add32(sub32(bottom,y),1));
    if(p->flags&4u)bitmap_row(row_image(p),add32(left,left_pad),y);
    else if(!(p->flags&0x100u)){
        int reserved=extra>>1;
        T_GUI_Bitmap *b=native_gui_menu_CheckBitmap(p);
        if(b){
            check_image(p,b,add32(left,left_pad),y);
            reserved=extra;
            if(reserved<b->wWidth)reserved=b->wWidth;
        }
        native_gui_SetBkColor(0,native_gui_GetWindowElementColor(on?16u:14u));
        text_row(p,add32(add32(left,reserved),left_pad),add32(y,pad),
            p->state&3u?18:on?17:15);
        arrow_image(t,p,y,extra,right_pad);
    }
    p->state=old_state;
    native_gui_SetInstantPaint(0);
}
