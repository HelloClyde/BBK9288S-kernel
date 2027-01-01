/* SPDX-License-Identifier: Apache-2.0
 * Native GAL and 2bpp operations use the same raster context and unsigned
 * pixel values. A declaration does not require the context's full layout. */
#ifndef NATIVE_GUI_RASTER_CALLS_H
#define NATIVE_GUI_RASTER_CALLS_H
struct raster_gc;

int native_gui_gal_GetFgColor(volatile struct raster_gc *gc, volatile unsigned *out);
int native_gui_gal_SetFgColor(volatile struct raster_gc *gc, unsigned color);
unsigned native_gui_gal_MapColor(volatile struct raster_gc *gc, const volatile unsigned char *rgb);
int native_gui_gal_UnmapPixel(volatile struct raster_gc *gc, unsigned pixel, volatile unsigned char *rgb);
unsigned native_gui_fb_MapColor(volatile struct raster_gc *gc, const volatile unsigned char *rgb);

void native_gui_packed2_read_pixel(volatile unsigned char *pixels, int x, int y, volatile unsigned char *out);
void native_gui_fb2_DrawPixel(volatile struct raster_gc *gc, int x, int y, unsigned color);
unsigned native_gui_fb2_ReadPixel(volatile struct raster_gc *gc, int x, int y);
int native_gui_gal_DrawPixel(volatile struct raster_gc *gc, int x, int y, unsigned color);
int native_gui_gal_GetPixel(volatile struct raster_gc *gc, int x, int y, volatile unsigned *out);

int native_gui_gal_SetClipping(volatile struct raster_gc *gc, int left, int top, int right, int bottom);
void native_gui_gal_DisableClipping(volatile struct raster_gc *gc);
void native_gui_gal_EnableClipping(volatile struct raster_gc *gc);
int native_gui_gal_GetClipping(volatile struct raster_gc *gc, volatile int *left, volatile int *top,
                              volatile int *right, volatile int *bottom);
int native_gui_gc_ClipPoint(volatile struct raster_gc *gc, int x, int y);
#endif
