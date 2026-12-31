/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_PREFERENCES_ROM_H
#define NATIVE_PREFERENCES_ROM_H
#include <stddef.h>
#include "native_gui_rom_data.h"

/* Menu icons are two vertically stacked states. The reminder screen uses
 * separate full-frame artwork for the background and the selected region. */
struct BbkPreferenceIcon {
    struct GuiResourceImage header;
    unsigned char rows[64][8];
};
struct BbkPreferencePanel {
    struct GuiResourceImage header;
    unsigned char rows[200][40];
};
struct GuiBank_preferences_images {
    struct BbkPreferenceIcon reminder;
    struct BbkPreferenceIcon version;
    struct BbkPreferenceIcon handwriting;
    struct BbkPreferenceIcon backlight;
    struct BbkPreferenceIcon brightness;
    struct BbkPreferenceIcon calibrate;
    struct BbkPreferenceIcon browse;
    struct BbkPreferenceIcon volume;
    struct BbkPreferenceIcon standby;
    struct BbkPreferenceIcon shutdown;
    struct BbkPreferencePanel reminder_layer;
    struct BbkPreferencePanel reminder_panel;
    struct BbkPreferenceIcon key_tone;
};
/* MainProc uses twelve-byte menu items. The window creation code uses
 * a different table of ten-byte caption slots with the same visible text. */
struct GuiBank_preferences_labels {
    unsigned char title[11][10];
    unsigned char title_padding[2];
    unsigned char help_standby[324];
    unsigned char help_shutdown[332];
    unsigned char help_backlight[340];
    unsigned char help_browse[380];
    unsigned char help_handwriting[296];
    unsigned char help_key_tone[304];
    unsigned char help_brightness[304];
    unsigned char help_menu[300];
    unsigned char help_reminder[264];
    unsigned char help_version[284];
    unsigned char help_volume[320];
    unsigned char product_text[2896];
    unsigned char list_class[8];
    unsigned char empty[4];
    unsigned char menu[11][12];
    unsigned char caption[12];
    unsigned char tap[8];
    unsigned char crosshair[16];
    unsigned char calibrate_caption[16];
    unsigned char version_format[8];
    unsigned char model[12];
    unsigned char version[8];
    unsigned char typeface[8];
    unsigned char charset[4];
    unsigned char view_class[12];
    unsigned char backlight_minutes[24];
    unsigned char backlight_always[20];
    unsigned char handwriting_second[32];
    unsigned char handwriting_tenths[32];
    unsigned char brightness_value[16];
    unsigned char browse_delay[32];
    unsigned char browse_manual[28];
    unsigned char shutdown_minutes[24];
    unsigned char standby_minutes[24];
    unsigned char speech_volume[16];
    unsigned char music_volume[16];
    unsigned char save_question[28];
    unsigned char save_caption[12];
};
_Static_assert(sizeof(struct GuiBank_preferences_images)==0x5550 &&
               offsetof(struct GuiBank_preferences_images,reminder_panel)==0x33f0,
               "settings image bank");
_Static_assert(sizeof(struct GuiBank_preferences_labels)==0x1b60 &&
               offsetof(struct GuiBank_preferences_labels,menu)==0x1944 &&
               offsetof(struct GuiBank_preferences_labels,caption)==0x19c8,
               "settings title tables");
#define BBK_PREF_IMAGE(field) (0x2210a30u+offsetof(struct GuiBank_preferences_images,field))
#define BBK_PREF_TEXT(field) (0x2215f80u+offsetof(struct GuiBank_preferences_labels,field))
/* Compute fixed addresses in the original unsigned arithmetic domain.
 * No array dereference occurs here, even for an invalid option index. */
#define BBK_PREF_ROW(field,index) (BBK_PREF_TEXT(field)+(unsigned)(index) * \
    (unsigned)sizeof(((struct GuiBank_preferences_labels *)0)->field[0]))
#endif
