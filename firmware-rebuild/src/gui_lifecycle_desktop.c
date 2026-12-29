/* SPDX-License-Identifier: Apache-2.0 */
#include "native_screen_layout.h"
#include "native_gui_stock_images.h"
#include "native_gui_core_resources.h"
#include "gui_lifecycle_internal.h"
#include "desktop_abi.h"
extern void (*volatile native_gui_idle_proc)(void);
LIFE_FN(native_gui_lifecycle_InitDesktopConfiguration)
unsigned native_gui_lifecycle_InitDesktopConfiguration(void){return 1;}
LIFE_FN(native_gui_lifecycle_InitDesktopState)
unsigned native_gui_lifecycle_InitDesktopState(void)
{
    if(!native_gui_lifecycle_InitDesktopConfiguration())return 0;
    native_gui_desk_capture=0;native_gui_desk_active=0;
    native_gui_desk_menu=0;native_gui_desk_pinned=0;native_gui_desk_help_window=0;
    return 1;
}
LIFE_FN(native_gui_lifecycle_InitDesktopCursors)
void native_gui_lifecycle_InitDesktopCursors(void)
{
    /* Addresses are original bitmap data records, not executable code. */
    native_gui_stock_bitmaps[0]=GUI_CONTROL_IMAGE(minimize);
    native_gui_stock_bitmaps[1]=GUI_CONTROL_IMAGE(maximize);
    native_gui_stock_bitmaps[2]=GUI_CONTROL_IMAGE(maximize);
    native_gui_stock_bitmaps[3]=GUI_CONTROL_IMAGE(close);
    native_gui_stock_bitmaps[4]=GUI_CONTROL_IMAGE(up);
    native_gui_stock_bitmaps[5]=GUI_CONTROL_IMAGE(up_alt);
    native_gui_stock_bitmaps[6]=GUI_CONTROL_IMAGE(down);
    native_gui_stock_bitmaps[7]=GUI_CONTROL_IMAGE(down_alt);
    native_gui_stock_bitmaps[8]=GUI_CONTROL_IMAGE(left);
    native_gui_stock_bitmaps[9]=GUI_CONTROL_IMAGE(left_alt);
    native_gui_stock_bitmaps[10]=GUI_CONTROL_IMAGE(right);
    native_gui_stock_bitmaps[11]=GUI_CONTROL_IMAGE(right_alt);
    native_gui_stock_bitmaps[12]=GUI_CONTROL_IMAGE(submenu);
    native_gui_stock_bitmaps[13]=GUI_CONTROL_IMAGE(submenu_selected);
    native_gui_stock_bitmaps[14]=GUI_CONTROL_IMAGE(submenu_disabled);
    native_gui_stock_bitmaps[15]=GUI_CONTROL_IMAGE(submenu_disabled);
    native_gui_stock_bitmaps[16]=GUI_CONTROL_IMAGE(check);
    native_gui_stock_bitmaps[17]=GUI_CONTROL_IMAGE(check_selected);
    native_gui_stock_bitmaps[18]=GUI_CONTROL_IMAGE(check_disabled);
    native_gui_stock_bitmaps[19]=GUI_CONTROL_IMAGE(check_disabled);
    native_gui_stock_bitmaps[20]=GUI_CONTROL_IMAGE(radio);
    native_gui_stock_bitmaps[21]=GUI_CONTROL_IMAGE(radio_selected);
    native_gui_stock_bitmaps[22]=GUI_CONTROL_IMAGE(radio_disabled);
    native_gui_stock_bitmaps[23]=GUI_CONTROL_IMAGE(radio_disabled);
    native_gui_stock_bitmaps[24]=GUI_CONTROL_IMAGE(control_glyphs);
    native_gui_stock_bitmaps[25]=GUI_CONTROL_IMAGE(list_checks);
}
LIFE_FN(native_gui_lifecycle_InitDesktopMetrics)
void native_gui_lifecycle_InitDesktopMetrics(void)
{
    native_gui_stock_icons[0]=&native_gui_stock_icon_records[0];
    native_gui_stock_icons[1]=&native_gui_stock_icon_records[1];
    native_gui_stock_icons[2]=&native_gui_stock_icon_records[2];
    native_gui_stock_icons[3]=&native_gui_stock_icon_records[3];
    native_gui_stock_icons[4]=&native_gui_stock_icon_records[4];
    native_gui_stock_icons[5]=&native_gui_stock_icon_records[5];
    native_gui_stock_icons[6]=&native_gui_stock_icon_records[6];
}
LIFE_FN(native_gui_lifecycle_InitDesktop)
unsigned native_gui_lifecycle_InitDesktop(void)
{
    native_gui_desk_preprocessor=0;LIFE_WORD(BBK_LCD_SHADOW_ENABLED_ADDR)=0;
    native_gui_screen_clip_state.region.head=0;
    native_gui_screen_clip_state.region.tail=0;
    native_gui_desk_InitZList(&native_gui_z_normal,0);
    native_gui_desk_InitZList(&native_gui_z_topmost,0);
    native_gui_InitBlockDataHeap(&native_gui_visible_clip_heap,20,16);
    native_gui_InitBlockDataHeap(&native_gui_window_clip_heap,20,32);
    if(!native_gui_lifecycle_InitDesktopState())return 0;
    native_gui_lifecycle_InitDesktopCursors();native_gui_lifecycle_InitDesktopMetrics();
    native_gui_desk_InitFilters();native_gui_desk_host_root=0;native_gui_idle_proc=0;
    return 1;
}

/* NOLOAD preserves untouched bitmap slots and the copied ROM record contents. */
__attribute__((used,aligned(4),section(".bss.native_gui_stock_bitmaps")))
__typeof__(native_gui_stock_bitmaps) native_gui_stock_bitmaps;
_Static_assert(sizeof(native_gui_stock_bitmaps)==120,"native_gui_stock_bitmaps extent");
__attribute__((used,aligned(4),section(".bss.native_gui_stock_icons")))
__typeof__(native_gui_stock_icons) native_gui_stock_icons;
_Static_assert(sizeof(native_gui_stock_icons)==28,"native_gui_stock_icons extent");
__attribute__((used,aligned(4),section(".bss.native_gui_stock_icon_records")))
__typeof__(native_gui_stock_icon_records) native_gui_stock_icon_records;
_Static_assert(sizeof(native_gui_stock_icon_records)==112,"native_gui_stock_icon_records extent");
