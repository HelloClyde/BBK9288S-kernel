/* SPDX-License-Identifier: Apache-2.0
 * 02031a72..02031b60. The clip method and the physical GC are fetched from
 * the live template. There is no fallback to a particular framebuffer.
 */
#include "native_screen_layout.h"
#include "native_boot_io.h"
#include "native_gui_boot.h"
#include "gui_gc_lifecycle.h"
int native_gui_SetDesktopRect(int,int,int,int);
typedef int (*SetGCClip)(volatile GC *,int,int,int,int);

BOOT_FN(native_dictionary_SetDesktopLayout)
int native_dictionary_SetDesktopLayout(unsigned mode)
{
    volatile struct BbkDisplayState *layout=(volatile struct BbkDisplayState *)BBK_LCD_MODE_ADDR;
    layout->mode=mode;
    layout->screen.width=mode ? BBK_LCD_ROWS : BBK_LCD_COLUMNS;
    layout->screen.height=mode ? BBK_LCD_COLUMNS : BBK_LCD_ROWS;
    unsigned width=layout->screen.width;
    BOOT_W(BBK_IO_BOARD_WIDTH)=width;
    unsigned height=layout->screen.height;
    BOOT_W(BBK_IO_BOARD_HEIGHT)=height;
    native_gui_output_template.base.width=(int)width;
    native_gui_output_template.base.height=(int)height;
    ((volatile GC *)native_gui_output_template.base.physical)->width=(int)width;
    ((volatile GC *)native_gui_output_template.base.physical)->height=(int)height;
    ((volatile GC *)native_gui_output_template.base.physical)->pitch=(int)width/4;
    volatile GC *gc=(volatile GC *)native_gui_output_template.base.physical;
    width=layout->screen.width;
    gc->virtual_width=(int)width;
    gc=(volatile GC *)native_gui_output_template.base.physical;
    height=layout->screen.height;
    gc->virtual_height=(int)height;
    SetGCClip clip=native_gui_output_template.base.set_clipping;
    gc=(volatile GC *)native_gui_output_template.base.physical;
    clip(gc,0,0,(int)(width-1),(int)(height-1));

    volatile __typeof__(native_gui_screen_dc) *screen=(volatile DC *)BBK_DC_SCREEN_ADDR;
    volatile Rect *bounds=R64(screen);
    bounds->left=0;
    bounds->top=0;
    width=layout->screen.width;
    bounds->right=(int)(width-1);
    height=layout->screen.height;
    bounds->bottom=(int)(height-1);
    return native_gui_SetDesktopRect(0,0,(int)width,(int)height);
}
