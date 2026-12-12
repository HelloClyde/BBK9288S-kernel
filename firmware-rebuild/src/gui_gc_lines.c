/* Endpoint spans, rectangle edges and native Bresenham rasterization. */
#include "native_gui_raster_lines.h"
FN(native_gui_gc_DrawHSpan)
void native_gui_gc_DrawHSpan(volatile GC *gc,int x1,int x2,int y)
{
    if(x1>x2){int swap=x1;x1=x2;x2=swap;}
    if(gc->clipping){
        int low=gc->min_x;if(x2<low)return;
        int high=gc->max_x;if(x1>=high)return;
        int bound=gc->min_y;if(y<bound)return;
        bound=gc->max_y;if(y>bound)return;
        if(x1<low)x1=low;
        high=gc->max_x;if(x2>high)x2=high;
    }else{
        if(x2<0)return;
        int bound=gc->width;if(x1>=bound)return;
        if(y<0)return;
        bound=gc->height;if(y>=bound)return;
        if(x1<0)x1=0;
        bound=gc->width;if(x2>=bound)x2=sub32(bound,1);
    }
    int length=add32(sub32(x2,x1),1);u32 color=gc->foreground;
    RawAxis draw=(RawAxis)method(gc,116);draw(gc,x1,y,length,color);
}
FN(native_gui_gc_DrawVSpan)
void native_gui_gc_DrawVSpan(volatile GC *gc,int x,int y1,int y2)
{
    if(y1>y2){int swap=y1;y1=y2;y2=swap;}
    if(gc->clipping){
        int bound=gc->min_x;if(x<bound)return;
        bound=gc->max_x;if(x>bound)return;
        int low=gc->min_y;if(y2<low)return;
        int high=gc->max_y;if(y1>high)return;
        if(y1<low)y1=low;if(y2>high)y2=high;
    }else{
        if(x<0)return;
        int bound=gc->width;if(x>=bound)return;
        if(y2<0)return;
        bound=gc->height;if(y1>=bound)return;
        if(y1<0)y1=0;if(y2>=bound)y2=sub32(bound,1);
    }
    int length=add32(sub32(y2,y1),1);u32 color=gc->foreground;
    RawAxis draw=(RawAxis)method(gc,128);draw(gc,x,y1,length,color);
}
FN(native_gui_gc_DrawRect)
void native_gui_gc_DrawRect(volatile GC *gc,int x1,int y1,int x2,int y2)
{
    native_gui_gc_DrawHSpan(gc,x1,x2,y1);native_gui_gc_DrawHSpan(gc,x1,x2,y2);
    native_gui_gc_DrawVSpan(gc,x1,y1,y2);native_gui_gc_DrawVSpan(gc,x2,y1,y2);
}
static inline int magnitude(int value){return value<0?(int)(0u-(u32)value):value;}
static inline int half_truncated(int value)
{
    int adjusted=add32(value,(int)((u32)value>>31));
    return (int)(((u32)adjusted>>1)|(adjusted<0?0x80000000u:0));
}
static void draw_point(volatile GC *gc,int x,int y)
{
    ClipPoint clip=(ClipPoint)method(gc,100);
    if(clip(gc,x,y)){
        PixelWrite write=(PixelWrite)method(gc,108);u32 color=gc->foreground;
        write(gc,x,y,color);
    }
}
FN(native_gui_gc_DrawLine)
void native_gui_gc_DrawLine(volatile GC *gc,int x1,int y1,int x2,int y2,int draw_last)
{
    if(y1==y2){
        if(!draw_last){
            if(x1>x2){int high=x1;x1=add32(x2,1);x2=high;}
            else x2=sub32(x2,1);
        }
        native_gui_gc_DrawHSpan(gc,x1,x2,y1);return;
    }
    if(x1==x2){
        if(!draw_last){
            if(y1>y2){int high=y1;y1=add32(y2,1);y2=high;}
            else y2=sub32(y2,1);
        }
        native_gui_gc_DrawVSpan(gc,x1,y1,y2);return;
    }
    int dx=magnitude(sub32(x2,x1)),dy=magnitude(sub32(y2,y1));
    int step_x=x2>x1?1:-1,step_y=y2>y1?1:-1;
    draw_point(gc,x1,y1);
    if(dx>=dy){
        int error=half_truncated(dx);
        while(x1!=x2){
            x1=add32(x1,step_x);error=add32(error,dy);
            if(error>=dx){error=sub32(error,dx);y1=add32(y1,step_y);}
            draw_point(gc,x1,y1);
        }
    }else{
        int error=half_truncated(dy);
        while(y1!=y2){
            y1=add32(y1,step_y);error=add32(error,dx);
            if(error>=dy){error=sub32(error,dy);x1=add32(x1,step_x);}
            draw_point(gc,x1,y1);
        }
    }
}
