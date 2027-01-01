/* SPDX-License-Identifier: Apache-2.0
 * Fixed 2bpp app strips. The historical power_images section actually
 * holds 12 dictionary/search icons and the formatting utility icon. */
#ifndef NATIVE_BUILTIN_IMAGES_H
#define NATIVE_BUILTIN_IMAGES_H
#include "native_gui_rom_data.h"
struct BuiltinIconStrip {
    struct GuiResourceImage header;
    unsigned char rows[64][8];
};
struct GuiBank_power_images {
    struct BuiltinIconStrip contemporary, bilingual, vocabulary, new_words;
    struct BuiltinIconStrip modern_chinese, english_chinese, idioms, chinese_english;
    struct BuiltinIconStrip phrases, classical, search, downloads, format;
};
struct GuiBank_playlist_image { struct BuiltinIconStrip player; };
extern const struct GuiBank_power_images native_app_rom_power_images;
extern const struct GuiBank_playlist_image native_app_rom_playlist_image;
#define BBK_BUILTIN_IMAGE(member) (0x21e5b10u+offsetof(struct GuiBank_power_images,member))
#define BBK_PLAYLIST_IMAGE(member) (0x2233c18u+offsetof(struct GuiBank_playlist_image,member))
_Static_assert(sizeof(struct BuiltinIconStrip)==528,"32x64 2bpp strip");
_Static_assert(0x21e5b10u+sizeof(native_app_rom_power_images)==0x21e75e0u,"icons and registry boundary");
_Static_assert(0x2233c18u+sizeof(native_app_rom_playlist_image)==0x2233e28u,"player strip and error captions");
#endif
