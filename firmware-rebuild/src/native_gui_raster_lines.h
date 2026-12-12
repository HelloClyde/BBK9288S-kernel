#ifndef NATIVE_GUI_RASTER_LINES_H
#define NATIVE_GUI_RASTER_LINES_H
#include "native_gui_packed_rows.h"
int native_gui_gc_ClipHLine(volatile GC*,volatile int*,volatile int*,volatile int*);
int native_gui_gc_ClipVLine(volatile GC*,volatile int*,volatile int*,volatile int*);
int native_gui_gc_ClipBox(volatile GC*,volatile int*,volatile int*,volatile int*,volatile int*);
int native_gui_gal_GetFgColor(volatile GC*,volatile u32*);
int native_gui_gal_SetFgColor(volatile GC*,u32);
int native_gui_gal_FillRect(volatile GC*,int,int,int,int,u32);
int native_gui_gal_DrawHLine(volatile GC*,int,int,int,u32);
int native_gui_gal_DrawVLine(volatile GC*,int,int,int,u32);
int native_gui_gal_DrawLine(volatile GC*,int,int,int,int,u32);
int native_gui_gal_DrawRect(volatile GC*,int,int,int,int,u32);
void native_gui_gc_DrawHSpan(volatile GC*,int,int,int);
void native_gui_gc_DrawVSpan(volatile GC*,int,int,int);
void native_gui_gc_DrawRect(volatile GC*,int,int,int,int);
void native_gui_gc_DrawLine(volatile GC*,int,int,int,int,int);
typedef void (*RawFill)(volatile GC*,int,int,int,int,u32);
typedef void (*RawAxis)(volatile GC*,int,int,int,u32);
typedef int (*ClipPoint)(volatile GC*,int,int);
static inline u32 method(volatile GC *gc,unsigned offset)
{return *(volatile u32*)((volatile u8*)gc+offset);}
#endif
