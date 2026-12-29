/* SPDX-License-Identifier: Apache-2.0
 * Stock angle conversion, quadrant traversal, and circular raster clipping. */
#include "native_gui_raster_lines.h"
#include "native_runtime_soft.h"
extern sf_u64 native_runtime_Cos(sf_u64);
extern sf_u64 native_runtime_Sin(sf_u64);
void native_gui_gc_ArcClipPixel(volatile GC *,int,int,u32);

static int projected_radius(int angle,int radius,int vertical)
{
    sf_u64 scaled=native_soft_double_div(native_soft_int_to_double(angle),0x4076800000000000ULL);
    sf_u64 radians=native_soft_double_mul(scaled,0x401921fb5442aaebULL);
    sf_u64 factor=vertical?native_runtime_Sin(radians):native_runtime_Cos(radians);
    /* Factory conversion rounds the radius to binary32 before promotion. */
    sf_u64 r=native_soft_float_to_double(native_soft_int_to_float(radius));
    return native_soft_double_to_int(native_soft_double_mul(r,factor));
}

static int quadrant(int x,int y,int cx,int cy)
{
    if(x>=cx)return y>cy?4:1;
    return y>=cy?3:2;
}

static sf_u32 slope(int x,int y,int cx,int cy)
{
    sf_u32 value=native_soft_int_to_float(sub32(y,cy));
    if(x!=cx)value=native_soft_float_div(value,native_soft_int_to_float(sub32(x,cx)));
    return value;
}

static int distance_error(int x,int y,int cx,int cy,int r2)
{
    unsigned dx=(unsigned)cx-(unsigned)x,dy=(unsigned)cy-(unsigned)y;
    int squared=(int)(dx*dx+dy*dy);
    return squared>r2?sub32(squared,r2):sub32(r2,squared);
}

FN(native_gui_gc_RasterArc)
void native_gui_gc_RasterArc(volatile GC *gc,int cx,int cy,int first,int last,int radius,u32 color)
{
    int r2=(int)((unsigned)radius*(unsigned)radius);
    int x=add32(cx,projected_radius(first,radius,0));
    int y=sub32(cy,projected_radius(first,radius,1));
    int end_x=add32(cx,projected_radius(last,radius,0));
    int end_y=sub32(cy,projected_radius(last,radius,1));
    int left=sub32(sub32(cx,radius),1),top=sub32(sub32(cy,radius),1);
    int right=add32(add32(cx,radius),1),bottom=add32(add32(cy,radius),1);
    PixelWrite plot=native_gui_gc_ArcClipPixel;
    if(gc->clipping){
        if(left>=gc->min_x && top>=gc->min_y && right<gc->max_x && bottom<gc->max_y)
            plot=gc->write_pixel;
    }else if(left>=0 && top>=0 && right<gc->width && bottom<gc->height)
        plot=gc->write_pixel;

    int part=quadrant(x,y,cx,cy);
    int stop=quadrant(end_x,end_y,cx,cy);
    sf_u32 limit=slope(end_x,end_y,cx,cy);
    int finished=0;
    do{
        plot(gc,x,y,color);
        /* Reaching an axis walks through the subsequent cases in order.
         * The fourth axis goes directly into the first candidate set. */
        if(part==1 && x==cx){if(stop==1)finished=1;part=2;}
        if(part==2 && y==cy){if(stop==2)finished=1;part=3;}
        if(part==3 && x==cx){if(stop==3)finished=1;part=4;}
        if(part==4 && y==cy){if(stop==4)finished=1;part=1;}

        int ax=x,ay=y,bx,by,dx=x,dy=y;
        if(part==1){
            ay=sub32(y,1);dx=sub32(x,1);bx=dx;by=ay;
        }else if(part==2){
            ax=sub32(x,1);dy=add32(y,1);bx=ax;by=dy;
        }else if(part==3){
            ay=add32(y,1);dx=add32(x,1);bx=dx;by=ay;
        }else{
            ax=add32(x,1);dy=sub32(y,1);bx=ax;by=dy;
        }
        int a=distance_error(ax,ay,cx,cy,r2);
        int b=distance_error(bx,by,cx,cy,r2);
        int d=distance_error(dx,dy,cx,cy,r2);
        /* The first winner is accepted without comparing against d. */
        if(a<=b){x=ax;y=ay;}
        else if(b<=d){x=bx;y=by;}
        else{x=dx;y=dy;}
        if(part==stop && native_soft_float_compare_wrapper_5(slope(x,y,cx,cy),limit)<=0)
            finished=1;
    }while(!finished);
    plot(gc,x,y,color);
}

FN(native_gui_gc_DrawArc)
void native_gui_gc_DrawArc(volatile GC *gc,int x,int y,int first,int last,int radius)
{
    int left=sub32(sub32(x,radius),1),top=sub32(sub32(y,radius),1);
    int right=add32(add32(x,radius),1),bottom=add32(add32(y,radius),1);
    if(gc->clipping){
        if(left>=gc->max_x || top>=gc->max_y || right<gc->min_x || bottom<gc->min_y)return;
    }else if(left>=gc->width || top>=gc->height || right<0 || bottom<0)return;
    native_gui_gc_RasterArc(gc,x,y,first,last,radius,gc->foreground);
}
