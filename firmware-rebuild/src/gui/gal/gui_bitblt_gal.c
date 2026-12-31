/* SPDX-License-Identifier: Apache-2.0 */
#include "raster_pixel.h"
#include "native_gui_bitblt.h"
static int plus(int a,int b){return (int)((u32)a+(u32)b);}
static int minus(int a,int b){return (int)((u32)a-(u32)b);}
static int last(int first,int size){return minus(plus(first,size),1);}
/* Shared geometric policy; the same-GC entry has the original strict upper
 * clip-edge check, whereas CrossBlit accepts the inclusive maximum. */
static int clipped(volatile GC *src,volatile GC *dst,int *sx,int *sy,int *w,int *h,int *dx,int *dy,int same)
{
    if(*w<=0||*h<=0||*sx>=src->width||last(*sx,*w)<0||*sy>=src->height||last(*sy,*h)<0)return 0;
    if(*sx<0){*dx=minus(*dx,*sx);*w=plus(*w,*sx);*sx=0;}
    if(*sy<0){*dy=minus(*dy,*sy);*h=plus(*h,*sy);*sy=0;}
    if(last(*sx,*w)>=src->width)*w=minus(src->width,*sx);
    if(last(*sy,*h)>=src->height)*h=minus(src->height,*sy);
    if(dst->clipping){
        if(last(*dx,*w)<dst->min_x||*dx>dst->max_x||last(*dy,*h)<dst->min_y||*dy>dst->max_y)return 0;
        if(*dx<dst->min_x){int amount=minus(dst->min_x,*dx);*sx=plus(*sx,amount);*w=minus(*w,amount);*dx=dst->min_x;}
        if(last(*dx,*w)>dst->max_x)*w=plus(minus(dst->max_x,*dx),1);
        if(*dy<dst->min_y){int amount=minus(dst->min_y,*dy);*sy=plus(*sy,amount);*h=minus(*h,amount);*dy=dst->min_y;}
        if(last(*dy,*h)>dst->max_y)*h=plus(minus(dst->max_y,*dy),1);
    }else{
        if(last(*dx,*w)<0||*dx>=dst->width||last(*dy,*h)<0||*dy>=dst->height)return 0;
        if(*dx<0){*sx=minus(*sx,*dx);*w=plus(*w,*dx);*dx=0;}
        if(last(*dx,*w)>=dst->width)*w=minus(dst->width,*dx);
        if(*dy<0){*sy=minus(*sy,*dy);*h=plus(*h,*dy);*dy=0;}
        if(last(*dy,*h)>=dst->height)*h=minus(dst->height,*dy);
    }
    if(*w<=0||*h<=0||*sx<0||last(*sx,*w)>=src->width||*sy<0||last(*sy,*h)>=src->height)return 0;
    if(dst->clipping){
        if(*dx<dst->min_x||*dy<dst->min_y)return 0;
        if(same){if(last(*dx,*w)>=dst->max_x||last(*dy,*h)>=dst->max_y)return 0;}
        else if(last(*dx,*w)>dst->max_x||last(*dy,*h)>dst->max_y)return 0;
    }else if(*dx<0||last(*dx,*w)>=dst->width||*dy<0||last(*dy,*h)>=dst->height)return 0;
    return 1;
}
FN(native_gui_gal_CopyBox)
int native_gui_gal_CopyBox(volatile GC *gc,int x,int y,int width,int height,int nx,int ny)
{
    if(!clipped(gc,gc,&x,&y,&width,&height,&nx,&ny,1))return -1;
    gc->copy_box(gc,x,y,width,height,nx,ny);return 0;
}
FN(native_gui_gal_CrossBlit)
int native_gui_gal_CrossBlit(volatile GC *src,int sx,int sy,int width,int height,volatile GC *dst,int dx,int dy)
{
    if(src==dst)return native_gui_gal_CopyBox(src,sx,sy,width,height,dx,dy);
    if(!clipped(src,dst,&sx,&sy,&width,&height,&dx,&dy,0))return -1;
    src->blit(dst,dx,dy,width,height,src,sx,sy);return 0;
}
