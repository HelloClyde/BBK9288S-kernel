/* SPDX-License-Identifier: Apache-2.0 - complete native menu-bar painting. */
#include "paint_abi.h"
#include "native_gui_menu_paint.h"
#include "native_gui_frames.h"
#include "native_gui_system_font_metrics.h"
#include "native_runtime.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned*)(a))
int native_gui_messagebox_GetMainWinMetrics(int);
unsigned native_gui_GetWindowElementColor(unsigned);
void native_gui_ClipRectIntersect(volatile DC*,const volatile Rect*);
unsigned native_gui_SetBkColor(unsigned,unsigned),native_gui_SetTextColor(unsigned,unsigned);
unsigned native_gui_SetBrushColor(unsigned,unsigned),native_gui_SetPenColor(unsigned,unsigned);
void native_gui_FillBox(int,int,int,int,int);
int native_gui_TextOutLen(int,int,int,const signed char*,int);
static int metric(int i){return native_gui_messagebox_GetMainWinMetrics(i);}
static int half_zero(int x){return(int)((unsigned)x+((unsigned)x>>31))>>1;}
FN(native_gui_menu_BarItemSize)
void native_gui_menu_BarItemSize(volatile native_gui_menu_item *item,volatile native_gui_menu_size *size)
{
    if(item->flags&4)size->width=((volatile T_GUI_Bitmap*)item->image_a)->wWidth;
    else if(item->flags&0x800)size->width=metric(21);
    else if(!(item->flags&0x100)){
        size->width=(int)(native_runtime_strlen((unsigned)item->text)*(unsigned)native_gui_GetSysCharWidth());
        if(item->flags&0x10000){
            size->width=add32(size->width,((volatile T_GUI_Bitmap*)item->image_a)->wWidth);
            size->width=add32(size->width,metric(12)>>1);
        }
    }
    item->cached_width=size->width;
    size->width=add32(size->width,half_zero(metric(12)));
    size->height=metric(8);
}
FN(native_gui_menu_PaintItem)
void native_gui_menu_PaintItem(int dc,const volatile native_gui_menu_item *item,int x,int y,int width,int height)
{
    int bar_height=metric(8),half=metric(12)>>1;
    native_gui_SetBrushColor((unsigned)dc,native_gui_GetWindowElementColor(9));
    native_gui_FillBox(dc,sub32(x,half),sub32(y,3),add32(width,(int)((unsigned)half*2u)),add32(height,3));
    if(item->flags&4){
        T_GUI_Bitmap *image=(item->state&8)?item->image_a:item->image_b;
        native_gui_FillBoxWithBitmap(dc,x,y,item->cached_width,bar_height,image);
        return;
    }
    if(item->flags&0x800){
        native_gui_SetPenColor((unsigned)dc,native_gui_GetWindowElementColor(10));
        int at=add32(x,item->cached_width>>1);
        native_gui_MoveTo(0,at,y);native_gui_LineTo(0,at,add32(y,bar_height));return;
    }
    if(item->flags&0x100)return;
    if(item->flags&0x10000){
        T_GUI_Bitmap *image=(item->state&8)?item->image_a:item->image_b;
        native_gui_FillBoxWithBitmap(dc,x,y,bar_height,bar_height,image);
        x=add32(x,add32(((volatile T_GUI_Bitmap*)image)->wWidth,half));
    }
    native_gui_SetTextColor((unsigned)dc,native_gui_GetWindowElementColor(10));
    native_gui_SetBkColor((unsigned)dc,native_gui_GetWindowElementColor(9));
    native_gui_TextOutLen(dc,x,y,item->text,-1);
}
FN(native_gui_menu_Paint)
void native_gui_menu_Paint(unsigned window,int dc,const volatile native_gui_rectangle *clip)
{
    unsigned menu=WORD(window+48u);
    if(!menu||*(volatile short*)menu!=2)return;
    int left=sub32((int)WORD(window+20u),(int)WORD(window+4u));
    int width=sub32(sub32((int)WORD(window+12u),(int)WORD(window+20u)),left);
    int height=add32(metric(8),(int)((unsigned)metric(10)*2u));
    int top=sub32(sub32((int)WORD(window+24u),(int)WORD(window+8u)),height);
    Rect bounds={left,top,add32(left,width),add32(top,height)};
    native_gui_SelectClipRect((volatile DC*)(unsigned)dc,&bounds);
    if(clip)native_gui_ClipRectIntersect((volatile DC*)(unsigned)dc,clip);
    native_gui_SetBrushColor((unsigned)dc,native_gui_GetWindowElementColor(9));
    native_gui_FillBox(dc,left,top,add32(width,3),add32(height,3));
    native_gui_SetBkColor((unsigned)dc,native_gui_GetWindowElementColor(9));
    native_gui_SetTextColor((unsigned)dc,native_gui_GetWindowElementColor(10));
    left=add32(left,metric(9));top=add32(top,metric(10));int spacing=metric(12);
    volatile native_gui_menu_item *item=*(volatile native_gui_menu_item *volatile*)(menu+16u);
    /* Factory owner-draw items otherwise expose an unwritten prior local
     * width. Defined zero is an explicit observable correction, not padding. */
    native_gui_menu_size size={0,0};
    while(item&&left<=(int)WORD(window+28u)){
        native_gui_menu_BarItemSize(item,&size);
        native_gui_menu_PaintItem(dc,item,left,top,size.width,height);
        left=add32(add32(left,spacing),size.width);item=item->next;
    }
}
