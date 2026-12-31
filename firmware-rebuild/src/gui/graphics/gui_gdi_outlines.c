/* SPDX-License-Identifier: Apache-2.0 - original logical pen position and outline drawing. */
#include "paint_abi.h"
typedef struct raster_gc GC;
void native_gui_InflateRect(volatile Rect*,int,int);
#include "native_gui_frames.h"
static int outline_map(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    if(!I32(dc,BBK_DC_AT(map_mode)))return add32(value,I32(dc,BBK_DC_AT(bounds.left)+axis));
    unsigned product=(unsigned)sub32(value,I32(dc,BBK_DC_AT(logical_x)+axis))*(unsigned)I32(dc,BBK_DC_AT(viewport_width)+axis);
    return add32(add32((int)native_runtime_map_divide(product,(unsigned)I32(dc,BBK_DC_AT(logical_width)+axis)),I32(dc,BBK_DC_AT(bounds.left)+axis)),I32(dc,BBK_DC_AT(viewport_x)+axis));
}
FN(native_gui_gal_BitsPerPixel)
int native_gui_gal_BitsPerPixel(struct T_GAL_GraphicContext *gc)
{return ((const volatile int*)gc)[5];}
FN(native_gui_MoveTo)
void native_gui_MoveTo(int handle,int x,int y)
{volatile DC *dc=screen_if_zero((volatile DC*)(unsigned)handle);I32(dc,BBK_DC_AT(pen_x))=x;I32(dc,BBK_DC_AT(pen_y))=y;}
FN(native_gui_LineTo)
void native_gui_LineTo(int handle,int x,int y)
{
    volatile DC *dc=screen_if_zero((volatile DC*)(unsigned)handle);
    int old_x=I32(dc,BBK_DC_AT(pen_x)),old_y=I32(dc,BBK_DC_AT(pen_y));I32(dc,BBK_DC_AT(pen_x))=x;I32(dc,BBK_DC_AT(pen_y))=y;
    if(handle&&dc->flags==0x82u&&!native_gui_internal_RefreshDCClip(dc,0))return;
    x=outline_map(dc,x,0);y=outline_map(dc,y,4);old_x=outline_map(dc,old_x,0);old_y=outline_map(dc,old_y,4);
    Rect bound={old_x,old_y,x,y};native_gui_NormalizeRect(&bound);native_gui_InflateRect(&bound,1,1);
    if(!native_gui_IntersectRect(&bound,&bound,&dc->effective.bound))return;
    volatile GC *gc=(volatile GC*)dc->gc;unsigned saved;native_gui_gal_output->get_foreground(gc,&saved);
    if(native_gui_gal_output->set_foreground)native_gui_gal_output->set_foreground(gc,D32(dc,BBK_DC_AT(pen_colour)));
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        if(!native_gui_DoesIntersect(&bound,&node->rect))continue;
        native_gui_gal_output->set_clipping(gc,node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
        if(old_y==y){int first=old_x>x?x:old_x;int last=old_x>x?old_x:x;
            native_gui_gal_output->draw_hline(gc,first,y,add32(sub32(last,first),1),D32(dc,BBK_DC_AT(pen_colour)));}
        else native_gui_gal_output->line(gc,old_x,old_y,x,y,D32(dc,BBK_DC_AT(pen_colour)));
    }
    if(native_gui_gal_output->set_foreground)native_gui_gal_output->set_foreground(gc,saved);
}
FN(native_gui_Rectangle)
void native_gui_Rectangle(int handle,int left,int top,int right,int bottom)
{
    volatile DC *dc=screen_if_zero((volatile DC*)(unsigned)handle);
    if(handle&&dc->flags==0x82u&&!native_gui_internal_RefreshDCClip(dc,0))return;
    left=outline_map(dc,left,0);top=outline_map(dc,top,4);right=outline_map(dc,right,0);bottom=outline_map(dc,bottom,4);
    Rect bound={left,top,right,bottom};native_gui_NormalizeRect(&bound);
    if(!native_gui_IntersectRect(&bound,&bound,&dc->effective.bound))return;
    volatile GC *gc=(volatile GC*)dc->gc;unsigned saved;native_gui_gal_output->get_foreground(gc,&saved);
    if(native_gui_gal_output->set_foreground)native_gui_gal_output->set_foreground(gc,D32(dc,BBK_DC_AT(pen_colour)));
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        if(!native_gui_DoesIntersect(&bound,&node->rect))continue;
        native_gui_gal_output->set_clipping(gc,node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
        native_gui_gal_output->rectangle(gc,left,top,right,bottom,D32(dc,BBK_DC_AT(pen_colour)));
    }
    if(native_gui_gal_output->set_foreground)native_gui_gal_output->set_foreground(gc,saved);
}
