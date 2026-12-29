#ifndef NATIVE_GUI_RASTER_LINES_H
#define NATIVE_GUI_RASTER_LINES_H
#include "native_gui_packed_rows.h"
int native_gui_gc_ClipHLine(volatile GC*,volatile int*,volatile int*,volatile int*);
int native_gui_gc_ClipVLine(volatile GC*,volatile int*,volatile int*,volatile int*);
int native_gui_gc_ClipBox(volatile GC*,volatile int*,volatile int*,volatile int*,volatile int*);
int native_gui_gal_FillRect(volatile GC*,int,int,int,int,u32);
int native_gui_gal_DrawHLine(volatile GC*,int,int,int,u32);
int native_gui_gal_DrawVLine(volatile GC*,int,int,int,u32);
int native_gui_gal_DrawLine(volatile GC*,int,int,int,int,u32);
int native_gui_gal_DrawRect(volatile GC*,int,int,int,int,u32);
void native_gui_gc_DrawHSpan(volatile GC*,int,int,int);
void native_gui_gc_DrawVSpan(volatile GC*,int,int,int);
void native_gui_gc_DrawRect(volatile GC*,int,int,int,int);
void native_gui_gc_DrawLine(volatile GC*,int,int,int,int,int);
#endif
