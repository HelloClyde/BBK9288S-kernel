/* SPDX-License-Identifier: Apache-2.0
 * Factory build labels, serial rates, heap diagnostics, and the two time
 * dialogs occupy one contiguous ROM bank. The city offset is a signed
 * count of minutes, with no daylight saving adjustment in this table. */
#ifndef NATIVE_TIME_CITY_ROM_H
#define NATIVE_TIME_CITY_ROM_H
#include "native_launcher_font_files.h"
enum { BBK_CITY_COUNT=21, BBK_SERIAL_RATES=5 };
struct BbkTimeCity {
    unsigned char name[32];
    int offset_minutes;
};
struct GuiBank_event_and_serial {
    struct BbkFontReloadText font_reload;
    unsigned baud_rates[BBK_SERIAL_RATES];
    unsigned char heap_title[28], heap_columns[28], heap_line[20], heap_full[28];
    struct BbkTimeCity cities[BBK_CITY_COUNT];
    unsigned char settings_help[564], city_help[304];
};
extern const struct GuiBank_event_and_serial native_app_rom_event_and_serial;
/* The original readers perform integer address arithmetic. Preserve their
 * access width and index domain, including the six-bit city index. */
#define BBK_EVENT_TEXT(member) (0x222f954u+offsetof(struct GuiBank_event_and_serial,member))
#define BBK_SERIAL_RATE(i) (BBK_EVENT_TEXT(baud_rates)+(unsigned)(i)*sizeof(unsigned))
#define BBK_CITY_FIELD(i,member) (BBK_EVENT_TEXT(cities)+(unsigned)(i)*sizeof(struct BbkTimeCity)+offsetof(struct BbkTimeCity,member))
_Static_assert(sizeof(struct BbkTimeCity)==36 && offsetof(struct BbkTimeCity,offset_minutes)==32,"city field offsets");
_Static_assert(BBK_SERIAL_RATE(0)==0x222fa00u && BBK_EVENT_TEXT(heap_title)==0x222fa14u,"rates and heap diagnostics");
_Static_assert(BBK_CITY_FIELD(0,name)==0x222fa7cu && BBK_CITY_FIELD(0,offset_minutes)==0x222fa9cu,"city directory");
_Static_assert(BBK_EVENT_TEXT(settings_help)==0x222fd70u && BBK_EVENT_TEXT(city_help)==0x222ffa4u,"time help pages");
_Static_assert(0x222f954u+sizeof(native_app_rom_event_and_serial)==0x22300d4u,"time icon follows help");
#endif
