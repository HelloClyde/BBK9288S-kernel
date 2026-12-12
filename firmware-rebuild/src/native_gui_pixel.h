#ifndef NATIVE_GUI_PIXEL_H
#define NATIVE_GUI_PIXEL_H
struct native_gui_device_context;
struct raster_gc;
void native_gui_SetPixel(volatile struct native_gui_device_context*,int,int,unsigned);
void native_gui_SetPixelRGB(volatile struct native_gui_device_context*,int,int,int,int,int);
unsigned native_gui_GetPixel(volatile struct native_gui_device_context*,int,int);
void native_gui_GetPixelRGB(volatile struct native_gui_device_context*,int,int,volatile int*,volatile int*,volatile int*);
unsigned native_gui_RGB2Pixel(volatile struct native_gui_device_context*,int,int,int);
int native_gui_gal_GetFgColor(volatile struct raster_gc*,volatile unsigned*);
int native_gui_gal_SetFgColor(volatile struct raster_gc*,unsigned);
unsigned native_gui_gal_MapColor(volatile struct raster_gc*,const volatile unsigned char*);
int native_gui_gal_UnmapPixel(volatile struct raster_gc*,unsigned,volatile unsigned char*);
unsigned native_gui_fb_MapColor(volatile struct raster_gc*,const volatile unsigned char*);
void native_gui_packed2_read_pixel(volatile unsigned char*,int,int,volatile unsigned char*);
void native_gui_fb2_DrawPixel(volatile struct raster_gc*,int,int,unsigned);
unsigned native_gui_fb2_ReadPixel(volatile struct raster_gc*,int,int);
int native_gui_gal_SetClipping(volatile struct raster_gc*,int,int,int,int);
void native_gui_gal_DisableClipping(volatile struct raster_gc*);
void native_gui_gal_EnableClipping(volatile struct raster_gc*);
int native_gui_gal_GetClipping(volatile struct raster_gc*,volatile int*,volatile int*,volatile int*,volatile int*);
int native_gui_gc_ClipPoint(volatile struct raster_gc*,int,int);
int native_gui_gal_DrawPixel(volatile struct raster_gc*,int,int,unsigned);
int native_gui_gal_GetPixel(volatile struct raster_gc*,int,int,volatile unsigned*);
#endif
