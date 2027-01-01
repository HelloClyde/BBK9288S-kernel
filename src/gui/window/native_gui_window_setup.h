/* SPDX-License-Identifier: Apache-2.0
 * Shared field writes performed by both C33 window constructors. */
#ifndef NATIVE_GUI_WINDOW_SETUP_H
#define NATIVE_GUI_WINDOW_SETUP_H
#include "native_gui_lifecycle.h"
#include "native_gui_z_order.h"
#include "native_gui_window_style.h"

/* Standalone clip storage for a child carrying WS_EX_CTRLASMAINWIN.
 * The main window embeds the same two fields at the end of its allocation. */
enum { NATIVE_GUI_VISIBLE_BYTES =
    sizeof(native_gui_main_fields)-offsetof(native_gui_main_fields,visible) };
_Static_assert(NATIVE_GUI_VISIBLE_BYTES==sizeof(native_gui_region_fields)+sizeof(native_u32),
               "visible region and version word");

/* An absent bar has only its status byte set. Keep this distinction and
 * read style separately for the two bars, in vertical-first order. */
static inline __attribute__((always_inline))
void native_gui_setup_bar(volatile native_scrollbar_state *bar,unsigned installed)
{
    if(installed){
        bar->minimum=0;
        bar->maximum=100;
        bar->position=0;
        bar->page=0;
        bar->thumb_position=0;
        bar->thumb_length=10;
        bar->flags=0;
    }else bar->flags=3;
}
static inline __attribute__((always_inline))
void native_gui_setup_bars(volatile native_gui_window_fields *window)
{
    native_gui_setup_bar(&window->vertical,window->style&BBK_WS_VSCROLL);
    native_gui_setup_bar(&window->horizontal,window->style&BBK_WS_HSCROLL);
}
#endif
