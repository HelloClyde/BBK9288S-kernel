/* GAL policy: validate extents, clip local values and execute real GC methods. */
#include "native_gui_raster_lines.h"
FN(native_gui_gal_FillRect)
int native_gui_gal_FillRect(volatile GC *gc,int x,int y,int width,int height,u32 color)
{
    if(width<=0||height<=0)return -1;
    if(!native_gui_gc_ClipBox(gc,&x,&y,&width,&height))return 0;
    RawFill fill=(RawFill)method(gc,104);fill(gc,x,y,width,height,color);return 0;
}
FN(native_gui_gal_DrawHLine)
int native_gui_gal_DrawHLine(volatile GC *gc,int x,int y,int width,u32 color)
{
    if(width<=0)return -1;
    if(!native_gui_gc_ClipHLine(gc,&x,&y,&width))return 0;
    RawAxis draw=(RawAxis)method(gc,116);draw(gc,x,y,width,color);return 0;
}
FN(native_gui_gal_DrawVLine)
int native_gui_gal_DrawVLine(volatile GC *gc,int x,int y,int height,u32 color)
{
    if(height<=0)return -1;
    if(!native_gui_gc_ClipVLine(gc,&x,&y,&height))return 0;
    RawAxis draw=(RawAxis)method(gc,128);draw(gc,x,y,height,color);return 0;
}
FN(native_gui_gal_DrawLine)
int native_gui_gal_DrawLine(volatile GC *gc,int x1,int y1,int x2,int y2,u32 color)
{
    u32 saved;native_gui_gal_GetFgColor(gc,&saved);native_gui_gal_SetFgColor(gc,color);
    native_gui_gc_DrawLine(gc,x1,y1,x2,y2,1);
    native_gui_gal_SetFgColor(gc,saved);return 0;
}
FN(native_gui_gal_DrawRect)
int native_gui_gal_DrawRect(volatile GC *gc,int x1,int y1,int x2,int y2,u32 color)
{
    u32 saved;native_gui_gal_GetFgColor(gc,&saved);native_gui_gal_SetFgColor(gc,color);
    native_gui_gc_DrawRect(gc,x1,y1,x2,y2);
    native_gui_gal_SetFgColor(gc,saved);return 0;
}
