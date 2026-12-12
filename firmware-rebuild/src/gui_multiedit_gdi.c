/* SPDX-License-Identifier: Apache-2.0 - mapped selection inversion and dotted lines. */
#include "paint_abi.h"
#undef FN
#include "native_gui_packed_operations.h"
#include "native_runtime_console.h"
#define GDI_FN(n) __attribute__((used,noinline,section(".c_" #n)))
int native_gui_bitmap_PixelStorageCompatible(const void*,int);
static int map_point(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    if(!I32(dc,112))return add32(value,I32(dc,64+axis));
    unsigned product=(unsigned)sub32(value,I32(dc,132+axis))*(unsigned)I32(dc,124+axis);
    int quotient=(int)native_runtime_map_divide(product,(unsigned)I32(dc,140+axis));
    return add32(add32(quotient,I32(dc,64+axis)),I32(dc,116+axis));
}
GDI_FN(native_gui_ReverseScr)
void native_gui_ReverseScr(int handle,int left,int top,int right,int bottom)
{
    if(left>right || top>bottom)return;
    volatile DC *dc=handle?(volatile DC*)(unsigned)handle:&native_gui_screen_dc;
    left=map_point(dc,left,0);top=map_point(dc,top,4);right=map_point(dc,right,0);bottom=map_point(dc,bottom,4);
    if(native_gui_fb_shadow_enabled)native_gui_packed2_InvertPackedBox(native_gui_fb_shadow_pixels,left,top,right,bottom);
    volatile struct raster_gc *gc=(volatile struct raster_gc*)dc->gc;
    native_gui_packed2_InvertPackedBox(gc->pixels,left,top,right,bottom);
}
GDI_FN(native_gui_DrawHVDotLine)
void native_gui_DrawHVDotLine(int handle,int x,int y,int length,unsigned horizontal)
{
    if(length<=0)return;
    volatile DC *dc=handle?(volatile DC*)(unsigned)handle:&native_gui_screen_dc;
    int bytes=native_gui_gal_output->bytes_fn((volatile struct raster_gc*)dc->gc);
    unsigned size=(unsigned)length*(unsigned)bytes;
    if(size&1u)size+=(unsigned)bytes;
    unsigned allocation=native_runtime_malloc(size);if(!allocation)return;
    u8 *buffer=(u8*)allocation;
    if(!native_gui_bitmap_PixelStorageCompatible(buffer,bytes)){
        native_runtime_printf((const char*)0x2099c58,(const char*)0x2099c5c);
        native_runtime_printf((const char*)0x2099c58,(const char*)0x2099d2c);
        return;
    }
    u8 *at=buffer;
    for(int offset=0;offset<(int)size;offset=add32(offset,bytes*2)){
        if(bytes==1){*at++=*(volatile u8*)((volatile u8*)dc+48);*at++=*(volatile u8*)((volatile u8*)dc+32);}
        else if(bytes==2){*(unsigned short*)at=*(volatile unsigned short*)((volatile u8*)dc+48);at+=2;*(unsigned short*)at=*(volatile unsigned short*)((volatile u8*)dc+32);at+=2;}
        else if(bytes==3){at[0]=*(volatile u8*)((volatile u8*)dc+48);at[1]=(u8)(D32(dc,48)>>8);at[2]=(u8)*(volatile unsigned short*)((volatile u8*)dc+50);at+=3;at[0]=*(volatile u8*)((volatile u8*)dc+32);at[1]=(u8)(D32(dc,32)>>8);at[2]=(u8)*(volatile unsigned short*)((volatile u8*)dc+34);at+=3;}
        else if(bytes==4){*(unsigned*)at=D32(dc,48);at+=4;*(unsigned*)at=D32(dc,32);at+=4;}
    }
    native_gui_PutSavedBoxOnDC((volatile DC*)(unsigned)handle,x,y,horizontal?length:1,horizontal?1:length,allocation);
    native_runtime_free(allocation);
}
