/* SPDX-License-Identifier: Apache-2.0 - exact SDK GC property callbacks. */
#include "dc_abi.h"
FN(native_gui_gal_Width)
int native_gui_gal_Width(struct T_GAL_GraphicContext *handle)
{return *(const volatile int*)handle;}
FN(native_gui_gal_Height)
int native_gui_gal_Height(struct T_GAL_GraphicContext *handle)
{return *((const volatile int*)handle+1);}
FN(native_gui_gal_Colors)
int native_gui_gal_Colors(struct T_GAL_GraphicContext *handle)
{return *((const volatile int*)handle+15);}
