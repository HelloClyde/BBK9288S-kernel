#ifndef PRIVATE_PIXEL_COLOR_H
#define PRIVATE_PIXEL_COLOR_H
#include "raster_pixel.h"
typedef u32 (*ColorMapper)(volatile GC*,const volatile u8*);
extern const volatile u8 native_gui_color_palette[];
int native_gui_gal_GetFgColor(volatile GC*,volatile u32*);
int native_gui_gal_SetFgColor(volatile GC*,u32);
u32 native_gui_gal_MapColor(volatile GC*,const volatile u8*);
int native_gui_gal_UnmapPixel(volatile GC*,u32,volatile u8*);
u32 native_gui_fb_MapColor(volatile GC*,const volatile u8*);
static inline ColorMapper gc_color_mapper(volatile GC *gc)
{return (ColorMapper)(*(volatile u32*)((volatile u8*)gc+160));}
#endif
