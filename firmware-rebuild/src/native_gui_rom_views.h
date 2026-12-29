/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_ROM_VIEWS_H
#define NATIVE_GUI_ROM_VIEWS_H
#include "native_gui_core_resources.h"
#include "native_gui_font_rom.h"

/* These same owner objects exist at their factory locations in both links. */
extern const struct GuiBank_control_images native_gui_rom_control_images;
extern const struct GuiBank_gif_control native_gui_rom_gif_control;
extern const struct GuiBank_drawing native_gui_rom_drawing;
extern const struct GuiBank_startup_text native_gui_rom_startup_text;

#define GUI_BUTTON_GLYPHS ((const unsigned char*)&native_gui_rom_control_images.GUI_ASSET_control_glyphs)
#define GUI_PACKED_TAIL_MASKS ((const volatile unsigned char*)native_gui_rom_gif_control.tail)
#define GUI_ROW_KEEP_LOW ((const volatile unsigned char*)native_gui_rom_gif_control.left)
#define GUI_ROW_KEEP_HIGH ((const volatile unsigned char*)native_gui_rom_gif_control.right)

/* Default initialization reads 17 RGB triples. The 17th starts in the
 * zero padding that follows rgb, so view the bytes of the whole object. */
#define GUI_SYSTEM_RGB ((const volatile unsigned char*)&native_gui_rom_drawing + offsetof(struct GuiBank_drawing,rgb))
_Static_assert(offsetof(struct GuiBank_drawing,rgb)==752 &&
               offsetof(struct GuiBank_drawing,reserved)==800 &&
               sizeof(native_gui_rom_drawing.reserved)>=3,"17 consecutive RGB triples");
_Static_assert(offsetof(struct GuiBank_gif_control,left)==12 &&
               offsetof(struct GuiBank_gif_control,right)==24 &&
               sizeof(native_gui_rom_gif_control.right)>=8,"packed edge masks");
#define GUI_MAIN_CLASS ((const char*)native_gui_rom_system_names.main_class)
#define GUI_GB2312_LABEL ((const char*)native_gui_rom_dialog_labels.bitmap_name)

/* Allocating an empty caption and creating a control without a caption
 * return two distinct ROM pointers even though each points to a NUL. */
#define GUI_EMPTY_CAPTION (native_gui_rom_system_names.empty)
#define GUI_EMPTY_ALLOCATION ((const char*)native_gui_rom_startup_text.empty)
_Static_assert(offsetof(struct GuiBank_gif_control,tail)==0 &&
               sizeof(native_gui_rom_gif_control.tail)==12,"2-bit row masks");
_Static_assert(offsetof(struct GuiBank_control_images,GUI_ASSET_control_glyphs)==416 &&
               offsetof(struct GuiBank_system_names,main_class)==72 &&
               offsetof(struct GuiBank_system_names,empty)==84 &&
               offsetof(struct GuiBank_startup_text,empty)==24 &&
               offsetof(struct GuiBank_dialog_labels,bitmap_name)==388,"window defaults");
#endif
