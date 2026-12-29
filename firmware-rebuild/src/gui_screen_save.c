/* SPDX-License-Identifier: Apache-2.0 - original physical screen capture. */
#include "paint_abi.h"
FN(native_gui_SaveScreenBox)
void native_gui_SaveScreenBox(int x,int y,int width,int height,u32 pixels)
{
    volatile GALPrefix *gal=native_gui_gal_output;
    int (*capture)(struct T_GAL_GraphicContext*,int,int,int,int,void*)=gal->get_box;
    unsigned physical=gal->physical;
    capture((struct T_GAL_GraphicContext*)physical,x,y,width,height,(void*)pixels);
}
