/* SPDX-License-Identifier: Apache-2.0 - mapped selection inversion and dotted lines. */
#include "native_rom_tail_views.h"
#include "paint_abi.h"
#undef FN
#include "native_gui_packed_operations.h"
#include "native_runtime_console.h"
#define GDI_FN(n) __attribute__((used,noinline,section(".c_" #n)))
int native_gui_bitmap_PixelStorageCompatible(const void*,int);
static int map_point(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    if(!I32(dc,BBK_DC_AT(map_mode)))return add32(value,I32(dc,BBK_DC_AT(bounds.left)+axis));
    unsigned product=(unsigned)sub32(value,I32(dc,BBK_DC_AT(logical_x)+axis))*(unsigned)I32(dc,BBK_DC_AT(viewport_width)+axis);
    int quotient=(int)native_runtime_map_divide(product,(unsigned)I32(dc,BBK_DC_AT(logical_width)+axis));
    return add32(add32(quotient,I32(dc,BBK_DC_AT(bounds.left)+axis)),I32(dc,BBK_DC_AT(viewport_x)+axis));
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
    if((unsigned)length&1u)size+=(unsigned)bytes;
    unsigned allocation=native_runtime_malloc(size);if(!allocation)return;
    u8 *buffer=(u8*)allocation;
    if(!native_gui_bitmap_PixelStorageCompatible(buffer,bytes)){
        native_runtime_printf((const char*)BBK_ROM_DRAW(public_draw.format),(const char*)BBK_ROM_DRAW(public_draw.invalid_destination));
        native_runtime_printf((const char*)BBK_ROM_DRAW(public_draw.format),(const char*)BBK_ROM_DRAW(public_draw.draw_dotted));
        return;
    }
    u8 *at=buffer;
    for(int offset=0;offset<(int)size;offset=add32(offset,bytes*2)){
        if(bytes==1){*at++=*(volatile u8*)((volatile u8*)dc+BBK_DC_AT(pen_colour));*at++=*(volatile u8*)((volatile u8*)dc+BBK_DC_AT(brush_colour));}
        else if(bytes==2){*(unsigned short*)at=*(volatile unsigned short*)((volatile u8*)dc+BBK_DC_AT(pen_colour));at+=2;*(unsigned short*)at=*(volatile unsigned short*)((volatile u8*)dc+BBK_DC_AT(brush_colour));at+=2;}
        else if(bytes==3){at[0]=*(volatile u8*)((volatile u8*)dc+BBK_DC_AT(pen_colour));at[1]=(u8)(D32(dc,BBK_DC_AT(pen_colour))>>8);at[2]=(u8)*(volatile unsigned short*)((volatile u8*)dc+BBK_DC_AT(pen_colour)+2);at+=3;at[0]=*(volatile u8*)((volatile u8*)dc+BBK_DC_AT(brush_colour));at[1]=(u8)(D32(dc,BBK_DC_AT(brush_colour))>>8);at[2]=(u8)*(volatile unsigned short*)((volatile u8*)dc+BBK_DC_AT(brush_colour)+2);at+=3;}
        else if(bytes==4){*(unsigned*)at=D32(dc,BBK_DC_AT(pen_colour));at+=4;*(unsigned*)at=D32(dc,BBK_DC_AT(brush_colour));at+=4;}
    }
    native_gui_PutSavedBoxOnDC((volatile DC*)(unsigned)handle,x,y,horizontal?length:1,horizontal?1:length,allocation);
    native_runtime_free(allocation);
}
