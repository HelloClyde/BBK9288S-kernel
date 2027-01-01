/* SPDX-License-Identifier: Apache-2.0
 * The viewer saves its entry at 0x23874b0. Selecting a related item uses
 * another 548-byte record at 0x23876d4. Keep the following gap opaque.
 */
#ifndef NATIVE_DICTIONARY_NAVIGATION_RAM_H
#define NATIVE_DICTIONARY_NAVIGATION_RAM_H
#include "native_dictionary_record.h"
struct NativeDictionaryWindowRam {
    unsigned window, dc, config_file;
};
struct NativeDictionaryNavigationRam {
    native_dictionary_viewer_record saved[2];
    unsigned char reserved_78f8[548], level, reserved_7b1d[3];
    struct NativeDictionaryWindowRam ui;
    unsigned reserved_7b2c[2], search_enabled;
    unsigned char field_7b38, reserved_7b39[3];
};
extern volatile native_dictionary_viewer_record native_dictionary_saved_records[2];
extern volatile unsigned char native_dictionary_saved_level;
extern volatile struct NativeDictionaryWindowRam native_dictionary_windows;
extern volatile unsigned native_dictionary_search_enabled;
extern volatile unsigned char native_dictionary_field_7b38;

#define BBK_DICT_NAV_ADDR(m) (0x23874b0u+__builtin_offsetof(struct NativeDictionaryNavigationRam,m))
/* Use integer addressing on the dynamic path. Original code decrements
 * the level byte without checking an upper bound. */
#define BBK_DICT_RECORD_SLOT(n) (BBK_DICT_NAV_ADDR(saved)+(unsigned)(n)*sizeof(native_dictionary_viewer_record))
_Static_assert(sizeof(struct NativeDictionaryNavigationRam)==0x68c,"navigation record");
_Static_assert(BBK_DICT_NAV_ADDR(saved[0].line)==0x23874b2u && BBK_DICT_NAV_ADDR(saved[0].count536)==0x23876c8u,"record fields");
_Static_assert(BBK_DICT_NAV_ADDR(saved[0].cursor544)==0x23876d0u && BBK_DICT_RECORD_SLOT(1)==0x23876d4u,"selection");
_Static_assert(BBK_DICT_RECORD_SLOT(2)==0x23878f8u && BBK_DICT_NAV_ADDR(level)==0x2387b1cu,"record end");
_Static_assert(BBK_DICT_NAV_ADDR(ui.window)==0x2387b20u && BBK_DICT_NAV_ADDR(ui.dc)==0x2387b24u,"viewer");
_Static_assert(BBK_DICT_NAV_ADDR(ui.config_file)==0x2387b28u && BBK_DICT_NAV_ADDR(search_enabled)==0x2387b34u,"source and search");
_Static_assert(BBK_DICT_NAV_ADDR(field_7b38)==0x2387b38u,"state byte");
#endif
