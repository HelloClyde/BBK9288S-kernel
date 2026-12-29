/* Exact native single-pixel color semantics, including palette quantization. */
#include "native_gui_rom_views.h"
#include "pixel_color.h"
FN(native_gui_gal_GetFgColor)
int native_gui_gal_GetFgColor(volatile GC *gc,volatile u32 *out){*out=gc->foreground;return 0;}
FN(native_gui_gal_SetFgColor)
int native_gui_gal_SetFgColor(volatile GC *gc,u32 color){gc->foreground=color;return 0;}
FN(native_gui_gal_MapColor)
u32 native_gui_gal_MapColor(volatile GC *gc,const volatile u8 *rgb)
{ColorMapper map=gc_color_mapper(gc);return map?map(gc,rgb):0xffffffffu;}
FN(native_gui_gal_UnmapPixel)
int native_gui_gal_UnmapPixel(volatile GC *gc,u32 pixel,volatile u8 *rgb)
{
    switch(gc->bpp){
    case 1:{u8 color=pixel?255:0;rgb[0]=color;rgb[1]=color;rgb[2]=color;break;}
    case 2:case 4:
        rgb[0]=*(const volatile u8*)((u32)GUI_SYSTEM_RGB+pixel*3u);
        rgb[1]=*(const volatile u8*)((u32)GUI_SYSTEM_RGB+pixel*3u+1);
        rgb[2]=*(const volatile u8*)((u32)GUI_SYSTEM_RGB+pixel*3u+2);break;
    case 8:rgb[0]=pixel&224u;rgb[1]=(pixel&28u)<<3;rgb[2]=pixel<<6;break;
    case 15:rgb[0]=(pixel>>7)&248u;rgb[1]=(pixel>>2)&248u;rgb[2]=pixel<<3;break;
    case 16:rgb[0]=(pixel>>8)&248u;rgb[1]=(pixel>>3)&252u;rgb[2]=pixel<<3;break;
    case 24:case 32:rgb[0]=pixel>>16;rgb[1]=pixel>>8;rgb[2]=pixel;break;
    }
    return 0;
}
FN(native_gui_fb_MapColor)
u32 native_gui_fb_MapColor(volatile GC *gc,const volatile u8 *rgb)
{
    switch(gc->bpp){
    case 1:return rgb[2]>128 && rgb[1]>128 && rgb[0]>128;
    case 2:{
        u32 value=(rgb[2]>63?1u:0u);
        if(rgb[1]>63)value+=2;
        if(rgb[0]>63)value+=4;
        if(rgb[2]>191 || rgb[1]>191 || rgb[0]>191)value+=4;
        if(rgb[2]>223 || rgb[1]>223 || rgb[0]>223)value+=4;
        return value>>2;
    }
    case 4:{
        if(rgb[2]==192 && rgb[1]==192 && rgb[0]==192)return 8;
        u32 value=(rgb[2]>63?1u:0u);
        if(rgb[1]>63)value+=2;
        if(rgb[0]>63)value+=4;
        if(rgb[2]>191 || rgb[1]>191 || rgb[0]>191)value+=8;
        return value;
    }
    case 8:return (rgb[0]&224u)|((rgb[1]&224u)>>3)|(rgb[2]>>6);
    case 15:return ((rgb[0]&248u)<<7)|((rgb[1]&248u)<<2)|(rgb[2]>>3);
    case 16:return ((rgb[0]&248u)<<8)|((rgb[1]&252u)<<3)|(rgb[2]>>3);
    case 24:case 32:return ((u32)rgb[0]<<16)|((u32)rgb[1]<<8)|rgb[2];
    default:return 0xffffffffu;
    }
}
