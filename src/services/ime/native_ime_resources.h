/* SPDX-License-Identifier: Apache-2.0
 * Fixed ROM records used by the IME, handwriting and keyboard controls.
 * These are numeric guest addresses, never host pointers. The same C types
 * back the const definitions in gui_rom_data.py. Their sizes and offsets
 * are checked when compiling both the resource bank and the consumers.
 */
#ifndef NATIVE_IME_RESOURCES_H
#define NATIVE_IME_RESOURCES_H
#include "native_gui_rom_data.h"

struct GuiBank_ime_images {
struct { struct GuiResourceImage header; unsigned char rows[48][40];  } image_218f150;
struct { struct GuiResourceImage header; unsigned char rows[48][40];  } image_218f8e0;
struct { struct GuiResourceImage header; unsigned char rows[48][40];  } image_2190070;
struct { struct GuiResourceImage header; unsigned char rows[48][40];  } image_2190800;
struct { struct GuiResourceImage header; unsigned char rows[48][40];  } image_2190f90;
struct { struct GuiResourceImage header; unsigned char rows[48][40];  } image_2191720;
struct { struct GuiResourceImage header; unsigned char rows[16][4];  } image_2191eb0;
struct { struct GuiResourceImage header; unsigned char rows[16][4];  } image_2191f00;
struct { struct GuiResourceImage header; unsigned char rows[48][40];  } image_2191f50;
struct { struct GuiResourceImage header; unsigned char rows[48][40];  } image_21926e0;
struct { struct GuiResourceImage header; unsigned char rows[48][40];  } image_2192e70;
struct { struct GuiResourceImage header; unsigned char rows[48][40];  } image_2193600;
struct { struct GuiResourceImage header; unsigned char rows[48][40];  } image_2193d90;
struct { struct GuiResourceImage header; unsigned char rows[48][40];  } image_2194520;
struct { struct GuiResourceImage header; unsigned char rows[16][4];  } image_2194cb0;
struct { struct GuiResourceImage header; unsigned char rows[16][4];  } image_2194d00;
struct { struct GuiResourceImage header; unsigned char rows[16][4];  } image_2194d50;
struct { struct GuiResourceImage header; unsigned char rows[16][4];  } image_2194da0;
struct { struct GuiResourceImage header; unsigned char rows[56][40];  } image_2194df0;
struct { struct GuiResourceImage header; unsigned char rows[56][40];  } image_21956c0;
struct { struct GuiResourceImage header; unsigned char rows[36][40];  } image_2195f90;
struct { struct GuiResourceImage header; unsigned char rows[36][40];  } image_2196540;
struct { struct GuiResourceImage header; unsigned char rows[13][5]; unsigned char trailing[3]; } image_2196af0;
struct { struct GuiResourceImage header; unsigned char rows[13][5]; unsigned char trailing[3]; } image_2196b44;
struct { struct GuiResourceImage header; unsigned char rows[13][6]; unsigned char trailing[2]; } image_2196b98;
struct { struct GuiResourceImage header; unsigned char rows[13][6]; unsigned char trailing[2]; } image_2196bf8;
struct { struct GuiResourceImage header; unsigned char rows[13][5]; unsigned char trailing[3]; } image_2196c58;
struct { struct GuiResourceImage header; unsigned char rows[13][5]; unsigned char trailing[3]; } image_2196cac;
struct { struct GuiResourceImage header; unsigned char rows[13][5]; unsigned char trailing[3]; } image_2196d00;
struct { struct GuiResourceImage header; unsigned char rows[13][6]; unsigned char trailing[2]; } image_2196d54;
struct { struct GuiResourceImage header; unsigned char rows[13][6]; unsigned char trailing[2]; } image_2196db4;
struct { struct GuiResourceImage header; unsigned char rows[13][6]; unsigned char trailing[2]; } image_2196e14;
};
_Static_assert(sizeof(struct GuiBank_ime_images)==32036,"GuiBank_ime_images extent");
#define IME_IMAGE(name) ((unsigned)&native_gui_rom_ime_images + offsetof(struct GuiBank_ime_images,IME_ASSET_##name))
#define IME_ASSET_uppercase image_218f150
#define IME_ASSET_lowercase image_218f8e0
#define IME_ASSET_punctuation_a image_2190070
#define IME_ASSET_punctuation_b image_2190800
#define IME_ASSET_strokes image_2190f90
#define IME_ASSET_digits image_2191720
#define IME_ASSET_next_page image_2191eb0
#define IME_ASSET_previous_page image_2191f00
#define IME_ASSET_lowercase_down image_2191f50
#define IME_ASSET_punctuation_a_down image_21926e0
#define IME_ASSET_uppercase_down image_2192e70
#define IME_ASSET_punctuation_b_down image_2193600
#define IME_ASSET_digits_down image_2193d90
#define IME_ASSET_strokes_down image_2194520
#define IME_ASSET_previous_page_down image_2194cb0
#define IME_ASSET_next_page_down image_2194d00
#define IME_ASSET_previous_page_disabled image_2194d50
#define IME_ASSET_next_page_disabled image_2194da0
#define IME_ASSET_grid image_2194df0
#define IME_ASSET_grid_down image_21956c0
#define IME_ASSET_row image_2195f90
#define IME_ASSET_row_down image_2196540
#define IME_ASSET_row_next_disabled image_2196af0
#define IME_ASSET_row_previous_disabled image_2196b44
#define IME_ASSET_grid_previous_disabled image_2196b98
#define IME_ASSET_grid_next_disabled image_2196bf8
#define IME_ASSET_row_column_1 image_2196c58
#define IME_ASSET_row_column_2_disabled image_2196cac
#define IME_ASSET_row_column_3_disabled image_2196d00
#define IME_ASSET_grid_column_0 image_2196d54
#define IME_ASSET_grid_column_1_disabled image_2196db4
#define IME_ASSET_grid_column_2_disabled image_2196e14

_Static_assert(sizeof(struct GuiImeCharacterTables)==222976,"GuiImeCharacterTables extent");
#define IME_OFFSET(member) ((unsigned)offsetof(struct GuiImeCharacterTables,member))
#define IME_CHARACTER_BASE ((unsigned)&native_gui_rom_ime_characters + IME_OFFSET(page))

_Static_assert(sizeof(struct GuiImeKeys)==432,"GuiImeKeys extent");
#define IME_KEY(member) ((unsigned)&native_gui_rom_ime_keys + offsetof(struct GuiImeKeys,member))

struct GuiBank_ime_title {
unsigned char title[4];
};
_Static_assert(sizeof(struct GuiBank_ime_title)==4,"GuiBank_ime_title extent");
#define IME_TITLE ((unsigned)&native_gui_rom_ime_title + offsetof(struct GuiBank_ime_title,title))

extern const struct GuiImeKeys native_gui_rom_ime_keys;
extern const struct GuiImeCharacterTables native_gui_rom_ime_characters;
extern const struct GuiBank_ime_images native_gui_rom_ime_images;
extern const struct GuiBank_ime_title native_gui_rom_ime_title;
#endif
