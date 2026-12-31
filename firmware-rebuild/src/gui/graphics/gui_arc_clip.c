/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_raster_lines.h"
FN(native_gui_gc_ArcClipPixel)
void native_gui_gc_ArcClipPixel(volatile GC *gc,int x,int y,u32 color)
{
    if(gc->clip_point(gc,x,y))gc->write_pixel(gc,x,y,color);
}
