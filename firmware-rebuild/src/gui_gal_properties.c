/* SPDX-License-Identifier: Apache-2.0 - exact SDK GC property callbacks. */
#include "raster_pixel.h"
#undef FN
#include "dc_abi.h"
FN(native_gui_gal_Width)
int native_gui_gal_Width(struct T_GAL_GraphicContext *handle)
{return *(const volatile int*)((unsigned)handle+offsetof(struct raster_gc,width));}
FN(native_gui_gal_Height)
int native_gui_gal_Height(struct T_GAL_GraphicContext *handle)
{return *(const volatile int*)((unsigned)handle+offsetof(struct raster_gc,height));}
FN(native_gui_gal_Colors)
int native_gui_gal_Colors(struct T_GAL_GraphicContext *handle)
{return *(const volatile int*)((unsigned)handle+offsetof(struct raster_gc,colors));}
