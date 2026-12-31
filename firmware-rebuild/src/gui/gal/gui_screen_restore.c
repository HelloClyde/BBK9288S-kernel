/* SPDX-License-Identifier: Apache-2.0 - owned physical saved-screen data. */
#include "paint_abi.h"
#include "native_gui_menu_support.h"
#include "native_runtime.h"
FN(native_gui_SaveCoveredScreenBox)
void *native_gui_SaveCoveredScreenBox(int x,int y,int width,int height)
{
    unsigned bytes=(unsigned)width*(unsigned)height*(unsigned)native_gui_gal_output->bytes;
    void *pixels=(void*)native_runtime_malloc(bytes);
    if(pixels)native_gui_SaveScreenBox(x,y,width,height,(unsigned)pixels);
    return pixels;
}
FN(native_gui_PutSavedBoxOnScreen)
void native_gui_PutSavedBoxOnScreen(int x,int y,int width,int height,void *pixels)
{
    volatile GALPrefix *gal=native_gui_gal_output;
    int maxx=(int)((unsigned)gal->width-1u),maxy=(int)((unsigned)gal->height-1u);
    gal->set_clipping((volatile struct raster_gc*)gal->physical,0,0,maxx,maxy);
    gal=native_gui_gal_output;
    gal->put_box((volatile struct raster_gc*)gal->physical,x,y,width,height,pixels);
}
