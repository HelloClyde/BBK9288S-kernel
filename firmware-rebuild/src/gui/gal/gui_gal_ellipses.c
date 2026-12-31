/* SPDX-License-Identifier: Apache-2.0
 * T_GAL_Output methods 196, 200 and 204. Restore foreground even on a
 * fully clipped ellipse. The raster GC and SDK GC share the same address. */
#include "native_gui_raster_lines.h"
void native_gui_gc_DrawEllipse(volatile GC*,int,int,int,int);
void native_gui_gc_DrawEllipseArc(volatile GC*,int,int,int,int,int,int,int,int);
void native_gui_gc_FillEllipseArc(volatile GC*,int,int,int,int,int,int,int,int);

FN(native_gui_gal_DrawEllipse)
int native_gui_gal_DrawEllipse(SDKGC *handle,int x,int y,int rx,int ry,u32 pixel)
{
    volatile GC *gc=(volatile GC*)handle;
    u32 previous;
    native_gui_gal_GetFgColor(gc,&previous);
    native_gui_gal_SetFgColor(gc,pixel);
    native_gui_gc_DrawEllipse(gc,x,y,rx,ry);
    native_gui_gal_SetFgColor(gc,previous);
    return 0;
}

FN(native_gui_gal_DrawEllipseArc)
int native_gui_gal_DrawEllipseArc(SDKGC *handle,int x,int y,int rx,int ry,
                                  int x1,int y1,int x2,int y2,u32 pixel)
{
    volatile GC *gc=(volatile GC*)handle;
    u32 previous;
    native_gui_gal_GetFgColor(gc,&previous);
    native_gui_gal_SetFgColor(gc,pixel);
    native_gui_gc_DrawEllipseArc(gc,x,y,rx,ry,x1,y1,x2,y2);
    native_gui_gal_SetFgColor(gc,previous);
    return 0;
}

FN(native_gui_gal_FillEllipseArc)
int native_gui_gal_FillEllipseArc(SDKGC *handle,int x,int y,int rx,int ry,
                                  int x1,int y1,int x2,int y2,u32 pixel)
{
    volatile GC *gc=(volatile GC*)handle;
    u32 previous;
    native_gui_gal_GetFgColor(gc,&previous);
    native_gui_gal_SetFgColor(gc,pixel);
    native_gui_gc_FillEllipseArc(gc,x,y,rx,ry,x1,y1,x2,y2);
    native_gui_gal_SetFgColor(gc,previous);
    return 0;
}
