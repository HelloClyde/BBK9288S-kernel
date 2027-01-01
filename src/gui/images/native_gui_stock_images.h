/* SPDX-License-Identifier: Apache-2.0
 * Expanded two-mask icons are shared by the loader, painter and desktop.
 * Factory RAM initialization supplies the seven stock records. Default
 * bitmap setup writes entries [0,26), and the API accepts [0,30).
 */
#ifndef NATIVE_GUI_STOCK_IMAGES_H
#define NATIVE_GUI_STOCK_IMAGES_H
#include <stddef.h>

typedef struct native_icon_record {
    int width,height;
    void *and_bits,*xor_bits;
} NativeIcon;
_Static_assert(sizeof(NativeIcon)==16 && offsetof(NativeIcon,and_bits)==8 &&
               offsetof(NativeIcon,xor_bits)==12,"expanded icon layout");

enum { GUI_STOCK_BITMAP_COUNT=30, GUI_STOCK_ICON_COUNT=7 };
extern volatile unsigned native_gui_stock_bitmaps[GUI_STOCK_BITMAP_COUNT];
extern volatile NativeIcon native_gui_stock_icon_records[GUI_STOCK_ICON_COUNT];
extern volatile NativeIcon *volatile native_gui_stock_icons[GUI_STOCK_ICON_COUNT];
#endif

