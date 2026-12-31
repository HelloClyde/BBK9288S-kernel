/* Packed 2-bit MSB-first pixels and their complete GAL point/clip service. */
#include "native_clock_display.h"
#include "raster_pixel.h"
static inline int add32(int a,int b){return (int)((u32)a+(u32)b);}
static inline int sub32(int a,int b){return (int)((u32)a-(u32)b);}
static inline int sx16(u32 v){return (int)(v&32767u)-(int)(v&32768u);}
static inline int asr2(int x){return (int)(((u32)x>>2)|(x<0?0xc0000000u:0));}

FN(native_gui_packed2_read_pixel)
void native_gui_packed2_read_pixel(volatile u8 *pixels,int x,int y,volatile u8 *out)
{
    u32 position=(u32)sx16((u32)y)*native_gui_fb_read_width+(u32)sx16((u32)x);
    u8 value=*(volatile u8*)((u32)pixels+(position>>2));
    *out=value;
    switch(position&3u){
    case 0:*out=value>>6;break;
    case 1:*out=*out>>4;break;
    case 2:*out=*out>>2;break;
    }
    *out=*out&3u;
}

/* Keep the native signed remainder and mask-ROM read even for a raw negative
 * x. Normal GAL callers reject out-of-range coordinates before reaching here.
 * Keep the physical mask byte address even when the slot exceeds three.
 */
static inline void put_packed(volatile u8 *address,u32 slot,u32 color)
{
    u32 value=*address;
    value&=bbk_packed_pixel_mask(slot);
    *address=(u8)(value|(color<<((slot*2u)&31u)));
}
static inline u32 pixel_slot(int x)
{
    int multiple=(int)((u32)(x<0?add32(x,3):x)&~3u);
    return (u8)sub32(3,sub32(x,multiple));
}
FN(native_gui_fb2_DrawPixel)
void native_gui_fb2_DrawPixel(volatile GC *gc,int x,int y,u32 color)
{
    color&=3u;
    if(native_gui_fb_shadow_enabled){
        u32 row=(u32)y*(u32)gc->pitch;
        volatile u8 *shadow=native_gui_fb_shadow_pixels;
        put_packed((volatile u8*)((u32)shadow+row+(u32)asr2(x)),pixel_slot(x),color);
    }
    u32 row=(u32)y*(u32)gc->pitch;
    volatile u8 *pixels=gc->pixels;
    put_packed((volatile u8*)((u32)pixels+row+(u32)asr2(x)),pixel_slot(x),color);
}
FN(native_gui_fb2_ReadPixel)
u32 native_gui_fb2_ReadPixel(volatile GC *gc,int x,int y)
{
    u8 value;
    native_gui_packed2_read_pixel(gc->pixels,x,y,&value);
    return value;
}
FN(native_gui_gal_SetClipping)
int native_gui_gal_SetClipping(volatile GC *gc,int left,int top,int right,int bottom)
{
    if(left<0||top<0||right>sub32(gc->width,1)||bottom>sub32(gc->height,1))return -1;
    gc->clipping=1;gc->min_x=left;gc->min_y=top;
    gc->max_x=add32(right,1);gc->max_y=add32(bottom,1);
    return 0;
}
FN(native_gui_gal_DisableClipping)
void native_gui_gal_DisableClipping(volatile GC *gc){gc->clipping=0;}
FN(native_gui_gal_EnableClipping)
void native_gui_gal_EnableClipping(volatile GC *gc)
{native_gui_gal_SetClipping(gc,0,0,sub32(gc->width,1),sub32(gc->height,1));}
FN(native_gui_gal_GetClipping)
int native_gui_gal_GetClipping(volatile GC *gc,volatile int *left,volatile int *top,volatile int *right,volatile int *bottom)
{
    *left=gc->min_x;*top=gc->min_y;
    *right=sub32(gc->max_x,1);*bottom=sub32(gc->max_y,1);
    return 0;
}
FN(native_gui_gc_ClipPoint)
int native_gui_gc_ClipPoint(volatile GC *gc,int x,int y)
{
    if(gc->clipping)return x>=gc->min_x && x<gc->max_x && y>=gc->min_y && y<gc->max_y;
    return x>=0 && x<gc->width && y>=0 && y<gc->height;
}
FN(native_gui_gal_DrawPixel)
int native_gui_gal_DrawPixel(volatile GC *gc,int x,int y,u32 color)
{
    if(native_gui_gc_ClipPoint(gc,x,y))gc->write_pixel(gc,x,y,color);
    return 0;
}
FN(native_gui_gal_GetPixel)
int native_gui_gal_GetPixel(volatile GC *gc,int x,int y,volatile u32 *out)
{
    if(x<0||x>=gc->width||y<0||y>=gc->height)return -1;
    *out=gc->read_pixel(gc,x,y);
    return 0;
}
