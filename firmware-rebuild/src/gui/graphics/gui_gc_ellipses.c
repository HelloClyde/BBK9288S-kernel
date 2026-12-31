/* SPDX-License-Identifier: Apache-2.0
 * The three factory rasterizers use the same 26.6 fixed point walk. An
 * ellipse arc is bounded by the two supplied points, not by angles. */
#include "native_gui_raster_lines.h"
#include "native_runtime_integer.h"
void native_gui_gc_ArcClipPixel(volatile GC*,int,int,u32);

typedef struct {
    volatile GC *gc;
    int cx,cy;
    PixelWrite write;
    u32 color;
    int left,top,right,bottom; /* inclusive arc endpoints */
    int ray_x,ray_y;
} Ellipse;

static int intersects(volatile GC *gc,int cx,int cy,int rx,int ry)
{
    int left=sub32(sub32(cx,rx),1), top=sub32(sub32(cy,ry),1);
    int right=add32(add32(cx,rx),1), bottom=add32(add32(cy,ry),1);
    if(gc->clipping)return left<gc->max_x && top<gc->max_y && right>=gc->min_x && bottom>=gc->min_y;
    return left<gc->width && top<gc->height && right>=0 && bottom>=0;
}

static PixelWrite select_writer(volatile GC *gc,int cx,int cy,int rx,int ry)
{
    int left=sub32(sub32(cx,rx),1), top=sub32(sub32(cy,ry),1);
    int right=add32(add32(cx,rx),1), bottom=add32(add32(cy,ry),1);
    if(gc->clipping){
        if(left>=gc->min_x && top>=gc->min_y && right<gc->max_x && bottom<gc->max_y)
            return gc->write_pixel;
    }else if(left>=0 && top>=0 && right<gc->width && bottom<gc->height)
        return gc->write_pixel;
    return native_gui_gc_ArcClipPixel;
}

static void arc_box(Ellipse *e,int x1,int y1,int x2,int y2)
{
    e->left=x1<x2?x1:x2;
    e->right=x1<x2?x2:x1;
    e->top=y1<y2?y1:y2;
    e->bottom=y1<y2?y2:y1;
}

/* Preserve the low word of the multiply before signed division. */
static int ratio(int value,int factor,int divisor)
{
    return (int)native_runtime_map_divide((u32)value*(u32)factor,(u32)divisor);
}

static void point(const Ellipse *e,int dx,int dy)
{
    int x=add32(e->cx,dx), y=add32(e->cy,dy);
    if(x<e->left || x>e->right || y<e->top || y>e->bottom)return;
    if(e->write){
        e->write(e->gc,x,y,e->color);
        return;
    }
    int start=e->cx;
    if(e->cy!=e->ray_y)
        start=add32(start,ratio(dy,sub32(e->cx,e->ray_x),sub32(e->cy,e->ray_y)));
    native_gui_gc_DrawLine(e->gc,start,y,x,y,1);
}

static void reflect(const Ellipse *e,int dx,int dy)
{
    point(e,dx,dy);
    if(dx)point(e,sub32(0,dx),dy);
    if(dy){
        point(e,dx,sub32(0,dy));
        if(dx)point(e,sub32(0,dx),sub32(0,dy));
    }
}

static void walk(const Ellipse *e,int rx,int ry)
{
    if(rx<=0)rx=1;
    if(ry<=0)ry=1;
    int wide=rx>ry,major=wide?rx:ry,minor=wide?ry:rx;
    int i=0,j=(int)((u32)major<<6);
    int a=65535,b=65535,c=65535,d=65535;
    do {
        int prev_a=a,prev_b=b,prev_c=c,prev_d=d;
        a=add32(i,32)>>6;
        b=add32(j,32)>>6;
        c=ratio(a,minor,major);
        d=ratio(b,minor,major);
        /* The previous b vs current b test avoids a duplicated diagonal. */
        if(wide){
            if((a!=prev_a||d!=prev_d)&&a<prev_b)reflect(e,a,d);
            if((b!=prev_b||c!=prev_c)&&a<b)reflect(e,b,c);
        }else{
            if((c!=prev_c||b!=prev_b)&&a<b)reflect(e,c,b);
            if((d!=prev_d||a!=prev_a)&&a<prev_b)reflect(e,d,a);
        }
        i=add32(i,(int)native_runtime_map_divide((u32)j,(u32)major));
        j=sub32(j,(int)native_runtime_map_divide((u32)i,(u32)major));
    }while(b>a);
}

FN(native_gui_gc_RasterEllipse)
void native_gui_gc_RasterEllipse(volatile GC *gc,int cx,int cy,int rx,int ry,u32 color)
{
    Ellipse e={gc,cx,cy,select_writer(gc,cx,cy,rx,ry),color,
               (-2147483647-1),(-2147483647-1),2147483647,2147483647,0,0};
    walk(&e,rx,ry);
}

FN(native_gui_gc_DrawEllipse)
void native_gui_gc_DrawEllipse(volatile GC *gc,int cx,int cy,int rx,int ry)
{
    if(intersects(gc,cx,cy,rx,ry))
        native_gui_gc_RasterEllipse(gc,cx,cy,rx,ry,gc->foreground);
}

FN(native_gui_gc_RasterEllipseArc)
void native_gui_gc_RasterEllipseArc(volatile GC *gc,int cx,int cy,int rx,int ry,
                                     int x1,int y1,int x2,int y2,u32 color)
{
    Ellipse e={gc,cx,cy,select_writer(gc,cx,cy,rx,ry),color};
    arc_box(&e,x1,y1,x2,y2);
    walk(&e,rx,ry);
}

FN(native_gui_gc_DrawEllipseArc)
void native_gui_gc_DrawEllipseArc(volatile GC *gc,int cx,int cy,int rx,int ry,
                                  int x1,int y1,int x2,int y2)
{
    if(intersects(gc,cx,cy,rx,ry))
        native_gui_gc_RasterEllipseArc(gc,cx,cy,rx,ry,x1,y1,x2,y2,gc->foreground);
}

FN(native_gui_gc_RasterFilledEllipseArc)
void native_gui_gc_RasterFilledEllipseArc(volatile GC *gc,int cx,int cy,int rx,int ry,
                                          int x1,int y1,int x2,int y2,u32 color)
{
    /* Factory passes the color here but DrawLine reads GC foreground. */
    (void)color;
    Ellipse e={gc,cx,cy,0,0};
    if((y1<y2 && y1<cy)||(y1>y2 && y1>cy)){
        int t=x1;x1=x2;x2=t;
        t=y1;y1=y2;y2=t;
    }
    arc_box(&e,x1,y1,x2,y2);
    e.ray_x=x2;
    e.ray_y=y2;
    walk(&e,rx,ry);
    /* Complete the wedge between the two radii, excluding the centre row. */
    int step=y1>cy?1:-1;
    for(int y=y1;y!=cy;y=sub32(y,step)){
        int dy=sub32(y,cy);
        int start=add32(cx,ratio(dy,sub32(cx,x1),sub32(cy,y1)));
        int end=add32(cx,ratio(dy,sub32(cx,x2),sub32(cy,y2)));
        native_gui_gc_DrawLine(gc,start,y,end,y,1);
    }
}

FN(native_gui_gc_FillEllipseArc)
void native_gui_gc_FillEllipseArc(volatile GC *gc,int cx,int cy,int rx,int ry,
                                  int x1,int y1,int x2,int y2)
{
    if(intersects(gc,cx,cy,rx,ry))
        native_gui_gc_RasterFilledEllipseArc(gc,cx,cy,rx,ry,x1,y1,x2,y2,gc->foreground);
}
