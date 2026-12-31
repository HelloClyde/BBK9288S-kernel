/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_raster_lines.h"
void native_gui_gc_DrawCircle(volatile GC *,int,int,int);

FN(native_gui_gal_DrawCircle)
int native_gui_gal_DrawCircle(SDKGC *handle,int x,int y,int radius,u32 color)
{
    volatile GC *gc=(volatile GC *)handle;
    u32 saved;
    native_gui_gal_GetFgColor(gc,&saved);
    native_gui_gal_SetFgColor(gc,color);
    native_gui_gc_DrawCircle(gc,x,y,radius);
    native_gui_gal_SetFgColor(gc,saved);
    return 0;
}
