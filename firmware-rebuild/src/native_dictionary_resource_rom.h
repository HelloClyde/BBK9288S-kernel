/* SPDX-License-Identifier: Apache-2.0
 * Two adjoining read-only records compiled by rom_app_data. Byte arrays
 * are supplied from the local factory image, not embedded in this header.
 */
#ifndef NATIVE_DICTIONARY_RESOURCE_ROM_H
#define NATIVE_DICTIONARY_RESOURCE_ROM_H
#include "native_gui_rom_data.h"
struct GuiBank_dictionary_marker {
    struct { struct GuiResourceImage header; unsigned char rows[12][3]; } image_2206824;
};
struct GuiBank_dictionary_speech {
    unsigned char bank_path[28], read_mode[4], open_error[32];
    unsigned char title[12], memory_error[12], playing[16];
    unsigned char font_indices[8], font_heights[12], font_widths[12];
};
extern const struct GuiBank_dictionary_marker native_app_rom_dictionary_marker;
extern const struct GuiBank_dictionary_speech native_app_rom_dictionary_speech;
#define BBK_DICT_MARKER_ADDR 0x2206824u
#define BBK_DICT_SPEECH_ROM(m) (BBK_DICT_MARKER_ADDR+sizeof(native_app_rom_dictionary_marker)+offsetof(struct GuiBank_dictionary_speech,m))
_Static_assert(sizeof(native_app_rom_dictionary_marker)==52 && sizeof(native_app_rom_dictionary_speech)==136,"dictionary ROM extents");
_Static_assert(BBK_DICT_SPEECH_ROM(bank_path)==0x2206858u && BBK_DICT_SPEECH_ROM(playing)==0x22068b0u,"bank path and status");
_Static_assert(BBK_DICT_SPEECH_ROM(font_indices)==0x22068c0u && BBK_DICT_SPEECH_ROM(font_heights)==0x22068c8u &&
               BBK_DICT_SPEECH_ROM(font_widths)==0x22068d4u && sizeof(native_app_rom_dictionary_speech.font_heights)==12,
               "face selection and width table offsets");
#endif
