/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_SETTINGS_RESOURCES_H
#define NATIVE_SETTINGS_RESOURCES_H
#include <stddef.h>
#include "native_settings_record.h"
#include "native_gui_rom_data.h"

/* The two consecutive factory rows use the exact on-disk record format.
 * Their padding bytes remain part of the image. */
struct GuiBank_settings_defaults {
    settings_record28 initial, limits;
};
struct GuiBank_slider_images {
    struct {
        struct GuiResourceImage header;
        unsigned char rows[12][2];
    } normal, pressed;
};
struct GuiBank_slider_name {
    unsigned char slider[12];
};
_Static_assert(sizeof(struct GuiBank_settings_defaults)==56 &&
               offsetof(struct GuiBank_settings_defaults,limits)==28,
               "settings initial and maximum rows");
_Static_assert(sizeof(struct GuiBank_slider_images)==80 &&
               offsetof(struct GuiBank_slider_images,pressed)==40 &&
               offsetof(struct GuiBank_slider_images,normal.rows)==16,
               "7 x 12 two-bit slider thumbs");
_Static_assert(sizeof(struct GuiBank_slider_name)==12,"slider control class");

/* The ROM linker script asserts each base. Keep the original volatile byte
 * reads and each call site's immediate address materialization. */
#define BBK_SETTINGS_LIMIT(member) (0x221099cu+offsetof(struct GuiBank_settings_defaults,limits.member))
#define BBK_SLIDER_IMAGE(member) (0x22109d4u+offsetof(struct GuiBank_slider_images,member))
#define BBK_SLIDER_NAME (0x2210a24u+offsetof(struct GuiBank_slider_name,slider))
#endif
