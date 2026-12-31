/* SPDX-License-Identifier: Apache-2.0
 * Contiguous launcher ROM records. These contain only layouts. The ROM
 * builder reads image contents from the verified original input, checks
 * the factory 2 bpp headers and asserts every offset when compiling.
 * Names for images without a verified consumer retain the index or
 * address suffix. Row padding belongs to its preceding image.
 */
#ifndef NATIVE_SHELL_RESOURCES_H
#define NATIVE_SHELL_RESOURCES_H
#include "native_gui_rom_data.h"

struct GuiBank_application_icons {
struct GuiIconPair application[11];
struct GuiDefaultIconPair fallback;
};
_Static_assert(sizeof(struct GuiBank_application_icons)==8032,"application_icons size");

struct GuiBank_shell_images {
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_00;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_01;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_02;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_03;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_04;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_05;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_06;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_07;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_08;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_09;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_10;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_11;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_12;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_13;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_14;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_15;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_16;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_17;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_18;
struct { struct GuiResourceImage header; unsigned char rows[64][8];  } strip_19;
struct { struct GuiResourceImage header; unsigned char rows[16][26];  } banner_102x16;
struct { struct GuiResourceImage header; unsigned char rows[25][22]; unsigned char trailing[2]; } volume_background;
struct { struct GuiResourceImage header; unsigned char rows[194][22];  } start_normal;
struct { struct GuiResourceImage header; unsigned char rows[194][22];  } start_selected;
struct { struct GuiResourceImage header; unsigned char rows[46][40];  } tabs_normal;
struct { struct GuiResourceImage header; unsigned char rows[46][40];  } tabs_selected;
struct { struct GuiResourceImage header; unsigned char rows[10][5]; unsigned char trailing[2]; } battery_0;
struct { struct GuiResourceImage header; unsigned char rows[10][5]; unsigned char trailing[2]; } battery_1;
struct { struct GuiResourceImage header; unsigned char rows[10][5]; unsigned char trailing[2]; } battery_3;
struct { struct GuiResourceImage header; unsigned char rows[10][5]; unsigned char trailing[2]; } battery_4;
struct { struct GuiResourceImage header; unsigned char rows[20][40];  } status_normal;
struct { struct GuiResourceImage header; unsigned char rows[20][40];  } status_active;
struct { struct GuiResourceImage header; unsigned char rows[17][5]; unsigned char trailing[3]; } symbol_5c20;
struct { struct GuiResourceImage header; unsigned char rows[17][5]; unsigned char trailing[3]; } symbol_5c88;
struct { struct GuiResourceImage header; unsigned char rows[18][5]; unsigned char trailing[2]; } mode_1;
struct { struct GuiResourceImage header; unsigned char rows[18][5]; unsigned char trailing[2]; } mode_2;
struct { struct GuiResourceImage header; unsigned char rows[18][5]; unsigned char trailing[2]; } mode_3;
struct { struct GuiResourceImage header; unsigned char rows[18][5]; unsigned char trailing[2]; } mode_4;
struct { struct GuiResourceImage header; unsigned char rows[18][5]; unsigned char trailing[2]; } mode_5;
struct { struct GuiResourceImage header; unsigned char rows[18][5]; unsigned char trailing[2]; } mode_6;
struct { struct GuiResourceImage header; unsigned char rows[18][5]; unsigned char trailing[2]; } mode_7;
struct { struct GuiResourceImage header; unsigned char rows[18][5]; unsigned char trailing[2]; } mode_8;
struct { struct GuiResourceImage header; unsigned char rows[18][5]; unsigned char trailing[2]; } mode_default;
struct { struct GuiResourceImage header; unsigned char rows[20][40];  } status_clock_bar;
struct { struct GuiResourceImage header; unsigned char rows[80][30];  } clock_popup;
struct { struct GuiResourceImage header; unsigned char rows[20][5];  } slider_first;
struct { struct GuiResourceImage header; unsigned char rows[20][5];  } slider_second;
struct { struct GuiResourceImage header; unsigned char rows[20][8];  } start_pressed;
struct { struct GuiResourceImage header; unsigned char rows[240][40];  } usb_panel;
struct { struct GuiResourceImage header; unsigned char rows[174][40];  } category_4;
struct { struct GuiResourceImage header; unsigned char rows[100][38];  } tip_pressed;
struct { struct GuiResourceImage header; unsigned char rows[100][38];  } tip_background;
struct { struct GuiResourceImage header; unsigned char rows[19][10]; unsigned char trailing[2]; } tip_disabled;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_01;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_02;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_03;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_04;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_05;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_06;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_07;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_08;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_09;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_10;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_11;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_12;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_13;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_14;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_15;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_16;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } tip_17;
struct { struct GuiResourceImage header; unsigned char rows[42][30];  } panel_2320;
struct { struct GuiResourceImage header; unsigned char rows[20][40];  } bar_281c;
};
_Static_assert(sizeof(struct GuiBank_shell_images)==78780,"shell_images size");

struct GuiBank_help_text {
unsigned char help_gbk[5636];
};
_Static_assert(sizeof(struct GuiBank_help_text)==5636,"help_text size");

/* Keyed by pinned ROM bases: usable by both SDK code and constant
 * initializers, with no extra lookup, storage or runtime relocation. */
#define BBK_SHELL_IMAGE(field) (0x21cf790u + offsetof(struct GuiBank_shell_images,field))
#define BBK_FALLBACK_ICON (0x21cd830u + offsetof(struct GuiBank_application_icons,fallback))
#define BBK_HOME_HELP_TEXT (0x21e2b4cu + offsetof(struct GuiBank_help_text,help_gbk))
_Static_assert(BBK_FALLBACK_ICON==0x21cf358u,"fallback icon record");
#endif
