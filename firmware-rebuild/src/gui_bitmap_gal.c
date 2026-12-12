/* SPDX-License-Identifier: Apache-2.0
 * Inclusive GAL bitmap clipping retains the original source row stride. */
#include "native_gui_bitmap.h"
#include "native_gui_packed_rows.h"
#include "native_runtime.h"
#include "native_runtime_integer.h"
#include "native_gui_bitblt.h"
FN(native_gui_gal_BytesPerPixel)
int native_gui_gal_BytesPerPixel(volatile GC *gc){int n=add32(gc->bpp,7);if(n<0)n=add32(n,7);return (int)((u32)n>>3)|(n<0?(int)0xe0000000u:0);}
static int clip_bitmap(volatile GC *gc,int *x,int *y,int *w,int *h,u32 *buffer,int bytes,int stride)
{
    if(*w<=0||*h<=0)return 0;
    int clip=gc->clipping;
    int left=clip?gc->min_x:0,top=clip?gc->min_y:0;
    int right=clip?gc->max_x:sub32(gc->width,1),bottom=clip?gc->max_y:sub32(gc->height,1);
    if(sub32(add32(*x,*w),1)<left||*x>right||sub32(add32(*y,*h),1)<top||*y>bottom)return 0;
    if(*y<top){int delta=sub32(top,*y);*h=sub32(*h,delta);*buffer+=(u32)delta*(u32)stride;*y=top;}
    if(*x<left){int delta=sub32(left,*x);*w=sub32(*w,delta);*buffer+=(u32)delta*(u32)bytes;*x=left;}
    if(sub32(add32(*y,*h),1)>bottom)*h=add32(sub32(bottom,*y),1);
    if(sub32(add32(*x,*w),1)>right)*w=add32(sub32(right,*x),1);
    return 1;
}
FN(native_gui_gal_PutBox)
int native_gui_gal_PutBox(volatile GC *gc,int x,int y,int width,int height,void *buffer)
{
    int bytes=native_gui_gal_BytesPerPixel(gc),stride=(int)((u32)width*(u32)bytes);u32 p=(u32)buffer;
    if(!clip_bitmap(gc,&x,&y,&width,&height,&p,bytes,stride))return -1;
    gc->put_box(gc,x,y,width,height,(void*)p,stride);return 0;
}
FN(native_gui_gal_PutBoxMask)
int native_gui_gal_PutBoxMask(volatile GC *gc,int x,int y,int width,int height,void *buffer,u32 key)
{
    int bytes=native_gui_gal_BytesPerPixel(gc),stride=(int)((u32)width*(u32)bytes);u32 p=(u32)buffer;
    if(!clip_bitmap(gc,&x,&y,&width,&height,&p,bytes,stride))return -1;
    gc->put_box_mask(gc,x,y,width,height,(void*)p,stride,key);return 0;
}
FN(native_gui_gal_ScaleBox)
int native_gui_gal_ScaleBox(volatile GC *gc,int sw,int sh,void *source,int dw,int dh,void *destination)
{native_gui_bitmap_Scale(gc,sw,sh,source,dw,dh,destination);return 0;}
FN(native_gui_bitmap_Scale)
int native_gui_bitmap_Scale(volatile GC *gc,int sw,int sh,void *source,int dw,int dh,void *destination)
{
    if(dw==0||dh==0)return 0;
    u32 dx=native_runtime_map_divide(65536,(u32)dw)*(u32)sw;
    u32 dy=native_runtime_map_divide(65536,(u32)dh)*(u32)sh;
    int bytes=native_gui_gal_BytesPerPixel(gc);if(bytes<1||bytes>4)return 0;
    u32 phase=0,previous=0,dest=(u32)destination,row_bytes=(u32)dw*(u32)bytes;
    for(int y=0;y<dh;y++){
        unsigned row=(u32)((int)phase>>16);
        if(y&&row==previous)native_runtime_memcpy(dest,dest-row_bytes,row_bytes);
        else{
            u32 in=(u32)source+row*(u32)sw*(u32)bytes,pos=0;
            for(int x=0;x<dw;x++){
                u32 at=in+(u32)((int)pos>>16)*(u32)bytes;
                for(int b=0;b<bytes;b++)*(volatile u8*)(dest+(u32)x*(u32)bytes+(u32)b)=*(const volatile u8*)(at+(u32)b);
                pos+=dx;
            }
        }
        previous=row;phase+=dy;dest+=row_bytes;
    }
    return 0;
}
FN(native_gui_fb2_PutBox)
void native_gui_fb2_PutBox(volatile GC *gc,int x,int y,int width,int height,void *buffer,int stride)
{
    if(native_gui_fb_shadow_enabled)native_gui_packed2_PutBox(native_gui_fb_shadow_pixels,x,y,width,height,(const volatile u8*)buffer,stride);
    native_gui_packed2_PutBox(gc->pixels,x,y,width,height,(const volatile u8*)buffer,stride);
}
FN(native_gui_fb2_PutBoxMask)
void native_gui_fb2_PutBoxMask(volatile GC *gc,int x,int y,int width,int height,void *buffer,int stride,u32 key)
{
    const volatile u8 *source=(const volatile u8*)buffer;
    for(int row=0;row<height;row++){
        for(int col=0;col<width;col++){unsigned value=source[col];if(value!=key)native_gui_fb2_DrawPixel(gc,add32(x,col),y,value&3u);}
        source+=stride;y=add32(y,1);
    }
}
