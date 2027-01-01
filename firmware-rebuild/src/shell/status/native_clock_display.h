/* SPDX-License-Identifier: Apache-2.0
 * The locally generated RomClockDisplay record has one fixed physical
 * address in both layouts. Its first halfword follows the return delay
 * slot. Derive the views from the same record used by the data compiler. */
#ifndef NATIVE_CLOCK_DISPLAY_H
#define NATIVE_CLOCK_DISPLAY_H
#include "native_rom_tail.h"
#define BBK_CLOCK_ADDR(field) (0x2099016u + offsetof(struct RomClockDisplay,field))
#define BBK_CLOCK_DISPLAY (*(const volatile struct RomClockDisplay *)0x2099016u)
_Static_assert(sizeof(native_rom_clock_display.month_lengths[0])==26 &&
               sizeof(native_rom_clock_display.rtc_signature)==4 &&
               sizeof(native_rom_clock_display.mono_masks)==8 &&
               sizeof(native_rom_clock_display.expand_nibble)==16,
               "Clock and display lookup sizes");

/* For x < 0 the stock raster API can select slots 4..6. The physical
 * bytes at 0x02099080 are shared with the raw RTC month lookup. The
 * reduced and full builds retain this read-only region from the local
 * factory input. Its historical entries are never called. */
static inline unsigned char bbk_packed_pixel_mask(unsigned slot)
{
    return *(const volatile unsigned char *)((unsigned)&native_rom_clock_display.clear_pixel[0]+slot);
}
#endif
