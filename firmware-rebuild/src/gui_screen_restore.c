/* SPDX-License-Identifier: Apache-2.0 - owned physical saved-screen data. */
#include "paint_abi.h"
#include "native_gui_menu_support.h"
#include "native_runtime.h"
struct T_GAL_GraphicContext;
typedef struct {
    struct T_GAL_GraphicContext *physical;
    int bytes,bits,width,height;
    unsigned opaque20[12];
    int (*set_clipping)(struct T_GAL_GraphicContext*,int,int,int,int);
    unsigned opaque72[14];
    int (*put_box)(struct T_GAL_GraphicContext*,int,int,int,int,void*);
} ScreenRestoreOutput;
_Static_assert(__builtin_offsetof(ScreenRestoreOutput,set_clipping)==68&&__builtin_offsetof(ScreenRestoreOutput,put_box)==128,"physical output slots");
static volatile ScreenRestoreOutput *output(void)
{return(volatile ScreenRestoreOutput*)native_gui_gal_output;}
FN(native_gui_SaveCoveredScreenBox)
void *native_gui_SaveCoveredScreenBox(int x,int y,int width,int height)
{
    unsigned bytes=(unsigned)width*(unsigned)height*(unsigned)output()->bytes;
    void *pixels=(void*)native_runtime_malloc(bytes);
    if(pixels)native_gui_SaveScreenBox(x,y,width,height,(unsigned)pixels);
    return pixels;
}
FN(native_gui_PutSavedBoxOnScreen)
void native_gui_PutSavedBoxOnScreen(int x,int y,int width,int height,void *pixels)
{
    volatile ScreenRestoreOutput *gal=output();
    int maxx=(int)((unsigned)gal->width-1u),maxy=(int)((unsigned)gal->height-1u);
    gal->set_clipping(gal->physical,0,0,maxx,maxy);
    gal=output();gal->put_box(gal->physical,x,y,width,height,pixels);
}
