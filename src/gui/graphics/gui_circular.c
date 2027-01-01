/* SPDX-License-Identifier: Apache-2.0
 * Native circular outlines. Only the origin is transformed. The radius
 * and both angular arguments reach the GAL unchanged. */
#include "paint_abi.h"
typedef struct raster_gc GC;
typedef struct T_GAL_GraphicContext SDKGC;
_Static_assert(offsetof(GALPrefix,get_foreground)==84 && offsetof(GALPrefix,set_foreground)==88,"GAL pen");

static int circular_coordinate(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    if(!D32(dc,BBK_DC_AT(map_mode)))return add32(value,I32(dc,BBK_DC_AT(bounds.left)+axis));
    unsigned distance=(unsigned)value-D32(dc,BBK_DC_AT(logical_x)+axis);
    unsigned product=distance*D32(dc,BBK_DC_AT(viewport_width)+axis);
    unsigned scaled=native_runtime_map_divide(product,D32(dc,BBK_DC_AT(logical_width)+axis));
    scaled+=D32(dc,BBK_DC_AT(bounds.left)+axis);
    return (int)(scaled+D32(dc,BBK_DC_AT(viewport_x)+axis));
}

INLINE void draw_circular(int handle,int x,int y,int radius,int arc,int first,int last)
{
    volatile DC *dc=screen_if_zero((volatile DC *)(unsigned)handle);
    if(handle && dc->flags==0x82u && !native_gui_internal_RefreshDCClip(dc,0))return;
    x=circular_coordinate(dc,x,0);
    y=circular_coordinate(dc,y,4);
    Rect bound={sub32(x,radius),sub32(y,radius),add32(x,radius),add32(y,radius)};
    /* The stock Circle path never normalizes an inverted radius. */
    if(arc)native_gui_NormalizeRect(&bound);
    bound.right=add32(bound.right,1);
    bound.bottom=add32(bound.bottom,1);
    if(!native_gui_IntersectRect(&bound,&bound,&dc->effective.bound))return;

    u32 saved;
    native_gui_gal_output->get_foreground((volatile GC *)dc->gc,&saved);
    __typeof__(native_gui_gal_output->set_foreground) set=native_gui_gal_output->set_foreground;
    if(set)set((volatile GC *)dc->gc,D32(dc,BBK_DC_AT(pen_colour)));
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        if(!native_gui_DoesIntersect(&bound,&node->rect))continue;
        volatile GALPrefix *gal=native_gui_gal_output;
        gal->set_clipping((volatile GC *)dc->gc,node->rect.left,node->rect.top,
                          sub32(node->rect.right,1),sub32(node->rect.bottom,1));
        volatile NativeGuiOutput *output=(volatile NativeGuiOutput *)native_gui_gal_output;
        if(arc)output->draw_arc((SDKGC *)dc->gc,x,y,first,last,radius,D32(dc,BBK_DC_AT(pen_colour)));
        else output->base.circle((SDKGC *)dc->gc,x,y,radius,D32(dc,BBK_DC_AT(pen_colour)));
    }
    set=native_gui_gal_output->set_foreground;
    if(set)set((volatile GC *)dc->gc,saved);
}

FN(native_gui_Circle)
void native_gui_Circle(int handle,int x,int y,int radius)
{
    draw_circular(handle,x,y,radius,0,0,0);
}

FN(native_gui_Arc)
void native_gui_Arc(int handle,int x,int y,int first,int last,int radius)
{
    draw_circular(handle,x,y,radius,1,first,last);
}
