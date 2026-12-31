/* SPDX-License-Identifier: Apache-2.0
 * 02032e4a, GUI table +0x470. Preserve the original 16-byte matching
 * window while respecting the SDK callee-saved R0..R3 contract. The
 * factory NUL store just beyond that window could corrupt saved R0. */
#include "native_gui_font_rom.h"
#include "native_gui_font_lifecycle.h"
_Static_assert(offsetof(TextDevFont, sbc_next) == 96, "SBC font link");

FONT_FN(native_gui_SetSysType)
unsigned int native_gui_SetSysType(const unsigned char *type)
{
    unsigned char name[17];
    unsigned n = 0;
    while (n < 16 && type[n]) {
        name[n] = (unsigned char)native_runtime_toupper(type[n]);
        ++n;
    }
    name[n] = 0;

    /* Both tags can occur in a name. VBF always takes precedence.
     * The factory reads two links. A null final link is a valid result.
     * A missing base or first node is rejected before dereference. */
    if (native_runtime_strstr((unsigned)name, BBK_FONT_NAME(vbf_name))) {
        TextDevFont *base = native_gui_font_system_logfont.sbc_devfont;
        if (!base || !base->sbc_next) return 0;
        native_gui_font_system_logfont.sbc_devfont = base->sbc_next->sbc_next;
    } else if (native_runtime_strstr((unsigned)name, BBK_FONT_NAME(rbf_name))) {
        native_gui_font_system_logfont.sbc_devfont = native_gui_font_dev_records;
    } else {
        return 0;
    }
    return 1;
}
