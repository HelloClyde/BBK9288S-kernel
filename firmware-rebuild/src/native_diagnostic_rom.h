/* SPDX-License-Identifier: Apache-2.0
 * GUI and serial demonstration resources. Retain the established
 * vowel and consonant fields and name unused image strips by order. */
#ifndef NATIVE_DIAGNOSTIC_ROM_H
#define NATIVE_DIAGNOSTIC_ROM_H
#include "native_gui_rom_data.h"
struct GuiBank_dictionary_icon {
    struct {struct GuiResourceImage header;unsigned char rows[64][8];} list_icon;
};
struct GuiBank_dictionary_samples {
    unsigned char vowels[192],consonants[176];
};
struct GuiBank_dictionary_panels {
    struct {struct GuiResourceImage header;unsigned char rows[174][40];} list_background;
    struct {struct GuiResourceImage header;unsigned char rows[48][40];} strip0,strip1;
};
struct GuiBank_diagnostic_labels {
    unsigned char interrupt_enable[16],rtc_counter[16],rtc_alarm[16],alarm_minute[16],alarm_hour[16];
    unsigned char help[36],confirm_exit[28],notice[8],title[8];
    unsigned char sent[8],blank[8],multiline[8],outgoing[56],edit[8],serial_title[16];
    unsigned char listbox[8],listbox3[12],number[4],short_label[8],long_label[24];
    unsigned char ok[4],rotate_button[12],rotate_title[16],heap_title[4],demo_start[12],demo_end[12];
};
extern const struct GuiBank_dictionary_icon native_app_rom_dictionary_icon;
extern const struct GuiBank_dictionary_samples native_app_rom_dictionary_samples;
extern const struct GuiBank_dictionary_panels native_app_rom_dictionary_panels;
extern const struct GuiBank_diagnostic_labels native_app_rom_diagnostic_labels;
#define BBK_DIAG_ICON(m) (0x2206d08u+offsetof(struct GuiBank_dictionary_icon,m))
#define BBK_DIAG_PANEL(m) (0x2207088u+offsetof(struct GuiBank_dictionary_panels,m))
#define BBK_DIAG_TEXT(m) (0x2209ae8u+offsetof(struct GuiBank_diagnostic_labels,m))
_Static_assert(0x2206d08u+sizeof(native_app_rom_dictionary_icon)==0x2206f18u,"list icon");
_Static_assert(0x2206f18u+sizeof(native_app_rom_dictionary_samples)==0x2207088u,"sample text");
_Static_assert(0x2207088u+sizeof(native_app_rom_dictionary_panels)==0x2209ae8u,"list panels");
_Static_assert(0x2209ae8u+sizeof(native_app_rom_diagnostic_labels)==0x2209c64u,"test window text");
#endif
