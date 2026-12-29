/* SPDX-License-Identifier: Apache-2.0
 * Original round rectangle with a center point and signed extents. */
#include "native_gui_fillbox.h"
#include "gui_ellipse_common.h"
unsigned native_gui_SetBrushColor(unsigned,unsigned);

INLINE int half_signed(int value)
{
    return add32(value,(int)((unsigned)value>>31))>>1;
}

static void horizontal(volatile DC *dc,int x,int y,int size)
{
    native_gui_gal_output->draw_hline((volatile GC *)dc->gc,x,y,size,D32(dc,BBK_DC_AT(pen_colour)));
}
static void vertical(volatile DC *dc,int x,int y,int size)
{
    native_gui_gal_output->draw_vline((volatile GC *)dc->gc,x,y,size,D32(dc,BBK_DC_AT(pen_colour)));
}

FN(native_gui_DrawRoundRect)
void native_gui_DrawRoundRect(int handle,int logical_x,int logical_y,int width,int height,
                              int rx,int ry,unsigned fill)
{
    volatile DC *dc=screen_if_zero((volatile DC *)(unsigned)handle);
    if(handle && dc->flags==0x82u && !native_gui_internal_RefreshDCClip(dc,0))return;
    int x=ellipse_coordinate(dc,logical_x,0);
    int y=ellipse_coordinate(dc,logical_y,4);
    int hw=half_signed(width),hh=half_signed(height);
    int left=sub32(x,hw),right=add32(x,hw),top=sub32(y,hh),bottom=add32(y,hh);
    Rect bound={left,top,add32(right,1),add32(bottom,1)};
    native_gui_NormalizeRect(&bound);
    if(!native_gui_IntersectRect(&bound,&bound,&dc->effective.bound))return;
    u32 saved;
    native_gui_gal_output->get_foreground((volatile GC *)dc->gc,&saved);
    ellipse_pen(dc,0,0);
    int dx=add32(rx,rx),dy=add32(ry,ry);
    int row=sub32(width,dx),column=sub32(height,dy);
    int hx=half_signed(row),hy=half_signed(column);
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        if(!native_gui_DoesIntersect(&bound,&node->rect))continue;
        set_node_clip(dc,node);
        if(width<dx && height<dy){
            native_gui_Ellipse(handle,logical_x,logical_y,hw,hh,0,0,fill?1u:0u);
            break;
        }
        if(width<dx){
            int upper=sub32(y,hy),lower=add32(y,hy);
            sector(dc,x,upper,hw,ry,right,upper,x,top,fill);
            sector(dc,x,upper,hw,ry,x,top,left,upper,fill);
            sector(dc,x,lower,hw,ry,left,lower,x,bottom,fill);
            sector(dc,x,lower,hw,ry,x,bottom,right,lower,fill);
            if(fill){
                native_gui_SetBrushColor((u32)handle,D32(dc,BBK_DC_AT(pen_colour)));
                native_gui_FillBox(handle,sub32(logical_x,hw),sub32(logical_y,hy),
                                   add32(width,!(width&1)),column);
            }
            vertical(dc,left,upper,column);
            vertical(dc,right,upper,column);
        }else if(height<dy){
            int west=sub32(x,hx),east=add32(x,hx);
            sector(dc,west,y,rx,hh,west,top,left,y,fill);
            sector(dc,west,y,rx,hh,left,y,west,bottom,fill);
            sector(dc,east,y,rx,hh,east,bottom,right,y,fill);
            sector(dc,east,y,rx,hh,right,y,east,top,fill);
            if(fill){
                native_gui_SetBrushColor((u32)handle,D32(dc,BBK_DC_AT(pen_colour)));
                /* Factory uses half the input ry at 0x20224e8. */
                native_gui_FillBox(handle,sub32(logical_x,hx),sub32(logical_y,half_signed(ry)),
                                   row,add32(height,!(height&1)));
            }
            horizontal(dc,west,top,row);
            horizontal(dc,west,bottom,row);
        }else{
            int west=add32(left,rx),east=sub32(right,rx);
            int upper=add32(top,ry),lower=sub32(bottom,ry);
            sector(dc,east,upper,rx,ry,right,upper,east,top,fill);
            sector(dc,west,upper,rx,ry,west,top,left,upper,fill);
            sector(dc,west,lower,rx,ry,left,lower,west,bottom,fill);
            sector(dc,east,lower,rx,ry,east,bottom,right,lower,fill);
            if(fill){
                native_gui_SetBrushColor((u32)handle,D32(dc,BBK_DC_AT(pen_colour)));
                int start=sub32(logical_x,hx);
                native_gui_FillBox(handle,start,sub32(logical_y,hh),row,ry);
                native_gui_FillBox(handle,sub32(logical_x,hw),sub32(logical_y,hy),width,column);
                native_gui_FillBox(handle,start,sub32(add32(logical_y,hh),ry),row,ry);
                west=sub32(x,hx);
            }
            horizontal(dc,west,top,row);
            horizontal(dc,west,bottom,row);
            vertical(dc,left,upper,column);
            vertical(dc,right,upper,column);
        }
    }
    ellipse_pen(dc,saved,1);
}
