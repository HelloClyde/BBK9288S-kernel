/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_raster_lines.h"
void native_gui_gc_DrawArc(volatile GC *,int,int,int,int,int);

FN(native_gui_gal_DrawArc)
int native_gui_gal_DrawArc(SDKGC *handle,int x,int y,int first,int last,int radius,u32 color)
{
    volatile GC *gc=(volatile GC *)handle;
    u32 saved;
    native_gui_gal_GetFgColor(gc,&saved);
    native_gui_gal_SetFgColor(gc,color);
    native_gui_gc_DrawArc(gc,x,y,first,last,radius);
    native_gui_gal_SetFgColor(gc,saved);
    return 0;
}
