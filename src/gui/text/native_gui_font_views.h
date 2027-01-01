/* SPDX-License-Identifier: Apache-2.0
 * Read registry slots through volatile views of their actual owners.
 * Charset callbacks may observe a newly installed registry on the next
 * iteration, so keep each individual slot read inside the loop.
 */
#ifndef NATIVE_GUI_FONT_VIEWS_H
#define NATIVE_GUI_FONT_VIEWS_H
#include "native_gui_font_lifecycle.h"

static inline int bbk_registered_font_count(void)
{
    volatile int *slot=&native_gui_font_count;
    return *slot;
}

static inline TextRawFontInfo *bbk_raw_fonts(void)
{
    TextRawFontInfo *volatile *slot=&native_gui_font_raw_records;
    return *slot;
}

static inline TextDevFont *bbk_device_fonts(void)
{
    TextDevFont *volatile *slot=&native_gui_font_dev_records;
    return *slot;
}
_Static_assert(sizeof(TextLogFont)==72 && offsetof(TextLogFont,sbc_devfont)==64 &&
               offsetof(TextLogFont,mbc_devfont)==68,"selected font device slots");
_Static_assert(sizeof(TextDevFont)==108 && sizeof(TextRawFontInfo)==24,
               "device and raw registry strides");
#endif
