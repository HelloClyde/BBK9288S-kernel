/* SPDX-License-Identifier: Apache-2.0
 * These resource addresses are guest values in a fixed ROM layout. The
 * same types back the actual C definitions. Field offsets and the complete
 * read-only payload are verified by the local product data generator.
 */
#ifndef NATIVE_GUI_CORE_RESOURCES_H
#define NATIVE_GUI_CORE_RESOURCES_H
#include "native_gui_rom_data.h"

struct GuiBank_drawing {
double sine_49_to_90[42];
unsigned char expand[4][4][16];
unsigned char start_mask[4];
unsigned char end_mask[4];
unsigned char reverse_nibble[16];
unsigned char keep_first[4];
unsigned char keep_last[4];
unsigned char background[4][16];
unsigned char foreground[4][16];
unsigned char rgb[16][3];
unsigned char reserved[4];
unsigned char format[4];
unsigned char bitmap_error[48];
unsigned char font_error[40];
unsigned char incore_error[44];
};
_Static_assert(sizeof(struct GuiBank_drawing)==940,"GuiBank_drawing extent");
#define GUI_DRAW_DATA(member) (0x209a000u + offsetof(struct GuiBank_drawing,member))

struct GuiBank_all_fonts {
unsigned char all[4];
};
_Static_assert(sizeof(struct GuiBank_all_fonts)==4,"GuiBank_all_fonts extent");
#define GUI_FONT_KEY(member) (0x209a3c8u + offsetof(struct GuiBank_all_fonts,member))

struct GuiBank_numeric_formats {
unsigned char signed_format[4];
unsigned char unsigned_format[4];
};
_Static_assert(sizeof(struct GuiBank_numeric_formats)==8,"GuiBank_numeric_formats extent");
#define GUI_NUMBER(member) (0x209a52cu + offsetof(struct GuiBank_numeric_formats,member))

struct GuiBank_message_text {
unsigned char button[8];
unsigned char caption[8];
unsigned char static_class[8];
unsigned char default_text[8];
};
_Static_assert(sizeof(struct GuiBank_message_text)==32,"GuiBank_message_text extent");
#define GUI_MESSAGE_TEXT(member) (0x209a6b0u + offsetof(struct GuiBank_message_text,member))

struct GuiBank_control_images {
struct { struct GuiResourceImage header; unsigned char rows[12][3];  } image_209a6e8;
struct { struct GuiResourceImage header; unsigned char rows[12][3];  } image_209a71c;
struct { struct GuiResourceImage header; unsigned char rows[12][3];  } image_209a750;
struct { struct GuiResourceImage header; unsigned char rows[12][3];  } image_209a784;
struct { struct GuiResourceImage header; unsigned char rows[12][3];  } image_209a7b8;
struct { struct GuiResourceImage header; unsigned char rows[12][3];  } image_209a7ec;
struct { struct GuiResourceImage header; unsigned char rows[12][3];  } image_209a820;
struct { struct GuiResourceImage header; unsigned char rows[12][3];  } image_209a854;
struct { struct GuiResourceImage header; unsigned char rows[39][18]; unsigned char trailing[2]; } image_209a888;
struct { struct GuiResourceImage header; unsigned char rows[12][4];  } image_209ab58;
struct { struct GuiResourceImage header; unsigned char rows[12][4];  } image_209ab98;
struct { struct GuiResourceImage header; unsigned char rows[12][4];  } image_209abd8;
struct { struct GuiResourceImage header; unsigned char rows[12][4];  } image_209ac18;
struct { struct GuiResourceImage header; unsigned char rows[11][9]; unsigned char trailing[1]; } image_209ac58;
struct { struct GuiResourceImage header; unsigned char rows[12][4];  } image_209accc;
struct { struct GuiResourceImage header; unsigned char rows[12][4];  } image_209ad0c;
struct { struct GuiResourceImage header; unsigned char rows[12][4];  } image_209ad4c;
struct { struct GuiResourceImage header; unsigned char rows[12][4];  } image_209ad8c;
struct { struct GuiResourceImage header; unsigned char rows[7][2]; unsigned char trailing[2]; } image_209adcc;
struct { struct GuiResourceImage header; unsigned char rows[7][2]; unsigned char trailing[2]; } image_209adec;
struct { struct GuiResourceImage header; unsigned char rows[7][2]; unsigned char trailing[2]; } image_209ae0c;
struct { struct GuiResourceImage header; unsigned char rows[7][2]; unsigned char trailing[2]; } image_209ae2c;
struct { struct GuiResourceImage header; unsigned char rows[14][4];  } image_209ae4c;
struct { struct GuiResourceImage header; unsigned char rows[14][4];  } image_209ae94;
struct { struct GuiResourceImage header; unsigned char rows[14][4];  } image_209aedc;
struct { struct GuiResourceImage header; unsigned char rows[14][4];  } image_209af24;
struct { struct GuiResourceImage header; unsigned char rows[12][4];  } image_209af6c;
struct { struct GuiResourceImage header; unsigned char rows[12][4];  } image_209afac;
struct { struct GuiResourceImage header; unsigned char rows[12][4];  } image_209afec;
struct { struct GuiResourceImage header; unsigned char rows[12][4];  } image_209b02c;
};
_Static_assert(sizeof(struct GuiBank_control_images)==2436,"GuiBank_control_images extent");
#define GUI_CONTROL_IMAGE(name) (0x209a6e8u + offsetof(struct GuiBank_control_images,GUI_ASSET_##name))
#define GUI_ASSET_up image_209a6e8
#define GUI_ASSET_up_alt image_209a71c
#define GUI_ASSET_down image_209a750
#define GUI_ASSET_down_alt image_209a784
#define GUI_ASSET_left image_209a7b8
#define GUI_ASSET_left_alt image_209a7ec
#define GUI_ASSET_right image_209a820
#define GUI_ASSET_right_alt image_209a854
#define GUI_ASSET_control_glyphs image_209a888
#define GUI_ASSET_check image_209ab58
#define GUI_ASSET_check_selected image_209ab98
#define GUI_ASSET_check_disabled image_209abd8
#define GUI_ASSET_check_selected_disabled image_209ac18
#define GUI_ASSET_list_checks image_209ac58
#define GUI_ASSET_radio image_209accc
#define GUI_ASSET_radio_selected image_209ad0c
#define GUI_ASSET_radio_disabled image_209ad4c
#define GUI_ASSET_radio_selected_disabled image_209ad8c
#define GUI_ASSET_glyph_18 image_209adcc
#define GUI_ASSET_glyph_19 image_209adec
#define GUI_ASSET_glyph_20 image_209ae0c
#define GUI_ASSET_glyph_21 image_209ae2c
#define GUI_ASSET_maximize image_209ae4c
#define GUI_ASSET_minimize image_209ae94
#define GUI_ASSET_close image_209aedc
#define GUI_ASSET_glyph_25 image_209af24
#define GUI_ASSET_submenu image_209af6c
#define GUI_ASSET_submenu_selected image_209afac
#define GUI_ASSET_submenu_disabled image_209afec
#define GUI_ASSET_submenu_selected_disabled image_209b02c

struct GuiBank_startup_text {
unsigned char keys[3][8];
unsigned char empty[4];
unsigned char graphics[44];
unsigned char string_heap[48];
unsigned char menu[28];
unsigned char control[32];
unsigned char desktop[24];
unsigned char free_queue[28];
unsigned char message_queue[24];
unsigned char engine[36];
unsigned char screen_dc[32];
unsigned char colors[48];
unsigned char resources[32];
unsigned char timer[28];
unsigned char event[36];
unsigned char fs_init[20];
unsigned char fs_failure[16];
unsigned char format_start[20];
unsigned char model[12];
unsigned char format_done[20];
unsigned char fs_corrupt[20];
unsigned char poweroff[20];
unsigned char spaces[20];
unsigned char gui_init[24];
unsigned char login[24];
unsigned char notice[12];
unsigned char percent[4];
unsigned char help_class[8];
unsigned char blank[4];
unsigned char help_caption[8];
};
_Static_assert(sizeof(struct GuiBank_startup_text)==700,"GuiBank_startup_text extent");
#define GUI_STARTUP_TEXT(member) (0x20cf3b4u + offsetof(struct GuiBank_startup_text,member))

struct GuiBank_skin_images {
unsigned offsets[34];
struct { struct GuiResourceImage header; unsigned char rows[16][9];  } image_20cf6f8;
struct { struct GuiResourceImage header; unsigned char rows[16][9];  } image_20cf798;
struct { struct GuiResourceImage header; unsigned char rows[16][9];  } image_20cf838;
struct { struct GuiResourceImage header; unsigned char rows[16][9];  } image_20cf8d8;
struct { struct GuiResourceImage header; unsigned char rows[16][9];  } image_20cf978;
struct { struct GuiResourceImage header; unsigned char rows[16][9];  } image_20cfa18;
struct { struct GuiResourceImage header; unsigned char rows[16][7];  } image_20cfab8;
struct { struct GuiResourceImage header; unsigned char rows[16][7];  } image_20cfb38;
struct { struct GuiResourceImage header; unsigned char rows[16][9];  } image_20cfbb8;
struct { struct GuiResourceImage header; unsigned char rows[16][9];  } image_20cfc58;
struct { struct GuiResourceImage header; unsigned char rows[240][40];  } image_20cfcf8;
struct { struct GuiResourceImage header; unsigned char rows[14][6];  } image_20d2288;
struct { struct GuiResourceImage header; unsigned char rows[14][6];  } image_20d22ec;
struct { struct GuiResourceImage header; unsigned char rows[14][6];  } image_20d2350;
struct { struct GuiResourceImage header; unsigned char rows[14][6];  } image_20d23b4;
struct { struct GuiResourceImage header; unsigned char rows[14][6];  } image_20d2418;
struct { struct GuiResourceImage header; unsigned char rows[14][6];  } image_20d247c;
struct { struct GuiResourceImage header; unsigned char rows[115][40];  } image_20d24e0;
struct { struct GuiResourceImage header; unsigned char rows[14][6];  } image_20d36e8;
struct { struct GuiResourceImage header; unsigned char rows[14][6];  } image_20d374c;
struct { struct GuiResourceImage header; unsigned char rows[14][6];  } image_20d37b0;
struct { struct GuiResourceImage header; unsigned char rows[14][6];  } image_20d3814;
struct { struct GuiResourceImage header; unsigned char rows[14][7]; unsigned char trailing[2]; } image_20d3878;
struct { struct GuiResourceImage header; unsigned char rows[14][7]; unsigned char trailing[2]; } image_20d38ec;
struct { struct GuiResourceImage header; unsigned char rows[16][4];  } image_20d3960;
struct { struct GuiResourceImage header; unsigned char rows[16][4];  } image_20d39b0;
struct { struct GuiResourceImage header; unsigned char rows[19][9]; unsigned char trailing[1]; } image_20d3a00;
struct { struct GuiResourceImage header; unsigned char rows[19][9]; unsigned char trailing[1]; } image_20d3abc;
struct { struct GuiResourceImage header; unsigned char rows[19][9]; unsigned char trailing[1]; } image_20d3b78;
struct { struct GuiResourceImage header; unsigned char rows[19][9]; unsigned char trailing[1]; } image_20d3c34;
struct { struct GuiResourceImage header; unsigned char rows[19][9]; unsigned char trailing[1]; } image_20d3cf0;
struct { struct GuiResourceImage header; unsigned char rows[19][9]; unsigned char trailing[1]; } image_20d3dac;
struct { struct GuiResourceImage header; unsigned char rows[19][9]; unsigned char trailing[1]; } image_20d3e68;
struct { struct GuiResourceImage header; unsigned char rows[19][9]; unsigned char trailing[1]; } image_20d3f24;
};
_Static_assert(sizeof(struct GuiBank_skin_images)==18800,"GuiBank_skin_images extent");
#define GUI_SKIN_FIELD(member) (0x20cf670u + offsetof(struct GuiBank_skin_images,member))

struct GuiBank_hdc_fonts {
unsigned char file[28];
unsigned char mode[4];
unsigned char charset[4];
unsigned char regular[8];
unsigned char ibold[8];
unsigned char bold[8];
unsigned char italic[8];
unsigned char rbf[4];
unsigned char read[4];
};
_Static_assert(sizeof(struct GuiBank_hdc_fonts)==76,"GuiBank_hdc_fonts extent");
#define GUI_HDC_FONT(member) (0x20d3ffcu + offsetof(struct GuiBank_hdc_fonts,member))

struct GuiBank_gif_control {
unsigned char tail[12];
unsigned char left[12];
unsigned char right[8];
unsigned char lead[8];
unsigned char class_name[8];
unsigned char malloc_error[28];
unsigned char signature[4];
unsigned char version_87[4];
unsigned char version_89[4];
};
_Static_assert(sizeof(struct GuiBank_gif_control)==88,"GuiBank_gif_control extent");
#define GUI_PAGE_DATA(member) (0x20d4078u + offsetof(struct GuiBank_gif_control,member))

#endif
