/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_ELLIPSE_COMMON_H
#define NATIVE_GUI_ELLIPSE_COMMON_H
#include "paint_abi.h"
typedef struct raster_gc GC;
typedef struct T_GAL_GraphicContext SDKGC;
static int ellipse_coordinate(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    if(!D32(dc,BBK_DC_AT(map_mode)))return add32(value,I32(dc,BBK_DC_AT(bounds.left)+axis));
    unsigned distance=(unsigned)value-D32(dc,BBK_DC_AT(logical_x)+axis);
    unsigned product=distance*D32(dc,BBK_DC_AT(viewport_width)+axis);
    unsigned scaled=native_runtime_map_divide(product,D32(dc,BBK_DC_AT(logical_width)+axis));
    scaled+=D32(dc,BBK_DC_AT(bounds.left)+axis);
    return (int)(scaled+D32(dc,BBK_DC_AT(viewport_x)+axis));
}
INLINE void set_node_clip(volatile DC *dc,volatile ClipNode *node)
{
    volatile GALPrefix *gal=native_gui_gal_output;
    gal->set_clipping((volatile GC *)dc->gc,node->rect.left,node->rect.top,
                      sub32(node->rect.right,1),sub32(node->rect.bottom,1));
}
INLINE void ellipse_pen(volatile DC *dc,u32 saved,int restore)
{
    __typeof__(native_gui_gal_output->set_foreground) set=native_gui_gal_output->set_foreground;
    if(set)set((volatile GC *)dc->gc,restore?saved:D32(dc,BBK_DC_AT(pen_colour)));
}
INLINE void oval(volatile DC *dc,int x,int y,int rx,int ry)
{
    volatile NativeGuiOutput *output=(volatile NativeGuiOutput *)native_gui_gal_output;
    output->draw_ellipse((SDKGC *)dc->gc,x,y,rx,ry,D32(dc,BBK_DC_AT(pen_colour)));
}
INLINE void sector(volatile DC *dc,int x,int y,int rx,int ry,int x1,int y1,int x2,int y2,unsigned fill)
{
    volatile NativeGuiOutput *output=(volatile NativeGuiOutput *)native_gui_gal_output;
    __typeof__(((NativeGuiOutput*)0)->draw_ellipse_arc) draw=fill?output->fill_ellipse_arc:output->draw_ellipse_arc;
    draw((SDKGC *)dc->gc,x,y,rx,ry,x1,y1,x2,y2,D32(dc,BBK_DC_AT(pen_colour)));
}
void native_gui_Ellipse(int,int,int,int,int,int,int,unsigned);
#endif
