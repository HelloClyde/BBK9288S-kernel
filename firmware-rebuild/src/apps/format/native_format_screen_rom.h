/* SPDX-License-Identifier: Apache-2.0
 * Fixed localized records from the stock build input. The two wake prompts
 * share the last 32 bytes of the bank with the format dialog strings. */
#ifndef NATIVE_FORMAT_SCREEN_ROM_H
#define NATIVE_FORMAT_SCREEN_ROM_H
struct GuiBank_format_labels {
    char help[216];
    char warning_top[20], warning_bottom[20], press_ok[24], restart_note[24];
    char progress_class[12], first_confirm[16], caption[8], repeat_confirm[24];
    char in_progress[16], volume_label[12], complete[12], title[8];
    char wake_top[16], wake_bottom[16];
};
extern const struct GuiBank_format_labels native_app_rom_format_labels;
#define BBK_FORMAT_TEXT(field) (0x222f778u + __builtin_offsetof(struct GuiBank_format_labels,field))
_Static_assert(sizeof(native_app_rom_format_labels)==444 &&
               BBK_FORMAT_TEXT(progress_class)==0x222f8a8u &&
               BBK_FORMAT_TEXT(volume_label)==0x222f8f4u &&
               BBK_FORMAT_TEXT(wake_bottom)+16u==0x222f934u,
               "format labels and wake prompts");
#endif
