/* SPDX-License-Identifier: Apache-2.0
 * GC circle midpoint iteration and eight reflections in original order. */
#include "native_gui_raster_lines.h"
_Static_assert(__builtin_offsetof(GC,foreground)==32 && __builtin_offsetof(GC,clipping)==40 &&
               __builtin_offsetof(GC,clip_point)==100,"native drawing fields");

static void circle_point(volatile GC *gc,int x,int y,u32 color,int clipped)
{
    if(!clipped || gc->clip_point(gc,x,y))
        gc->write_pixel(gc,x,y,color);
}

FN(native_gui_gc_CircleOctants)
void native_gui_gc_CircleOctants(volatile GC *gc,int a,int b,int x,int y,u32 color)
{
    int edge=a>b?a:b;
    int clipped=gc->clipping &&
        (sub32(x,edge)<gc->min_x || add32(x,edge)>=gc->max_x ||
         sub32(y,edge)<gc->min_y || add32(y,edge)>=gc->max_y);
    /* Coincident points are intentionally drawn again, including a==0. */
    circle_point(gc,add32(x,a),add32(y,b),color,clipped);
    circle_point(gc,sub32(x,a),add32(y,b),color,clipped);
    circle_point(gc,add32(x,a),sub32(y,b),color,clipped);
    circle_point(gc,sub32(x,a),sub32(y,b),color,clipped);
    circle_point(gc,add32(x,b),add32(y,a),color,clipped);
    circle_point(gc,sub32(x,b),add32(y,a),color,clipped);
    circle_point(gc,add32(x,b),sub32(y,a),color,clipped);
    circle_point(gc,sub32(x,b),sub32(y,a),color,clipped);
}

FN(native_gui_gc_DrawCircle)
void native_gui_gc_DrawCircle(volatile GC *gc,int x,int y,int radius)
{
    u32 color=gc->foreground;
    if(radius<=0){
        if(gc->clip_point(gc,x,y))gc->write_pixel(gc,x,y,color);
        return;
    }
    if(gc->clipping &&
       (add32(x,radius)<gc->min_x || sub32(x,radius)>=gc->max_x ||
        add32(y,radius)<gc->min_y || sub32(y,radius)>=gc->max_y))return;
    int a=0,b=radius,decision=sub32(1,radius);
    for(;;){
        native_gui_gc_CircleOctants(gc,a,b,x,y,color);
        if(a>=b)break;
        if(decision<0){
            decision=add32(add32(decision,3),add32(a,a));
        }else{
            int difference=sub32(a,b);
            decision=add32(add32(decision,5),add32(difference,difference));
            b=sub32(b,1);
        }
        a=add32(a,1);
    }
}
