#ifndef NATIVE_GUI_PIXEL_H
#define NATIVE_GUI_PIXEL_H
struct native_gui_device_context;
void native_gui_SetPixel(volatile struct native_gui_device_context*,int,int,unsigned);
void native_gui_SetPixelRGB(volatile struct native_gui_device_context*,int,int,int,int,int);
unsigned native_gui_GetPixel(volatile struct native_gui_device_context*,int,int);
void native_gui_GetPixelRGB(volatile struct native_gui_device_context*,int,int,volatile int*,volatile int*,volatile int*);
unsigned native_gui_RGB2Pixel(volatile struct native_gui_device_context*,int,int,int);
#include "native_gui_raster_calls.h"
#endif
