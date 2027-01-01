/* SPDX-License-Identifier: Apache-2.0
 * The four scan maps live in RomInputResources. Extended scans start
 * at index 1 because scan 58 is handled by the primary map.
 */
#ifndef NATIVE_KEY_TABLES_H
#define NATIVE_KEY_TABLES_H
#include "native_rom_tail_views.h"

#define BBK_KEY_MAP(field) ((const unsigned char *)BBK_ROM_INPUT(field))
enum {
    BBK_LAST_PRIMARY_SCAN = sizeof(native_rom_input_resources.keys) - 1,
    BBK_LAST_SCAN = BBK_LAST_PRIMARY_SCAN + sizeof(native_rom_input_resources.extended) - 1
};
_Static_assert(BBK_LAST_PRIMARY_SCAN == 58 && BBK_LAST_SCAN == 98, "keyboard scan limits");
_Static_assert(sizeof(native_rom_input_resources.modified) == BBK_LAST_PRIMARY_SCAN + 1,
               "modified scan map");
_Static_assert(sizeof(native_rom_input_resources.extended_modified) ==
               sizeof(native_rom_input_resources.extended), "extended scan map");
#endif
