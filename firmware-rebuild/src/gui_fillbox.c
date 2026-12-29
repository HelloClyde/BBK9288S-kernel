/* SPDX-License-Identifier: Apache-2.0
 * Original GDI solid fill: map the requested corners, intersect the effective
 * DC region, temporarily select its brush color and restore GC foreground.
 */
#include "paint_abi.h"
#include "native_gui_fillbox.h"
static int fill_map(volatile DC *dc,int coordinate,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return coordinate;
    if(!I32(dc,BBK_DC_AT(map_mode)))return add32(coordinate,I32(dc,BBK_DC_AT(bounds.left)+axis));
    unsigned product=(unsigned)sub32(coordinate,I32(dc,BBK_DC_AT(logical_x)+axis))*(unsigned)I32(dc,BBK_DC_AT(viewport_width)+axis);
    int quotient=(int)native_runtime_map_divide(product,(unsigned)I32(dc,BBK_DC_AT(logical_width)+axis));
    return add32(add32(quotient,I32(dc,BBK_DC_AT(bounds.left)+axis)),I32(dc,BBK_DC_AT(viewport_x)+axis));
}
FN(native_gui_FillBox)
void native_gui_FillBox(int handle,int x,int y,int width,int height)
{
    volatile DC *dc=handle?(volatile DC*)(unsigned)handle:&native_gui_screen_dc;
    if(handle&&D32(dc,BBK_DC_PREFIX(flags))==0x82u&&!native_gui_internal_RefreshDCClip(dc,0))return;
    int ex=add32(x,width),ey=add32(y,height);
    x=fill_map(dc,x,0);y=fill_map(dc,y,4);ex=fill_map(dc,ex,0);ey=fill_map(dc,ey,4);
    Rect area={x,y,sub32(ex,1),sub32(ey,1)};native_gui_NormalizeRect(&area);
    if(!native_gui_IntersectRect(&area,&area,&dc->effective.bound))return;
    unsigned foreground;native_gui_gal_output->get_foreground((volatile struct raster_gc*)dc->gc,&foreground);
    int (*set_foreground)(volatile struct raster_gc*,unsigned)=native_gui_gal_output->set_foreground;
    if(set_foreground)set_foreground((volatile struct raster_gc*)dc->gc,D32(dc,BBK_DC_AT(brush_colour)));
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        Rect clipped;
        if(native_gui_IntersectRect(&clipped,&area,&node->rect)){
            native_gui_gal_output->set_clipping((volatile struct raster_gc*)dc->gc,node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
            native_gui_gal_output->fill_box((volatile struct raster_gc*)dc->gc,clipped.left,clipped.top,
                add32(sub32(clipped.right,clipped.left),1),add32(sub32(clipped.bottom,clipped.top),1),D32(dc,BBK_DC_AT(brush_colour)));
        }
    }
    set_foreground=native_gui_gal_output->set_foreground;
    if(set_foreground)set_foreground((volatile struct raster_gc*)dc->gc,foreground);
}
