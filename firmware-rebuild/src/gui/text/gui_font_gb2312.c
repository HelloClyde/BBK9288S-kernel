/* SPDX-License-Identifier: Apache-2.0
 * 02031d00: the initialized GB2312 CharsetOps matcher. This record is
 * separate from the factory two-entry ISO/GBK font lookup list. */
#include "native_gui_font_rom.h"
#include "native_gui_font_lifecycle.h"

FONT_FN(native_gui_font_GB2312Matches)
unsigned native_gui_font_GB2312Matches(const unsigned char *s)
{
    /* Read up to sixteen bytes, irrespective of their encoding. The
     * original writes the NUL beyond name[16] on a full prefix. Give
     * the terminator its own byte as in the ISO/GBK matchers. */
    unsigned char name[17];
    unsigned n = 0;
    while (n < 16 && s[n]) {
        name[n] = (unsigned char)native_runtime_toupper(s[n]);
        ++n;
    }
    name[n] = 0;
    return native_runtime_strstr((unsigned)name, BBK_SYSTEM_NAME(gb)) &&
           native_runtime_strstr((unsigned)name, BBK_SYSTEM_NAME(number));
}
