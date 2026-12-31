/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_OPTION_IMAGES_H
#define NATIVE_OPTION_IMAGES_H
#include <stddef.h>
#include "native_gui_rom_data.h"

/* Factory icon, option backgrounds and power overlays. The raw rows use two
 * bits per pixel. The trailing bytes are ROM alignment, outside the bitmap.
 * Panel, strip and tile names with numbers identify unassigned art only. */
struct GuiBank_alarm_format_images {
    struct { struct GuiResourceImage header; unsigned char rows[64][8]; } settings_icon;
    struct { struct GuiResourceImage header; unsigned char rows[120][40]; } shutdown;
    struct { struct GuiResourceImage header; unsigned char rows[120][40]; } standby;
    struct { struct GuiResourceImage header; unsigned char rows[120][40]; } backlight;
    struct { struct GuiResourceImage header; unsigned char rows[120][40]; } browse;
    struct { struct GuiResourceImage header; unsigned char rows[200][40]; } key_tone;
    struct { struct GuiResourceImage header; unsigned char rows[200][40]; } key_tone_layer;
    struct { struct GuiResourceImage header; unsigned char rows[16][10]; } volume_focus;
    struct { struct GuiResourceImage header; unsigned char rows[140][33]; } panel_140;
    struct { struct GuiResourceImage header; unsigned char rows[138][33], trailing[2]; } panel_138;
    struct { struct GuiResourceImage header; unsigned char rows[24][5]; } thumb;
    struct { struct GuiResourceImage header; unsigned char rows[24][5]; } thumb_pressed;
    struct { struct GuiResourceImage header; unsigned char rows[40][34]; } strip_136;
    struct { struct GuiResourceImage header; unsigned char rows[8][4]; } tile_2229ed0;
    struct { struct GuiResourceImage header; unsigned char rows[8][4]; } tile_2229f00;
    struct { struct GuiResourceImage header; unsigned char rows[25][7], trailing[1]; } calibration_current;
    struct { struct GuiResourceImage header; unsigned char rows[15][4]; } calibration_last;
    struct { struct GuiResourceImage header; unsigned char rows[120][40]; } brightness;
    struct { struct GuiResourceImage header; unsigned char rows[120][40]; } handwriting;
    struct { struct GuiResourceImage header; unsigned char rows[68][33]; } power_mode4;
    struct { struct GuiResourceImage header; unsigned char rows[90][33], trailing[2]; } power_mode2;
    struct { struct GuiResourceImage header; unsigned char rows[70][33], trailing[2]; } power_mode1;
    struct { struct GuiResourceImage header; unsigned char rows[63][33], trailing[1]; } power_mode3;
    struct { struct GuiResourceImage header; unsigned char rows[86][35], trailing[2]; } power_mode7;
};
_Static_assert(sizeof(struct GuiBank_alarm_format_images)==0x10fb0 &&
               offsetof(struct GuiBank_alarm_format_images,settings_icon)==0 &&
               offsetof(struct GuiBank_alarm_format_images,power_mode7)==0x103dc,
               "option and power image bank");
#define BBK_OPTION_GRAPHIC(field) (0x221e7c8u+offsetof(struct GuiBank_alarm_format_images,field))
#endif
