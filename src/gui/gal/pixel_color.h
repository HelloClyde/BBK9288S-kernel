#ifndef PRIVATE_PIXEL_COLOR_H
#define PRIVATE_PIXEL_COLOR_H
#include "raster_pixel.h"
static inline ColorMapper gc_color_mapper(volatile GC *gc)
{return gc->map_color;}
#endif
