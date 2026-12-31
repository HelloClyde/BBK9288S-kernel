/* SPDX-License-Identifier: Apache-2.0 - original physical screen capture. */
#include "paint_abi.h"
FN(native_gui_SaveScreenBox)
void native_gui_SaveScreenBox(int x,int y,int width,int height,u32 pixels)
{
    volatile GALPrefix *gal=native_gui_gal_output;
    __typeof__(((GALPrefix *)0)->get_box) capture=gal->get_box;
    SDKGC *physical=(SDKGC *)gal->physical;
    capture(physical,x,y,width,height,(void*)pixels);
}
