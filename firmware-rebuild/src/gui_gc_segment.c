/* SPDX-License-Identifier: Apache-2.0
 * Factory integer line clipping. Intersections use the original segment
 * origin throughout, including a second pass on the same endpoint. */
#include "native_gui_raster_lines.h"
#include "native_runtime_integer.h"
int native_gui_font_Abs(int);

FN(native_gui_gc_FloorRatio)
int native_gui_gc_FloorRatio(int numerator,int denominator)
{
    unsigned n=(unsigned)numerator;
    unsigned d=(unsigned)denominator;
    if(denominator>0){
        if(numerator>0)return (int)native_runtime_map_divide(n,d);
        n=0u-n;
    }else{
        d=0u-d;
        if(numerator<=0)return (int)native_runtime_map_divide(0u-n,d);
    }
    unsigned q=0u-native_runtime_map_divide(n,d);
    if(native_runtime_signed_remainder(n,d))q--;
    return (int)q;
}

FN(native_gui_gc_CeilRatio)
int native_gui_gc_CeilRatio(int numerator,int denominator)
{
    if(denominator<=0){
        denominator=(int)(0u-(unsigned)denominator);
        numerator=~numerator;
    }else numerator=sub32(numerator,1);
    return add32(native_gui_gc_FloorRatio(numerator,denominator),1);
}

typedef struct {int left,top,right,bottom;} Limits;
enum {LEFT=1,RIGHT=2,TOP=4,BOTTOM=8};

static unsigned sides(int x,int y,const Limits *box)
{
    unsigned flags=x<box->left ? LEFT : x>box->right ? RIGHT : 0;
    if(y<box->top)flags|=TOP;
    else if(y>box->bottom)flags|=BOTTOM;
    return flags;
}

static int crossing(int delta,int axis,int other,int dominant,int same_sign,int high)
{
    unsigned twice=(unsigned)delta*2u;
    int divisor=(int)((unsigned)axis*2u);
    if(dominant){
        int rounded=(int)(twice*(unsigned)other+(unsigned)axis);
        return native_gui_gc_FloorRatio(rounded,divisor);
    }
    int edge=(int)((high?twice+1u:twice-1u)*(unsigned)other);
    if(same_sign)return sub32(native_gui_gc_CeilRatio(edge,divisor),high);
    return add32(native_gui_gc_FloorRatio(edge,divisor),high);
}

FN(native_gui_gc_ClipSegment)
int native_gui_gc_ClipSegment(volatile GC *gc,volatile int *x0,volatile int *y0,
        volatile int *x1,volatile int *y1,volatile int *start_changed,volatile int *end_changed)
{
    Limits box;
    if(gc->clipping){
        box.left=gc->min_x;box.top=gc->min_y;
        box.right=gc->max_x;box.bottom=gc->max_y;
    }else{
        box.left=box.top=0;
        box.right=sub32(gc->width,1);box.bottom=sub32(gc->height,1);
    }
    int ax=*x0,ay=*y0,bx=*x1,by=*y1;
    unsigned a=sides(ax,ay,&box),b=sides(bx,by,&box);
    if(!(a|b))return 1;
    if(a&b)return 0;
    int dx=sub32(bx,ax),dy=sub32(by,ay);
    int x_major=native_gui_font_Abs(dx)>native_gui_font_Abs(dy);
    int same_sign=(dx<0)==(dy<0);
    do{
        unsigned out=a?a:b;
        int x,y;
        if(out&(LEFT|RIGHT)){
            int high=!!(out&RIGHT);
            x=high?box.right:box.left;
            int shift=crossing(sub32(x,*x0),dx,dy,x_major,same_sign,high);
            y=add32(*y0,shift);
        }else{
            int high=!!(out&BOTTOM);
            y=high?box.bottom:box.top;
            int shift=crossing(sub32(y,*y0),dy,dx,!x_major,same_sign,high);
            x=add32(*x0,shift);
        }
        if(a){
            ax=x;ay=y;
            a=sides(x,y,&box);
            *start_changed=1;
        }else{
            bx=x;by=y;
            b=sides(x,y,&box);
            *end_changed=1;
        }
        if(a&b)return 0;
    }while(a|b);
    *x0=ax;*y0=ay;*x1=bx;*y1=by;
    return -1;
}

FN(native_gui_gc_ClipLine)
int native_gui_gc_ClipLine(volatile GC *gc,volatile int *x0,volatile int *y0,
                           volatile int *x1,volatile int *y1)
{
    int a=*x0,b=*x1;
    int c=*y0,d=*y1;
    if(a==b){
        /* In the point case R8 still holds X when R7 is loaded from it. */
        if(c==d)return native_gui_gc_ClipPoint(gc,a,a);
        volatile int *low=c>d?y1:y0;
        volatile int *high=c>d?y0:y1;
        int size=add32(sub32(*high,*low),1);
        int result=native_gui_gc_ClipVLine(gc,x0,low,&size);
        if(result==-1)*high=sub32(add32(*low,size),1);
        return result;
    }
    if(c==d){
        /* Horizontal inputs also go through the vertical clipping entry,
         * including its choice of the opposite endpoint's Y pointer. */
        volatile int *low=a>b?x1:x0;
        volatile int *high=a>b?x0:x1;
        int size=add32(sub32(*high,*low),1);
        int result=native_gui_gc_ClipVLine(gc,low,a>b?y0:y1,&size);
        if(result==-1)*high=sub32(add32(*low,size),1);
        return result;
    }
    int start,end;
    return native_gui_gc_ClipSegment(gc,x0,y0,x1,y1,&start,&end);
}
